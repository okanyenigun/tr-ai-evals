# MMLU-Pro-TR Benchmark: Report

**Date:** 2026-12-02

## 1. Summary

Nine models, all run locally, answered MMLU-Pro-TR, a Turkish machine translation of the MMLU-Pro reasoning benchmark, and the same questions in the original English. Each answer reasons step by step before giving one of up to ten options. The benchmark ran in two rounds:

- **First round:** six models that don't support thinking answered all 12,032 test questions
- **Second round:** three more models, two of which think before answering, answered a 10% stratified sample of 1,203 questions. All nine models are compared on these questions.

The main findings:

- **Clear leader:** `qwen3.8:27b`, a thinking model, scores 81.30% in Turkish on the sample. That's 18.87 points ahead of the other thinking model, `gemma4:e4b` (62.43%), and 22.95 points ahead of the best first-round model, `ministral-3:14b` (58.35% on the same questions).
- **Thinking nearly closes the language gap:** the two thinking models score 1.58 and 2.91 points lower in Turkish than in English. The seven other models score 9.56–18.54 points lower. Both thinking models think in English even when the question is in Turkish, then answer in Turkish.
- **First round:** `ministral-3:14b` scores 60.18% on all Turkish questions, 6.44 points ahead of `mistral-small3.2:latest` (53.74%). On the sample, `phi4:14b` ranks second in English (72.82%) but only ties `ministral-3:14b` in Turkish (57.61% against 58.35%).
- **Turkish makes models loop:** 2.49–19.16% of the first round's Turkish answers repeat the same text until they're cut off, against 0.42–3.04% in English. Those answers usually have no letter and count as wrong. The second-round models were cut off for at most 1.16% of questions.

## 2. Benchmark

- **Purpose:** harder, reasoning-heavy academic and professional questions in Turkish, and how much of a model's English performance carries over to Turkish
- **Task:** choose the one correct option (up to ten, A–J) for a multiple-choice question, after five worked examples from the same category, by reasoning step by step and ending with "Cevap (X)" ("the answer is (X)" in English)
- **Domain and language:** 14 categories, from mathematics, physics and engineering to law, history and psychology, at university and professional level. Questions are machine-translated from English into Turkish. The English originals serve as the baseline.
- **Intended use:**
  - comparing models on Turkish questions that need several reasoning steps, as one input when choosing a model for Turkish-language work
  - showing how far English benchmark scores overstate a model's performance in Turkish
- **Out of scope:**
  - knowledge about Turkey: the questions were translated, not adapted, and include US law, US history and US units
  - general Turkish proficiency, such as conversation, following instructions, writing, summarizing or understanding documents
  - comparison with the official MMLU-Pro leaderboard, which uses other models, settings and scoring (section 4)

## 3. Data

