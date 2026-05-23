"""
Rich terminal renderer.  All display logic lives here — the rest of the
codebase stays free of Rich imports.
"""
from rich.console import Console
from rich.panel   import Panel
from rich.table   import Table
from rich.text    import Text
from rich         import box

from engine.world import WorldState, Tile, ITEM_META

console = Console()


# ── Tile / cell styling ────────────────────────────────────────────────────

def _cell(state: WorldState, x: int, y: int) -> tuple[str, str]:
    """Return (symbol, rich_style) for a cell."""
    if x == state.agent_x and y == state.agent_y:
        return "@", "bold bright_green"
    if x == state.goal_x and y == state.goal_y:
        return "G", "bold yellow"

    gi   = state.get_ground_item(x, y)
    door = state.get_door(x, y)
    tile = state.get_tile(x, y)

    if gi:
        meta = ITEM_META.get(gi.item.type, {"symbol": "?", "color": "white"})
        return meta["symbol"], f"bold {meta['color']}"
    if door:
        return ("D", "bold red") if door.locked else ("d", "bold green")

    return {
        Tile.FLOOR:       ("·", "bright_black"),
        Tile.WALL:        ("#", "bold white"),
        Tile.DOOR_LOCKED: ("D", "bold red"),
        Tile.DOOR_OPEN:   ("d", "bold green"),
        Tile.WATER:       ("~", "blue"),
        Tile.PIT:         ("^", "bold red"),
    }.get(tile, ("?", "white"))


# ── Public render functions ────────────────────────────────────────────────

def render_world(state: WorldState, title: str = "World"):
    grid_text = Text()
    for y in range(state.height):
        for x in range(state.width):
            sym, style = _cell(state, x, y)
            grid_text.append(sym, style=style)
        grid_text.append("\n")
    console.print(Panel(grid_text, title=f"[bold cyan]{title}[/]",
                        border_style="bright_blue", padding=(0, 1)))


def render_status(state: WorldState, goal: str):
    tbl = Table(show_header=False, box=box.SIMPLE, padding=(0, 1))
    tbl.add_column("k", style="bold cyan",  width=14)
    tbl.add_column("v", style="white")

    tbl.add_row("Position", f"({state.agent_x}, {state.agent_y})")
    tbl.add_row("Steps",    f"{state.steps} / {state.max_steps}")
    tbl.add_row("Goal",     f"[yellow]{goal}[/]")

    if state.inventory:
        inv = ", ".join(
            f"[{ITEM_META.get(i.type,{}).get('color','white')}]{i.name}[/]"
            for i in state.inventory
        )
    else:
        inv = "[dim]empty[/]"
    tbl.add_row("Inventory", inv)

    console.print(Panel(tbl, title="[bold green]Status[/]", border_style="green"))

    if state.event_log:
        log_text = Text()
        for i, ev in enumerate(reversed(state.event_log[-5:])):
            log_text.append(f"  • {ev}\n", style="white" if i == 0 else "dim")
        console.print(Panel(log_text, title="[bold blue]Events[/]",
                            border_style="blue"))


def render_action(action_name: str, action_input: dict):
    reasoning = action_input.get("reasoning", "")
    console.print(
        f"[bold bright_green]▶ ACTION[/]  "
        f"[yellow]{action_name}[/]"
        + (f"  [dim italic]({reasoning})[/]" if reasoning else "")
    )


def render_result(result: dict):
    color = "green" if result.get("success") else "red"
    prefix = "✓" if result.get("success") else "✗"
    free   = "  [dim](free)[/]" if result.get("free_action") else ""
    console.print(f"  [{color}]{prefix}[/] {result.get('message', '')}{free}")
    console.rule(style="dim")


def render_reasoning(reasoning: str):
    if reasoning:
        console.print(Panel(
            f"[italic dim]{reasoning}[/]",
            title="[bold magenta]Agent Reasoning[/]",
            border_style="magenta",
            padding=(0, 1),
        ))


def render_done(state: WorldState, goal: str):
    if state.goal_reached:
        console.print(Panel(
            f"[bold green]GOAL ACHIEVED![/]\n"
            f"Task: {goal}\n"
            f"Completed in [bold]{state.steps}[/] steps.",
            title="[bold yellow]★  SUCCESS  ★[/]",
            border_style="yellow",
        ))
    elif state.failed:
        last = state.event_log[-1] if state.event_log else "Unknown failure"
        console.print(Panel(
            f"[bold red]MISSION FAILED[/]\n{last}",
            title="[bold red]✗  FAILED  ✗[/]",
            border_style="red",
        ))
    else:
        console.print(Panel(
            f"[yellow]Maximum steps ({state.max_steps}) reached without completing the goal.[/]",
            title="[bold orange3]⏱  TIMEOUT[/]",
            border_style="orange3",
        ))
