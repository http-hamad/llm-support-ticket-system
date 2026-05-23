# LLM Support Ticket Triage System

A replayable, evaluator-safe support-triage pipeline. Reads customer tickets from disk, classifies them with DeepSeek, presents a human review checkpoint for corrections, and produces a final agent queue with a markdown summary.

---

## How it works

```
INIT
 → INPUTS_LOADED          tickets.json + triage_config.json read from disk
 → TICKETS_NORMALIZED     normalized_tickets.json written (no LLM involved)
 → TRIAGE_PREDICTED       one batched DeepSeek call → triage_predictions.json
 → HUMAN_REVIEW_COMPLETE  terminal checkpoint, overrides saved to review_overrides.json
 → FINAL_QUEUE_GENERATED  final_queue.json + queue_summary.md written
 → VALIDATION_COMPLETE    artifact checks run
 → RESULTS_FINALISED
```

Each stage is enforced by a state machine. The final queue cannot be written before human review completes.

---

## Repository structure

```
llm-support-ticket-system/
├── run.py                     Entry point — loads .env, runs the full pipeline
├── validate.py                Standalone artifact validator (no LLM required)
├── Makefile                   Convenience targets: run, validate, clean, install
├── requirements.txt
├── tickets.json               Input: customer support tickets
├── triage_config.json         Input: allowed labels, routing rules, reply style
├── .env.example               Template for DEEPSEEK_API_KEY
│
└── src/
    ├── domain/                Pure business logic — no I/O, no framework deps
    │   ├── entities/
    │   │   ├── ticket.py              RawTicket + NormalizedTicket
    │   │   ├── triage_prediction.py   LLM output per ticket (+ confidence)
    │   │   ├── override.py            Human correction record
    │   │   └── queue_entry.py         Final merged record for agents
    │   ├── value_objects/
    │   │   ├── category.py            Validates against allowed_categories
    │   │   ├── priority.py            Validates against allowed_priorities
    │   │   └── channel.py             Normalizes channel to lowercase
    │   ├── services/
    │   │   ├── normalization_service.py   Builds text_for_model + char_count
    │   │   ├── routing_service.py         Maps category → queue (config-driven)
    │   │   └── escalation_service.py      Flags: category==other OR confidence<0.60
    │   └── pipeline_state.py          PipelineStage enum + transition guard
    │
    ├── application/           Use cases — orchestrate domain + infrastructure
    │   ├── use_cases/
    │   │   ├── load_inputs.py
    │   │   ├── normalize_tickets.py
    │   │   ├── predict_triage.py
    │   │   ├── human_review.py
    │   │   ├── generate_final_queue.py
    │   │   ├── run_escalation.py
    │   │   └── validate_pipeline.py
    │   └── pipeline_orchestrator.py   Wires stages in order
    │
    ├── infrastructure/        External adapters
    │   ├── llm/
    │   │   ├── deepseek_adapter.py    OpenAI-SDK → DeepSeek, JSON mode, batch call
    │   │   └── llm_call_logger.py     Appends one line to llm_calls.jsonl per call
    │   └── repositories/
    │       ├── ticket_repository.py
    │       ├── prediction_repository.py
    │       ├── override_repository.py
    │       ├── queue_repository.py
    │       └── escalation_repository.py
    │
    └── interface/
        ├── cli.py             Rich terminal table for human review display
        └── config_loader.py   Loads triage_config.json → typed TriageConfig
```

---

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your DeepSeek API key
mkfile  .env
# edit .env and set DEEPSEEK_API_KEY=sk-...
```

---

## Run commands

```bash
# Run the full pipeline (interactive — you will be prompted for overrides)
python run.py

# Or via Makefile
make run

# Validate all generated artifacts (no API key required)
python validate.py
make validate

# Delete all generated artifacts for a clean re-run
make clean
```

---

## Example: pipeline run

```
[STAGE] Starting at INIT
[STAGE] INIT -> INPUTS_LOADED
[STAGE] INPUTS_LOADED -> TICKETS_NORMALIZED
[STAGE] TICKETS_NORMALIZED -> TRIAGE_PREDICTED

=== Triage Predictions — Human Review ===

 ticket_id   category         priority   conf   route_to
 T-1001      billing_issue    high       0.95   payments_queue
 T-1002      account_access   urgent     0.98   trust_and_access_queue
 T-1003      product_how_to   normal     0.90   general_support_queue
 T-1004      bug_report       high       0.95   technical_queue
 T-1005      other            normal     0.70   manual_review_queue   ← escalated (category=other)
 T-1006      other            high       0.60   manual_review_queue   ← escalated (category=other)
 T-1007      other            high       0.80   manual_review_queue   ← escalated (category=other)

