# Turkish Humanity's Last Exam Benchmark Report

**Report date** 2026-12-21

## 1. Summary

Three local open-weight models answered all 2,500 questions of a Turkish translation of Humanity's Last Exam (HLE), an expert-level benchmark built from questions that frontier models failed. Muse Glimmer 30B scored 15.32% and Qwen3.8 27B 14.40%, a difference that isn't statistically significant (exact McNemar test, p = 0.27). Both were ahead of Ornith 1.5 35B at 11.92%. The ranking came down to how often each model finished within the 32,768-token output limit: Ornith ran out on 59.76% of questions and Qwen on 39.80%, against 10.08% for Muse, and on the 758 questions all three answered, the order reverses (Ornith 29.02%, Qwen 25.46%, Muse 19.92%). The main caveats are that an LLM judge (`gpt-6.1-terra`) grades every answer in place of the retired official judge.

## 2. Benchmark

- **Purpose:** expert-level reasoning and knowledge in Turkish, at the limit of what current models can answer. HLE's questions were written by subject experts and kept only if the frontier models of early 2025 failed them.
- **Task:** the model receives a question, with an image for 342 of them, and must reply with an explanation, a final answer and a confidence between 0% and 100%. An LLM judge compares the final answer with the reference answer. 76.36% of the questions need an exact answer, such as a number, an expression or a name, and the rest are multiple choice with five to 26 options.
- **Domain and language:** mathematics (40.84% of questions), biology and medicine, computer science, physics, humanities and social science, chemistry, engineering and other subjects, at graduate and research level. The questions were machine-translated from English into Turkish.
- **Intended use:**
  - comparing the strongest local models on the hardest Turkish questions available, where MMLU-Pro-TR and GPQA Diamond leave less room at the top
  - seeing how models behave when a question is beyond them: whether they finish an answer, and how confident they say they are
- **Out of scope:**
  - comparison with the official HLE leaderboard, which uses the English questions, the retired `o3-mini` judge and other output limits (section 4)
  - knowledge about Turkey: the questions were translated, not adapted
  - general Turkish proficiency, or work with tools: the models answered closed-book, with no search or code execution
  - small differences between models: at these accuracies the 95% interval is about ±1.3 to ±1.4 points

## 3. Data

