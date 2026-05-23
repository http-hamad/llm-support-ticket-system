# PipelineStage enum and state machine — enforces strict stage ordering across the pipeline
from enum import Enum


class PipelineStage(str, Enum):
    INIT = "INIT"
    INPUTS_LOADED = "INPUTS_LOADED"
    TICKETS_NORMALIZED = "TICKETS_NORMALIZED"
    TRIAGE_PREDICTED = "TRIAGE_PREDICTED"
    HUMAN_REVIEW_COMPLETE = "HUMAN_REVIEW_COMPLETE"
    FINAL_QUEUE_GENERATED = "FINAL_QUEUE_GENERATED"
    VALIDATION_COMPLETE = "VALIDATION_COMPLETE"
    RESULTS_FINALISED = "RESULTS_FINALISED"


_TRANSITIONS: dict[PipelineStage, PipelineStage] = {
    PipelineStage.INIT: PipelineStage.INPUTS_LOADED,
    PipelineStage.INPUTS_LOADED: PipelineStage.TICKETS_NORMALIZED,
    PipelineStage.TICKETS_NORMALIZED: PipelineStage.TRIAGE_PREDICTED,
    PipelineStage.TRIAGE_PREDICTED: PipelineStage.HUMAN_REVIEW_COMPLETE,
    PipelineStage.HUMAN_REVIEW_COMPLETE: PipelineStage.FINAL_QUEUE_GENERATED,
    PipelineStage.FINAL_QUEUE_GENERATED: PipelineStage.VALIDATION_COMPLETE,
    PipelineStage.VALIDATION_COMPLETE: PipelineStage.RESULTS_FINALISED,
}


class PipelineStateMachine:
    def __init__(self) -> None:
        self.current = PipelineStage.INIT

    def advance(self) -> PipelineStage:
        next_stage = _TRANSITIONS.get(self.current)
        if next_stage is None:
            raise RuntimeError(f"No transition defined from {self.current}")
        prev = self.current
        self.current = next_stage
        print(f"[STAGE] {prev.value} -> {self.current.value}")
        return self.current

    def require(self, stage: PipelineStage) -> None:
        if self.current != stage:
            raise RuntimeError(
                f"Stage mismatch: expected {stage.value}, currently at {self.current.value}"
            )
