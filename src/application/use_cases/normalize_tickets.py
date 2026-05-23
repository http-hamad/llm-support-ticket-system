# Use case: normalize raw tickets deterministically and write normalized_tickets.json before any LLM call
from src.domain.entities.ticket import NormalizedTicket, RawTicket
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.domain.services import normalization_service
from src.infrastructure.repositories import ticket_repository


def execute(state: PipelineStateMachine, raw_tickets: list[RawTicket]) -> list[NormalizedTicket]:
    state.require(PipelineStage.INPUTS_LOADED)

    normalized = normalization_service.normalize_all(raw_tickets)
    ticket_repository.write_normalized(normalized)

    state.advance()
    return normalized