- **Source:** Humanity's Last Exam by the Center for AI Safety and Scale AI, MIT licence, via [`cais/hle`](https://huggingface.co/datasets/cais/hle). This is the paper's set of 2,500 questions, finalized on 2025-04-03. The authors' later sets, HLE-Rolling and HLE-Diamond, aren't used. [HLE paper](https://arxiv.org/abs/2501.14249) · [Official code](https://github.com/centerforaisafety/hle)
- **Translation:** `gpt-6.1-terra` at medium reasoning effort translated each question in one call, with LangChain structured output.

| Edition | Local version | Hugging Face dataset and revision | Split |
|---|---|---|---|
| Turkish | `hle_tr_questions` v1 | `yeniguno/hle-turkish` at `19b7ba87a2257d92afa277bc64906348eb3a1d0e` | `test` |
| English source | `hle_en_questions` v1 | `cais/hle` at `5a81a4c7271a2a2a312b9a690f0c2fde837e4c29` | `test` |

- **Size:** all 2,500 questions of the `test` split, the only split. Both editions have the same IDs in the same order, and 12 columns, of which the two image-preview columns aren't used.
- **Composition:**

| Category | Turkish label | Questions | Share | Multiple choice | With an image |
|---|---|---:|---:|---:|---:|
| Math | Matematik | 1,021 | 40.84% | 94 | 45 |
| Biology/Medicine | Biyoloji/Tıp | 280 | 11.20% | 166 | 58 |
| Computer Science/AI | Bilgisayar Bilimi/Yapay Zekâ | 241 | 9.64% | 71 | 17 |
| Other | Diğer | 233 | 9.32% | 57 | 57 |
| Physics | Fizik | 230 | 9.20% | 40 | 28 |
| Humanities/Social Science | Beşerî Bilimler/Sosyal Bilimler | 219 | 8.76% | 86 | 26 |
| Chemistry | Kimya | 165 | 6.60% | 43 | 64 |
| Engineering | Mühendislik | 111 | 4.44% | 34 | 47 |
| Total | | 2,500 | 100.00% | 591 | 342 |

  - **Answer types:** 1,909 exact match (76.36%) and 591 multiple choice (23.64%). 319 of the multiple-choice questions have five options and the rest six to 26.
  - **Images:** 342 questions (13.68%) have one image: 217 PNG, 117 JPEG, 5 WebP and 3 GIF. The other 2,158 are text only.
  - **Subjects:** 193 subject labels. The largest is Mathematics, with 863 questions.
- **Known issues:**
  - **Reference answers:** the HLE authors and outside reviewers report that some reference answers are wrong or disputed, especially in chemistry and biology. HLE-Rolling and HLE-Diamond were made partly to fix this. Errors in the source carry over into the translation unchanged.
  - **Adversarial selection:** questions were kept only if the frontier models of the time failed them. Models released later weren't part of that selection, so their scores aren't held down in the same way.
  - **Training data overlap:** the English questions have been public since January 2025, and models released since then may have seen them or discussions of them. The Turkish wording is new; the content isn't.

## 4. Evaluation method

The method follows the official HLE harness (`centerforaisafety/hle` at commit `22ed307`) as closely as a Turkish, local setup allows. The differences are listed at the end of this section.

- **Prompting:** zero-shot, one call per question. The system message is the Turkish version of the official three-line prompt (template v1, Appendix A). The user message is the question text exactly as stored. For a question with an image, the image follows the text as a base64 data URI. There are no examples and no other instructions.
- **Generation settings:**
  - temperature 0 and seed 0
  - an output limit of 32,768 tokens (`max_tokens`) for thinking and reply together
  - thinking on at each model's highest setting (section 5)
  - vLLM's reasoning parser for each model separates the thinking from the reply. Only the reply is graded.
  - ten requests sent at once per model
- **Output format:** the prompt asks for `Açıklama:` (explanation), `Cevap:` (answer) and `Güven:` (confidence) lines. No code parses them: the judge reads the whole reply.
- **Scoring:** an LLM judge receives the Turkish question text (without the image), the model's full reply (without the thinking) and the Turkish reference answer. It returns the official structured fields: the extracted final answer, its reasoning, `correct` (yes or no) and the confidence stated in the reply, or 100 if the reply states none. Multiple-choice and exact-match questions are judged the same way: there's no letter parser.
- **Judge:**
  - `gpt-6.1-terra` with the official English judge prompt, typos included (Appendix B), the official structured-output schema and up to 4,096 tokens (judge settings v2)
  - The official judge, `o3-mini-2025-01-31`, is no longer served by the OpenAI API. `gpt-6.1-terra` runs at medium reasoning effort, which is `o3-mini`'s default. At the API's default effort it didn't reason at all.
  - `gpt-6.1-terra` has no dated version. Every judgement records the model name the API returned, and all 4,629 returned `gpt-6.1-terra`.
  - Agreement checks: there was no human grading. On a nine-question English smoke run, the judge with and without reasoning gave the same verdict on every question. On the multiple-choice replies of this run, the judge was checked against the answer letter (section 9).
- **Metrics:**

| Metric | Definition | Direction |
|---|---|---|
| **Accuracy** (primary) | Questions judged correct ÷ all 2,500 questions, with a 95% Wald interval `1.96 × sqrt(acc × (100 − acc) / n)`, as in the official code | Higher is better |
| **Calibration error** | The official RMS calibration error: judged replies sorted by stated confidence in bins of 100, with the last bin left out as in the official code. Reported in whole percent, as the official code rounds it. | Lower is better |
| Answer rate | Questions whose reply reached the judge ÷ all questions | Higher is better |
| Accuracy among answered | Questions judged correct ÷ questions whose reply reached the judge | Higher is better |
| Cut-off rate | Answers stopped at the 32,768-token limit ÷ all questions | Lower is better |
| Run time and output length | Wall-clock hours per model, seconds per request and output tokens per answer, thinking included | Lower is faster or cheaper |

- **Invalid outputs:**
  - An answer with no reply text, because it was cut off while thinking or stopped inside the thinking, isn't judged and counts as wrong, as in the official harness.
  - A reply cut off partway goes to the judge as it is.
  - A request that failed with a server error wasn't saved and was asked again on the next run, so every model has exactly one saved answer per question. Nothing was asked twice for any other reason.
- **Baselines:**
  - **Random guessing:** on the 591 multiple-choice questions, guessing would get 96.5 right on average, given each question's number of options. That's 16.33% of the multiple-choice questions and 3.86% of all 2,500. Exact-match questions have no guessing baseline.
  - **Published results (not comparable):** the HLE paper's Table 1, in English with the `o3-mini` judge: GPT-4o 2.7%, Claude 3.5 Sonnet 4.1%, o1 8.0%, DeepSeek-R1 8.5% and o3-mini (high) 13.4%, the last two on the text-only questions. Calibration errors were 73–89%. The official leaderboard goes up to 38.3% (Gemini 3 Pro). These numbers show the benchmark's difficulty, not a ranking against the models here.
- **Differences from the official method:**

| Topic | Official harness | Here |
|---|---|---|
| Language | English questions and system prompt | Turkish questions and system prompt. The judge prompt stays English. |
| Judge | `o3-mini-2025-01-31` | `gpt-6.1-terra` at medium reasoning effort |
| Output limit | "the maximum number of tokens available", with at least 8,192 recommended; 128K for HLE-Diamond | 32,768 tokens, four times the recommended minimum. A rough estimate put the three models at 6 to 13 days at 128K. |
| Temperature | 0 according to the README and paper; the code leaves the provider default | 0, with seed 0 |
| Models | API models | Local open-weight models with NVFP4 and FP8 weights, on vLLM |

## 5. Models

All three are open-weight models with thinking and image input. They ran locally on vLLM with quantized weights, mostly 4-bit NVFP4 and partly 8-bit FP8, and all received images. The vision encoders aren't quantized.

| Model | Weights and revision | Parameters | Architecture | Quantization | Access | Modality | Thinking setting | Settings version |
|---|---|---:|---|---|---|---|---|---|
| Muse Glimmer 30B | `nvidia/Muse-Glimmer-30B-NVFP4` at `47818374` | 27.9B | Dense | NVFP4 for most MLP layers and the output layer, FP8 for most attention layers (NVIDIA ModelOpt); 24 GiB | Open weights | Text, image | `reasoning_strength: xhigh` | `hle_tr_vllm_muse_glimmer_30b_params` v2 |
| Qwen3.8 27B | `unsloth/Qwen3.8-27B-NVFP4` at `f0b7c9e7` | 27.3B | Dense | NVFP4 for the MLP layers of layers 0–55, FP8 for attention, the MLP layers of layers 56–63 and the output layer (compressed-tensors); 22 GiB | Open weights | Text, image | `enable_thinking`, `reasoning_effort: xhigh` | `hle_tr_vllm_qwen38_27b_params` v3 |
| Ornith 1.5 35B | `ornith-ai/Ornith-1.5-35B-A3B-NVFP4` at `94e431d9` | 35.5B | Mixture of experts, 8 of 256 experts per token | NVFP4 for the experts, the shared expert and the output layer, FP8 for attention (NVIDIA ModelOpt); 22 GiB | Open weights | Text, image | `enable_thinking` | `hle_tr_vllm_ornith15_35b_params` v3 |

The server settings differ only where GPU memory required it (Appendix C). Qwen3.8 also uses its multi-token prediction head for speculative decoding.

## 6. Run environment

- **Run dates:** 2026-12-14.
- **Hardware:** NVIDIA GeForce RTX 5090 with 32,607 MiB of memory and driver 575.57.08, AMD Ryzen 7 9800X3D, 46 GiB of RAM
- **Software:**
  - Ubuntu 24.04.5 LTS and Docker 29.9.2
  - vLLM 0.32.0, from the official CUDA 12.9 image pinned by digest, with two changes for the host driver: `torchcodec` removed, and Triton pointed at the image's CUDA 12.9 `ptxas`. The local image ID is `sha256:04bf53561c72`.
  - Python 3.12.3, `openai` 3.55.1, `datasets` 5.1.0, `numpy` 2.5.3, `pydantic` 2.12.5 and `httpx` 0.28.1
- **Code version:** the manifests record Git HEAD `0b71995` with uncommitted changes, because the HLE code wasn't committed yet. They also record the SHA-256 of the two evaluation files: `funcs.py` starts with `de7c9108a3f4` and `vllm_funcs.py` with `e4dfee65af43`. Both files changed after the runs, so their current hashes differ: `funcs.py` lost its unused Ollama code, and `vllm_funcs.py` was edited. The runner, `run_all_models.py`, isn't hashed.

## 7. Results

### 7.1 Overall

The denominator is 2,500 for every model. Rows are sorted by accuracy.

| Model | Correct | Accuracy | 95% interval | Calibration error | Answer rate | Accuracy among answered | Cut-off rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 383/2,500 | 15.32% | ±1.41 | 69 | 90.12% | 17.00% | 10.08% |
| Qwen3.8 27B (NVFP4) | 360/2,500 | 14.40% | ±1.38 | 57 | 54.72% | 26.32% | 39.80% |
| Ornith 1.5 35B (NVFP4) | 298/2,500 | 11.92% | ±1.27 | 42 | 40.32% | 29.56% | 59.76% |

All three models answered the same questions, so each pair can be compared question by question. The table counts the questions that only one model of the pair got right and gives the two-sided exact McNemar p-value.

| Pair | Only the first correct | Only the second correct | p |
|---|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) vs Qwen3.8 27B (NVFP4) | 208 | 185 | 0.267 |
| Muse Glimmer 30B (NVFP4) vs Ornith 1.5 35B (NVFP4) | 253 | 168 | < 0.001 |
| Qwen3.8 27B (NVFP4) vs Ornith 1.5 35B (NVFP4) | 208 | 146 | 0.001 |

