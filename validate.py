# Standalone validation script — checks all pipeline artifacts without running the pipeline
import json
import os
import sys
from pathlib import Path


def _load_json(path: Path) -> tuple[bool, object, str]:
    if not path.exists():
        return False, None, f"{path} does not exist"
    try:
        with open(path) as f:
            return True, json.load(f), ""
    except json.JSONDecodeError as e:
        return False, None, f"{path} is invalid JSON: {e}"


def _result(name: str, passed: bool, msg: str = "") -> dict:
    return {"name": name, "passed": passed, "msg": msg}


def check_artifacts_exist() -> list[dict]:
    required = [
        "tickets.json",
        "triage_config.json",
        "normalized_tickets.json",
        "triage_predictions.json",
        "review_overrides.json",
        "final_queue.json",
        "queue_summary.md",
    ]
    optional = ["escalations.json", "llm_calls.jsonl"]
    results = []
    for f in required:
        exists = Path(f).exists()
        results.append(_result(f"exists:{f}", exists, "" if exists else f"MISSING: {f}"))
    for f in optional:
        exists = Path(f).exists()
        results.append(_result(f"exists:{f}(optional)", True, "" if exists else f"Optional artifact absent: {f}"))
    return results


def check_json_valid() -> list[dict]:
    files = [
        "tickets.json", "triage_config.json", "normalized_tickets.json",
        "triage_predictions.json", "review_overrides.json", "final_queue.json",
    ]
    if Path("escalations.json").exists():
        files.append("escalations.json")
    results = []
    for f in files:
        ok, _, msg = _load_json(Path(f))
        results.append(_result(f"json_valid:{f}", ok, msg))
    return results


def check_normalization_order() -> list[dict]:
    norm = Path("normalized_tickets.json")
    pred = Path("triage_predictions.json")
    if not norm.exists() or not pred.exists():
        return [_result("normalization_order", False, "Required files missing for mtime comparison")]
    norm_mtime = norm.stat().st_mtime
    pred_mtime = pred.stat().st_mtime
    passed = norm_mtime <= pred_mtime
    msg = "" if passed else (
        f"normalized_tickets.json mtime ({norm_mtime:.0f}) > triage_predictions.json mtime ({pred_mtime:.0f}) "
        "— normalization did not precede prediction"
    )

    # Also check ticket_ids match
    ok_t, tickets, _ = _load_json(Path("tickets.json"))
    ok_n, normalized, _ = _load_json(norm)
    results = [_result("normalization_order:mtime", passed, msg)]
    if ok_t and ok_n:
        raw_ids = {t["ticket_id"] for t in tickets}
        norm_ids = {n["ticket_id"] for n in normalized}
        ids_match = raw_ids == norm_ids
        results.append(_result(
            "normalization_order:ids_match",
            ids_match,
            "" if ids_match else f"ID mismatch — raw: {raw_ids}, normalized: {norm_ids}",
        ))
        # char_count correctness
        bad = [
            n["ticket_id"] for n in normalized
            if n.get("char_count") != len(n.get("text_for_model", ""))
        ]
        results.append(_result(
            "normalization_order:char_count",
            not bad,
            "" if not bad else f"char_count mismatch for: {bad}",
        ))
    return results


def check_prediction_completeness() -> list[dict]:
    ok_n, normalized, _ = _load_json(Path("normalized_tickets.json"))
    ok_p, predictions, _ = _load_json(Path("triage_predictions.json"))
    if not ok_n or not ok_p:
        return [_result("prediction_completeness", False, "Required files missing or invalid")]

    norm_ids = [n["ticket_id"] for n in normalized]
    pred_ids = [p["ticket_id"] for p in predictions]

    missing = set(norm_ids) - set(pred_ids)
    duplicates = [tid for tid in pred_ids if pred_ids.count(tid) > 1]
    count_match = len(norm_ids) == len(predictions)

    return [
        _result("prediction_completeness:all_present", not missing, f"Missing predictions for: {missing}" if missing else ""),
        _result("prediction_completeness:no_duplicates", not duplicates, f"Duplicate predictions: {set(duplicates)}" if duplicates else ""),
        _result("prediction_completeness:count", count_match, f"Expected {len(norm_ids)}, got {len(predictions)}" if not count_match else ""),
    ]


def check_category_priority_constraints() -> list[dict]:
    ok_c, config, _ = _load_json(Path("triage_config.json"))
    ok_p, predictions, _ = _load_json(Path("triage_predictions.json"))
    ok_q, queue, _ = _load_json(Path("final_queue.json"))
    if not ok_c or not ok_p or not ok_q:
        return [_result("constraints", False, "Required files missing or invalid")]

    allowed_cats = set(config["allowed_categories"])
    allowed_pris = set(config["allowed_priorities"])
    results = []

    bad_cat = [p["ticket_id"] for p in predictions if p.get("category") not in allowed_cats]
    bad_pri = [p["ticket_id"] for p in predictions if p.get("priority") not in allowed_pris]
    results.append(_result("constraints:pred_category", not bad_cat, f"Invalid categories in predictions: {bad_cat}" if bad_cat else ""))
    results.append(_result("constraints:pred_priority", not bad_pri, f"Invalid priorities in predictions: {bad_pri}" if bad_pri else ""))

    bad_fcat = [e["ticket_id"] for e in queue if e.get("final_category") not in allowed_cats]
    bad_fpri = [e["ticket_id"] for e in queue if e.get("final_priority") not in allowed_pris]
    results.append(_result("constraints:queue_category", not bad_fcat, f"Invalid final_categories in queue: {bad_fcat}" if bad_fcat else ""))
    results.append(_result("constraints:queue_priority", not bad_fpri, f"Invalid final_priorities in queue: {bad_fpri}" if bad_fpri else ""))

    return results


