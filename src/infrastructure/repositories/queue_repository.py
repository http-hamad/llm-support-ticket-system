# Repository for writing final_queue.json and queue_summary.md
import json
from pathlib import Path

from src.domain.entities.queue_entry import QueueEntry
from src.domain.entities.override import Override

QUEUE_PATH = Path("final_queue.json")
SUMMARY_PATH = Path("queue_summary.md")


def write_queue(entries: list[QueueEntry], path: Path = QUEUE_PATH) -> None:
    with open(path, "w") as f:
        json.dump([e.model_dump() for e in entries], f, indent=2)


def read_queue(path: Path = QUEUE_PATH) -> list[QueueEntry]:
    with open(path) as f:
        return [QueueEntry.model_validate(item) for item in json.load(f)]


def write_summary(
    entries: list[QueueEntry],
    overrides: list[Override],
    path: Path = SUMMARY_PATH,
) -> None:
    total = len(entries)

    by_category: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    by_queue: dict[str, int] = {}
    for e in entries:
        by_category[e.final_category] = by_category.get(e.final_category, 0) + 1
        by_priority[e.final_priority] = by_priority.get(e.final_priority, 0) + 1
        by_queue[e.final_route_to] = by_queue.get(e.final_route_to, 0) + 1

    lines = [
        "# Queue Summary\n",
        f"**Total tickets:** {total}\n",
        "\n## By Category\n",
        *[f"- {k}: {v}\n" for k, v in sorted(by_category.items())],
        "\n## By Priority\n",
        *[f"- {k}: {v}\n" for k, v in sorted(by_priority.items())],
        "\n## By Destination Queue\n",
        *[f"- {k}: {v}\n" for k, v in sorted(by_queue.items())],
        "\n## Overridden Tickets\n",
    ]

    if overrides:
        for o in overrides:
            lines.append(
                f"- {o.ticket_id}: {o.old_category}/{o.old_priority}"
                f" -> {o.new_category}/{o.new_priority}\n"
            )
    else:
        lines.append("- None\n")

    with open(path, "w") as f:
        f.writelines(lines)
