# Repository for writing and reading escalations.json
import json
from pathlib import Path

from src.domain.entities.triage_prediction import TriagePrediction

ESCALATIONS_PATH = Path("escalations.json")


def write(escalations: list[TriagePrediction], path: Path = ESCALATIONS_PATH) -> None:
    with open(path, "w") as f:
        json.dump([e.model_dump() for e in escalations], f, indent=2)


def read(path: Path = ESCALATIONS_PATH) -> list[TriagePrediction]:
    with open(path) as f:
        return [TriagePrediction.model_validate(item) for item in json.load(f)]