def check_routing_rules() -> list[dict]:
    ok_c, config, _ = _load_json(Path("triage_config.json"))
    ok_p, predictions, _ = _load_json(Path("triage_predictions.json"))
    ok_q, queue, _ = _load_json(Path("final_queue.json"))
    if not ok_c or not ok_p or not ok_q:
        return [_result("routing", False, "Required files missing or invalid")]

    routing = config["routing_rules"]
    results = []

    bad_pred = [
        p["ticket_id"] for p in predictions
        if routing.get(p.get("category")) != p.get("route_to")
    ]
    results.append(_result("routing:predictions", not bad_pred, f"route_to mismatch in predictions: {bad_pred}" if bad_pred else ""))

    bad_queue = [
        e["ticket_id"] for e in queue
        if routing.get(e.get("final_category")) != e.get("final_route_to")
    ]
    results.append(_result("routing:queue", not bad_queue, f"final_route_to mismatch in queue: {bad_queue}" if bad_queue else ""))

    return results


def check_override_application() -> list[dict]:
    ok_o, overrides, _ = _load_json(Path("review_overrides.json"))
    ok_q, queue, _ = _load_json(Path("final_queue.json"))
    ok_c, config, _ = _load_json(Path("triage_config.json"))
    if not ok_o or not ok_q or not ok_c:
        return [_result("overrides", False, "Required files missing or invalid")]

    if not overrides:
        return [_result("overrides:none_present", True, "No overrides recorded — skipping override checks")]

    queue_map = {e["ticket_id"]: e for e in queue}
    routing = config["routing_rules"]
    results = []

    for o in overrides:
        tid = o["ticket_id"]
        entry = queue_map.get(tid)
        if entry is None:
            results.append(_result(f"overrides:{tid}:exists_in_queue", False, f"{tid} not found in final_queue.json"))
            continue
        results.append(_result(f"overrides:{tid}:was_overridden", entry.get("was_overridden") is True, f"{tid} was_overridden should be True"))
        results.append(_result(f"overrides:{tid}:category", entry.get("final_category") == o["new_category"],
            f"{tid} final_category '{entry.get('final_category')}' != override '{o['new_category']}'"))
        results.append(_result(f"overrides:{tid}:priority", entry.get("final_priority") == o["new_priority"],
            f"{tid} final_priority '{entry.get('final_priority')}' != override '{o['new_priority']}'"))
        expected_route = routing.get(o["new_category"])
        results.append(_result(f"overrides:{tid}:route_to", entry.get("final_route_to") == expected_route,
            f"{tid} final_route_to '{entry.get('final_route_to')}' != expected '{expected_route}'"))

    return results


def check_reply_length() -> list[dict]:
    ok_c, config, _ = _load_json(Path("triage_config.json"))
    ok_q, queue, _ = _load_json(Path("final_queue.json"))
    if not ok_c or not ok_q:
        return [_result("reply_length", False, "Required files missing or invalid")]

    max_words = config["reply_style"]["max_words"]
    over_limit = [
        (e["ticket_id"], len(e.get("suggested_reply", "").split()))
        for e in queue
        if len(e.get("suggested_reply", "").split()) > max_words
    ]
    return [_result(
        "reply_length",
        not over_limit,
        f"Replies exceed {max_words} words: {over_limit}" if over_limit else "",
    )]


def check_escalation_rules() -> list[dict]:
    if not Path("escalations.json").exists():
        return [_result("escalations:file_present", True, "escalations.json absent — skipping")]

    # Use final_queue for post-override category, triage_predictions for confidence
    ok_p, predictions, _ = _load_json(Path("triage_predictions.json"))
    ok_q, queue, _ = _load_json(Path("final_queue.json"))
    ok_e, escalations, _ = _load_json(Path("escalations.json"))
    if not ok_p or not ok_q or not ok_e:
        return [_result("escalations", False, "Required files missing or invalid")]

    confidence_map = {p["ticket_id"]: p.get("confidence", 1.0) for p in predictions}
    escalated_ids = {e["ticket_id"] for e in escalations}
    expected_ids = {
        e["ticket_id"] for e in queue
        if e.get("final_category") == "other" or confidence_map.get(e["ticket_id"], 1.0) < 0.60
    }

    missing = expected_ids - escalated_ids
    extra = escalated_ids - expected_ids
    return [
        _result("escalations:no_missing", not missing, f"Should be escalated but not in file: {missing}" if missing else ""),
        _result("escalations:no_extra", not extra, f"In escalations but shouldn't be: {extra}" if extra else ""),
    ]


def main() -> int:
    all_checks: list[dict] = []
    all_checks += check_artifacts_exist()
    all_checks += check_json_valid()
    all_checks += check_normalization_order()
    all_checks += check_prediction_completeness()
    all_checks += check_category_priority_constraints()
    all_checks += check_routing_rules()
    all_checks += check_override_application()
    all_checks += check_reply_length()
    all_checks += check_escalation_rules()

    passed = [c for c in all_checks if c["passed"]]
    failed = [c for c in all_checks if not c["passed"]]

    print(f"\n=== Validation Report ({len(passed)}/{len(all_checks)} checks passed) ===\n")

    if failed:
        print("FAILURES:")
        for c in failed:
            print(f"  [FAIL] {c['name']}: {c['msg']}")
        print()

    if not failed:
        print(f"All {len(all_checks)} checks passed — artifacts are valid.")
        return 0
    else:
        return 1


if __name__ == "__main__":
    sys.exit(main())
