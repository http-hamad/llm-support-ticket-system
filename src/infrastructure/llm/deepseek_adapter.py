# DeepSeek LLM adapter — triage prediction (batched) and queue summary generation
import json
import sys

from openai import OpenAI

from src.domain.entities.override import Override
from src.domain.entities.queue_entry import QueueEntry
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.entities.ticket import NormalizedTicket
from src.domain.services import routing_service
from src.infrastructure.llm import llm_call_logger
from src.interface.config_loader import TriageConfig

PROVIDER = "deepseek"
MODEL = "deepseek-chat"
BASE_URL = "https://api.deepseek.com"


def _build_system_prompt(config: TriageConfig) -> str:
    routing_str = json.dumps(config.routing_rules, indent=2)
    categories_str = json.dumps(config.allowed_categories)
    priorities_str = json.dumps(config.allowed_priorities)
    return f"""You are a customer support triage assistant.

Return ONLY a JSON object with this exact shape:
{{
  "predictions": [
    {{
      "ticket_id": "<same as input>",
      "category": "<one of allowed_categories>",
      "priority": "<one of allowed_priorities>",
      "reason": "<short explanation>",
      "suggested_reply": "<reply following tone and word limit>",
      "route_to": "<routing_rules[category]>",
      "confidence": <float 0.0-1.0>
    }}
  ]
}}

RULES (enforced in post-processing):
- category must be exactly one value from: {categories_str}
- priority must be exactly one value from: {priorities_str}
- route_to must match routing_rules[category]: {routing_str}
- suggested_reply tone: {config.reply_style.tone}. Max {config.reply_style.max_words} words.
- confidence: 1.0 = very certain, 0.0 = completely uncertain
- Output one prediction per input ticket, in the same order.
- Every input ticket must have exactly one prediction."""


def _build_user_message(tickets: list[NormalizedTicket], config: TriageConfig) -> str:
    ticket_data = [
        {"ticket_id": t.ticket_id, "text": t.text_for_model} for t in tickets
    ]
    return (
        f"TRIAGE CONFIG:\n"
        f"allowed_categories: {json.dumps(config.allowed_categories)}\n"
        f"allowed_priorities: {json.dumps(config.allowed_priorities)}\n"
        f"routing_rules: {json.dumps(config.routing_rules)}\n"
        f"reply_style: tone=\"{config.reply_style.tone}\", max_words={config.reply_style.max_words}\n\n"
        f"TICKETS TO TRIAGE ({len(tickets)} tickets):\n"
        f"{json.dumps(ticket_data, indent=2)}\n\n"
        f"Return the predictions JSON object now."
    )


def _fallback(ticket_id: str, reason: str) -> TriagePrediction:
    print(f"  [WARN] Fallback applied for {ticket_id}: {reason}", file=sys.stderr)
    return TriagePrediction(
        ticket_id=ticket_id,
        category="other",
        priority="normal",
        reason=f"Fallback: {reason}",
        suggested_reply="We have received your ticket and will respond shortly.",
        route_to="manual_review_queue",
        confidence=0.0,
        fallback_used=True,
    )


def predict_all(
    tickets: list[NormalizedTicket],
    config: TriageConfig,
    api_key: str,
) -> list[TriagePrediction]:
    client = OpenAI(api_key=api_key, base_url=BASE_URL)
    system_prompt = _build_system_prompt(config)
    user_message = _build_user_message(tickets, config)
    full_prompt = system_prompt + "\n\n" + user_message

    response = client.chat.completions.create(
        model=MODEL,
        response_format={"type": "json_object"},
        temperature=0.2,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )

    llm_call_logger.log(
        stage="TRIAGE_PREDICTED",
        provider=PROVIDER,
        model=MODEL,
        prompt=full_prompt,
        input_artifacts=["normalized_tickets.json"],
        output_artifact="triage_predictions.json",
    )

    raw_content = response.choices[0].message.content
    try:
        data = json.loads(raw_content)
        predictions_raw: list[dict] = data.get("predictions", [])
    except (json.JSONDecodeError, AttributeError) as e:
        print(f"[ERROR] Failed to parse LLM response: {e}", file=sys.stderr)
        return [_fallback(t.ticket_id, "LLM response parse failure") for t in tickets]

    ticket_ids = [t.ticket_id for t in tickets]
    result: list[TriagePrediction] = []

    for i, ticket_id in enumerate(ticket_ids):
        raw = next((p for p in predictions_raw if p.get("ticket_id") == ticket_id), None)
        if raw is None:
            result.append(_fallback(ticket_id, "prediction missing from LLM response"))
            continue
        try:
            # Validate category and priority before constructing
            cat = raw.get("category", "")
            pri = raw.get("priority", "")
            if cat not in config.allowed_categories:
                raise ValueError(f"invalid category '{cat}'")
            if pri not in config.allowed_priorities:
                raise ValueError(f"invalid priority '{pri}'")

            # Always recompute route_to from config — never trust LLM routing
            route = routing_service.resolve(cat, config.routing_rules)
            raw["route_to"] = route

            prediction = TriagePrediction.model_validate(raw)
            result.append(prediction)
        except Exception as e:
            result.append(_fallback(ticket_id, str(e)))

    return result


def generate_summary(
    entries: list[QueueEntry],
    overrides: list[Override],
    api_key: str,
) -> str:
    """Call DeepSeek to write queue_summary.md as a structured markdown report."""
    client = OpenAI(api_key=api_key, base_url=BASE_URL)

    # Build deterministic stats to ground the LLM
    by_category: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    by_queue: dict[str, int] = {}
    for e in entries:
        by_category[e.final_category] = by_category.get(e.final_category, 0) + 1
        by_priority[e.final_priority] = by_priority.get(e.final_priority, 0) + 1
        by_queue[e.final_route_to] = by_queue.get(e.final_route_to, 0) + 1

    override_lines = (
        [f"- {o.ticket_id}: {o.old_category}/{o.old_priority} -> {o.new_category}/{o.new_priority}" for o in overrides]
        if overrides else ["- None"]
    )

    stats_block = json.dumps({
        "total_tickets": len(entries),
        "by_category": by_category,
        "by_priority": by_priority,
        "by_destination_queue": by_queue,
        "overridden_tickets": [o.model_dump() for o in overrides],
        "queue_entries": [e.model_dump() for e in entries],
    }, indent=2)

    system_prompt = (
        "You are a support operations analyst. "
        "Write a clear, professional queue summary report in Markdown. "
        "Use the structured data provided — do not invent numbers. "
        "Include: a title, an executive summary paragraph, breakdown tables or lists by category/priority/queue, "
        "a section on human overrides, and a brief operational notes section flagging anything that needs attention "
        "(e.g. escalated tickets, urgent items, overrides). "
        "Output only the Markdown — no code fences, no preamble."
    )
    user_message = f"Queue data:\n{stats_block}\n\nOverride log:\n" + "\n".join(override_lines)
    full_prompt = system_prompt + "\n\n" + user_message

    response = client.chat.completions.create(
        model=MODEL,
        temperature=0.4,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )

    llm_call_logger.log(
        stage="FINAL_QUEUE_GENERATED",
        provider=PROVIDER,
        model=MODEL,
        prompt=full_prompt,
        input_artifacts=["final_queue.json", "review_overrides.json"],
        output_artifact="queue_summary.md",
    )

    return response.choices[0].message.content or ""
