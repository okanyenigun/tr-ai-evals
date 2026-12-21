"""Answer HLE questions with a local vLLM server in Docker, through its OpenAI-compatible API.

Results are saved in the layout that funcs.judge_answers and funcs.compute_metrics read.
"""

from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import UTC, datetime
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import time
from time import perf_counter

import httpx
from openai import OpenAI

from tr_ai_evals.benchmarks.hle import funcs

CONTAINER = "hle-vllm"
CONFIG_LABEL = "tr-ai-evals.hle.config"
CACHE_VOLUME = "tr-ai-evals-vllm-cache"


def base_url(params: dict) -> str:
    return f"http://127.0.0.1:{params['port']}"


def image_id(image: str) -> str | None:
    """The local image's content id, which changes whenever the image does."""
    return funcs.command_output(
        "docker", "image", "inspect", "--format", "{{.Id}}", image
    )


def build_image(params: dict) -> str:
    """Build the server image from its versioned Dockerfile (cached by Docker) and return its id."""
    dockerfile = funcs.HERE / params["server"]["dockerfile"]
    subprocess.run(
        ["docker", "build", "--quiet", "--tag", params["server"]["image"],
         "--file", str(dockerfile), str(dockerfile.parent)],
        check=True, capture_output=True,
    )  # fmt: skip
    return image_id(params["server"]["image"])


def server_config(params: dict) -> str:
    """A short hash of the server settings and the exact image, used to reuse a running container."""
    return funcs.short_hash(
        {**params["server"], "image_id": image_id(params["server"]["image"])}
    )


def docker_command(params: dict, hf_cache: Path) -> list[str]:
    """The docker run command for the server: localhost only, with the Hugging Face cache read-only."""
    return [
        "docker", "run", "--detach",
        "--name", CONTAINER,
        "--label", f"{CONFIG_LABEL}={server_config(params)}",
        "--gpus", "all",
        "--ipc", "host",
        "--publish", f"127.0.0.1:{params['port']}:8000",
        "--volume", f"{hf_cache}:/root/.cache/huggingface:ro",
        # torch.compile and CUDA graph caches survive restarts in a named volume.
        "--volume", f"{CACHE_VOLUME}:/root/.cache/vllm",
        "--env", "HF_HUB_OFFLINE=1",
        params["server"]["image"],
        params["server"]["model"],
        "--revision", params["server"]["revision"],
        "--served-model-name", params["server"]["served_model_name"],
        *params["server"]["args"],
    ]  # fmt: skip


def container_state() -> dict | None:
    """The running state and config label of the server container, or None if there is none."""
    result = subprocess.run(
        ["docker", "inspect", CONTAINER], capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    info = json.loads(result.stdout)[0]
    return {
        "running": info["State"]["Running"],
        "config": info["Config"]["Labels"].get(CONFIG_LABEL),
    }


def server_logs(tail: int | str = 40) -> str:
    result = subprocess.run(
        ["docker", "logs", "--tail", str(tail), CONTAINER],
        capture_output=True,
        text=True,
    )
    return result.stdout + result.stderr


def save_server_log(folder: Path, name: str) -> Path | None:
    """Write the server container's whole log to a new file, if the container exists."""
    if container_state() is None:
        return None
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}_{datetime.now(UTC):%Y%m%dT%H%M%SZ}.log"
    path.write_text(server_logs("all"), encoding="utf-8")
    return path


def stop_server() -> None:
    subprocess.run(["docker", "rm", "--force", CONTAINER], capture_output=True)


def start_server(
    params: dict, hf_cache: Path | None = None, timeout_seconds: int = 1800
) -> None:
    """Build the image, start the server (or keep the running one if it has the same settings and image), and wait until it is ready."""
    build_image(params)
    state = container_state()
    wanted = server_config(params)
    if state and not (state["running"] and state["config"] == wanted):
        stop_server()
        state = None
    if state is None:
        hf_cache = hf_cache or Path.home() / ".cache" / "huggingface"
        subprocess.run(
            docker_command(params, hf_cache), check=True, capture_output=True
        )
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{base_url(params)}/health", timeout=5).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        state = container_state()
        if state is None or not state["running"]:
            raise RuntimeError(f"The vLLM server stopped:\n{server_logs()}")
        time.sleep(5)
    raise TimeoutError(f"The vLLM server was not ready in time:\n{server_logs()}")


def run_environment(params: dict) -> dict:
    try:
        response = httpx.get(f"{base_url(params)}/version", timeout=5)
        response.raise_for_status()
        server_version = response.json().get("version")
    except (httpx.HTTPError, ValueError):
        server_version = None
    git_status = funcs.command_output("git", "status", "--porcelain")
    return {
        "git": {
            "commit": funcs.command_output("git", "rev-parse", "HEAD"),
            "dirty": bool(git_status) if git_status is not None else None,
        },
        "vllm": server_version,
        "docker": funcs.command_output(
            "docker", "version", "--format", "{{.Server.Version}}"
        ),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            package: version(package)
            for package in ("datasets", "httpx", "numpy", "openai", "pydantic")
        },
        "gpu": funcs.command_output(
            "nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"
        ),
    }


def build_messages(row: dict, template: dict) -> list[dict]:
    """The official messages: the system prompt, then the question text and, if any, its image as a data URI."""
    if row["image"]:
        content = [
            {"type": "text", "text": row["question"]},
            {"type": "image_url", "image_url": {"url": row["image"]}},
        ]
    else:
        content = row["question"]
    return [
        {"role": template["system_role"], "content": template["system_prompt"]},
        {"role": "user", "content": content},
    ]


