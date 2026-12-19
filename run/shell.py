"""One local MCP tool, restricted to system binaries/libraries and the trial directory."""

import os, sys, ctypes as c, subprocess as sp, json, resource


def restrict():
    libc = c.CDLL(None, use_errno=True)

    def ok(n):
        if n < 0:
            raise OSError(c.get_errno(), os.strerror(c.get_errno()))
        return n

    rights = (1 << 15) - 1
    fd = ok(libc.syscall(444, c.byref(c.c_uint64(rights)), 8, 0))
    for path, mask in [
        ("/usr", 13),
        ("/lib", 13),
        ("/lib64", 13),
        ("/bin", 13),
        ("/dev/null", 6),
        ("/dev/urandom", 4),
        (".", rights),
    ]:
        if not os.path.exists(path):
            continue
        p = os.open(path, os.O_PATH)
        ok(libc.syscall(445, fd, 1, c.byref((c.c_uint64 * 2)(mask, p)), 0))
        os.close(p)
    ok(libc.prctl(38, 1, 0, 0, 0))
    ok(libc.syscall(446, fd, 0))
    os.close(fd)
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.restype = c.c_void_p
    ctx = c.c_void_p(lib.seccomp_init(0x7FFF0000))
    for name in [
        "socket",
        "socketpair",
        "ptrace",
        "process_vm_readv",
        "process_vm_writev",
        "kill",
        "tkill",
        "tgkill",
        "io_uring_setup",
    ]:
        ok(
            lib.seccomp_rule_add(
                ctx, 0x50001, lib.seccomp_syscall_resolve_name(name.encode()), 0
            )
        )
    ok(lib.seccomp_load(ctx))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64000000, 64000000))
    resource.setrlimit(resource.RLIMIT_AS, (2**31, 2**31))


def run(command):
    try:
        r = sp.run(
            ["/bin/bash", "--noprofile", "--norc", "-c", command],
            preexec_fn=restrict,
            stdout=sp.PIPE,
            stderr=sp.STDOUT,
            timeout=45,
            env=dict(
                PATH="/usr/bin:/bin",
                HOME=os.getcwd(),
                TMPDIR=os.getcwd(),
                LANG="C.UTF-8",
                PYTHONDONTWRITEBYTECODE="1",
            ),
        )
        return (
            str(r.returncode)
            + "\n"
            + r.stdout[:65000].decode(errors="replace")
            + ("\n[truncated]" if len(r.stdout) > 65000 else "")
        )
    except Exception as e:
        return str(e)


if __name__ == "__main__":
    os.chdir(sys.argv[1])
    for line in sys.stdin:
        q = json.loads(line)
        if "id" not in q:
            continue
        m = q["method"]
        if m == "initialize":
            result = dict(
                protocolVersion=q["params"]["protocolVersion"],
                capabilities={"tools": {}},
                serverInfo={"name": "lab", "version": "1"},
            )
        elif m == "tools/list":
            result = {
                "tools": [
                    dict(
                        name="shell",
                        description="Run Bash in your task directory. Python 3, rg, grep, awk and ordinary shell commands available. Files persist. Returns exit status then up to 65,000 bytes. 45 seconds per command.",
                        inputSchema={
                            "type": "object",
                            "properties": {"command": {"type": "string"}},
                            "required": ["command"],
                        },
                    )
                ]
            }
        elif m == "tools/call":
            cmd = q["params"]["arguments"]["command"]
            result = {"content": [{"type": "text", "text": run(cmd)}]}
        else:
            result = {}
        print(json.dumps(dict(jsonrpc="2.0", id=q["id"], result=result)), flush=True)
