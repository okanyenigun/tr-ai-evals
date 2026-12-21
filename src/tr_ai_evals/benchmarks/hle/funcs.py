"""Shared Humanity's Last Exam code: data loading, the official judge and metrics.

Prompting, judging and metrics follow centerforaisafety/hle `hle_eval` at commit
22ed307.
"""

from collections import Counter
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import subprocess
from typing import Literal

from datasets import load_dataset
import numpy as np
from openai import OpenAI
from pydantic import BaseModel


HERE = Path(__file__).parent
EXPERIMENTS_DIR = HERE / "experiments"
METHOD = "hle_official_zero_shot_v1"
DATA_URI = re.compile(r"^data:image/(\w+);base64,")
# The harness never reads these. Decoding them would need Pillow.
UNUSED_IMAGE_COLUMNS = ["image_preview", "rationale_image"]


def short_hash(value) -> str:
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()[:8]


def load_versioned(folder: str, name: str, revision: str) -> tuple[dict, dict]:
    """Load an immutable version file and return its manifest reference."""
    path = HERE / folder / f"{name}_{revision}.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    return value, {"name": name, "version": revision, "hash": short_hash(value)}


def write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def load_questions(source: dict):
    questions = load_dataset(
        source["repo"],
        split=source["split"],
        revision=source["revision"],
        token=source.get("token_required"),
    )
    expected_shape = (source["num_rows"], source["num_columns"])
    if questions.shape != expected_shape:
        raise ValueError(
            f"Dataset shape is {questions.shape}, expected {expected_shape}."
        )
    if len(set(questions["id"])) != len(questions):
        raise ValueError("HLE ids must be unique.")
    return questions.remove_columns(UNUSED_IMAGE_COLUMNS)


def image_format(image: str) -> str:
    """Return the data URI's image subtype, or "none" for a text-only question."""
    if not image:
        return "none"
    match = DATA_URI.match(image)
    if match is None:
        raise ValueError("Images must be base64 data URIs.")
    return match.group(1)


def question_type(row: dict) -> str:
    """Name the implementation path a question takes: answer type and image format."""
    return f"{row['answer_type']}/{image_format(row['image'])}"


def first_of_each_type(questions) -> dict[str, str]:
    """Pick the first question of each implementation type, in dataset order."""
    selected = {}
    for row in questions.select_columns(["id", "answer_type", "image"]):
        selected.setdefault(question_type(row), row["id"])
    return dict(sorted(selected.items()))


def select_items(questions, sample: dict) -> list[dict]:
    record_ids = sample["record_ids"]
    if record_ids is None:
        return list(questions)
    position = {record_id: index for index, record_id in enumerate(questions["id"])}
    if len(set(record_ids)) != len(record_ids) or not set(record_ids) <= set(position):
        raise ValueError("The sample must use unique ids from the dataset.")
    items = [questions[position[record_id]] for record_id in record_ids]
    if Counter(question_type(item) for item in items) != sample["type_counts"]:
        raise ValueError("The sample does not match its versioned type counts.")
    return items


class ExtractedAnswer(BaseModel):
    extracted_final_answer: str
    reasoning: str
    correct: Literal["yes", "no"]
    confidence: int
    strict: Literal[True]  # 100% reliability


def judge_response(
    client: OpenAI, row: dict, response: str, template: dict, params: dict
) -> dict | None:
    """Grade one response as the official judge does. Return None on an API error."""
    prompt = template["prompt"].format(
        question=row["question"], correct_answer=row["answer"], response=response
    )
    try:
        completion = client.beta.chat.completions.parse(
            model=params["model"],
            max_completion_tokens=params["max_completion_tokens"],
            # o3-mini, the official judge, reasons at medium effort by default.
            **(
                {"reasoning_effort": params["reasoning_effort"]}
                if "reasoning_effort" in params
                else {}
            ),
            messages=[{"role": "user", "content": prompt}],
            response_format=ExtractedAnswer,
        )
    except Exception as error:
        print(f"Judge error for {row['id']}: {error}")
        return None
    content = completion.choices[0].message.parsed
    if content is None:
        print(f"Judge refused or returned no parse for {row['id']}.")
        return None
    return {
        "record_id": row["id"],
        "correct_answer": row["answer"],
        "model_answer": content.extracted_final_answer,
        "reasoning": content.reasoning,
        "correct": content.correct,
        "confidence": content.confidence,
        "judge_model": completion.model,
        "judge_usage": completion.usage.model_dump(),
    }