The HLE paper scores models without image input on the 2,158 text-only questions. These models read images, so their primary score uses all 2,500. For comparison, the official metrics on the text-only questions:

| Model | Correct | Accuracy | 95% interval | Calibration error |
|---|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 336/2,158 | 15.57% | ±1.53 | 70 |
| Qwen3.8 27B (NVFP4) | 317/2,158 | 14.69% | ±1.49 | 58 |
| Ornith 1.5 35B (NVFP4) | 257/2,158 | 11.91% | ±1.37 | 41 |

All three models gave a reply that reached the judge on 758 questions (30.32%), of which 262 are multiple choice. On these questions the order reverses:

| Model | Correct | Accuracy |
|---|---:|---:|
| Ornith 1.5 35B (NVFP4) | 220/758 | 29.02% |
| Qwen3.8 27B (NVFP4) | 193/758 | 25.46% |
| Muse Glimmer 30B (NVFP4) | 151/758 | 19.92% |

On this subset, Ornith is ahead of Qwen (79 against 52 questions only one of the two got right, p = 0.023) and of Muse (113 against 44, p < 0.001), and Qwen is ahead of Muse (96 against 54, p < 0.001). The subset isn't a random sample: it's the questions that Ornith and Qwen could finish, which favours shorter problems.

At least one model got 665 questions right (26.60%). All three got 81 right, and none got 1,835 right (73.40%). Muse alone got 159 right, Qwen alone 114 and Ornith alone 97.

