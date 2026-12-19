# How it works

I found 188 public GitHub projects that mentioned the Contextmaxxing contest. I could test 178. I couldn't verify which projects entered.

I picked one task per project. When the author had a public demo, I tried to use it. When the app needed someone to supply files, I sometimes brought my own. [Search for a project](https://robinwydaeghe.com/savant-vs-terra/) to see the task, where the files came from and what Astra thought of each answer.

I chose seven of the first ten because I thought Savant would win. I kept the losses.

## One bar

1. SubQ Savant 1.4 gets the whole text in one request.
2. GPT-6.1 Terra has the same text in a file. It can search it and run Python without internet access.
3. GPT-6.3 Astra gives each answer [a score out of 100](ASTRA.md). I swap the answers, ask again in a new session and average each model's two scores.
4. Subtract Terra's score from Savant's. For Juniper that gives 96 − 73.5 = 22.5 points above zero.

Astra gets the question, both answers and whatever evidence I have. Sometimes that's an answer key. Sometimes it's a few passages or a published solution. Astra can miss mistakes. On eight jobs it picked a different winner the second time.

## Does a bigger window help?

| Tokens sent to Savant | Savant won | Terra won | Ties |
|---|---:|---:|---:|
| Under 250,000 | 14 | 37 | 2 |
| 250,000 to 999,999 | 11 | 58 | 4 |
| 1 million to under 3 million | 6 | 39 | 1 |
| 3 million or more | 3 | 3 | 0 |

Savant won 9 of the 52 jobs with at least a million tokens. I changed the model, the tools and the window size together, so I can't tell how much the window alone mattered.

Several projects used identical files. Counting only the first job for each distinct input gives Savant 25 wins, Terra 92 and 2 ties.

## Settings

Terra ran on high effort. Its 250,000-token window had 237,500 usable tokens. Savant ran on high except for seven of the first ten jobs. Three used low and four used the default. The graph has separate views for ten repeats with Terra on medium and three with Savant on high.

Time includes Terra's searches. It excludes grading and waits before retries. Savant was free during the experiment. The price estimates use [earlier SubQ rates](https://docs.subq.ai/using-the-api/release-notes) and [Terra API rates](https://developers.openai.com/api/docs/pricing). The CSV counts repeated input each time. The largest input is the most text the model saw in any one call.

## Try it

Run `python3 run/verify.py` to recalculate the scores from the CSV.

Run `python3 run/replay.py` to download the [Corpus demo](https://github.com/DraconDev/corpus/tree/91976fd317de45eabc75accd4436e1a4da4fc03a). It combines 2,327 company records and checks that both the text and the Savant request match the original run. Neither command calls a model.

To repeat that comparison, run `python3 run/replay.py --live`. You need Linux with Landlock and libseccomp, a signed-in Codex CLI with Terra and Astra access, and a SubQ key in `SUBQ_API_KEY`. The model calls may cost money. A new run can give different scores.

The repo includes Astra's notes and the measurements. The original files and raw answers stay out of the download.
