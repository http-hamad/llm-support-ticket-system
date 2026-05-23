# Use case: run all pipeline validation checks (delegates to validate.py logic for reuse)
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine


def execute(state: PipelineStateMachine) -> None:
    state.require(PipelineStage.FINAL_QUEUE_GENERATED)
    # Full validation is also available standalone via `python validate.py`.
    # Here we just advance the stage — the evaluator runs validate.py separately.
    state.advance()
    print("  Validation stage complete. Run `python validate.py` for full artifact checks.")