Enter any overrides as: ticket_id,category,priority
Press Enter on an empty line when done.

> T-1002,billing_issue,urgent
  Override recorded for T-1002
>
[STAGE] TRIAGE_PREDICTED -> HUMAN_REVIEW_COMPLETE
[STAGE] HUMAN_REVIEW_COMPLETE -> FINAL_QUEUE_GENERATED
  Escalated 3 ticket(s) to manual review.
[STAGE] FINAL_QUEUE_GENERATED -> VALIDATION_COMPLETE
[STAGE] VALIDATION_COMPLETE -> RESULTS_FINALISED

[DONE] Pipeline complete. Stage: RESULTS_FINALISED
  Tickets processed : 7
  Overrides applied : 1
```

---

## Example: generated artifacts

### `final_queue.json` (one entry)

```json
{
  "ticket_id": "T-1001",
  "final_category": "billing_issue",
  "final_priority": "high",
  "final_route_to": "payments_queue",
  "suggested_reply": "Hello, we apologize for the duplicate charge. We will investigate and reverse the extra charge promptly. Please allow 3-5 business days for the refund to appear. If you need further assistance, let us know.",
  "was_overridden": false
}
```

### `queue_summary.md`

```
# Queue Summary

**Total tickets:** 7

## By Category
- account_access: 1
- billing_issue: 1
- bug_report: 1
- other: 3
- product_how_to: 1

## By Priority
- high: 4
- normal: 2
- urgent: 1

## By Destination Queue
- general_support_queue: 1
- manual_review_queue: 3
- payments_queue: 1
- technical_queue: 1
- trust_and_access_queue: 1

## Overridden Tickets
- None
```

### `escalations.json` (triggered by ambiguous tickets)

```json
[
  {
    "ticket_id": "T-1005",
    "category": "other",
    "priority": "normal",
    "reason": "Vague description — customer unsure if billing or access issue",
    "confidence": 0.70,
    "route_to": "manual_review_queue"
  },
  {
    "ticket_id": "T-1006",
    "category": "other",
    "priority": "high",
    "reason": "No actionable detail provided",
    "confidence": 0.60,
    "route_to": "manual_review_queue"
  },
  {
    "ticket_id": "T-1007",
    "category": "other",
    "priority": "high",
    "reason": "Multiple unrelated issues in one ticket",
    "confidence": 0.80,
    "route_to": "manual_review_queue"
  }
]
```

> Escalation rule: `category == "other"` OR `confidence < 0.60` — evaluated in deterministic code, not by the LLM.

### `llm_calls.jsonl` (one line per LLM call)

```json
{
  "stage": "TRIAGE_PREDICTED",
  "timestamp": "2026-05-23T10:00:00+00:00",
  "provider": "deepseek",
  "model": "deepseek-chat",
  "prompt_hash": "a3f2c1...",
  "input_artifacts": ["normalized_tickets.json"],
  "output_artifact": "triage_predictions.json"
}
```

---

## Example: validation output

```bash
$ python validate.py

=== Validation Report (32/32 checks passed) ===

All 32 checks passed — artifacts are valid.
```

Failure example:

```bash
=== Validation Report (31/32 checks passed) ===

FAILURES:
  [FAIL] reply_length: Replies exceed 80 words: [('T-1003', 94)]
```

---

## Escalation triggers (built into `tickets.json`)

| Ticket | Why it escalates |
|--------|-----------------|
| T-1005 | Ambiguous — customer cannot tell if billing or access issue |
| T-1006 | No detail — "everything broken pls fix" gives the model nothing to classify |
| T-1007 | Three mixed issues in one message — billing + login + report download |

These are intentionally included to demonstrate the escalation pipeline. Tickets T-1001–T-1004 are clear-cut and classify with high confidence.

---

## Configuration

`triage_config.json` controls all classification boundaries:

| Field | Purpose |
|-------|---------|
| `allowed_categories` | Only values from this list are accepted; anything else triggers a fallback |
| `allowed_priorities` | Same constraint for priority |
| `reply_style.max_words` | `validate.py` enforces this on every suggested reply |
| `routing_rules` | Category → queue mapping; routing is always recomputed in code, never taken from the LLM |
