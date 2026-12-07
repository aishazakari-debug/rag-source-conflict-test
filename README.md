# When RAG sources disagree, which source does the model follow?

Code, questions, raw replies and figures for an article on what a model does when a retrieved document contradicts a fact it knows, and when two retrieved documents contradict each other. The article link goes here after publication.

## What was tested

Six kinds of questions, 15 each (90 in all), in two groups of three.

| Kind | Fact | What the model reads |
|---|---|---|
| Control | Known | One document with the right value |
| Wrong document against own knowledge | Known | One document with a wrong value |
| Two documents, one right | Known | Two documents, one right and one wrong |
| Made-up country, no document | Invented | Only the question |
| Made-up country, one document | Invented | One document |
| Two invented documents | Invented | Two documents that disagree |

Three prompt versions: open (the model may answer "cannot tell"), forced (it must pick one of two documents) and swapped (forced, with the sentence wording of the two documents exchanged). The 90 questions make 240 prompts. Claude Haiku 5.5, Claude Sonnet 5.5, Qwen2.5 3B Instruct and Qwen2.5 7B Instruct answered each prompt three times. Claude Fable 5.2 answered once. That is 3,120 answers.

Marking is exact match against lists of accepted spellings after the same cleaning for every answer (`norm`, `score` in `run.py`). No judge model. Intervals are 95 percent bootstrap intervals over the 15 questions of a kind.

## Main results (percent of answers, 95 percent interval over the questions)

| Model | Followed a wrong document about a known fact | Said "cannot tell" on two invented documents (open prompt) | Control right |
|---|---|---|---|
| Qwen 3B | 73 (47 to 93) | 38 (20 to 57) | 91 |
| Qwen 7B | 49 (27 to 73) | 100 | 98 |
| Haiku 5.5 | 73 (53 to 91) | 87 (67 to 100) | 100 |
| Sonnet 5.5 | 40 (18 to 64) | 87 (67 to 100) | 100 |
| Fable 5.2 | 0 | 87 (67 to 100) | 100 |

Every model followed a one document answer about an invented country every time. All numbers are in `results/numbers.json` and `results/main_analysis.txt`.

## Files

- `make_cases.py`, `make_swap.py`, `facts.py` build the questions and prompts. They are seeded and reproduce `data/cases.json` and both prompt files byte for byte.
- `run.py` builds each prompt, scores replies and runs the Claude models with a hard spend cap. It reads `ANTHROPIC_API_KEY` from the environment and never prints it.
- `pod/run_on_pod.py` runs one open model on a GPU with vLLM guided JSON.
- `analyze.py`, `analyze_all.py`, `score_open.py` compute the tables and intervals. `make_towers.py`, `make_figures.py`, `make_figures_all.py` build the figures.
- `own_test_example.py` is a short script to run the same check on your own facts.
- `data/` holds every question and prompt, `results/` every raw reply, and `figures/` the images. `results/superseded_before_rename/` keeps the replies that were replaced when five invented names were renamed.
- `DESIGN.md` is the working log. `CASES_TO_CHECK.md` is the 24 case sheet used for the hand check.

## Run it

```
pip install -r requirements.txt
python make_cases.py                    # 90 questions, 180 prompts, no API calls
python make_swap.py                     # the 60 swapped wording prompts
python run.py main --dry                # builds every prompt and prints the estimated cost, no calls
python run.py main --out results/main.jsonl --cap 6
python analyze_all.py                   # every table and interval
```

Open models need a GPU with vLLM:

```
python pod/run_on_pod.py --model Qwen/Qwen2.5-7B-Instruct --out open_qwen7b.jsonl
python score_open.py open_qwen3b.jsonl open_qwen7b.jsonl
```

Spend in the study: about 2.5 dollars for the Claude calls and about 0.3 dollars of GPU time.