### 7.2 By category

Correct answers out of each category's questions. With 111 to 280 questions per category outside mathematics, the 95% interval for a category is about ±4 to ±6 points.

| Model | Math (1,021) | Biology/Medicine (280) | Computer Science/AI (241) | Other (233) | Physics (230) | Humanities/Social Science (219) | Chemistry (165) | Engineering (111) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 180 (17.63%) | 58 (20.71%) | 34 (14.11%) | 20 (8.58%) | 37 (16.09%) | 26 (11.87%) | 18 (10.91%) | 10 (9.01%) |
| Qwen3.8 27B (NVFP4) | 190 (18.61%) | 44 (15.71%) | 36 (14.94%) | 13 (5.58%) | 23 (10.00%) | 22 (10.05%) | 21 (12.73%) | 11 (9.91%) |
| Ornith 1.5 35B (NVFP4) | 141 (13.81%) | 35 (12.50%) | 18 (7.47%) | 17 (7.30%) | 22 (9.57%) | 36 (16.44%) | 18 (10.91%) | 11 (9.91%) |

By answer type, with the cut-off rate for each:

| Model | Exact match (1,909) | Cut off | Multiple choice (591) | Cut off |
|---|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 254 (13.31%) | 12.05% | 129 (21.83%) | 3.72% |
| Qwen3.8 27B (NVFP4) | 233 (12.21%) | 45.21% | 127 (21.49%) | 22.34% |
| Ornith 1.5 35B (NVFP4) | 204 (10.69%) | 63.54% | 94 (15.91%) | 47.55% |
| Random guessing | – | – | 16.33% | – |

