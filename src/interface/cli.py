# CLI display helpers — formats the human review table and final queue in the terminal
from src.domain.entities.triage_prediction import TriagePrediction
from src.domain.entities.queue_entry import QueueEntry

try:
    from rich.console import Console
    from rich.table import Table
    _RICH = True
except ImportError:
    _RICH = False


def display_predictions(predictions: list[TriagePrediction]) -> None:
    print("\n=== Triage Predictions — Human Review ===\n")
    if _RICH:
        console = Console()
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("ticket_id", style="dim")
        table.add_column("category")
        table.add_column("priority")
        table.add_column("confidence", justify="right")
        table.add_column("route_to")
        for p in predictions:
            table.add_row(
                p.ticket_id,
                p.category,
                p.priority,
                f"{p.confidence:.2f}",
                p.route_to,
            )
        console.print(table)
    else:
        header = f"{'ticket_id':<12} {'category':<20} {'priority':<10} {'conf':>6}  {'route_to'}"
        print(header)
        print("-" * len(header))
        for p in predictions:
            print(f"{p.ticket_id:<12} {p.category:<20} {p.priority:<10} {p.confidence:>6.2f}  {p.route_to}")
    print()


def _truncate(text: str, limit: int = 60) -> str:
    return text if len(text) <= limit else text[:limit - 1] + "…"


def display_final_queue(entries: list[QueueEntry]) -> None:
    print("\n=== Final Agent Queue ===\n")
    if _RICH:
        console = Console(width=160)
        table = Table(show_header=True, header_style="bold green", show_lines=False)
        table.add_column("ticket_id", style="dim", min_width=9, no_wrap=True)
        table.add_column("final_category", min_width=15, no_wrap=True)
        table.add_column("final_priority", min_width=8, no_wrap=True)
        table.add_column("final_route_to", min_width=24, no_wrap=True)
        table.add_column("ovr", justify="center", min_width=3, no_wrap=True)
        table.add_column("suggested_reply (preview)", no_wrap=True)
        for e in entries:
            table.add_row(
                e.ticket_id,
                e.final_category,
                e.final_priority,
                e.final_route_to,
                "✓" if e.was_overridden else "",
                _truncate(e.suggested_reply),
            )
        console.print(table)
    else:
        header = f"{'ticket_id':<12} {'category':<20} {'priority':<10} {'route_to':<26} {'ovr':<5}  suggested_reply (preview)"
        print(header)
        print("-" * len(header))
        for e in entries:
            ovr = "yes" if e.was_overridden else ""
            print(f"{e.ticket_id:<12} {e.final_category:<20} {e.final_priority:<10} {e.final_route_to:<26} {ovr:<5}  {_truncate(e.suggested_reply)}")
    print()
