# Override entity — records a human correction made at the review checkpoint
from pydantic import BaseModel


class Override(BaseModel):
    ticket_id: str
    old_category: str
    new_category: str
    old_priority: str
    new_priority: str
