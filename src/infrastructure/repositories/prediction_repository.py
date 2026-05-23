# Repository for reading and writing triage_predictions.json
import json
from pathlib import Path

from src.domain.entities.triage_prediction import TriagePrediction

PREDICTIONS_PATH = Path("triage_predictions.json")


def write(predictions: list[TriagePrediction], path: Path = PREDICTIONS_PATH) -> None:
    with open(path, "w") as f:
        json.dump([p.model_dump() for p in predictions], f, indent=2)


def read(path: Path = PREDICTIONS_PATH) -> list[TriagePrediction]:
    with open(path) as f:
        return [TriagePrediction.model_validate(item) for item in json.load(f)]