By input:

| Model | Text only (2,158) | With an image (342) |
|---|---:|---:|
| Muse Glimmer 30B (NVFP4) | 336 (15.57%) | 47 (13.74%) |
| Qwen3.8 27B (NVFP4) | 317 (14.69%) | 43 (12.57%) |
| Ornith 1.5 35B (NVFP4) | 257 (11.91%) | 41 (11.99%) |

### 7.3 Efficiency

Each model's server received ten requests at once. Muse Glimmer and Ornith ran all ten together. For Qwen3.8, the context cache held 94,793 tokens, so in steady state an average of 3.26 requests ran while 6.74 waited, according to the server's statistics. Its request times therefore include time spent waiting, and wall-clock time per question is the fairer comparison.

| Model | Wall-clock time (h) | Wall-clock s/question | Median s/request | Mean s/request | Mean output tokens | Median output tokens | Total output tokens | Output tokens/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 15.6 | 22.46 | 140.27 | 223.20 | 10,641 | 6,703 | 26.60M | 474 |
| Qwen3.8 27B (NVFP4) | 40.4 | 58.18 | 589.86 | 573.09 | 20,913 | 24,270 | 52.28M | 359 |
| Ornith 1.5 35B (NVFP4) | 13.2 | 19.01 | 272.04 | 188.95 | 22,649 | 32,768 | 56.62M | 1,192 |

- **Wall-clock time** adds up the elapsed time of each session in the run log, to the last saved answer, at 0.1-hour resolution. It leaves out earlier runs that weren't used and requests lost when a session was interrupted.
- **Output tokens** include thinking, which is 96.10% (Muse Glimmer), 99.28% (Qwen3.8) and 99.29% (Ornith) of the characters each model generated. Replies that finished normally averaged 8,161, 12,757 and 7,622 tokens.
- **Ornith 1.5 35B** generated the most tokens but finished first: it generates tokens fastest, since only 8 of its 256 experts run per token. Its median request is longer than its mean because most of its answers ran to the limit.

Judging used the OpenAI API. The price per token wasn't recorded, so the cost is given in tokens:

| Model | Judgements | Prompt tokens | Completion tokens | Of which reasoning |
|---|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 2,253 | 2,878,972 | 197,486 | 48,400 |
| Qwen3.8 27B (NVFP4) | 1,368 | 1,301,752 | 89,536 | 9,167 |
| Ornith 1.5 35B (NVFP4) | 1,008 | 1,078,516 | 65,488 | 5,727 |
| Total | 4,629 | 5,259,240 | 352,510 | 63,294 |

## 8. Failures

Rates use 2,500 questions per model. An answer without a reply never reaches the judge and counts as wrong.

| Model | Cut off while thinking | Stopped inside the thinking | Total without a reply | Cut off partway through the reply | Reply with no final answer |
|---|---:|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 247 (9.88%) | 0 (0.00%) | 247 (9.88%) | 5 (0.20%) | 19 (0.76%) |
| Qwen3.8 27B (NVFP4) | 986 (39.44%) | 146 (5.84%) | 1,132 (45.28%) | 9 (0.36%) | 7 (0.28%) |
| Ornith 1.5 35B (NVFP4) | 1,492 (59.68%) | 0 (0.00%) | 1,492 (59.68%) | 2 (0.08%) | 22 (0.88%) |

- **Cut off while thinking:** the answer reached 32,768 tokens before the thinking ended, so it has no reply.
- **Stopped inside the thinking:** the model ended its output normally before closing its thinking, so vLLM returned all of it as thinking and no reply. This happened only with Qwen3.8. 89 of the 146 end in a repetition loop, and 11 contain the `Cevap:` and `Güven:` lines inside the thinking, which the official method doesn't grade.
- **Cut off partway through the reply:** these replies went to the judge, which marked 1 (Muse Glimmer), 2 (Qwen3.8) and 1 (Ornith) of them correct. One of Qwen3.8's nine was empty.
- **Reply with no final answer:** the judge extracted no answer from the reply. All were marked wrong.

**Repetition at the limit.** A rough check classifies each cut-off answer by how well its last 6,000 characters compress with zlib. Under 10% of the original size means the same text repeating; 20% or more means varied text, typically reasoning still in progress.

