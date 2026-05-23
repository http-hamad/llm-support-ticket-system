# Escalation service — deterministic flagging: category==other OR confidence<0.60
from src.domain.entities.triage_prediction import TriagePrediction

CONFIDENCE_THRESHOLD = 0.60


def should_escalate(prediction: TriagePrediction) -> bool:
    return prediction.category == "other" or prediction.confidence < CONFIDENCE_THRESHOLD


def get_escalations(predictions: list[TriagePrediction]) -> list[TriagePrediction]:
    return [p for p in predictions if should_escalate(p)]