def ask_question(client: OpenAI, row: dict, template: dict, params: dict) -> dict:
    """Make one call. Request errors propagate, and a rerun retries the question."""
    before = perf_counter()
    completion = client.chat.completions.create(
        model=params["server"]["served_model_name"],
        messages=build_messages(row, template),
        **params["request"],
        extra_body={"chat_template_kwargs": params["chat_template_kwargs"]},
    )
    choice = completion.choices[0]
    extra = choice.message.model_extra or {}
    return {
        "record_id": row["id"],
        "category": row["category"],
        "answer_type": row["answer_type"],
        "image_format": funcs.image_format(row["image"]),
        "response": choice.message.content,
        "thinking": extra.get("reasoning_content") or extra.get("reasoning"),
        "stop_reason": choice.finish_reason,
        "prompt_tokens": completion.usage.prompt_tokens,
        "output_tokens": completion.usage.completion_tokens,
        "seconds": perf_counter() - before,
    }


def completed(futures):
    """Yield futures as they finish, waking every second so Ctrl+C is handled at once."""
    remaining = set(futures)
    while remaining:
        done, remaining = wait(remaining, timeout=1, return_when=FIRST_COMPLETED)
        yield from done


def generate_answers(
    items: list[dict],
    *,
    experiment: int,
    template: dict,
    params: dict,
    versions: dict,
    max_consecutive_errors: int = 5,
    on_answer: Callable[[dict, dict, Path], str] | None = None,
) -> tuple[list[dict], dict, Path]:
    """Answer each item once and save the responses. Rerunning resumes the same run.

    A failed request is reported and not saved, so the next run retries it. After
    max_consecutive_errors failures in a row the run stops. on_answer is called with
    each saved record, its item and the run folder; the text it returns is added to
    the progress line.
    """
    client = OpenAI(
        base_url=f"{base_url(params)}/v1",
        api_key="EMPTY",
        timeout=params["request_timeout_seconds"],
        max_retries=0,
    )
    served = [model.id for model in client.models.list().data]
    if served != [params["server"]["served_model_name"]]:
        raise ValueError(f"The server is serving {served}, not the selected model.")

    config = {
        "experiment": experiment,
        "method": funcs.METHOD,
        "backend": "vllm",
        "image_id": image_id(params["server"]["image"]),
        **params["server"],
        **versions,
        "request": params["request"],
        "chat_template_kwargs": params["chat_template_kwargs"],
        "record_ids": [item["id"] for item in items],
    }
    model_slug = re.sub(r"[^A-Za-z0-9.]+", "-", params["server"]["served_model_name"])
    run_id = f"vllm-{model_slug}_{funcs.short_hash(config)}"
    folder = funcs.EXPERIMENTS_DIR / f"experiment_{experiment}" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        manifest = {
            **config,
            "run_id": run_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "code_sha256": {
                path.name: sha256(path.read_bytes()).hexdigest()
                for path in (Path(__file__), Path(funcs.__file__))
            },
            "environment": run_environment(params),
        }
        funcs.write_json(manifest_path, manifest)

    answers_path = folder / "answers.jsonl"
    records = funcs.read_jsonl(answers_path)
    pending = [item for item in items if item["id"] not in records]
    print(f"{run_id}: {len(records)} saved, {len(pending)} to answer.", flush=True)
    errors = consecutive_errors = 0
    started = perf_counter()
    pool = ThreadPoolExecutor(max_workers=params["max_concurrency"])
    try:
        with answers_path.open("a", encoding="utf-8") as answers:
            futures = {
                pool.submit(ask_question, client, item, template, params): item
                for item in pending
            }
            for number, future in enumerate(completed(futures), start=1):
                item = futures[future]
                prefix = f"[{number}/{len(pending)} {(perf_counter() - started) / 3600:.1f}h] {funcs.question_type(item)}"
                try:
                    record = future.result()
                except Exception as error:
                    # Not saved, so a rerun asks the question again.
                    errors += 1
                    consecutive_errors += 1
                    print(
                        f"{prefix}: ERROR {type(error).__name__}: {str(error)[:300]}",
                        flush=True,
                    )
                    if consecutive_errors >= max_consecutive_errors:
                        raise RuntimeError(
                            f"{consecutive_errors} requests failed in a row; the server may be down.\n"
                            f"{server_logs()}"
                        ) from error
                    continue
                consecutive_errors = 0
                answers.write(json.dumps(record, ensure_ascii=False) + "\n")
                answers.flush()
                records[item["id"]] = record
                extra = on_answer(record, item, folder) if on_answer else ""
                print(
                    f"{prefix}: {record['stop_reason']}, "
                    f"{record['output_tokens'] or 0:,} output tokens, {record['seconds']:.0f}s"
                    f"{extra}",
                    flush=True,
                )
    finally:
        # On an error or Ctrl+C, drop the queued questions instead of waiting for them.
        pool.shutdown(wait=False, cancel_futures=True)
    if errors:
        print(
            f"{errors} questions failed and were not saved. Rerun to retry them.",
            flush=True,
        )
    return (
        [records[item["id"]] for item in items if item["id"] in records],
        manifest,
        folder,
    )
