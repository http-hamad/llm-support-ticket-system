# Repository for writing final_queue.json and queue_summary.md
import json
from pathlib import Path

from src.domain.entities.queue_entry import QueueEntry

QUEUE_PATH = Path("final_queue.json")
SUMMARY_PATH = Path("queue_summary.md")


def write_queue(entries: list[QueueEntry], path: Path = QUEUE_PATH) -> None:
    with open(path, "w") as f:
        json.dump([e.model_dump() for e in entries], f, indent=2)


def read_queue(path: Path = QUEUE_PATH) -> list[QueueEntry]:
    with open(path) as f:
        return [QueueEntry.model_validate(item) for item in json.load(f)]


def write_summary(markdown: str, path: Path = SUMMARY_PATH) -> None:
    with open(path, "w") as f:
        f.write(markdown)
