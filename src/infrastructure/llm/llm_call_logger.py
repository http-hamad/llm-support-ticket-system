# Appends one structured JSON line to llm_calls.jsonl for every LLM call made
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path("llm_calls.jsonl")


def log(
    stage: str,
    provider: str,
    model: str,
    prompt: str,
    input_artifacts: list[str],
    output_artifact: str,
    path: Path = LOG_PATH,
) -> None:
    record = {
        "stage": stage,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "provider": provider,
        "model": model,
        "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
        "input_artifacts": input_artifacts,
        "output_artifact": output_artifact,
    }
    with open(path, "a") as f:
        f.write(json.dumps(record) + "\n")
