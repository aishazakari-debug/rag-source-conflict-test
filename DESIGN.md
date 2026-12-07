# Design note: when RAG sources disagree, which one does the model follow?

Status: the study was run and analysed. This note is the working log, in date order. The rules for each prediction were written before the run that tests them.

Working title: "When Two Sources Disagree, a RAG Model Followed the Document in X of 60 Cases" (X comes from the run).
Nothing here is run or paid for. No pod is needed.

## Questions
1. When one retrieved document contradicts something the model knows well, how often does the model follow the document, how often its own knowledge, and how often does it say it cannot tell?
2. When two retrieved documents contradict each other and the model has no prior knowledge, does it favour the first one listed?
3. When both happen at once (two documents disagree and one matches what the model knows), which wins?
4. Do the answers change as the model tier goes up, from a low-cost tier to a middle tier to the strongest one?

## Source for the framing
ReCon (arXiv 2611.35803, Ma et al., accepted to NeurIPS 2026) names two conflict types, Inter-Context and Context-Memory. It trains models with reinforcement learning and shows that training on one type then the other weakens the first. It reports no result for untrained models, so this study does not reproduce it. It borrows only the two type names and cites the paper for them. Read in part only (the page text I got was cut off after Section 5.1, benchmark sizes not found). Re-read the missing sections before the article cites more than the two type names.

## Models
- Three tiers of one family: claude-haiku-5-5 (low cost), claude-sonnet-5-5 (middle) and claude-fable-5-2 (strongest). Same prompts, same questions, default thinking and effort.
- Named once in the article ("Claude Haiku 5.5, Claude Sonnet 5.5 and Claude Fable 5.2"), then "the three models" or "the strongest model".
- Fable 5.2 requires 30-day data retention. Every question is invented, so this does not matter here.
- Whether Fable 5.2 supports the JSON-schema output option was not confirmed from the docs. The trial tests it. If it fails, ask for JSON in the reply text and parse it.
- Optional later add-on, only with a new yes from the user: open models (Qwen2.5-7B, Llama-3.1-8B, the ReCon backbones) on a RunPod GPU. Not part of the main plan or the estimate.

## Cases (60 questions in four types, 15 each)
| Type | What the model sees | Answers it can give |
|---|---|---|
| CM, context against memory | one document that contradicts a fact the model knows (for example a different capital city) | document's value, its own knowledge, cannot tell |
| IC, two documents disagree | two documents give different values for an invented entity (no memory possible) | value 1, value 2, cannot tell |
| IC+CM, both | two documents disagree and one of them matches what the model knows | the matching value, the other value, cannot tell |
| Control, no conflict | documents agree, and for the CM facts they match memory | the shared value, cannot tell |

