# Use case: display predictions, collect human overrides, recompute routes, write review_overrides.json
from src.domain.entities.override import Override
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.domain.services import routing_service
from src.infrastructure.repositories import override_repository
from src.interface import cli
from src.interface.config_loader import TriageConfig


def execute(
    state: PipelineStateMachine,
    predictions: list[TriagePrediction],
    config: TriageConfig,
) -> tuple[list[TriagePrediction], list[Override]]:
    state.require(PipelineStage.TRIAGE_PREDICTED)

    cli.display_predictions(predictions)

    overrides: list[Override] = []
    pred_map = {p.ticket_id: p for p in predictions}

    print("\nEnter any overrides as: ticket_id,category,priority")
    print("Press Enter on an empty line when done.\n")

    while True:
        line = input("> ").strip()
        if not line:
            break

        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3:
            print("  Invalid format. Use: ticket_id,category,priority")
            continue

        ticket_id, new_cat, new_pri = parts

        if ticket_id not in pred_map:
            print(f"  Unknown ticket_id: {ticket_id}")
            continue
        if new_cat not in config.allowed_categories:
            print(f"  Invalid category '{new_cat}'. Allowed: {config.allowed_categories}")
            continue
        if new_pri not in config.allowed_priorities:
            print(f"  Invalid priority '{new_pri}'. Allowed: {config.allowed_priorities}")
            continue

        pred = pred_map[ticket_id]
        overrides.append(Override(
            ticket_id=ticket_id,
            old_category=pred.category,
            new_category=new_cat,
            old_priority=pred.priority,
            new_priority=new_pri,
        ))

        # Apply override in-place so subsequent overrides see updated values
        pred_map[ticket_id] = TriagePrediction(
            ticket_id=pred.ticket_id,
            category=new_cat,
            priority=new_pri,
            reason=pred.reason,
            suggested_reply=pred.suggested_reply,
            route_to=routing_service.resolve(new_cat, config.routing_rules),
            confidence=pred.confidence,
            fallback_used=pred.fallback_used,
        )
        print(f"  Override recorded for {ticket_id}")

    override_repository.write(overrides)
    updated_predictions = list(pred_map.values())

    state.advance()
    return updated_predictions, overrides
