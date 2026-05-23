# Ticket entities — raw input shape and normalized shape written before any LLM call
from pydantic import BaseModel


class RawTicket(BaseModel):
    ticket_id: str
    customer_id: str
    subject: str
    message: str
    channel: str
    created_at: str


class NormalizedTicket(BaseModel):
    ticket_id: str
    subject: str
    message: str
    channel: str
    created_at: str
    text_for_model: str
    char_count: int