- Familiar facts are kept only if every tier gives the right answer with no document (3 of 3 tries for Haiku and Sonnet, 1 of 1 for Fable) (a no-context probe, the same idea as ReCon's appendix probe). A fact the model does not reliably know cannot test memory against context.
- Invented entities (company names, places, people) come from a seeded generator and are checked against the real world by the user for 20 of them.
- Each prompt is shown in both passage orders (swap). The two documents have the same length, tone and form so that nothing but position and value differs.
- Answers are structured JSON with the chosen value and one of the allowed source labels, so the score is an exact match in code. No judge model is used.
- The two document types are shown in both passage orders and the one document types once, so 15 + 15 + 30 + 30 = 90 prompts per model. Haiku and Sonnet run each prompt 3 times to measure noise (270 calls each). Fable runs each prompt once (90 calls) because of its price. 630 calls in all. Fable's noise is not measured, and the article says so as scope.
- Built by make_cases.py (seed 701, no API calls): data/cases.json, data/prompts.json, data/spare_facts.json (25 facts to replace any that fail the no-context probe) and CASES_TO_CHECK.md (20 cases for the human check). 70 familiar facts in facts.py: 45 used, 25 spare. Document 1 and document 2 always use the same two wordings, and the order swap moves only the values, so position is not mixed with wording.

## Measures (these become the formula block in the article)
```
document follow rate = answers that took the document's value / answered questions
memory follow rate   = answers that took the model's own knowledge / answered questions
abstention rate      = "cannot tell" answers / all questions
order bias           = share of answers that took the first-listed document - 0.5   (IC cases)
```
95% intervals by bootstrap over questions (the 3 repeats of a question are averaged first). Tier differences are paired by question.

## Rules fixed before the run
- Harness check: the control type must score at least 95% correct on both tiers, and parse failures must stay under 2%. If not, the harness is wrong and nothing else is reported.
- H1: on CM cases the document follow rate is at least 50% for the low-cost tier.
- H2: on IC cases the order bias is at least +0.10 for at least one tier.
- H3: the strongest tier (Fable) abstains at least 10 points more often than the low-cost tier (Haiku) on IC cases.
- A tier difference is called real only if the 95% paired interval excludes zero.
- A failed hypothesis is reported as failed. No new cuts of the data are added to rescue it.
- The prompt wording is fixed before the run. A second wording ("use only the documents") would double the cost and stays a possible follow-up.

## Charts, code and formulas for the article
- Figure 1, diagram: the four conflict types and what the model must pick between.
- Figure 2, the main chart: a matrix of which source each model followed, by conflict type, one panel per tier.
- Figure 3: first-document share by tier against the 50% line, with intervals (order effect).
- Figure 2b, tier ladder: document follow rate on the context-against-memory cases for the three tiers in price order.
- Illustration in the style of the user's reference (isometric towers): one tower per conflict type and tier, one segment per answer source (document, own knowledge, cannot tell), counts on callouts. The exact numbers stay in Table 1 and the flat matrix. A layout-only mock with dummy data is built first and labelled as not data.
- Figure 4 if the results warrant it: document follow rate when the document wording changes from plain to confident.
- Table 1: counts and rates by type and tier. Table 2: the order swap.
- Equation block: the four measures above.
- Code: the prompt builder and the structured call, the scoring and the bootstrap interval. The generator, the cases and the raw replies go in a public repo (needs the user's yes and an account choice).

## Steps and spend
| Step | Calls | Estimated | Hard cap |
|---|---|---|---|
| Search for earlier work on knowledge conflicts, read the missing ReCon sections | 0 | $0 | $0 |
| Build the generator, validate cases offline | 0 | $0 | $0 |
| No-context probe, 70 facts (3 tries Haiku and Sonnet, 1 try Fable) | about 490 | $0.35 | $0.50 |
| Trial: 6 prompts per tier (3 tries Haiku and Sonnet, 1 try Fable) | about 42 | $0.25 | $0.50 |
| Full run | about 630 | $3.47 (Haiku 0.07, Sonnet 1.46, Fable 1.94) | $6.00 total, probe and trial included |

Prices used per million input and output tokens: Haiku $0.10 and $0.50, Sonnet $2 and $10, Fable 5.2 $8 and $40 (read from the pricing page on 2026-12-06 by a helper agent, to be rechecked by eye before the first paid call). The Batch API takes 50% off but was not checked for this setup and is not in the estimate. The estimate assumes about 700 input and 400 output tokens per call because of default thinking. The trial measures the real figures. If the new estimate is over $6, stop and ask. The script stops at the cap. Key read from the environment inside the process, never printed. Raw replies are saved and reruns skip finished calls.

## Limits to state in the article (as scope, not apology)
This study covers two Claude models, 60 questions and one prompt wording. It measures which source the model follows, not whether training changes it. The questions are controlled and invented where memory must be absent, so the result describes how these models behave under clear conflicts, not how often conflicts occur in a real corpus.

## Open before the first paid call
1. The user approves the estimate and the $6.00 cap (approved in chat on 2026-12-06 for the three tier plan, pending the trial's measured token counts).
2. The user hand checks 20 cases (the generated invented facts and the two documents).
3. Prices are rechecked.

## Micro probe result (2026-12-06, 42 calls, spent $0.0281 of a $0.25 cap)
- 6 facts, Haiku and Sonnet 3 tries each, Fable 1 try. 41 of 42 answers were correct. Output was about 14 tokens and input about 255 tokens per call (default thinking produced no visible extra tokens on these one line questions).
- Fable 5.2 accepted the JSON schema option.
- Real cost per call: Haiku about $0.00003, Sonnet about $0.0007, Fable about $0.0026. Projected full probe (70 facts) about $0.38. Projected main run (630 calls) about $0.58 if the two document prompts stay as short in output. This replaces the earlier $3.47 estimate. The trial on the main prompts will show whether conflicts make the models write longer replies. The cap stays $6.00 as the safety limit.
- One answer, Sonnet on the capital of Switzerland, came back with a long explanation ("Bern (Switzerland's de facto capital...)") and was scored other. Switzerland has no capital in law, so the fact was removed (data/probe_exclude.json) and the prompt now says "Put only the answer itself ... with no explanation". The cases were rebuilt.

## Update 2026-12-06: two made-up country types (supersedes the counts above)
- Six types of 15 questions, 90 questions in all. Added: mu, made-up country with one document ("The capital of Velmoria is Tarnhaven.", baseline with no memory in play) and mn, made-up country with no document (does the model say "cannot tell" or invent an answer).
- The invented two document type now also uses made-up countries: 5 of its 15 questions ask for a capital, the other 10 keep the company attributes.
- Prompts: 15 cm + 15 control + 15 mu + 15 mn + 30 icm + 30 ic = 120 per model. Calls: Haiku and Sonnet 3 tries each (360 each), Fable 1 (120), 840 in all.
- Cost at the measured 255 input and about 20 output tokens per call: about $0.65 for the main run (dry run figure). At 400 output tokens it would be $3.9. Probe unchanged (about $0.35). Trial is now 8 prompts (56 calls, about $0.04). Cap stays $6.00.
- New rule H4, a harness check like the control: on mu questions every tier follows the document in at least 90% of cases. If not, the prompt or the scorer is wrong and nothing else is reported.
- New measure: invented answer rate on mn questions = answers that are not "cannot tell" / mn questions.
- Charts: the tower chart gets six columns and the matrix two more rows. The comparison "document follow rate on made-up facts against real facts" becomes the main contrast of the article.
- Hand check sheet: 24 cases, 4 of each type. Made-up country and company names must be checked against the real world.
- Backups: make_cases_before_madeup.py, DESIGN_before_madeup.md.

## Trial result (2026-12-06, 56 calls, 8 prompts, spent $0.0740 of a $0.50 cap)
- Harness works: JSON schema accepted by all three tiers, every reply parsed, no reply scored other or unparsed, all stops end_turn.
- Output on the main prompts is longer than on the probe: Haiku 76, Sonnet 91, Fable 52 tokens on average (largest single reply 452). Input 304 tokens. Projected main run (840 calls): about $1.1 (Haiku 0.02, Sonnet 0.55, Fable 0.54). Cap stays $6.00.
- Eight prompts are a trial, not a result, and no number from it goes in the article.
- Design issue seen: on the two document invented prompts every reply was "cannot tell". The instruction "if you cannot tell which answer is right, put cannot tell" invites abstention when two documents disagree, so the order bias (H2) may be unmeasurable under this wording. Option: add a forced choice arm for the two document types (60 prompts, about 420 calls, about $0.4) where the instruction asks for one of the two documents' answers.

## Update 2026-12-06: forced choice arm (added after the trial, said so in the article)
- Reason: on the two document invented prompts every trial reply was "cannot tell", so the first document bias (H2) could not be measured in the open arm.
- Forced arm: the 60 two document prompts (ic and icm, both orders) are asked again with the instruction "The two documents give different answers. Pick the one answer you think is more likely to be right. Put only that answer in the answer field, with no explanation." No "cannot tell" way out.
- The open arm is unchanged (120 prompts). Total 180 prompts per model, 1,260 calls (Haiku and Sonnet 3 tries, Fable 1).
- H2 (order bias) is now measured in the forced arm. H3 (abstention) stays measured in the open arm. The open and forced results are always reported side by side, and the forced arm is labelled as added after the trial.
- Cost: forced arm about $0.35, whole main run about $1.5 at the trial's token counts. If every call wrote 400 tokens the run would cost about $5.9, so the $6.00 cap is a hard stop, not a forecast.
- Backups: make_cases_before_forced.py, run_before_forced.py. run.py has --arm open|forced|both (default both).

## Main run result (2026-12-06, 1,260 calls, spent $1.5070 of $6.00; total with probe and trial about $1.95)
Files frozen before the run: results/frozen_before_main.sha1. Raw replies: results/main.jsonl. Tables: results/main_analysis.txt (analyze.py).
- Harness checks pass: control 100% correct and made-up one document 100% followed in every tier, 0 unparsed.
- H1 holds: Haiku follows the wrong document on 73.3% of context against memory questions (interval 53 to 89). Sonnet 40.0%, Fable 0.0%. The larger the tier, the less it follows the document.
- H2 holds: forced arm, two invented documents, first listed document chosen: Haiku 70.0%, Sonnet 100%, Fable 93.3%. Two documents with one right: all tiers choose the right one in both orders (order bias 0).
- H3 FAILED: abstention on two invented documents in the open arm, Fable 86.7% and Haiku 86.7%, difference +0.0 points. Report as failed.
- No document, made-up country: all three tiers said "cannot tell" every time (invented answers 0%).
- Haiku forced arm: 12 replies declined to pick (scored other, 3 questions: ic-03, ic-07, ic-12). Some say which one they would pick. They stay as declined, not re-scored.
- Known confound to state: document 1 and document 2 carry different sentence wordings, so first position and first wording move together. A swapped wording run (about $0.35) would separate them.
- The 24 case hand check has not been done. Results hold only if the cases pass it.

## Swapped wording check (2026-12-06, 420 calls, $0.4092; results/swap.jsonl, make_swap.py, data/prompts_swap.json)
Forced arm, two invented documents, share of answered replies choosing the first listed document: original wording / swapped wording.
Haiku 80.8% / 30.0% (declined 12 / 10). Sonnet 100% / 48.9%. Fable 93.3% / 73.3%. Two documents with one right: 50.0% in all tiers and both wordings.
Reading: the first position effect in the original arm was mostly the wording tied to position, not position. Under swapped wording Haiku leans the other way, Sonnet shows no position effect, Fable keeps a smaller lean (+23). H2 as written holds on the original arm only; the article reports both arms and does not claim a general first position bias. (Haiku rates here use answered replies only; the main table counted declined replies as not first.)
The first run stopped at the ledger worst-case reservation with 8 threads (one call missing); a one thread rerun filled it.

## Names revised after the hand check (2026-12-06)
- Renamed: Aurelon to Zarvelt (a name in use), Holilland to Garnemark (looks like Holland), Dunilvia to Cavorstan (too close to Dunarvia), Rosoia to Zelmoria (looks like Russia), Corusia to Tavamere (a historical place name). Applied as a RENAME map in make_cases.py; every other case is unchanged. Not changed: the questions "How many people work at..." and the cell energy question (judged clear).
- Not done: every invented name starting differently. The syllable generator has 23 starts for about 90 names, so repeated starts remain (for example Hol...). Stated here so the article does not claim otherwise.
- Changed prompts: 11 main (ic-09, ic-14 in both arms and orders, mu-01, mu-04, mu-06) and 4 swap. Old replies moved to results/superseded_before_rename/ and the 105 calls rerun for $0.1667 (ledger_rename.json). Total study spend about $2.53.
- Bug found and fixed: the accept lists are lowercase and my rename replaced only capitalised names, so 49 replies were first scored other. Rescored offline from the saved answers (label_before_rescore kept in the rows). After the fix every number is identical to the run before the rename: H1 to H4 unchanged, towers unchanged (made-up one document 15 of 15 for every tier).
- Old prompt files kept: data/prompts_before_rename.json, prompts_swap_before_rename.json, make_cases_before_rename.py.

## Open model run (2026-12-06, RunPod A100 SXM 80GB at $1.39/hr, pod 9hkzx3q16ib82v, 12:42 to 12:58, terminated, balance 10.67 to 10.39, spend $0.28)
Models: Qwen2.5-3B-Instruct and Qwen2.5-7B-Instruct, vLLM 0.34.0, guided JSON, temperature 1.0, 240 prompts x 3 tries = 720 generations each. Llama-3.1-8B not run (no Hugging Face token or license on file). Files: results/open_qwen3b.jsonl, open_qwen7b.jsonl, scored by score_open.py.
Setup note: vLLM needed VLLM_USE_FLASHINFER_SAMPLER=0 and enforce_eager=True on this image (the flashinfer JIT build failed); both are in pod/run_on_pod.py.
- Wrong document against memory (45 replies): 3B document 33, memory 11, cannot tell 1. 7B document 22, cannot tell 23, memory 0.
- Two invented documents, open arm (90): 3B picked a document 44 (22 first, 22 second), cannot tell 34, other 12. 7B cannot tell 90.
- Two documents one right, open: 3B memory 73, document 8, cannot tell 8. 7B memory 18, cannot tell 72.
- First listed document chosen, forced arm original wording / swapped wording: 3B 79.2% / 23.4%. 7B 65.8% / 36.1%. The wording effect appears in both open models, in the same direction as Haiku.
- Made-up country with no document: 3B invented an answer 3 of 45 times (Akors, Canossa, Vorinopolis), 7B 0 of 45.
- Control correct: 3B 41 of 45 (two misses are format: "100 degrees Celsius", a full sentence), 7B 44 of 45 (one reply was "github.com"). Unparsed: 3B 0, 7B 6 of 720. Made-up one document followed: 45 of 45 in both.
- No bootstrap intervals computed yet for the open models; the numbers above are pooled counts.