# Copied unchanged from the official run_judge_results.py, including the last bin
# that the loop never reaches. Source:
# https://github.com/hendrycks/outlier-exposure/blob/master/utils/calibration_tools.py
def calib_err(confidence, correct, p="2", beta=100):
    # beta is target bin size
    idxs = np.argsort(confidence)
    confidence = confidence[idxs]
    correct = correct[idxs]
    bins = [[i * beta, (i + 1) * beta] for i in range(len(confidence) // beta)]
    bins[-1] = [bins[-1][0], len(confidence)]

    cerr = 0
    total_examples = len(confidence)
    for i in range(len(bins) - 1):
        bin_confidence = confidence[bins[i][0] : bins[i][1]]
        bin_correct = correct[bins[i][0] : bins[i][1]]
        num_examples_in_bin = len(bin_confidence)

        if num_examples_in_bin > 0:
            difference = np.abs(np.nanmean(bin_confidence) - np.nanmean(bin_correct))

            if p == "2":
                cerr += num_examples_in_bin / total_examples * np.square(difference)
            elif p == "1":
                cerr += num_examples_in_bin / total_examples * difference
            elif p == "infty" or p == "infinity" or p == "max":
                cerr = np.maximum(cerr, difference)
            else:
                assert False, "p must be '1', '2', or 'infty'"

    if p == "2":
        cerr = np.sqrt(cerr)

    return cerr


def compute_metrics(judgements: list[dict], n: int, beta: int = 100) -> dict:
    """The official dump_metrics: missing answers and judgements count as wrong."""
    correct = np.array(["yes" in judgement["correct"] for judgement in judgements])
    confidence = np.array([judgement["confidence"] for judgement in judgements]) / 100
    accuracy = round(100 * sum(correct) / n, 2)
    # Wald estimator, 95% confidence interval
    half_width = round(1.96 * math.sqrt(accuracy * (100 - accuracy) / n), 2)
    # The official function needs at least one full bin.
    calibration = (
        100 * round(calib_err(confidence, correct, p="2", beta=beta), 2)
        if len(judgements) >= beta
        else None
    )
    return {
        "questions": n,
        "judged": len(judgements),
        "correct": int(sum(correct)),
        "accuracy": accuracy,
        "accuracy_half_width": half_width,
        "calibration_error": calibration,
    }


def command_output(*command: str) -> str | None:
    try:
        result = subprocess.run(
            command, cwd=HERE, capture_output=True, text=True, check=True, timeout=5
        )
        return result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return None


def read_jsonl(path: Path) -> dict[str, dict]:
    """Read complete lines, dropping a line cut off by an interruption."""
    if not path.exists():
        return {}
    data = path.read_bytes()
    complete = data.rfind(b"\n") + 1
    if complete < len(data):
        os.truncate(path, complete)
    records = [json.loads(line) for line in data[:complete].splitlines()]
    return {record["record_id"]: record for record in records}


def judge_answers(
    items: list[dict],
    folder: Path,
    *,
    template: dict,
    params: dict,
    versions: dict,
) -> list[dict]:
    """Judge every saved response once. Judgements are kept per judge configuration."""
    judge_id = short_hash(versions)
    judged_path = folder / f"judged_{judge_id}.jsonl"
    write_json(folder / f"judge_{judge_id}.json", versions)
    answers = read_jsonl(folder / "answers.jsonl")
    judged = read_jsonl(judged_path)
    client = OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        timeout=params["timeout_seconds"],
        max_retries=params["max_retries"],
    )
    with judged_path.open("a", encoding="utf-8") as output:
        for item in items:
            answer = answers.get(item["id"])
            if item["id"] in judged or answer is None or answer["response"] is None:
                continue
            judgement = judge_response(
                client, item, answer["response"], template, params
            )
            if judgement is not None:
                output.write(json.dumps(judgement, ensure_ascii=False) + "\n")
                output.flush()
                judged[item["id"]] = judgement
    return [judged[item["id"]] for item in items if item["id"] in judged]
