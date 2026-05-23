# Use case: load tickets.json and triage_config.json from disk, advance pipeline to INPUTS_LOADED
from src.domain.entities.ticket import RawTicket
from src.domain.pipeline_state import PipelineStage, PipelineStateMachine
from src.infrastructure.repositories import ticket_repository
from src.interface import config_loader
from src.interface.config_loader import TriageConfig
from src.domain.value_objects import category, priority


def execute(state: PipelineStateMachine) -> tuple[list[RawTicket], TriageConfig]:
    state.require(PipelineStage.INIT)

    tickets = ticket_repository.read_raw()
    config = config_loader.load()

    # Inject allowed values into value object validators
    category.configure(config.allowed_categories)
    priority.configure(config.allowed_priorities)

    state.advance()
    return tickets, config
