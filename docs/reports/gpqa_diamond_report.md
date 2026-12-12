# Turkish GPQA Diamond Benchmark Report

**Report date** 2026-12-12

## 1. Summary

Six local models answered all 198 questions in the Turkish translation of GPQA Diamond, a graduate-level science benchmark. `qwen3.8:27b` led with 79.29% accuracy, followed by `muse-glimmer:30b` at 76.77%, a difference of five questions. Physics was the strongest domain for all six models. Output length mattered for the ranking: `ornith-1.5:35b` answered 93.23% of its valid responses correctly, but 65 of its 198 attempts ended without a scoreable choice. The full results cover Turkish only, with a single attempt per question and a strict final-answer format.

## 2. Benchmark

This benchmark measures how well locally runnable models answer specialist science questions in Turkish. Each model sees a question and four choices, reasons briefly, and selects one answer. The questions cover graduate-level chemistry, physics, and biology. GPQA's authors designed the benchmark for scalable oversight research and selected Diamond items using both specialist validation and difficulty for researchers outside the question's field. [GPQA paper, data collection](https://arxiv.org/html/2311.12022v1#S2)

The results support model selection for closed-book scientific multiple-choice tasks in Turkish. Their scope is the translated questions, local model versions, and scoring protocol described here. General Turkish proficiency, the quality of written explanations, independent scientific research ability, and direct comparisons with public GPQA leaderboards fall outside that scope.

## 3. Data

The source is GPQA Diamond by David Rein and colleagues, released under CC BY 4.0. Diamond has 198 questions selected from the 546-question Extended set. Selection required strong agreement from in-domain validators and at most one correct answer from three out-of-domain validators. The authors also admitted some items where the second specialist could account for their initial error after reviewing the explanation. [GPQA dataset card](https://huggingface.co/datasets/Idavidrein/gpqa) · [GPQA paper, dataset splits](https://arxiv.org/html/2311.12022v1#S2.SS3)

The Turkish edition was machine-translated with OpenAI `gpt-6.1-terra` using LangChain structured output. Calibration batches covered all three domains and informed the translation prompt. The release translates the questions, options, explanations, and other human-readable fields. It preserves the original 78 columns, feature types, record IDs, row order, and answer fields.

| Edition | Local version | Hugging Face revision | Configuration and split |
|---|---|---|---|
| Turkish | `gpqa_diamond_tr_questions` v1 | `6e1b93f02eec7789722aaf87b03ce7304c6100fa` | `gpqa_diamond/train` |
| English source | `gpqa_diamond_en_questions` v1 | `83022cefff930aea54f654c0b282e74b9eeda5c6` | `gpqa_diamond/train` |

The Hub calls the split `train`. This run uses all 198 Turkish rows as evaluation items. The English and Turkish revisions have matching record IDs in the same order. [Turkish dataset](https://huggingface.co/datasets/yeniguno/gpqa-diamond-turkish) · [English source](https://huggingface.co/datasets/Idavidrein/gpqa)

| Domain | Items | Share | Subdomains |
|---|---:|---:|---:|
| Chemistry (Kimya) | 93 | 46.97% | 3 |
| Physics (Fizik) | 86 | 43.43% | 8 |
| Biology (Biyoloji) | 19 | 9.60% | 2 |
| Total | 198 | 100.00% | 13 |

Organic chemistry alone accounts for 72 questions. Two chemistry items have repeated distractors in the English source and in the translation. Both retain four labeled positions and one distinct keyed choice. Automated checks verified the schema and answer alignment. Translation fidelity beyond the reviewed calibration items and overlap with model training data remain uncertain.

## 4. Evaluation method

- **Prompting.** The Turkish v1 template presents the question and options as one user message using the model's Ollama chat template. It asks for a brief justification and a separate final line in the form `Cevap (X)`. Each question gets one closed-book, zero-shot call. Appendix A gives the exact prompt.
- **Choice order.** The runner shuffles the four source choice fields in dataset order with Python seed 0. The correct letter follows the source answer field. Every model receives the same order per question, and the English baseline runner uses the same shuffle.
- **Generation.** Ollama parameters v2 set temperature 0 and generation seed 0. The five thinking-capable models use `think=True`, a 16,384-token output budget shared by reasoning and answer, and a 22,528-token context. Gemma 3 uses a 4,096-token output budget and an 8,192-token context. The longest logged prompt was 2,879 tokens for a thinking model and 2,469 for Gemma 3, within the respective context budgets even after allowing for the full output limit.
- **Scoring.** The parser reads the last nonblank line of the assistant's answer text, removes Markdown bold markers, and matches `Cevap (A)` through `Cevap (D)` case-insensitively. A trailing period is allowed. The extracted letter is compared with the shuffled key. Ollama's separate thinking field is outside the parser.
- **Invalid outputs and failed requests.** A missing or malformed final choice earns zero. A length-limited answer with a valid final line remains eligible for credit. The one Ollama `peg-native` parser failure also earns zero and is recorded separately as a failed request.
- **Baselines.** Uniform guessing across four labeled positions gives 25.00%. The seeded key has 55 A, 60 B, 46 C, and 37 D answers, so always choosing B gives 30.30%. The paper's English experiments use different prompts and models. [GPQA paper, baselines](https://arxiv.org/html/2311.12022v1#S4)

| Metric | Definition | Direction |
|---|---|---|
| **Accuracy** (primary) | Correct choices divided by all 198 questions, including invalid outputs and failed requests | Higher is better |
| Valid-answer rate | Attempts with an extracted A–D letter divided by all questions | Higher is better |
| Accuracy among valid answers | Correct choices divided by attempts with an extracted letter | Higher is better |
| Cut-off rate | Attempts stopped at the generation limit or by Ollama's repetition guard divided by all questions | Lower is better |
| Time per question | Wall-clock seconds per request, including thinking, on the recorded worker setup | Lower is faster |
| Output length | Mean Ollama output tokens per timed generation, including thinking where enabled | Lower uses fewer tokens |

## 5. Models

All six open-weight models ran locally with text input. The table lists supported input modalities.

| Model | Ollama digest prefix | Parameters | Quantization | Access | Modality | Thinking |
|---|---|---:|---|---|---|---|
| `qwen3.8:27b` | `aaee06c39dcf` | 27.3B | `Q4_K_M` | Open weights | Text, image | On |
| `muse-glimmer:30b` | `de878ce33ad8` | 27.9B | `Q4_K_M` | Open weights | Text, image | On |
| `ornith-1.5:35b` | `9f3b89b25219` | 35.5B | `Q4_K_M` | Open weights | Text, image | On |
| `gemma4:e4b` | `c6eb396dbd59` | 8.0B | `Q4_K_M` | Open weights | Text, image, audio | On |
| `gemma3:27b` | `a418f5838eaf` | 27.4B | `Q4_K_M` | Open weights | Text, image | Unsupported |
| `deepseek-r1:14b` | `c333b7232bdb` | 14.8B | `Q4_K_M` | Open weights | Text | On |

## 6. Run environment

- **Hardware.** NVIDIA GeForce RTX 5090 with 32,607 MiB of VRAM, AMD Ryzen 7 9800X3D, and 46 GiB of system RAM.
- **Software.** Ubuntu 24.04.5 LTS, Ollama 0.34.2, Python 3.12.3, `ollama` 0.6.3, `polyollama` 0.2.0, and `datasets` 5.1.0.
- **Parallel execution.** PolyOllama sizes each model's worker pool using available GPU memory and RAM, with a cap of 16 workers and one spare slot when memory limits the pool. NVIDIA MPS shares the GPU across workers. Workers take questions from a shared queue and save answers as they finish. Gemma 4 used four workers and each other model used one.
- **Code version.** The manifests record Git HEAD `cd018b6c7ddb4ba3b0ec3a6b70b1a830dd916968` with a dirty working tree. The recorded evaluator SHA-256 starts with `1d0d8db80554` and the launcher hash with `b2f0b0cd038d`. The resumed run's manifest also records failure policy v1 and resume code hash `40c6a6fb53da`.

## 7. Results

### 7.1 Overall

The denominator is 198 for every model, including the one failed request. Rows are sorted by accuracy.

| Model | Quantization | Correct | Accuracy | Valid-answer rate | Accuracy among valid answers | Cut-off rate |
|---|---|---:|---:|---:|---:|---:|
| `qwen3.8:27b` | `Q4_K_M` | 157/198 | 79.29% | 92.93% | 85.33% | 6.57% |
| `muse-glimmer:30b` | `Q4_K_M` | 152/198 | 76.77% | 90.91% | 84.44% | 9.09% |
| `ornith-1.5:35b` | `Q4_K_M` | 124/198 | 62.63% | 67.17% | 93.23% | 29.80% |
| `gemma4:e4b` | `Q4_K_M` | 102/198 | 51.52% | 100.00% | 51.52% | 0.00% |
| `gemma3:27b` | `Q4_K_M` | 79/198 | 39.90% | 97.98% | 40.72% | 2.02% |
| `deepseek-r1:14b` | `Q4_K_M` | 57/198 | 28.79% | 65.66% | 43.85% | 32.32% |

### 7.2 By category

| Model | Quantization | Chemistry (93) | Physics (86) | Biology (19) |
|---|---|---:|---:|---:|
| `qwen3.8:27b` | `Q4_K_M` | 62/93 (66.67%) | 81/86 (94.19%) | 14/19 (73.68%) |
| `muse-glimmer:30b` | `Q4_K_M` | 60/93 (64.52%) | 81/86 (94.19%) | 11/19 (57.89%) |
| `ornith-1.5:35b` | `Q4_K_M` | 43/93 (46.24%) | 73/86 (84.88%) | 8/19 (42.11%) |
| `gemma4:e4b` | `Q4_K_M` | 38/93 (40.86%) | 57/86 (66.28%) | 7/19 (36.84%) |
| `gemma3:27b` | `Q4_K_M` | 25/93 (26.88%) | 47/86 (54.65%) | 7/19 (36.84%) |
| `deepseek-r1:14b` | `Q4_K_M` | 23/93 (24.73%) | 31/86 (36.05%) | 3/19 (15.79%) |

### 7.3 Efficiency

Request time includes reasoning and server latency. Total request time adds the measured requests, so concurrent requests contribute separately. Elapsed time spans the run's manifest timestamp to its last saved answer. DeepSeek's elapsed time includes the interruption before resumption. Its failed request has no recorded latency or token count, so its efficiency statistics cover 197 requests.

| Model | Quantization | Workers | Median s/question | Mean s/question | Mean output tokens | Total request time (h) | Elapsed time (min) |
|---|---|---:|---:|---:|---:|---:|---:|
| `qwen3.8:27b` | `Q4_K_M` | 1 | 21.52 | 36.82 | 4,529 | 2.03 | 121.78 |
| `muse-glimmer:30b` | `Q4_K_M` | 1 | 43.89 | 75.03 | 5,574 | 4.13 | 247.80 |
| `ornith-1.5:35b` | `Q4_K_M` | 1 | 14.44 | 27.32 | 7,223 | 1.50 | 90.36 |
| `gemma4:e4b` | `Q4_K_M` | 4 | 29.44 | 32.36 | 2,770 | 1.78 | 28.49 |
| `gemma3:27b` | `Q4_K_M` | 1 | 6.80 | 8.81 | 625 | 0.48 | 29.52 |
| `deepseek-r1:14b` | `Q4_K_M` | 1 | 20.54 | 62.69 | 7,314 | 3.43 | 1,045.40 |

## 8. Failures

Rates use 198 questions per model. Every observed cutoff had Ollama's `length` stop reason and reached the model's configured token budget. All cutoffs in this run lacked a valid final line. Ten invalid attempts ended normally, including one empty response.

| Model | Quantization | Invalid at token limit | Invalid after normal stop | Total invalid |
|---|---|---:|---:|---:|
| `qwen3.8:27b` | `Q4_K_M` | 13 (6.57%) | 1 (0.51%) | 14 (7.07%) |
| `muse-glimmer:30b` | `Q4_K_M` | 18 (9.09%) | 0 (0.00%) | 18 (9.09%) |
| `ornith-1.5:35b` | `Q4_K_M` | 59 (29.80%) | 6 (3.03%) | 65 (32.83%) |
| `gemma4:e4b` | `Q4_K_M` | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) |
| `gemma3:27b` | `Q4_K_M` | 4 (2.02%) | 0 (0.00%) | 4 (2.02%) |
| `deepseek-r1:14b` | `Q4_K_M` | 64 (32.32%) | 3 (1.52%) | 67 (33.84%) |

One request returned a server error before a scoreable answer reached the evaluator. It counted as zero and is separate from the invalid-answer totals above.

## 9. Analysis

- **Qwen and Muse are close on accuracy.** Qwen led by 2.53 percentage points. On the same questions, Qwen alone got 16 right and Muse alone got 11 right. The two-sided exact McNemar test gives `p = 0.442` for that difference. Both got 81 of 86 physics questions right. On one worker each, Qwen's mean request took 36.82 seconds, compared with 75.03 seconds for Muse. These differences are reported in sections 7.1–7.3.
- **Ornith's answer completion drives much of its overall score.** It was correct on 124 of the 133 questions with a valid answer and reached the token cap on 59 questions. In chemistry alone, 47 of 93 attempts were invalid. Its 93.23% conditional accuracy describes the subset with valid answers. The overall result is 62.63%. See sections 7.1–7.2 and 8.
- **Physics was the strongest domain across the model set.** Each model's physics accuracy exceeded its own chemistry and biology scores. Biology is measured with 19 questions, so a single additional correct answer changes that domain score by 5.26 points. All six got 20 questions right in common, and 16 questions received zero credit from every model. See section 7.2.
- **Gemma 4 had the shortest elapsed run.** It returned a valid letter on every question and finished in about 28.5 minutes across four workers. Gemma 3 had the lowest mean request latency at 8.81 seconds on one worker. Those are two different measurements of speed under the server allocations in section 7.3.

## 10. Limitations

- **Coverage.** Graduate-level scientific multiple choice is a narrow task. Chemistry and physics account for 179 of 198 items, and the 19 biology items are split across two subdomains.
- **Language.** The Turkish text is a machine translation. Terminology, wording, or formatting may change difficulty even when a choice retains its source label. A full paired English run is needed to estimate the effect of language for these six models.
- **Format and generation.** Scores combine question solving with the ability to finish within the token budget and produce the required final line. Conditional accuracy describes a model-dependent subset of the questions. Thinking and non-thinking configurations also use different token budgets.
- **Runtime.** Wall time depends on GPU sharing, server count, and interruptions. DeepSeek's elapsed value includes time between sessions. The measured comparison is for these local quantizations, software versions, and decoding settings.
- **Data exposure.** Prior model exposure to GPQA or its answers is unmeasured. The benchmark's source access terms request that examples stay out of online reports. [GPQA dataset access terms](https://huggingface.co/datasets/Idavidrein/gpqa)

## 11. Reproducibility

Run the Turkish benchmark from the repository root:

```bash
uv run src/tr_ai_evals/benchmarks/gpqa_diamond/run_all_models.py
```

The command uses experiment 3 and resumes compatible saved runs. The six model tags, worker cap, and reserve are set in the [runner](../../src/tr_ai_evals/benchmarks/gpqa_diamond/run_all_models.py). The same runner exposes `--en` for the English configuration.

| Component | Version and identity |
|---|---|
| Turkish dataset | `gpqa_diamond_tr_questions` v1 (`12c12eb0`), Hub revision `6e1b93f02eec7789722aaf87b03ce7304c6100fa` |
| English source dataset | `gpqa_diamond_en_questions` v1 (`1100bac0`), Hub revision `83022cefff930aea54f654c0b282e74b9eeda5c6` |
| Turkish evaluation template | `gpqa_diamond_tr_template` v1 (`311e5ce7`) |
| Generation settings | `gpqa_diamond_ollama_params` v2 (`b5992add`) |
| Full Turkish question set | `gpqa_diamond_tr_full` v1 (`9fe834c2`) |

Translation settings are versioned separately. The pinned Turkish dataset and its published provenance identify the exact release evaluated here. [Translation prompt](../../src/tr_ai_evals/benchmarks/gpqa_diamond/templates/gpqa_diamond_translation_template_v1.json) · [Translation parameters](../../src/tr_ai_evals/benchmarks/gpqa_diamond/params/gpqa_diamond_translation_params_v1.json)

The local results are under `src/tr_ai_evals/benchmarks/gpqa_diamond/experiments/experiment_3/<run ID>/`. The directory is Git-ignored. Each run contains `manifest.json`, `answers.jsonl`, and `summary.json`.

| Model | Run ID |
|---|---|
| `qwen3.8:27b` | `qwen3.8-27b_937a5982` |
| `muse-glimmer:30b` | `muse-glimmer-30b_3238baf2` |
| `ornith-1.5:35b` | `ornith-1.5-35b_24ef9f9e` |
| `gemma4:e4b` | `gemma4-e4b_eb155f58` |
| `gemma3:27b` | `gemma3-27b_5c7ddedd` |
| `deepseek-r1:14b` | `deepseek-r1-14b_a52146e6` |

To regenerate the tables, read the six answer files listed above and verify one record per manifest ID. Sum `correct` for accuracy, count non-null `answer` for answer coverage, and group by `domain` for the breakdown. Group `invalid` records by `stop_reason` and count records with `error` separately. Calculate time and token statistics from non-null `seconds` and `output_tokens`. Pair the files by `record_id` for model comparisons. The evaluator records the elapsed request time and parsed answer next to each response. [Evaluator](../../src/tr_ai_evals/benchmarks/gpqa_diamond/funcs.py)

## 12. Version history

| Date | Change |
|---|---|
| 2026-12-12 | First report for the completed six-model Turkish run. |

## Appendix

### A. Turkish prompt template

```text
Soru: {question}

Seçenekler:
(A) {choice_a}
(B) {choice_b}
(C) {choice_c}
(D) {choice_d}

Yanıtınızı kısaca gerekçelendirin. Son satıra şu biçimde yalnızca seçiminizi yazın:
Cevap (X)
X yerine A, B, C veya D harflerinden birini yazın.
```

### B. Subdomain composition

| Domain | Subdomain | Questions |
|---|---|---:|
| Chemistry | Organic Chemistry | 72 |
| Chemistry | Chemistry (general) | 20 |
| Chemistry | Inorganic Chemistry | 1 |
| Physics | Quantum Mechanics | 25 |
| Physics | Physics (general) | 19 |
| Physics | High-Energy Particle Physics | 14 |
| Physics | Astrophysics | 13 |
| Physics | Relativistic Mechanics | 7 |
| Physics | Electromagnetism and Photonics | 6 |
| Physics | Condensed Matter Physics | 1 |
| Physics | Optics and Acoustics | 1 |
| Biology | Molecular Biology | 15 |
| Biology | Genetics | 4 |
