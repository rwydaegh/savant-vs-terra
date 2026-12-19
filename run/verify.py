"""Recompute the public scores and confirm the paired inputs without model access."""

import csv
from collections import Counter
from pathlib import Path


def verify(path):
    rows = list(csv.DictReader(path.open()))
    assert len(rows) == 382
    main_count = sum(r["comparison"] == "main" and r["model"] == "terra" for r in rows)
    assert main_count == 178
    pairs = {}
    for r in rows:
        k = r["comparison"], r["project"]
        assert r["model"] in ("savant", "terra")
        pair = pairs.setdefault(k, {})
        assert r["model"] not in pair
        pair[r["model"]] = r
        assert r["finish"] in ("completed", "stop", "response.completed")
        grades = [int(r[g]) for g in ["grade1", "grade2"]]
        assert all(0 <= g <= 100 for g in grades)
        assert sum(grades) / 2 == float(r["score"])
        assert float(r["seconds"]) > 0
        assert r["terra_effort"] == ("medium" if k[0] == "terra-medium" else "high")
        if r["model"] == "terra":
            assert 0 < int(r["peak"]) <= 237500
        else:
            assert r["peak"] == r["input"]
        n, c, w, o = map(int, [r["input"], r["cached"], r["write"], r["output"]])
        expected = (
            (n - c) * 0.1 + c * 0.01 + o * 0.5
            if r["model"] == "savant"
            else n - c - w + c * 0.05 + w * 1.25 + o * 5
        ) / 1e6
        assert abs(float(r["cost"]) - expected) < 1e-8
    assert Counter(k for k, i in pairs) == Counter(
        {
            "main": main_count,
            "larger": sum(k == "larger" for k, i in pairs),
            "terra-medium": 10,
            "savant-high": 3,
        }
    )
    assert (
        len(
            {
                pair["terra"]["project_url"]
                for (k, i), pair in pairs.items()
                if k == "main"
            }
        )
        == main_count
    )
    for (k, i), pair in pairs.items():
        a, b = pair["savant"], pair["terra"]
        assert (
            a["source_sha256"]
            == b["source_sha256"]
            == pairs["larger" if k == "larger" else "main", i]["terra"]["source_sha256"]
        )
        assert a["request_sha256"] == b["request_sha256"]
        if k == "larger":
            prev = pairs["main", "p" + i[1:]]["savant"]
            assert a["project_url"] == prev["project_url"] and int(a["input"]) > int(
                prev["input"]
            )
        if k not in ("main", "larger"):
            m = "savant" if k == "terra-medium" else "terra"
            same = pairs["main", i][m]
            for field in ["seconds", "input", "cached", "output", "cost", "calls"]:
                assert pair[m][field] == same[field]
            if k == "savant-high":
                assert (
                    a["savant_effort"] == "high"
                    and pairs["main", i]["savant"]["savant_effort"] == "low"
                )
    for group in ["main", "terra-medium", "savant-high"]:
        diffs = [
            float(p["savant"]["score"]) - float(p["terra"]["score"])
            for (k, i), p in pairs.items()
            if k == group
        ]
        print(
            group,
            "Savant",
            sum(x > 0 for x in diffs),
            "Terra",
            sum(x < 0 for x in diffs),
            "ties",
            diffs.count(0),
        )


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[1] / "measurements.csv")
