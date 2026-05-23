# Loads triage_config.json from disk and returns a validated TriageConfig object
import json
from pathlib import Path

from pydantic import BaseModel


class ReplyStyle(BaseModel):
    tone: str
    max_words: int


class TriageConfig(BaseModel):
    allowed_categories: list[str]
    allowed_priorities: list[str]
    reply_style: ReplyStyle
    routing_rules: dict[str, str]


def load(path: Path = Path("triage_config.json")) -> TriageConfig:
    with open(path) as f:
        return TriageConfig.model_validate(json.load(f))
