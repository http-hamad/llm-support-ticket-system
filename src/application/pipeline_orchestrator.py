# Orchestrator — wires all use cases together in strict pipeline stage order
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.application.use_cases import (
    load_inputs,
    normalize_tickets,
    predict_triage,
    human_review,
    generate_final_queue,
    run_escalation,
    validate_pipeline,
)
from src.interface import cli


def run(api_key: str) -> None:
    state = PipelineStateMachine()
    print(f"[STAGE] Starting at {state.current.value}")

    raw_tickets, config = load_inputs.execute(state)
    normalized = normalize_tickets.execute(state, raw_tickets)
    predictions = predict_triage.execute(state, normalized, config, api_key)
    updated_predictions, overrides = human_review.execute(state, predictions, config)
    entries = generate_final_queue.execute(state, updated_predictions, overrides, api_key)

    # Escalation runs as a sub-step between FINAL_QUEUE_GENERATED and VALIDATION_COMPLETE
    run_escalation.execute(updated_predictions)

    validate_pipeline.execute(state)
    cli.display_final_queue(entries)
    state.advance()  # RESULTS_FINALISED

    print(f"\n[DONE] Pipeline complete. Stage: {state.current.value}")
    print(f"  Tickets processed : {len(entries)}")
    print(f"  Overrides applied : {len(overrides)}")
    print(f"\nGenerated artifacts:")
    for artifact in [
        "normalized_tickets.json",
        "triage_predictions.json",
        "review_overrides.json",
        "final_queue.json",
        "queue_summary.md",
        "escalations.json",
        "llm_calls.jsonl",
    ]:
        print(f"  - {artifact}")