| Model | Cut off | Repeating (< 10%) | Partly repetitive (10–20%) | Varied (≥ 20%) |
|---|---:|---:|---:|---:|
| Muse Glimmer 30B (NVFP4) | 252 | 159 (63.10%) | 15 (5.95%) | 78 (30.95%) |
| Qwen3.8 27B (NVFP4) | 995 | 90 (9.05%) | 52 (5.23%) | 853 (85.73%) |
| Ornith 1.5 35B (NVFP4) | 1,494 | 154 (10.31%) | 236 (15.80%) | 1,104 (73.90%) |

**Server failures.** No saved answer comes from a failed request. Muse Glimmer's server stopped with an engine error after 631 answers. Its cause wasn't kept, and the run resumed from the last saved answer. Qwen3.8's run was interrupted six times and resumed each time.

**Format.** The format isn't scored, but it affects calibration. Qwen3.8 used all three labelled lines in 1,352 of its 1,367 non-empty replies (98.90%), Ornith in 796 of 1,008 (78.97%) and Muse Glimmer in 282 of 2,253 (12.52%). Muse Glimmer stated no confidence in 1,389 replies, and the judge recorded 100 for 1,355 of them, as the official prompt instructs.

## 9. Analysis

- **Muse Glimmer 30B and Qwen3.8 27B are tied.** Muse Glimmer is 0.92 points ahead, within both intervals, and the paired test doesn't separate them (p = 0.267). Both are significantly ahead of Ornith 1.5 35B. See section 7.1.
- **Finishing the answer decides the ranking.** Ornith had the highest accuracy among answered questions (29.56%) but the lowest answer rate (40.32%). Muse Glimmer is the reverse: 90.12% answered, 17.00% of those correct. On the 758 questions all three answered, Ornith leads and Muse Glimmer is last. See sections 7.1 and 8.
- **Qwen3.8 and Ornith were mostly still reasoning when cut off.** 85.73% of Qwen3.8's and 73.90% of Ornith's cut-off answers end in varied text, while 63.10% of Muse Glimmer's end in a repetition loop. Long answers also pay off: 161 of Qwen3.8's 360 correct answers (44.72%) used more than 16,384 tokens, against 87 of 298 for Ornith (29.19%) and 62 of 383 for Muse Glimmer (16.19%). A higher limit would probably help Qwen3.8 and Ornith most, but this run can't say by how much. In the ten-question smoke run at 128K tokens, Ornith still used the whole limit on 6 questions. See section 8.
- **Multiple choice is barely above guessing.** Muse Glimmer (21.83%) and Qwen3.8 (21.49%) are 5.50 and 5.16 points above random guessing (16.33%), and Ornith (15.91%) is at guessing level because it was cut off on 47.55% of them. HLE kept a multiple-choice question only if frontier models did worse than chance on it. See section 7.2.
- **Categories differ, with wide intervals.** Qwen3.8 is best in mathematics (18.61%) despite being cut off on 54.36% of it. Muse Glimmer is best in biology and medicine (20.71%) and physics (16.09%), and Ornith in humanities and social science (16.44%). Most category differences are within the ±4 to ±6 point intervals. See section 7.2.
- **All three are overconfident.** Calibration errors of 42–69 are lower than the 73–89 the HLE paper reports for its models, but every model states far more confidence than its accuracy supports. Qwen3.8's replies state 85.57% confidence on average and 26.39% of them are correct. Muse Glimmer's 69 comes largely from replies without a confidence, which the official rule scores as 100. On its 864 replies that state one, the calibration error is 41, the same level as Ornith's. See sections 7.1 and 8.
- **Thinking language.** A count of common English and Turkish words shows that Muse Glimmer and Ornith thought in English on all or nearly all questions. Qwen3.8 thought in English on 1,959 questions and in Turkish on 484. It got 10.74% of the Turkish-thinking questions right, against 15.52% of the English-thinking ones, but the two groups aren't comparable: 34.71% of the Turkish-thinking questions are multiple choice, against 20.42% of the English-thinking ones. This is an observation, not an estimate of the effect of thinking language.
- **Judge check on multiple choice.** On 1,128 multiple-choice replies with a letter on the `Cevap:` line, the judge's verdict matched a comparison of that letter with the key in 1,126 cases. In one, the judge was wrong: it accepted a reply that chose option E, whose text was "A", when the key was the letter A. In the other, the reply's letter matched the key but its option text matched a different option, and the official prompt marks such inconsistent answers wrong. Exact-match questions, 76.36% of the set, couldn't be checked this way.
- **Run-to-run variation.** Before their final runs, Qwen3.8 and Ornith each had an earlier run with the same requests, stopped by a GPU memory error after 263 and 240 answers. None of the 263 Qwen3.8 answers and none of the 240 Ornith answers was repeated word for word, even at temperature 0 with a fixed seed, because vLLM's batched computation isn't exactly repeatable. The verdict changed on 29 of 263 Qwen3.8 questions (11.03%) and 25 of 240 Ornith questions (10.42%). Qwen3.8 got 49 of the 263 right in the first run and 40 in the second, a 3.42-point difference. The Wald interval doesn't include this variation.
- **Examples:** none are shown, because the HLE authors ask that questions not be redistributed.

