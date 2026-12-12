"""Export aggregate results for the reported Turkish GPQA Diamond runs.

Usage: uv run src/tr_ai_evals/benchmarks/gpqa_diamond/export_space_data.py
"""

from collections import Counter
import json
from pathlib import Path


BENCHMARK_DIR = Path(__file__).resolve().parent
ROOT = BENCHMARK_DIR.parents[3]
EXPERIMENT = 3
DOMAIN_KEYS = {"Biyoloji": "biology", "Fizik": "physics", "Kimya": "chemistry"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def reported_runs():
    for path in sorted((ROOT / "docs" / "models").glob("*/*.json")):
        model = read_json(path)
        for score in model["scores"]:
            if (
                score["benchmark"] == "gpqa_diamond"
                and score["language"] == "tr"
                and score["coverage"] == "full"
                and score["run"]["experiment"] == EXPERIMENT
            ):
                yield model["quantization"], score


def main() -> None:
    overall = []
    correct_by_domain = {}
    domain_by_id = None
    experiment = BENCHMARK_DIR / "experiments" / f"experiment_{EXPERIMENT}"
    for quantization, score in reported_runs():
        run = score["run"]
        metrics = score["metrics"]
        folder = experiment / run["id"]
        manifest = read_json(folder / "manifest.json")
        answers = [
            json.loads(line)
            for line in (folder / "answers.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        domains = {answer["record_id"]: answer["domain"] for answer in answers}
        correct = Counter(answer["domain"] for answer in answers if answer["correct"])
        if (
            manifest["model_digest"] != run["model_digest"]
            or len(domains) != len(answers)
            or len(answers) != metrics["questions"]
            or domains.keys() != set(manifest["record_ids"])
            or correct.total() != metrics["correct"]
        ):
            raise ValueError(f"Saved answers do not match the reported run {run['id']}.")
        if domain_by_id is None:
            domain_by_id = domains
        if domains != domain_by_id:
            raise ValueError(f"Question domains differ for run {run['id']}.")

        model = run["ollama_tag"]
        model_column = f"Exp {EXPERIMENT} (TR): {model}"
        if model_column in correct_by_domain:
            raise ValueError(f"More than one published result for {model} in this experiment.")
        correct_by_domain[model_column] = correct
        overall.append({
            "Experiment": EXPERIMENT,
            "Language": "TR",
            "Model": model,
            "Quantization": quantization,
            "Questions": metrics["questions"],
            "Correct": metrics["correct"],
            "Incorrect": metrics["questions"] - metrics["correct"],
            "Invalid / missing": metrics["questions"] - metrics["valid_answers"],
            "Accuracy": metrics["accuracy"],
            "Valid-answer rate": metrics["valid_answer_rate"],
            "Accuracy among valid predictions": metrics["accuracy_among_valid_answers"],
            "Cut-off rate": metrics["cut_off_rate"],
        })

    if not overall:
        raise ValueError("No reported Turkish GPQA Diamond runs found.")
    overall.sort(key=lambda row: (-row["Accuracy"], row["Model"]))
    domain_rows = [
        {
            "Course": DOMAIN_KEYS[domain],
            "Questions": count,
            **{column: correct[domain] / count for column, correct in correct_by_domain.items()},
        }
        for domain, count in sorted(Counter(domain_by_id.values()).items())
    ]

    output = ROOT / "data" / "gpqa_diamond"
    output.mkdir(parents=True, exist_ok=True)
    for name, rows in (
        ("overall_comparison.json", overall),
        ("course_accuracy_comparison.json", domain_rows),
    ):
        (output / name).write_text(
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Wrote {len(overall)} runs and {len(domain_rows)} domains to {output}.")


if __name__ == "__main__":
    main()
