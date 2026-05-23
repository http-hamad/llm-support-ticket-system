# Use case: merge predictions with overrides to produce final_queue.json and queue_summary.md
from src.domain.entities.override import Override
from src.domain.entities.queue_entry import QueueEntry
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.infrastructure.repositories import queue_repository


def execute(
    state: PipelineStateMachine,
    predictions: list[TriagePrediction],
    overrides: list[Override],
) -> list[QueueEntry]:
    state.require(PipelineStage.HUMAN_REVIEW_COMPLETE)

    overridden_ids = {o.ticket_id for o in overrides}

    entries = [
        QueueEntry(
            ticket_id=p.ticket_id,
            final_category=p.category,
            final_priority=p.priority,
            final_route_to=p.route_to,
            suggested_reply=p.suggested_reply,
            was_overridden=p.ticket_id in overridden_ids,
        )
        for p in predictions
    ]

    queue_repository.write_queue(entries)
    queue_repository.write_summary(entries, overrides)

    state.advance()
    return entries