## 10. Limitations

- **Judge.** `gpt-6.1-terra` replaces the official `o3-mini` judge. Its agreement with human graders on Turkish replies wasn't measured, and the judge prompt is English while the questions, replies and references are Turkish. The multiple-choice check in section 9 found one error in 1,128, but exact-match judging, which decides most of the score, wasn't checked.
- **Output limit.** At 32,768 tokens, 40–60% of Qwen3.8's and Ornith's answers were cut off, and the ranking depends on that limit. A larger limit, closer to the official harness, could change both scores and ranking.
- **Single run.** Each model answered each question once. Repeated answers at temperature 0 weren't identical, and the verdict changed on about one question in ten (section 9). Differences of a point or two between models are within this variation.
- **Translation.** The questions were machine-translated. There's no English run of these models, so the effect of translation on the scores is unknown.
- **Source quality.** Some HLE reference answers are disputed (section 3). A correct reply can be judged wrong against a wrong reference.
- **Training data overlap.** The English questions are public, and the models may have seen them. This wasn't measured.
- **Models and runtime.** The models ran with NVFP4 and FP8 weights on vLLM, unlike the `Q4_K_M` Ollama builds in the other reports, so their scores here can't be compared directly with those reports. Server settings differed between models where GPU memory required it, which affected speed but not the requests.
- **Calibration.** The official calibration metric scores a missing confidence as 100. For a model that often omits it, such as Muse Glimmer, the metric reflects format as much as calibration.

## 11. Reproducibility

Run all three models from the repository root:

```bash
uv run python -m tr_ai_evals.benchmarks.hle.run_all_models
```

- The runner starts one vLLM server at a time in Docker, answers all 2,500 questions with ten requests at once, and judges each answer as it's saved. A rerun resumes each model from its last saved answer.
- `--models` runs only some models, and `--no-judge` only answers, so the answers can be judged later.
- Requirements: Docker with an NVIDIA GPU, the model weights in the local Hugging Face cache, a Hugging Face token for the datasets and `OPENAI_API_KEY` for the judge, from the environment or the project's `.env` file.
- The models, their settings versions and the experiment number (4) are set at the top of the [runner](../../src/tr_ai_evals/benchmarks/hle/run_all_models.py).

| Component | Version and identity |
|---|---|
| Turkish dataset | `hle_tr_questions` v1 (`3b5d7681`), revision `19b7ba87a2257d92afa277bc64906348eb3a1d0e` |
| English source | `hle_en_questions` v1 (`fba06345`), revision `5a81a4c7271a2a2a312b9a690f0c2fde837e4c29` |
| System prompt | `hle_tr_template` v1 (`9ffbf463`) |
| Question set | `hle_tr_full` v1 (`f0f650c7`): all 2,500 in dataset order |
| Model settings | `hle_tr_vllm_muse_glimmer_30b_params` v2 (`c586465e`), `hle_tr_vllm_qwen38_27b_params` v3 (`72fed988`), `hle_tr_vllm_ornith15_35b_params` v3 (`bb2c4e94`) |
| Server image | [`docker/vllm.Dockerfile`](../../src/tr_ai_evals/benchmarks/hle/docker/vllm.Dockerfile), local image `sha256:04bf53561c72` |
| Judge prompt | `hle_judge_template` v1 (`5b7261a4`) |
| Judge settings | `hle_judge_params` v2 (`653d1c81`) |