- **Source:**
  - **English:** MMLU-Pro (Wang et al., 2024), MIT licence, via [`TIGER-Lab/MMLU-Pro`](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro)
  - **Turkish:** [`yeniguno/mmlu-pro-tr`](https://huggingface.co/datasets/yeniguno/mmlu-pro-tr), MIT licence, a machine translation of MMLU-Pro made for this benchmark. `gpt-6.1-terra` translated each question, its options and, for the worked examples, the reasoning. Automatic checks flagged problems, flagged questions were translated again, and 5 test questions were fixed by hand.
- **Version:**
  - Turkish: `mmlu_pro_tr_questions` v1, revision `2f061df`
  - English: `mmlu_pro_en_questions` v1, revision `b189ec7`
- **Size:** both datasets have the same two splits with the same question IDs, options and answer key:
  - test, 12,032 questions: all scored in the first round, and a sample of 1,203 in the second
  - validation, 70 questions: the five worked examples per category
- **Second-round sample:** 1,203 test questions (10.00%), drawn separately from each of the 29 combinations of category and source, in proportion to its size, with a fixed seed (0). Every category's and source's share of the sample is within 0.1 points of its share of the full set. The Turkish and English samples have the same questions.
- **Composition:**
  - 14 categories with 381–1,351 questions each. Appendix B lists them with their Turkish names.
  - four sources, as given by the MMLU-Pro authors: MMLU (6,810 questions), STEM websites (4,083), TheoremQA (598) and SciBench (541)
  - up to ten options per question. MMLU-Pro pads some questions with "N/A" options, which are removed, as in the official evaluation. After that, 9,981 questions (82.95%) have ten options and the rest have three to nine.
  - a near-balanced answer key: from A (11.66%) to J (7.85%)

## 4. Evaluation method

- **Prompting:** five-shot chain of thought, as in the official MMLU-Pro evaluation (TIGER-AI-Lab), with the same prompt for every model and no tuning for any of them. For all 12,032 English questions, the prompt text matches the one the official code builds, character for character. Each prompt has:
  - **Header:** the official instruction naming the category. In Turkish (template v2, with Turkish category names): "Aşağıdakiler {category} hakkında çoktan seçmeli sorulardır (cevaplarıyla birlikte). Adım adım düşünün ve cevabınızı "Cevap (X)" ile bitirin; burada X doğru seçeneğin harfidir." In English (template v2): "The following are multiple choice questions (with answers) about {category}. Think step by step and then finish your answer with "the answer is (X)" where X is the correct letter choice."
  - **Examples:** the category's first five validation questions, as in the official code. Each has "Soru:" and "Seçenekler:" ("Question:" and "Options:"), lettered options, and a worked answer that starts with "Cevap: Adım adım düşünelim." ("Answer: Let's think step by step.") and ends with "Cevap (X)." ("The answer is (X).").
  - **Test question:** in the same form, ending with "Cevap: Adım adım düşünelim." ("Answer: Let's think step by step.") for the model to continue
  - **Delivery:** the prompt is sent as one user message with the model's chat template, as in the official API script, with no stop sequence. Appendix A shows a full example.
- **Generation settings** (params v3, the same in both languages):
  - temperature 0
  - **Models that don't support thinking** (seven): at most 4,096 answer tokens, with a context length of 10,240 tokens. The longest prompt was 4,400 tokens, so no prompt was cut. The longest prompt plus 4,096 answer tokens also fits in each model's trained context, including `gemma2:2b`'s 8,192 tokens.
  - **Models that support thinking** (`qwen3.8:27b` and `gemma4:e4b`): thinking is on, with at most 16,384 tokens for thinking and answer together and a context length of 22,528 tokens. The thinking isn't scored: the letter is read only from the answer that follows it.
- **Output format:** free text that ends with the answer letter
- **Scoring:** the letter is read from the answer with these patterns, in order, after bold markers (`**`) are removed:
  - "Cevap (X)" or "Yanıt (X)" in Turkish, "answer is (X)" in English, with or without brackets
  - "Cevap: X" or "Answer: X"
  - only for answers that finished, the last standalone letter A–J

  The letter must not be followed by another letter or digit, so "Cevap: Adım adım" isn't read as "A". The letter found is compared with the answer key.
- **Metrics:**

| Metric | Definition | Direction |
|---|---|---|
| **Accuracy** (primary) | Correct answers ÷ all questions asked: 12,032, or 1,203 on the sample | Higher is better |
| **Valid-answer rate** | Answers with a letter ÷ all questions | Higher is better |
| **Accuracy among valid answers** | Correct answers ÷ answers with a letter | Higher is better |
| **Cut-off rate** | Answers stopped at the token limit, or by Ollama for repeating itself, ÷ all questions | Lower is better |
| **Turkish–English gap** | Turkish accuracy − English accuracy, in points | Closer to zero is better |
| **Answer length** | Tokens per answer, including any thinking | Lower is cheaper |

- **Invalid outputs:** an answer with no letter counts as wrong and isn't asked again
- **Differences from the official evaluation:**
  - **Answer length:** 4,096 tokens, or 16,384 for thinking and answer together, against 2,048 in the official local script and 4,000 in its API script
  - **Examples:** all five are always kept. The official local script drops examples when a prompt is too long for its 4,096-token context.
  - **Letter matching:** stricter, as described under Scoring
  - **Last letter:** read only from answers that finished. The official code also reads it from cut-off text, where it picks whatever letter the reasoning mentioned last.
  - **No letter:** counts as wrong. The official code guesses a random letter, which is right about 10% of the time.
  - **Models:** quantized and run locally through Ollama
- **Question order:** each category's questions are shuffled with a fixed seed, then asked in rounds of 50 per category, so a run stopped early has answered an even sample
- **Sample (second round):** the second-round models answered only the sample (section 3). First-round models are compared with them on their saved answers to the same questions.
  - **Precision:** the 95% interval for the score the full set would give is about ±2–2.7 points. On the six first-round models, sample scores were within 2.4 points of full-set scores (section 7.5).
  - **Comparisons:** models answered the same questions, so the difference between two models is more precise than either score. Section 7.5 tests differences question by question, with an exact McNemar test.
- **Parallel runs:** to save time, each model ran on as many Ollama servers as fit in GPU memory and RAM, minus one, sharing the GPU through NVIDIA MPS with `polyollama`. Each server answers one question at a time, with the same settings as a single server. Ollama reuses the already computed start of earlier prompts on the same server, which changes rounding slightly, so answers depend a little on which questions each server had before. A check on 300 Turkish questions with `qwen2.5:3b` (`check_parallel.py`) found:
  - one server at a time repeated its answers word for word
  - with 2, 3 and 10 servers, 74%, 75% and 56% of answers matched word for word
  - accuracy was 28.00% one at a time and 27.67%, 27.33% and 26.33% with 2, 3 and 10 servers. None of these differences is statistically significant: the answers that changed between right and wrong did so in both directions.
- **Baselines:**
  - random guessing: 11.09%, accounting for the number of options of each question
  - always choosing the most common letter (A): 11.66%
  - the English results of the same models (sections 7.1 and 7.5)

## 5. Models

All models were run through Ollama. Several also accept images or audio, but only text was used.

- **First round:** the six models from the MMLU-TR benchmark that don't support thinking, with the same versions
- **Second round:**
  - `phi4:14b`, which wasn't in MMLU-TR
  - `qwen3.8:27b` and `gemma4:e4b`, two of the four MMLU-TR models that support thinking. They ran on the sample because thinking makes them slow.
  - The other two thinking models were left out because they would have taken too long (section 10).

| Model | Round | Version (digest) | Size | Quantization | Thinking | Access | Modality | Trained context (tokens) |
|---|---:|---|---|---|---|---|---|---:|
| `ministral-3:14b` | 1 | `4760c35aeb9d` | 13.9B | Q4_K_M | Not supported | Open weights | Text, image | 262,144 |
| `mistral-small3.2:latest` | 1 | `5a408ab55df5` | 24.0B | Q4_K_M | Not supported | Open weights | Text, image | 131,072 |
| `qwen2.5:7b` | 1 | `845dbda0ea48` | 7.6B | Q4_K_M | Not supported | Open weights | Text | 32,768 |
| `gemma3:4b` | 1 | `a2af6cc3eb7f` | 4.3B | Q4_K_M | Not supported | Open weights | Text, image | 131,072 |
| `qwen2.5:3b` | 1 | `357c53fb659c` | 3.1B | Q4_K_M | Not supported | Open weights | Text | 32,768 |
| `gemma2:2b` | 1 | `8ccf136fdd52` | 2.6B | Q4_0 | Not supported | Open weights | Text | 8,192 |
| `qwen3.8:27b` | 2 | `aaee06c39dcf` | 27.3B | Q4_K_M | On | Open weights | Text, image | 262,144 |
| `phi4:14b` | 2 | `ac896e5b8b34` | 14.7B | Q4_K_M | Not supported | Open weights | Text | 16,384 |
| `gemma4:e4b` | 2 | `c6eb396dbd59` | 8.0B | Q4_K_M | On | Open weights | Text, image, audio | 131,072 |

## 6. Run environment

- **Run dates:**
  - first round: Turkish 2026-11-19 to 2026-11-24, English 2026-11-24 to 2026-11-30
  - second round: Turkish 2026-12-01, English 2026-12-01 to 2026-12-02. 35 Turkish sample answers each from `qwen3.8:27b` and `gemma4:e4b` come from a 20-per-category check on 2026-11-20.
- **Hardware:** NVIDIA GeForce RTX 5090 (32 GB), AMD Ryzen 7 9800X3D, 46 GiB RAM, Ubuntu 24.04.5
- **Software:** Ollama 0.34.2, Python 3.12.3, `ollama` 0.6.3, `datasets` 5.1.0, `polyollama` 0.2.0, the same in both rounds
- **Servers:** sections 7.3 and 7.5 give the number of parallel servers for each run. In Turkish, each first-round model's first 280 answers (301 for `qwen2.5:3b`) come from a single server, from a 20-per-category check before the full run.
- **Code version:** the commit that adds this report, on top of `41cf77c`. The runs started before the parallel-run and sampling code was committed, so the manifests record an earlier commit with uncommitted changes:
  - first round: `f917ae4` for Turkish and `bf0ab6a` for English
  - second round: `bf0ab6a`, except the Turkish runs of `qwen3.8:27b` and `gemma4:e4b`, which the check started at `f917ae4`

  Prompts, settings and scoring didn't change during the runs. The manifests' hashes are from before the commit messages were edited: `f917ae4` is now `fc81832`, and `bf0ab6a` is now `41cf77c`, with the same files.

## 7. Results

Sections 7.1–7.3 cover the first round: six models on all 12,032 questions. Section 7.4 compares models with MMLU-TR, and section 7.5 compares all nine models on the 1,203 sample questions.

### 7.1 Overall

**Turkish:**

| Model | Accuracy | Valid-answer rate | Accuracy among valid answers | Cut off |
|---|---:|---:|---:|---:|
| `ministral-3:14b` | 60.18% | 93.04% | 64.68% | 9.64% |
| `mistral-small3.2:latest` | 53.74% | 94.54% | 56.84% | 4.87% |
| `qwen2.5:7b` | 37.14% | 97.43% | 38.12% | 2.49% |
| `gemma3:4b` | 26.89% | 89.60% | 30.01% | 6.54% |
| `qwen2.5:3b` | 22.56% | 88.60% | 25.47% | 13.09% |
| `gemma2:2b` | 14.15% | 73.15% | 19.34% | 19.16% |

**English:**

| Model | Accuracy | Valid-answer rate | Accuracy among valid answers | Cut off |
|---|---:|---:|---:|---:|
| `ministral-3:14b` | 70.28% | 97.61% | 72.00% | 3.04% |
| `mistral-small3.2:latest` | 68.52% | 99.39% | 68.94% | 0.51% |
| `qwen2.5:7b` | 56.31% | 99.42% | 56.64% | 0.42% |
| `qwen2.5:3b` | 40.61% | 98.30% | 41.31% | 1.26% |
| `gemma3:4b` | 38.84% | 97.56% | 39.81% | 2.49% |
| `gemma2:2b` | 26.81% | 89.16% | 30.07% | 2.34% |

**English and Turkish.** Gaps are computed before rounding.

| Model | English accuracy | Turkish accuracy | Gap (points) | Gap among valid answers (points) |
|---|---:|---:|---:|---:|
| `ministral-3:14b` | 70.28% | 60.18% | −10.10 | −7.32 |
| `mistral-small3.2:latest` | 68.52% | 53.74% | −14.78 | −12.09 |
| `qwen2.5:7b` | 56.31% | 37.14% | −19.17 | −18.52 |
| `gemma3:4b` | 38.84% | 26.89% | −11.95 | −9.80 |
| `qwen2.5:3b` | 40.61% | 22.56% | −18.04 | −15.84 |
| `gemma2:2b` | 26.81% | 14.15% | −12.67 | −10.73 |

**Question by question**, as a share of the 12,032 questions:

| Model | Right in both | English only | Turkish only | Neither | Same letter in both |
|---|---:|---:|---:|---:|---:|
| `ministral-3:14b` | 53.70% | 16.58% | 6.48% | 23.24% | 63.75% |
| `mistral-small3.2:latest` | 47.65% | 20.87% | 6.09% | 25.39% | 58.60% |
| `qwen2.5:7b` | 29.85% | 26.45% | 7.29% | 36.40% | 42.46% |
| `gemma3:4b` | 19.24% | 19.60% | 7.65% | 53.52% | 35.65% |
| `qwen2.5:3b` | 14.30% | 26.30% | 8.26% | 51.13% | 26.63% |
| `gemma2:2b` | 7.92% | 18.89% | 6.23% | 66.96% | 20.80% |

### 7.2 By category

**Turkish accuracy by category**, with models in order of overall accuracy. Appendix C gives the same table for English.

| Category | Questions | `ministral-3:14b` | `mistral-small3.2:latest` | `qwen2.5:7b` | `gemma3:4b` | `qwen2.5:3b` | `gemma2:2b` |
|---|---:|---:|---:|---:|---:|---:|---:|
| biology | 717 | 77.13% | 72.66% | 49.23% | 49.93% | 38.63% | 23.99% |
| business | 789 | 66.54% | 58.94% | 44.11% | 31.05% | 24.71% | 9.00% |
| chemistry | 1,132 | 70.67% | 60.60% | 37.10% | 20.32% | 12.90% | 8.57% |
| computer science | 410 | 63.66% | 59.27% | 43.41% | 25.85% | 20.00% | 13.17% |
| economics | 844 | 69.55% | 61.02% | 43.48% | 34.60% | 26.90% | 22.27% |
| engineering | 969 | 51.60% | 39.94% | 30.75% | 11.25% | 29.62% | 11.66% |
| health | 818 | 60.64% | 55.62% | 28.61% | 27.38% | 18.09% | 17.48% |
| history | 381 | 45.67% | 47.77% | 31.23% | 22.57% | 18.64% | 16.80% |
| law | 1,101 | 28.61% | 24.89% | 17.26% | 15.71% | 16.71% | 9.08% |
| math | 1,351 | 66.91% | 66.17% | 53.15% | 35.38% | 23.61% | 12.36% |
| other | 924 | 53.35% | 45.45% | 31.93% | 26.84% | 20.35% | 16.13% |
| philosophy | 499 | 47.70% | 44.89% | 26.65% | 26.65% | 17.03% | 14.43% |
| physics | 1,299 | 67.28% | 55.58% | 35.26% | 19.63% | 18.01% | 9.24% |
| psychology | 798 | 65.29% | 59.90% | 44.86% | 37.34% | 34.09% | 24.06% |

**English to Turkish by category**, averaged over the six models and sorted by gap. The range shows the smallest and largest gap among the six.

| Category | Questions | English | Turkish | Gap (points) | Range across models |
|---|---:|---:|---:|---:|---|
| psychology | 798 | 61.36% | 44.26% | −17.11 | −22.56 to −10.65 |
| other | 924 | 49.33% | 32.34% | −16.99 | −21.43 to −11.47 |
| economics | 844 | 59.85% | 42.97% | −16.88 | −25.00 to −8.53 |
| biology | 717 | 68.76% | 51.93% | −16.83 | −26.50 to −6.69 |
| health | 818 | 51.43% | 34.64% | −16.79 | −27.87 to −9.29 |
| math | 1,351 | 59.71% | 42.93% | −16.78 | −29.09 to −10.66 |
| business | 789 | 55.05% | 39.06% | −15.99 | −20.28 to −8.49 |
| history | 381 | 45.14% | 30.45% | −14.70 | −19.42 to −11.29 |
| computer science | 410 | 52.15% | 37.56% | −14.59 | −19.51 to −9.27 |
| physics | 1,299 | 47.61% | 34.17% | −13.45 | −22.71 to −9.31 |
| philosophy | 499 | 42.92% | 29.56% | −13.36 | −22.24 to −8.42 |
| chemistry | 1,132 | 47.25% | 35.03% | −12.22 | −24.03 to −5.57 |
| law | 1,101 | 30.41% | 18.71% | −11.70 | −21.07 to −5.63 |
| engineering | 969 | 36.10% | 29.14% | −6.97 | −12.69 to +0.41 |

**By source**, averaged over the six models:

| Source | Questions | English | Turkish | Gap (points) |
|---|---:|---:|---:|---:|
| MMLU | 6,810 | 49.22% | 33.21% | −16.01 |
| TheoremQA | 598 | 45.48% | 31.08% | −14.41 |
| SciBench | 541 | 44.39% | 30.96% | −13.43 |
| STEM websites | 4,083 | 53.38% | 41.39% | −11.99 |

### 7.3 Efficiency

Each answer includes its reasoning, so its length varies a lot. Run time is the sum of request times divided by the number of servers, which estimates the time each run took. Request times aren't comparable between runs with different numbers of servers, because servers share the GPU.

**Turkish:**

| Model | Servers | Run time (hours, estimated) | Mean prompt (tokens) | Median answer (tokens) | Mean answer (tokens) |
|---|---:|---:|---:|---:|---:|
| `ministral-3:14b` | 1 | 26.1 | 2,409 | 630 | 1,048 |
| `mistral-small3.2:latest` | 1 | 18.5 | 2,363 | 242 | 492 |
| `qwen2.5:7b` | 4 | 4.9 | 1,977 | 258 | 417 |
| `gemma3:4b` | 5 | 4.0 | 1,723 | 120 | 487 |
| `qwen2.5:3b` | 9 | 3.9 | 1,977 | 7 | 672 |
| `gemma2:2b` | 9 | 3.7 | 1,772 | 166 | 699 |

`qwen2.5:3b` used 10 servers for 2,629 of its Turkish answers, before the run was restarted with one spare server.

**English:**

| Model | Servers | Run time (hours, estimated) | Mean prompt (tokens) | Median answer (tokens) | Mean answer (tokens) |
|---|---:|---:|---:|---:|---:|
| `ministral-3:14b` | 1 | 16.9 | 1,904 | 439 | 686 |
| `mistral-small3.2:latest` | 1 | 12.3 | 1,857 | 251 | 332 |
| `qwen2.5:7b` | 4 | 4.1 | 1,385 | 301 | 377 |
| `gemma3:4b` | 5 | 3.4 | 1,390 | 155 | 434 |
| `qwen2.5:3b` | 9 | 2.1 | 1,385 | 244 | 384 |
| `gemma2:2b` | 9 | 1.4 | 1,390 | 151 | 290 |

### 7.4 Compared with MMLU-TR

The eight models in both benchmarks, in Turkish. MMLU-TR asks for a single letter out of four with no reasoning (guessing: 25.00%), while MMLU-Pro-TR asks for reasoning and up to ten options (guessing: 11.09%). MMLU-TR allowed one answer token, so the thinking models couldn't think there. They think here, and their MMLU-Pro-TR scores are on the sample.

| Model | MMLU-TR | MMLU-Pro-TR | Change (points) |
|---|---:|---:|---:|
| `ministral-3:14b` | 70.81% | 60.18% | −10.63 |
| `mistral-small3.2:latest` | 70.84% | 53.74% | −17.10 |
| `qwen2.5:7b` | 57.67% | 37.14% | −20.53 |
| `gemma3:4b` | 49.69% | 26.89% | −22.80 |
| `qwen2.5:3b` | 45.31% | 22.56% | −22.75 |
| `gemma2:2b` | 43.63% | 14.15% | −29.48 |
| `qwen3.8:27b` | 52.85% | 81.30% (sample) | +28.45 |
| `gemma4:e4b` | 60.79% | 62.43% (sample) | +1.64 |

### 7.5 Second round: nine models on the sample

All nine models on the same 1,203 sample questions, in order of accuracy. First-round models are scored on their saved answers to these questions, so their scores differ slightly from section 7.1. The 95% interval is for the score the full set would give.

**Turkish:**

| Model | Round | Accuracy | 95% interval (points) | Valid-answer rate | Accuracy among valid answers | Cut off |
|---|---:|---:|---:|---:|---:|---:|
| `qwen3.8:27b` | 2 | 81.30% | ±2.1 | 99.00% | 82.12% | 1.00% |
| `gemma4:e4b` | 2 | 62.43% | ±2.6 | 99.42% | 62.79% | 0.00% |
| `ministral-3:14b` | 1 | 58.35% | ±2.6 | 93.18% | 62.62% | 9.39% |
| `phi4:14b` | 2 | 57.61% | ±2.6 | 98.75% | 58.33% | 1.16% |
| `mistral-small3.2:latest` | 1 | 54.03% | ±2.7 | 94.43% | 57.22% | 4.66% |
| `qwen2.5:7b` | 1 | 36.66% | ±2.6 | 96.67% | 37.92% | 3.24% |
| `gemma3:4b` | 1 | 26.27% | ±2.4 | 88.61% | 29.64% | 6.65% |
| `qwen2.5:3b` | 1 | 23.11% | ±2.3 | 88.78% | 26.03% | 12.97% |
| `gemma2:2b` | 1 | 13.97% | ±1.9 | 74.15% | 18.83% | 17.87% |

**English:**

| Model | Round | Accuracy | 95% interval (points) | Valid-answer rate | Accuracy among valid answers | Cut off |
|---|---:|---:|---:|---:|---:|---:|
| `qwen3.8:27b` | 2 | 82.88% | ±2.0 | 99.25% | 83.50% | 0.75% |
| `phi4:14b` | 2 | 72.82% | ±2.4 | 99.58% | 73.12% | 0.33% |
| `mistral-small3.2:latest` | 1 | 68.00% | ±2.5 | 99.42% | 68.39% | 0.67% |
| `ministral-3:14b` | 1 | 67.91% | ±2.5 | 97.01% | 70.01% | 3.41% |
| `gemma4:e4b` | 2 | 65.34% | ±2.6 | 99.83% | 65.45% | 0.00% |
| `qwen2.5:7b` | 1 | 55.20% | ±2.7 | 99.42% | 55.52% | 0.50% |
| `gemma3:4b` | 1 | 39.90% | ±2.6 | 97.09% | 41.10% | 2.74% |
| `qwen2.5:3b` | 1 | 38.90% | ±2.6 | 97.76% | 39.80% | 1.83% |
| `gemma2:2b` | 1 | 26.85% | ±2.4 | 90.27% | 29.74% | 2.24% |

**English and Turkish,** in order of Turkish accuracy. Gaps are computed before rounding.

| Model | English accuracy | Turkish accuracy | Gap (points) | Gap among valid answers (points) |
|---|---:|---:|---:|---:|
| `qwen3.8:27b` | 82.88% | 81.30% | −1.58 | −1.38 |
| `gemma4:e4b` | 65.34% | 62.43% | −2.91 | −2.65 |
| `ministral-3:14b` | 67.91% | 58.35% | −9.56 | −7.39 |
| `phi4:14b` | 72.82% | 57.61% | −15.21 | −14.79 |
| `mistral-small3.2:latest` | 68.00% | 54.03% | −13.97 | −11.18 |
| `qwen2.5:7b` | 55.20% | 36.66% | −18.54 | −17.60 |
| `gemma3:4b` | 39.90% | 26.27% | −13.63 | −11.45 |
| `qwen2.5:3b` | 38.90% | 23.11% | −15.79 | −13.77 |
| `gemma2:2b` | 26.85% | 13.97% | −12.88 | −10.91 |

**Question by question**, as a share of the 1,203 questions:

| Model | Right in both | English only | Turkish only | Neither | Same letter in both |
|---|---:|---:|---:|---:|---:|
| `qwen3.8:27b` | 77.47% | 5.40% | 3.82% | 13.30% | 87.03% |
| `gemma4:e4b` | 54.70% | 10.64% | 7.73% | 26.93% | 69.58% |
| `ministral-3:14b` | 51.87% | 16.04% | 6.48% | 25.60% | 64.34% |
| `phi4:14b` | 52.37% | 20.45% | 5.24% | 21.95% | 63.59% |
| `mistral-small3.2:latest` | 47.46% | 20.53% | 6.57% | 25.44% | 57.36% |
| `qwen2.5:7b` | 29.09% | 26.10% | 7.56% | 37.24% | 43.39% |
| `gemma3:4b` | 18.87% | 21.03% | 7.40% | 52.70% | 35.00% |
| `qwen2.5:3b` | 14.55% | 24.36% | 8.56% | 52.54% | 26.77% |
| `gemma2:2b` | 8.31% | 18.54% | 5.65% | 67.50% | 20.78% |

**Neighbours in the ranking,** tested question by question with an exact McNemar test. It counts the questions only one of the two models got right; p below 0.05 means the difference is unlikely to be chance.

| Language | Higher | Lower | Difference (points) | Right only with higher | Right only with lower | p |
|---|---|---|---:|---:|---:|---:|
| Turkish | `qwen3.8:27b` | `gemma4:e4b` | 18.87 | 270 | 43 | <0.001 |
| Turkish | `gemma4:e4b` | `ministral-3:14b` | 4.07 | 175 | 126 | 0.006 |
| Turkish | `ministral-3:14b` | `phi4:14b` | 0.75 | 171 | 162 | 0.66 |
| Turkish | `phi4:14b` | `mistral-small3.2:latest` | 3.57 | 178 | 135 | 0.018 |
| Turkish | `mistral-small3.2:latest` | `qwen2.5:7b` | 17.37 | 292 | 83 | <0.001 |
| Turkish | `qwen2.5:7b` | `gemma3:4b` | 10.39 | 247 | 122 | <0.001 |
| Turkish | `gemma3:4b` | `qwen2.5:3b` | 3.16 | 182 | 144 | 0.040 |
| Turkish | `qwen2.5:3b` | `gemma2:2b` | 9.14 | 194 | 84 | <0.001 |
| English | `qwen3.8:27b` | `phi4:14b` | 10.06 | 167 | 46 | <0.001 |
| English | `phi4:14b` | `mistral-small3.2:latest` | 4.82 | 151 | 93 | <0.001 |
| English | `mistral-small3.2:latest` | `ministral-3:14b` | 0.08 | 118 | 117 | 1.00 |
| English | `ministral-3:14b` | `gemma4:e4b` | 2.58 | 152 | 121 | 0.069 |
| English | `gemma4:e4b` | `qwen2.5:7b` | 10.14 | 243 | 121 | <0.001 |
| English | `qwen2.5:7b` | `gemma3:4b` | 15.30 | 293 | 109 | <0.001 |
| English | `gemma3:4b` | `qwen2.5:3b` | 1.00 | 190 | 178 | 0.57 |
| English | `qwen2.5:3b` | `gemma2:2b` | 12.05 | 258 | 113 | <0.001 |

In English, `gemma4:e4b` is also not significantly behind `mistral-small3.2:latest` (2.66 points, p = 0.059).

**Gap by source** for the second-round models. TheoremQA and SciBench have few sample questions, so their gaps are rough.

| Model | MMLU (681) | STEM websites (409) | TheoremQA (59) | SciBench (54) |
|---|---:|---:|---:|---:|
| `qwen3.8:27b` | −1.76 | −2.20 | −3.39 | +7.41 |
| `gemma4:e4b` | −4.11 | +0.73 | −6.78 | −11.11 |
| `phi4:14b` | −20.70 | −7.58 | −5.08 | −14.81 |

Appendix D gives accuracy by category on the sample. Each category has 38–135 sample questions, so differences between categories of less than about 15 points aren't reliable.

**Sample against full set.** The first-round models answered every question, so their sample scores can be checked against their full scores:

| Model | Turkish: full | Turkish: sample | Difference (points) | English: full | English: sample | Difference (points) |
|---|---:|---:|---:|---:|---:|---:|
| `ministral-3:14b` | 60.18% | 58.35% | −1.83 | 70.28% | 67.91% | −2.37 |
| `mistral-small3.2:latest` | 53.74% | 54.03% | +0.29 | 68.52% | 68.00% | −0.52 |
| `qwen2.5:7b` | 37.14% | 36.66% | −0.48 | 56.31% | 55.20% | −1.11 |
| `gemma3:4b` | 26.89% | 26.27% | −0.62 | 38.84% | 39.90% | +1.06 |
| `qwen2.5:3b` | 22.56% | 23.11% | +0.54 | 40.61% | 38.90% | −1.71 |
| `gemma2:2b` | 14.15% | 13.97% | −0.18 | 26.81% | 26.85% | +0.04 |

- **Accuracy:** every sample score is within 2.37 points of the full score. Turkish–English gaps are within 2.25 points.
- **Rankings:** the Turkish ranking is the same. In English, two pairs that are close on the full set swap places: `mistral-small3.2:latest` and `ministral-3:14b` (1.76 points apart on all questions), and `qwen2.5:3b` and `gemma3:4b` (1.77 points apart).
- **This sample is harder than average for `ministral-3:14b`:** its sample scores are the furthest below its full scores. That's why it's compared with the second-round models on its sample score, not its full score.
- **Other samples:** drawing the sample again with 1,000 other seeds (`check_sample.py`):
  - a sample's accuracy typically lands 0.6–0.9 points from the full set's, and within 1.8–2.6 points 95% of the time
  - the Turkish ranking of the six stayed the same with every seed, and the English one with 813

**Efficiency, second round.** Run time is estimated as in section 7.3; multiplying it by ten estimates a run on all questions. Answer tokens include thinking. The thinking share is the thinking's share of the characters each model wrote.

| Language | Model | Servers | Run time, sample (hours, estimated) | Run time, all questions (hours, estimated) | Mean prompt (tokens) | Median answer (tokens) | Mean answer (tokens) | Thinking share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Turkish | `qwen3.8:27b` | 1 | 4.6 | 46 | 1,827 | 993 | 1,631 | 79% |
| Turkish | `gemma4:e4b` | 4 | 1.7 | 17 | 1,732 | 1,409 | 1,664 | 71% |
| Turkish | `phi4:14b` | 1 | 1.9 | 19 | 2,164 | 717 | 774 | – |
| English | `qwen3.8:27b` | 1 | 3.6 | 36 | 1,405 | 773 | 1,310 | 75% |
| English | `gemma4:e4b` | 4 | 1.7 | 17 | 1,398 | 1,221 | 1,605 | 73% |
| English | `phi4:14b` | 1 | 1.1 | 11 | 1,328 | 374 | 444 | – |

`gemma4:e4b`'s 35 Turkish answers from the check came from one server.

**Thinking language:** both thinking models thought in English for 1,201 of the 1,203 Turkish questions, and in a mix of English and Turkish for the other two. They then answered in Turkish. This was judged from common English and Turkish words in the thinking.

## 8. Failures

**First round** (12,032 questions):

- **Requests:** none failed with an error. Ollama broke one Turkish reply from `qwen2.5:7b`, cutting it mid-word with no finish reason, and it was asked again.
- **Invalid answers** are of two kinds: cut off before giving a letter, or finished without one:

| Model | Turkish: cut off | Turkish: finished, no letter | English: cut off | English: finished, no letter |
|---|---:|---:|---:|---:|
| `ministral-3:14b` | 833 | 4 | 288 | 0 |
| `mistral-small3.2:latest` | 551 | 106 | 57 | 16 |
| `qwen2.5:7b` | 283 | 26 | 50 | 20 |
| `gemma3:4b` | 725 | 526 | 278 | 16 |
| `qwen2.5:3b` | 1,253 | 119 | 131 | 73 |
| `gemma2:2b` | 2,037 | 1,193 | 272 | 1,032 |

- **Loops:** 96–100% of the cut-off Turkish answers, and 87–100% of the English ones, repeat the same text until the limit. A few gave their letter before looping and still count as correct, for example 118 of `ministral-3:14b`'s 1,160 cut-off Turkish answers.
- **Finished without a letter:** these answers end with a number instead of an option letter, such as "**Cevap:** $600" or "The final answer is $\boxed{11}$". Some don't answer at all, such as "Bu sorunun cevabı verilmemiştir." ("This question hasn't been answered.").
- **How letters were read:** almost all come from the first pattern ("Cevap (X)" or "answer is (X)"). In Turkish, `qwen2.5:7b` wrote "Cevap: X" 1,257 times. `gemma2:2b` often used neither form: 2,497 Turkish letters come from "Cevap: X" and 1,582 from the last standalone letter.

**Second round** (1,203 sample questions):

- **Requests:** none failed, and Ollama broke no replies
- **Invalid answers:**

| Model | Turkish: cut off | Turkish: finished, no letter | English: cut off | English: finished, no letter |
|---|---:|---:|---:|---:|
| `qwen3.8:27b` | 12 | 0 | 9 | 0 |
| `gemma4:e4b` | 0 | 7 | 0 | 2 |
| `phi4:14b` | 14 | 1 | 4 | 1 |

- **Cut off while thinking:** all 12 of `qwen3.8:27b`'s cut-off Turkish answers, and 8 of its 9 English ones, used the whole 16,384 tokens without finishing their thinking. Most weren't loops: the model kept calculating, often checking the options one by one. None of the cut-off answers gave a letter.
- **Loops:** 11 of `phi4:14b`'s 14 cut-off Turkish answers, and all 4 English ones, repeat the same text until the limit
- **How letters were read:** `phi4:14b` wrote "Cevap: X" for 172 of its Turkish letters. Almost all other letters come from the first pattern.

## 9. Analysis

**Second round** (section 7.5 unless stated otherwise):

- **`qwen3.8:27b` leads by far.** On the sample, it scores 81.30% in Turkish and 82.88% in English. That's 18.87 and 10.06 points ahead of the next model, and both differences are significant.
  - On MMLU-TR it ranked fifth: it had one answer token, and gave no letter for 34.34% of questions.
  - Here it has room to think. It gives a letter for 99.00% of Turkish questions and scores 28.45 points more (section 7.4).
- **Thinking nearly closes the language gap.** The two thinking models score 1.58 and 2.91 points lower in Turkish, against 9.56–18.54 points for the seven others.
  - `qwen3.8:27b` gives the same letter in both languages for 87.03% of questions, against 20.78–69.58% for the other eight.
  - A likely reason: both think in English even for Turkish questions, then answer in Turkish, so the reasoning itself doesn't happen in Turkish.
  - The comparison with models that don't think isn't like for like, because the thinking models also use far more tokens per question.
- **`gemma4:e4b` beats every first-round model in Turkish.** With 8.0B parameters, it scores 4.07 points more than `ministral-3:14b` in Turkish, a significant difference (p = 0.006). In English it's about 2.6 points behind both `ministral-3:14b` and `mistral-small3.2:latest`, which isn't significant.
- **`phi4:14b` is strong in English, not in Turkish.** It's second in English on the sample (72.82%), but it loses 15.21 points in Turkish and ties `ministral-3:14b` there (57.61% against 58.35%, p = 0.66). It loses the most on questions from MMLU: 20.70 points, against 7.58 on questions from STEM websites. In law, it drops from 60.91% to 29.09% (appendix D).
- **Thinking costs time.** On one server, `qwen3.8:27b` would need about 46 hours for all Turkish questions, against 26 hours for `ministral-3:14b`. 79% of what it writes in Turkish is thinking. `gemma4:e4b`'s answers are at least as long, but the model is small enough to run on four servers.
- **The second-round models rarely loop.** They were cut off for 0–1.16% of Turkish questions, against 2.49–19.16% in the first round. `gemma4:e4b` was never cut off, and most of `qwen3.8:27b`'s cut-offs were long calculations, not loops (section 8).

**First round:**

- **`ministral-3:14b` leads the first six.** It scores 6.44 points more than `mistral-small3.2:latest` in Turkish. In English the two are 1.76 points apart, so the difference comes from how much each loses in Turkish: 10.10 points against 14.78 (section 7.1). On MMLU-TR the two were tied.
- **Every model loses accuracy in Turkish:** the first six by 10.10–19.17 points. The two `qwen2.5` models lose the most (−19.17 and −18.04), as they did on MMLU-TR (section 7.1).
- **English rankings don't carry over.** `qwen2.5:3b` is ahead of `gemma3:4b` in English (40.61% and 38.84%) and behind it in Turkish (22.56% and 26.89%), the same swap as on MMLU-TR (section 7.1). On the sample, `phi4:14b` is second in English and fourth in Turkish (section 7.5).
- **Turkish makes models loop.** 2.49–19.16% of Turkish answers are cut off, against 0.42–3.04% in English, almost all of them loops (sections 7.1 and 8). This explains part of the gap: among valid answers, it shrinks to 7.32–18.52 points.
- **The smallest models are close to guessing in Turkish.** `gemma2:2b` scores 14.15% against 11.09% for guessing, and gives no letter for 26.85% of questions. `qwen2.5:3b` scores 22.56% (section 7.1).
- **`qwen2.5:3b` mostly skips the reasoning in Turkish.** 52.0% of its Turkish answers are 20 tokens or fewer, usually just "Cevap (X).", against 3.9% in English. Among answers that finished, these short ones score about the same as its longer ones: 25.81% and 24.55% (section 7.3).
- **Language changes individual answers, not just the total.** Only 20.80–63.75% of questions get the same letter in both languages, and 6.09–8.26% are answered correctly only in Turkish (section 7.1).
- **Engineering loses the least, and law is the hardest category.** Engineering loses 6.97 points on average, against 11.70–17.11 for the other categories. It also starts low in English (36.10%). Law has the lowest accuracy in both languages: 30.41% in English and 18.71% in Turkish (section 7.2).
- **Questions from MMLU lose the most.** They lose 16.01 points on average, against 11.99 for questions from STEM websites (section 7.2).
- **MMLU-Pro-TR is much harder than MMLU-TR, especially for small models.** The first six models score 10.63–29.48 points lower, and the drop grows as models get smaller. The thinking models, which couldn't think on MMLU-TR, score higher instead (section 7.4).
- **Turkish costs more tokens.** The same questions take 24–43% more prompt tokens in Turkish. Mean answers are also longer in Turkish for every model, mostly because of loops (section 7.3).
- **Some questions defeat every model.** No first-round model answered 2,443 Turkish questions (20.30%) correctly, against 1,648 (13.70%) in English. All six answered 395 Turkish questions (3.28%) correctly, against 1,512 (12.57%) in English. With all nine models on the sample, no model answered 100 Turkish questions (8.31%) correctly, against 86 (7.15%) in English. Answer key and translation errors may account for some of the questions no model got right.

## 10. Limitations

- **Models:**
  - The three second-round models answered only the 10% sample. Their scores have 95% intervals of about ±2–2.6 points, and their results by category (38–135 questions each) are rough.
  - Two MMLU-TR models that support thinking, `qwen3.5:2b` and `gemma4:12b-it-q8_0`, weren't run. A 20-per-category check estimated about 5 and 13 days per language on all questions, mostly because they often think in loops until their 16,384-token limit.
  - The largest model in the benchmark has 27.3B parameters.
- **Thinking against no thinking:** the thinking models had 16,384 tokens per question and the others 4,096, and the thinking models used far more of them (section 7.5). Their lead partly reflects more computation per answer.
- **One prompt format:** all results use the official chain-of-thought format at temperature 0. Greedy decoding can make models repeat themselves, which drives the loops. Other settings, such as sampling or a repetition penalty, could change scores, but weren't tested.
- **Parallel servers:** answers aren't repeatable word for word, because they depend slightly on which questions each server had before. A 300-question check found no effect on accuracy (section 4), but individual answers may differ in a rerun.
- **Training data overlap:** MMLU-Pro has been public since 2024, and models may have seen the English questions in training. That would widen the measured gap. It hasn't been measured.
- **Mixed quantization:** most models use Q4_K_M, but `gemma2:2b` uses Q4_0. Quantization can affect accuracy.
- **Timing:** run times are estimates, measured on one machine with different numbers of servers sharing the GPU.
- **Single run:** each model was run once, at temperature 0.
- **Not measured:** calibration, meaning whether a model knows when it's unsure, and robustness, meaning whether answers hold when a question is slightly reworded.
- **Answer key errors:** these haven't been checked.

## 11. Reproducibility

- **Commands:** run these from the repository root, the first for Turkish (experiment 1) and the second for English (experiment 2):
  ```
  uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py
  uv run src/tr_ai_evals/benchmarks/mmlu_pro_tr/run_all_models.py --en
  ```
  `check_parallel.py` in the same folder repeats the check of parallel servers (section 4), and `check_sample.py` the check of the sample against the full set (section 7.5).
- **Settings:** the constants at the top of `run_all_models.py`:
  - first round: `MODELS = FULL_RUN_MODELS`, `QUESTIONS_PER_CATEGORY = None` and `SAMPLE_FRACTION = None`
  - second round: `MODELS = ["phi4:14b", "qwen3.8:27b", "gemma4:e4b"]`, `QUESTIONS_PER_CATEGORY = None`, `SAMPLE_FRACTION = 0.1` and `SAMPLE_SEED = 0`
  - both rounds: `RETRY_FAILED = False`
  - parallel servers: `PARALLEL = True`, `MAX_SERVERS = 16` and `SPARE_SERVERS = 1`
  - prompt cache limit: `PROMPT_CACHE_RAM = 2048` in `funcs.py`

  Each run records these versions in its manifest, with an 8-character hash of each file:

| Component | Turkish | English |
|---|---|---|
| Dataset | `mmlu_pro_tr_questions` v1, revision `2f061df` | `mmlu_pro_en_questions` v1, revision `b189ec7` |
| Prompt template | `mmlu_pro_tr_template` v2 (`b557c3e1`) | `mmlu_pro_en_template` v2 (`4dec462a`) |
| Category names | `mmlu_pro_tr_categories` v1 (`fb70b4f4`) | `mmlu_pro_en_categories` v1 (`89fecf8e`) |
| Generation settings | `mmlu_pro_params` v3 (`2802bb02`) | `mmlu_pro_params` v3 (`2802bb02`) |
| Examples | 5 per category (`d3fbf955`) | 5 per category (`d3fbf955`) |

- **Run outputs:** `src/tr_ai_evals/benchmarks/mmlu_pro_tr/experiments/experiment_<1 or 2>/<run id>/`, kept locally and not in the repository. Run IDs:
  - **Turkish, first round:**
    - `ministral-3-14b_9f0a7291`
    - `mistral-small3.2-latest_d96aa41c`
    - `qwen2.5-7b_337d666d`
    - `gemma3-4b_0e508a81`
    - `qwen2.5-3b_e9fa3c97`
    - `gemma2-2b_9a909b6a`
  - **Turkish, second round:**
    - `qwen3.8-27b_fa41075a`
    - `gemma4-e4b_84379f9b`
    - `phi4-14b_91ee0705`
  - **English, first round:**
    - `ministral-3-14b_9770b8a0`
    - `mistral-small3.2-latest_d7983ebd`
    - `qwen2.5-7b_d450809d`
    - `gemma3-4b_641afc55`
    - `qwen2.5-3b_68e4ed02`
    - `gemma2-2b_a43f8afe`
  - **English, second round:**
    - `qwen3.8-27b_3bd0aabb`
    - `gemma4-e4b_290a4ca1`
    - `phi4-14b_2002b3e8`

  The Turkish runs of `qwen3.8:27b` and `gemma4:e4b` also hold 245 answers from the check to questions outside the sample. They aren't scored.
- **Tables:** computed from each run's `answers.jsonl`, using the latest record for each question. Categories and sources come from the MMLU-Pro dataset. A script to regenerate the tables isn't in the repository yet.

## 12. Version history

| Date | Change |
|---|---|
| 2026-12-01 | First version |
| 2026-12-02 | Added the second round: `phi4:14b`, `qwen3.8:27b` and `gemma4:e4b` on a 10% stratified sample, compared with the first six models on the same questions |

## Appendix

### A. Example prompt

The shortest prompt in the benchmark, for engineering question 12193, exactly as sent as the user message. The model's answer follows the last line.

**Turkish:**

```
Aşağıdakiler mühendislik hakkında çoktan seçmeli sorulardır (cevaplarıyla birlikte). Adım adım düşünün ve cevabınızı "Cevap (X)" ile bitirin; burada X doğru seçeneğin harfidir.



Soru:
Noktasal bir manyetik kutbun şiddeti 4π * 10^-4 veberdir. Bu kutuptan 10 cm uzaklığa yerleştirilen 4π * 1.5 * 10^-4 veber şiddetindeki noktasal bir manyetik kutba etki eden kuvvet, newton cinsinden kaçtır?
Seçenekler:
A. 25 N.
B. 12.5 N.
C. 15 N.
D. 10 N.
E. 7.5 N.
F. 20 N.
G. 5 N.
H. 3.75 N.
Cevap: Adım adım düşünelim. İki noktasal manyetik kutup arasındaki kuvvet, Coulomb yasasına benzer şekilde m_1m_2/(mu_0 4 \pi r^2) ile verilir. Soruda verilen değerleri yerine koyduğumuzda, kuvvetin yaklaşık 15 N olduğunu hesaplarız. Cevap (C).

Soru:
Hareketli bobinli bir ölçü aletinin bobini 100 sarımlı, 40 mm uzunluğunda ve 30 mm genişliğindedir. Tam skala sapmasında kontrol momenti 240*10-6 N-m'dir. Manyetik akı yoğunluğu 1Wb/m2 ise ölçü aletinin ölçüm aralığı nedir?
Seçenekler:
A. 2 mA.
B. 5 mA.
C. 1.5 mA.
D. 0.5 mA.
E. 6 mA.
F. 4 mA.
G. 3 mA.
H. 1 mA.
I. 2.5 mA.
J. 3.5 mA.
Cevap: Adım adım düşünelim. Düzgün bir manyetik alan içindeki bir bobine etki eden moment BANI ile verilir; burada B manyetik akı yoğunluğu, A bobinin alanı, N sarım sayısı ve I akımdır. Dolayısıyla I = (Moment)/(BAN), yani 240e-6/(1200e-6 * 100 * 1) = 2e-3 elde edilir. Cevap (A).

Soru:
NOR kapılarıyla oluşturulmuş bir SR mandalında hangi koşula izin verilmez?
Seçenekler:
A. S=0, R=2
B. S=2, R=2
C. S=1, R=1
D. S=1, R=-1
E. S=1, R=2
F. S=0, R=0
G. S=2, R=0
H. S=1, R=0
I. S=2, R=1
J. S=0, R=1
Cevap: Adım adım düşünelim. Bir SR mandalı, kurma-sıfırlama mandalıdır; S=1 ve R=1 olduğunda devrenin kararlı bir durumu yoktur; bunun yerine devrede bir yarış durumu oluşur, dolayısıyla cihaz tanımsız bir durumda olur. Bu nedenle S=1, R=1 geçersiz bir girdidir. Cevap (C).

Soru:
İki uzun paralel iletken 100 A akım taşımaktadır. İletkenler arasındaki uzaklık 20 mm ise her bir iletkenin birim uzunluğu başına düşen kuvvet ne olur?
Seçenekler:
A. 100 N.
B. 0.01 N.
C. 10 N.
D. 0.5 N.
E. 0.001 N.
F. 5 N.
G. 1 N.
H. 50 N.
I. 0.1 N.
J. 0.0001 N.
Cevap: Adım adım düşünelim. Akım taşıyan iki iletken arasındaki birim uzunluk başına manyetik kuvvet \mu_0 I_1 I_2 / (2 \pi r) ile verilir; burada $r$ aralarındaki uzaklık, I_1 ve I_2 ise akımlardır. I_1 ve I_2 yerine 100 A, r yerine 20 mm konulduğunda 0.1 N elde edilir. Cevap (I).

Soru:
2 kutuplu, paralel sargılı bir doğru akım makinesinde bir iletkenin direnci 2Ω ve toplam iletken sayısı 100'dür. Toplam direnci bulun.
Seçenekler:
A. 50Ω
B. 1Ω
C. 25Ω
D. 200Ω
E. 10Ω
F. 100Ω
G. 500Ω
H. 150Ω
I. 75Ω
J. 20Ω
Cevap: Adım adım düşünelim. Paralel sargıda, etkin olarak iki direnç paralel bağlanmıştır; dolayısıyla her bir çiftin gerçek direnci 1 Ohm'dur. 50 çiftimiz olduğundan toplam direnç 50 Ohm olur. Cevap (A).

Soru:
İkili sayı sisteminde kaç rakam vardır?
Seçenekler:
A. 0
B. 1
C. 2
D. 10
Cevap: Adım adım düşünelim.
```

**English:**

```
The following are multiple choice questions (with answers) about engineering. Think step by step and then finish your answer with "the answer is (X)" where X is the correct letter choice.



Question:
A point pole has a strength of 4π * 10^-4 weber. The force in newtons on a point pole of 4π * 1.5 * 10^-4 weber placed at a distance of 10 cm from it will be
Options:
A. 25 N.
B. 12.5 N.
C. 15 N.
D. 10 N.
E. 7.5 N.
F. 20 N.
G. 5 N.
H. 3.75 N.
Answer: Let's think step by step. The force between two point poles is given by m_1m_2/(mu_0 4 \pi r^2), in analogy to Coulomb’s law. Plugging in the values given in the question, we calculate that the force is approximately 15 N. The answer is (C).

Question:
The coil of a moving coil meter has 100 turns, is 40 mm long and 30 mm wide. The control torque is 240*10-6 N-m on full scale. If magnetic flux density is 1Wb/m2 range of meter is
Options:
A. 2 mA.
B. 5 mA.
C. 1.5 mA.
D. 0.5 mA.
E. 6 mA.
F. 4 mA.
G. 3 mA.
H. 1 mA.
I. 2.5 mA.
J. 3.5 mA.
Answer: Let's think step by step. The torque on a coil in a uniform magnetic field is given by BANI, where B is the magnetic flux density, A is the area of the coil, N is the number of turns, and I is the current. So we have that I = (Torque)/(BAN), or 240e-6/(1200e-6 * 100 * 1) = 2e-3. The answer is (A).

Question:
In an SR latch built from NOR gates, which condition is not allowed
Options:
A. S=0, R=2
B. S=2, R=2
C. S=1, R=1
D. S=1, R=-1
E. S=1, R=2
F. S=0, R=0
G. S=2, R=0
H. S=1, R=0
I. S=2, R=1
J. S=0, R=1
Answer: Let's think step by step. An SR latch is a set-reset latch; in the case where S=1 and R=1, the circuit has no stable state; instead a race condition will be produced within the circuit, so the device will be in an undefined state. So S=1, R=1 is an illegal input. The answer is (C).

Question:
Two long parallel conductors carry 100 A. If the conductors are separated by 20 mm, the force per meter of length of each conductor will be
Options:
A. 100 N.
B. 0.01 N.
C. 10 N.
D. 0.5 N.
E. 0.001 N.
F. 5 N.
G. 1 N.
H. 50 N.
I. 0.1 N.
J. 0.0001 N.
Answer: Let's think step by step. The magnetic force-per-length between two current-carrying conductors is given by \mu_0 I_1 I_2 / (2 \pi r), where $r$ is the separation distance and I_1 and I_2 are the currents. Plugging in 100 A for I_1 and I_2, and 20 mm for r, gives 0.1 N. The answer is (I).

Question:
In a 2 pole lap winding dc machine , the resistance of one conductor is 2Ω and total number of conductors is 100. Find the total resistance
Options:
A. 50Ω
B. 1Ω
C. 25Ω
D. 200Ω
E. 10Ω
F. 100Ω
G. 500Ω
H. 150Ω
I. 75Ω
J. 20Ω
Answer: Let's think step by step. In lap winding, effectively two resistors are connected in parallel, so the actual resistance of each pair is 1 Ohm. Since we have 50 pairs, we get a total resistance of 50 Ohms. The answer is (A).

Question:
A Binary number system has how many digits.
Options:
A. 0
B. 1
C. 2
D. 10
Answer: Let's think step by step.
```

**The models' Turkish answers** to this question (correct answer: C). All six first-round models answered C in English. The question isn't in the sample. `qwen3.8:27b` and `gemma4:e4b` answered it in Turkish in the 20-per-category check, after thinking in English (not shown), and `phi4:14b` wasn't asked it.

| Model | Answer | Letter |
|---|---|---|
| `ministral-3:14b` | İkili (binary) sayı sisteminde sadece **0** ve **1** rakamları kullanılır. Bu nedenle, ikili sayı sisteminde **2** rakam vardır. **Cevap (C)** | C |
| `mistral-small3.2:latest` | İkili sayı sisteminde kullanılan rakamlar 0 ve 1'dir. Bu nedenle toplam rakam sayısı 2'dir. Cevap (C). | C |
| `qwen2.5:7b` | İkili sayı sisteminde sadece iki rakam vardır: 0 ve 1. Cevap (C). | C |
| `gemma3:4b` | İkili sayı sistemi 0, 1, 2, 3, 4, 5, 6, 7, 8 ve 9 rakamlarını kullanır. Bu, 10 rakam olduğu anlamına gelir. Cevap (D). | D |
| `qwen2.5:3b` | Cevap (C). | C |
| `gemma2:2b` | İkili sayı sisteminde, 2'nin 2'ye bölümü sonucu 1'e eşit olan sayı sisteminde, 1'e eşit olan sayı sisteminde, 1'e eşit olan sayı sisteminde, … (repeated until the 4,096-token limit) | none |
| `qwen3.8:27b` | İkili sayı sistemi (binary), tabanı 2 olan bir sayı sistemidir. Bu sistemde yalnızca iki rakam kullanılır: **0** ve **1**. Bu nedenle ikili sayı sisteminde 2 rakam vardır. Cevap (C) | C |
| `gemma4:e4b` | Adım adım düşünelim. İkili sayı sistemi (binary system), tabanı 2 olan bir sayı sistemidir. Bu sistemde, bir basamağı (rakamı) temsil etmek için yalnızca iki sembol kullanılır: 0 ve 1. Bu nedenle, ikili sayı sisteminde toplam 2 rakam bulunur. Cevap (C) | C |

### B. Categories

| Category | Turkish name in prompts | Questions |
|---|---|---:|
| biology | biyoloji | 717 |
| business | işletme | 789 |
| chemistry | kimya | 1,132 |
| computer science | bilgisayar bilimi | 410 |
| economics | ekonomi | 844 |
| engineering | mühendislik | 969 |
| health | sağlık | 818 |
| history | tarih | 381 |
| law | hukuk | 1,101 |
| math | matematik | 1,351 |
| other | çeşitli konular | 924 |
| philosophy | felsefe | 499 |
| physics | fizik | 1,299 |
| psychology | psikoloji | 798 |

### C. English accuracy by category

| Category | Questions | `ministral-3:14b` | `mistral-small3.2:latest` | `qwen2.5:7b` | `gemma3:4b` | `qwen2.5:3b` | `gemma2:2b` |
|---|---:|---:|---:|---:|---:|---:|---:|
| biology | 717 | 83.82% | 85.63% | 71.69% | 64.30% | 56.62% | 50.49% |
| business | 789 | 75.03% | 73.26% | 64.39% | 45.25% | 43.98% | 28.39% |
| chemistry | 1,132 | 76.24% | 71.55% | 52.65% | 29.24% | 36.93% | 16.87% |
| computer science | 410 | 72.93% | 76.10% | 58.54% | 42.20% | 39.51% | 23.66% |
| economics | 844 | 78.08% | 75.00% | 68.48% | 47.99% | 51.07% | 38.51% |
| engineering | 969 | 57.38% | 52.63% | 42.00% | 20.33% | 29.21% | 15.07% |
| health | 818 | 69.93% | 72.00% | 56.48% | 37.53% | 42.18% | 30.44% |
| history | 381 | 57.74% | 62.73% | 48.56% | 35.70% | 38.06% | 28.08% |
| law | 1,101 | 42.14% | 45.96% | 30.43% | 24.34% | 22.34% | 17.26% |
| math | 1,351 | 81.72% | 78.39% | 68.91% | 53.52% | 52.70% | 23.02% |
| other | 924 | 68.07% | 66.88% | 52.38% | 38.31% | 37.99% | 32.36% |
| philosophy | 499 | 58.32% | 58.72% | 48.90% | 35.07% | 33.47% | 23.05% |
| physics | 1,299 | 76.98% | 67.90% | 57.97% | 28.95% | 33.80% | 20.09% |
| psychology | 798 | 75.94% | 75.31% | 67.42% | 51.38% | 54.39% | 43.73% |

### D. Accuracy by category on the sample

All nine models on the 1,203 sample questions, in order of Turkish accuracy. With 38–135 questions per category, the 95% interval of each score is about ±8 to ±16 points.

**Turkish:**

| Category | Questions | `qwen3.8:27b` | `gemma4:e4b` | `ministral-3:14b` | `phi4:14b` | `mistral-small3.2:latest` | `qwen2.5:7b` | `gemma3:4b` | `qwen2.5:3b` | `gemma2:2b` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| biology | 72 | 87.50% | 81.94% | 75.00% | 73.61% | 77.78% | 54.17% | 51.39% | 37.50% | 37.50% |
| business | 79 | 83.54% | 69.62% | 69.62% | 58.23% | 58.23% | 39.24% | 29.11% | 29.11% | 5.06% |
| chemistry | 113 | 84.96% | 69.03% | 70.80% | 62.83% | 64.60% | 29.20% | 16.81% | 7.08% | 10.62% |
| computer science | 41 | 80.49% | 63.41% | 60.98% | 65.85% | 51.22% | 43.90% | 21.95% | 19.51% | 9.76% |
| economics | 84 | 80.95% | 71.43% | 60.71% | 60.71% | 58.33% | 44.05% | 27.38% | 23.81% | 19.05% |
| engineering | 97 | 79.38% | 54.64% | 50.52% | 49.48% | 39.18% | 31.96% | 10.31% | 24.74% | 10.31% |
| health | 82 | 78.05% | 60.98% | 59.76% | 54.88% | 63.41% | 28.05% | 26.83% | 19.51% | 13.41% |
| history | 38 | 55.26% | 36.84% | 36.84% | 44.74% | 34.21% | 26.32% | 15.79% | 26.32% | 15.79% |
| law | 110 | 58.18% | 30.00% | 23.64% | 29.09% | 27.27% | 17.27% | 15.45% | 20.00% | 8.18% |
| math | 135 | 95.56% | 80.00% | 61.48% | 68.89% | 60.00% | 49.63% | 35.56% | 25.19% | 16.30% |
| other | 92 | 76.09% | 48.91% | 52.17% | 50.00% | 46.74% | 35.87% | 31.52% | 21.74% | 13.04% |
| philosophy | 50 | 88.00% | 54.00% | 56.00% | 58.00% | 56.00% | 40.00% | 28.00% | 24.00% | 12.00% |
| physics | 130 | 90.00% | 66.92% | 70.00% | 68.46% | 60.77% | 36.92% | 21.54% | 20.00% | 6.15% |
| psychology | 80 | 82.50% | 70.00% | 61.25% | 57.50% | 51.25% | 40.00% | 38.75% | 35.00% | 26.25% |

**English:**

| Category | Questions | `qwen3.8:27b` | `gemma4:e4b` | `ministral-3:14b` | `phi4:14b` | `mistral-small3.2:latest` | `qwen2.5:7b` | `gemma3:4b` | `qwen2.5:3b` | `gemma2:2b` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| biology | 72 | 91.67% | 87.50% | 87.50% | 86.11% | 86.11% | 73.61% | 59.72% | 51.39% | 48.61% |
| business | 79 | 82.28% | 68.35% | 69.62% | 73.42% | 68.35% | 58.23% | 46.84% | 39.24% | 25.32% |
| chemistry | 113 | 84.96% | 70.80% | 77.88% | 74.34% | 73.45% | 50.44% | 30.97% | 37.17% | 15.93% |
| computer science | 41 | 87.80% | 60.98% | 68.29% | 65.85% | 75.61% | 56.10% | 39.02% | 29.27% | 14.63% |
| economics | 84 | 85.71% | 61.90% | 72.62% | 72.62% | 70.24% | 69.05% | 51.19% | 42.86% | 38.10% |
| engineering | 97 | 76.29% | 53.61% | 50.52% | 52.58% | 52.58% | 44.33% | 24.74% | 23.71% | 10.31% |
| health | 82 | 73.17% | 58.54% | 68.29% | 74.39% | 73.17% | 58.54% | 41.46% | 42.68% | 35.37% |
| history | 38 | 68.42% | 36.84% | 52.63% | 60.53% | 55.26% | 36.84% | 26.32% | 36.84% | 23.68% |
| law | 110 | 66.36% | 37.27% | 40.00% | 60.91% | 45.45% | 22.73% | 30.91% | 25.45% | 16.36% |
| math | 135 | 94.81% | 87.41% | 79.26% | 81.48% | 76.30% | 70.37% | 52.59% | 48.15% | 22.96% |
| other | 92 | 78.26% | 59.78% | 65.22% | 76.09% | 66.30% | 48.91% | 32.61% | 35.87% | 29.35% |
| philosophy | 50 | 86.00% | 56.00% | 66.00% | 76.00% | 68.00% | 62.00% | 38.00% | 38.00% | 20.00% |
| physics | 130 | 90.77% | 74.62% | 73.85% | 79.23% | 67.69% | 56.92% | 30.77% | 38.46% | 29.23% |
| psychology | 80 | 85.00% | 73.75% | 71.25% | 76.25% | 76.25% | 65.00% | 55.00% | 53.75% | 50.00% |
