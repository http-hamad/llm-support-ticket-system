# Use case: apply deterministic escalation rules and write escalations.json
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.services import escalation_service
from src.infrastructure.repositories import escalation_repository


def execute(predictions: list[TriagePrediction]) -> list[TriagePrediction]:
    escalations = escalation_service.get_escalations(predictions)
    escalation_repository.write(escalations)
    print(f"  Escalated {len(escalations)} ticket(s) to manual review.")
    return escalations