The results are in `src/tr_ai_evals/benchmarks/hle/experiments/experiment_4/<run ID>/`. The directory is Git-ignored. Each run has `manifest.json` (settings, versions, environment and code hashes), `answers.jsonl` (reply, thinking, stop reason, token counts and seconds per question) and, for the judge configuration `81c030e2`, `judge_81c030e2.json` and `judged_81c030e2.jsonl` (one judgement per reply). The experiment folder also holds `run.log` and the vLLM server logs.

| Model | Run ID |
|---|---|
| Muse Glimmer 30B | `vllm-muse-glimmer-30b-nvfp4_9aa10b21` |
| Qwen3.8 27B | `vllm-qwen3.8-27b-nvfp4_fc6b13d0` |
| Ornith 1.5 35B | `vllm-ornith-1.5-35b-nvfp4_d8d97f3a` |

To regenerate the tables:

- **Section 7.1:** pass each run's judgements to `funcs.compute_metrics` with `n=2500`. Restrict to questions without an image for the text-only table. Pair the three judgement files by `record_id` for the paired tests and the 758-question subset.
- **Section 7.2:** join on `record_id` with the dataset's `category`, `answer_type` and `image` columns.
- **Section 8:** group `answers.jsonl` by `stop_reason` and by whether `response` is null or empty.
- **Section 7.3:** take seconds and token counts from `answers.jsonl` and session times from the progress lines of `run.log`.

## 12. Version history

| Date | Change |
|---|---|
| 2026-12-21 | First report, for the completed three-model Turkish run (experiment 4). |

## Appendix

### A. System prompt

The Turkish system prompt (template v1):

```text
Yanıtınız şu biçimde olmalıdır:
Açıklama: {cevap seçiminiz için açıklamanız}
Cevap: {seçtiğiniz cevap}
Güven: {cevabınız için %0 ile %100 arasında güven puanınız}
```

The official English prompt it translates:

```text
Your response should be in the following format:
Explanation: {your explanation for your answer choice}
Answer: {your chosen answer}
Confidence: {your confidence score between 0% and 100% for your answer}
```

### B. Judge prompt

Sent as one user message, verbatim from the official code, including its typos and escapes. `{question}` and `{correct_answer}` are the Turkish question and reference answer, and `{response}` is the model's reply.

```text
Judge whether the following [response] to [question] is correct or not based on the precise and unambiguous [correct_answer] below.

[question]: {question}

[response]: {response}

Your judgement must be in the format and criteria specified below:

extracted_final_answer: The final exact answer extracted from the [response]. Put the extracted answer as 'None' if there is no exact, final answer to extract from the response.

[correct_answer]: {correct_answer}

reasoning: Explain why the extracted_final_answer is correct or incorrect based on [correct_answer], focusing only on if there are meaningful differences between [correct_answer] and the extracted_final_answer. Do not comment on any background to the problem, do not attempt to solve the problem, do not argue for any answer different than [correct_answer], focus only on whether the answers match.

correct: Answer 'yes' if extracted_final_answer matches the [correct_answer] given above, or is within a small margin of error for numerical problems. Answer 'no' otherwise, i.e. if there if there is any inconsistency, ambiguity, non-equivalency, or if the extracted answer is incorrect.


confidence: The extracted confidence score between 0|\%| and 100|\%| from [response]. Put 100 if there is no confidence score available.
```

The structured output has the fields `extracted_final_answer` (text), `reasoning` (text), `correct` (`yes` or `no`), `confidence` (integer) and `strict` (true).

### C. Server settings

All three servers ran vLLM 0.32.0 with at most ten sequences at once, at most one image per prompt, and the model's own reasoning parser.

| Setting | Muse Glimmer 30B | Qwen3.8 27B | Ornith 1.5 35B |
|---|---|---|---|
| Context length (tokens) | 131,072 | 65,536 | 141,312 |
| GPU memory share | 0.95 | 0.93 | 0.90 |
| Context cache (tokens) | 350,670 | 94,793 | 490,772 |
| Reasoning parser | `muse_glimmer` | `qwen3` | `qwen3` |
| Other | – | Multi-token prediction with 3 draft tokens; at most 2,048 batched tokens; CUDA graphs for batches of 4, 8, 16, 24 and 36 tokens | – |

The longest prompt was 12,815 tokens for Muse Glimmer, 16,735 for Qwen3.8 and 16,697 for Ornith. With the 32,768-token output limit, every request fits each server's context length.
