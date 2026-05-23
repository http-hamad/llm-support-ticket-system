# Repository for reading raw tickets.json and writing normalized_tickets.json
import json
from pathlib import Path

from src.domain.entities.ticket import NormalizedTicket, RawTicket

RAW_PATH = Path("tickets.json")
NORMALIZED_PATH = Path("normalized_tickets.json")


def read_raw(path: Path = RAW_PATH) -> list[RawTicket]:
    with open(path) as f:
        return [RawTicket.model_validate(item) for item in json.load(f)]


def write_normalized(tickets: list[NormalizedTicket], path: Path = NORMALIZED_PATH) -> None:
    with open(path, "w") as f:
        json.dump([t.model_dump() for t in tickets], f, indent=2)


def read_normalized(path: Path = NORMALIZED_PATH) -> list[NormalizedTicket]:
    with open(path) as f:
        return [NormalizedTicket.model_validate(item) for item in json.load(f)]
