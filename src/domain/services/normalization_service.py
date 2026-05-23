# Deterministic normalization — builds text_for_model and char_count without any LLM call
from src.domain.entities.ticket import NormalizedTicket, RawTicket
from src.domain.value_objects import channel


def normalize(ticket: RawTicket) -> NormalizedTicket:
    text_for_model = f"Subject: {ticket.subject}\nMessage: {ticket.message}"
    return NormalizedTicket(
        ticket_id=ticket.ticket_id,
        subject=ticket.subject,
        message=ticket.message,
        channel=channel.normalize(ticket.channel),
        created_at=ticket.created_at,
        text_for_model=text_for_model,
        char_count=len(text_for_model),
    )


def normalize_all(tickets: list[RawTicket]) -> list[NormalizedTicket]:
    return [normalize(t) for t in tickets]
