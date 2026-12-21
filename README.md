# Turkish AI Benchmarks

Benchmarks for evaluating AI models on Turkish-language tasks.

## Mission

Our mission is to contribute to the Turkish AI ecosystem. We give developers, researchers and organizations working in Turkish reliable evidence of how AI models perform on Turkish-language tasks. The benchmarks, code and results are public, so anyone can use them, repeat them and build on them.

## Why this project exists

Most AI benchmarks are in English, and English results say little about how a model handles Turkish.

This project evaluates models on Turkish-language tasks, the way someone choosing a model for Turkish-language work needs: reproducibly, and under the same conditions for every model.

## Principles

- **Reproducible:** every run records the exact dataset revision, prompts, settings and model weights. Published versions are never edited; changes become new versions.
- **Same conditions for every model:** all models in a benchmark get the same prompts and settings, with no tuning for any one model.

## Benchmarks

| Benchmark | What it measures | Report | Code |
|---|---|---|---|
| Turkish University Entrance Exam | Academic knowledge and reasoning, using 4,858 multiple-choice questions from ÖSS, YGS and LYS exams held in 2006–2017 | [Report](docs/reports/university_entrance_report.md) | [`university_entrance`](src/tr_ai_evals/benchmarks/university_entrance/) |
| MMLU-TR | Academic and professional knowledge across 57 subjects, using 14,042 multiple-choice questions machine-translated from MMLU, with the English originals as a baseline | [Report](docs/reports/mmlu_tr_report.md) | [`mmlu_tr`](src/tr_ai_evals/benchmarks/mmlu_tr/) |
| MMLU-Pro-TR | Harder, reasoning-heavy academic and professional questions across 14 categories, using 12,032 multiple-choice questions with up to ten options, machine-translated from MMLU-Pro and answered step by step, with the English originals as a baseline | [Report](docs/reports/mmlu_pro_tr_report.md) | [`mmlu_pro_tr`](src/tr_ai_evals/benchmarks/mmlu_pro_tr/) |
| GPQA Diamond | Graduate-level scientific reasoning across chemistry, physics and biology, using all 198 Diamond questions translated into Turkish | [Report](docs/reports/gpqa_diamond_report.md) | [`gpqa_diamond`](src/tr_ai_evals/benchmarks/gpqa_diamond/) |
| Humanity's Last Exam (HLE) | Expert-level reasoning and knowledge at the limit of current models, using all 2,500 HLE questions, 342 of them with an image, machine-translated into Turkish, answered with thinking and graded by an LLM judge | [Report](docs/reports/hle_report.md) | [`hle`](src/tr_ai_evals/benchmarks/hle/) |

The results can also be explored, filtered and downloaded in the [Hugging Face Space](https://huggingface.co/spaces/yeniguno/tr-ai-evals).
