# Use case: call DeepSeek for all tickets in one batch, apply fallback on parse errors, write triage_predictions.json
from src.domain.entities.ticket import NormalizedTicket
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.infrastructure.llm import deepseek_adapter
from src.infrastructure.repositories import prediction_repository
from src.interface.config_loader import TriageConfig


def execute(
    state: PipelineStateMachine,
    tickets: list[NormalizedTicket],
    config: TriageConfig,
    api_key: str,
) -> list[TriagePrediction]:
    state.require(PipelineStage.TICKETS_NORMALIZED)

    predictions = deepseek_adapter.predict_all(tickets, config, api_key)
    prediction_repository.write(predictions)

    state.advance()
    return predictions
