# QueueEntry entity — final merged record sent to agent queues after human review
from pydantic import BaseModel


class QueueEntry(BaseModel):
    ticket_id: str
    final_category: str
    final_priority: str
    final_route_to: str
    suggested_reply: str
    was_overridden: bool
