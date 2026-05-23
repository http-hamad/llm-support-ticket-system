# Repository for reading and writing review_overrides.json
import json
from pathlib import Path

from src.domain.entities.override import Override

OVERRIDES_PATH = Path("review_overrides.json")


def write(overrides: list[Override], path: Path = OVERRIDES_PATH) -> None:
    with open(path, "w") as f:
        json.dump([o.model_dump() for o in overrides], f, indent=2)


def read(path: Path = OVERRIDES_PATH) -> list[Override]:
    with open(path) as f:
        return [Override.model_validate(item) for item in json.load(f)]
