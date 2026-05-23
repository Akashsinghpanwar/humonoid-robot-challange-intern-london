"""
Builds structured observations for the LLM agent.

Design principle: give the agent everything it needs to reason, but no more.
  - A windowed ASCII map  (spatial awareness)
  - Immediate-neighbour descriptions  (action pre-validation)
  - Sorted list of visible entities  (attention guide)
  - Inventory + discoveries  (persistent memory proxy)
  - Rolling event log  (short-term memory)
"""
from __future__ import annotations
from engine.world import WorldState, Tile, ITEM_META, DIRECTIONS


VIEW_RADIUS = 5   # cells visible in each direction from the agent


def build_observation(state: WorldState, goal: str) -> dict:
    """Return a structured observation dict."""

    # ── Local map (view_radius × view_radius window) ──────────────────────
    ax, ay = state.agent_x, state.agent_y
    x0 = max(0, ax - VIEW_RADIUS)
    x1 = min(state.width  - 1, ax + VIEW_RADIUS)
    y0 = max(0, ay - VIEW_RADIUS)
    y1 = min(state.height - 1, ay + VIEW_RADIUS)

    map_rows: list[str] = []
    legend:   dict[str, str] = {}

    for y in range(y0, y1 + 1):
        row = ""
        for x in range(x0, x1 + 1):
            if x == ax and y == ay:
                row += "@"
                legend["@"] = "YOU (the agent)"
            elif x == state.goal_x and y == state.goal_y:
                row += "G"
                legend["G"] = "GOAL — reach here to win"
            else:
                gi   = state.get_ground_item(x, y)
                door = state.get_door(x, y)
                tile = state.get_tile(x, y)
                if gi:
                    meta = ITEM_META.get(gi.item.type, {"symbol": "?"})
                    sym  = meta["symbol"]
                    row += sym
                    legend[sym] = f"{gi.item.name} (pick up)"
                elif door:
                    if door.locked:
                        row += "D"
                        legend["D"] = f"Locked door (needs {door.required_item})"
                    else:
                        row += "d"
                        legend["d"] = "Open door (walk through)"
                elif tile == Tile.FLOOR:
                    row += "."
                elif tile == Tile.WALL:
                    row += "#"
                    legend["#"] = "Wall (impassable)"
                elif tile == Tile.PIT:
                    row += "^"
                    legend["^"] = "Pit (fatal!)"
                elif tile == Tile.WATER:
                    row += "~"
                    legend["~"] = "Water (impassable)"
                else:
                    row += "?"
        map_rows.append(row)

    map_view = "\n".join(map_rows)

    # ── Immediate neighbours (N/S/E/W) ────────────────────────────────────
    neighbours: dict[str, str] = {}
    for dname, (dx, dy) in DIRECTIONS.items():
        nx, ny = ax + dx, ay + dy
        tile   = state.get_tile(nx, ny)
        door   = state.get_door(nx, ny)
        gi     = state.get_ground_item(nx, ny)
        is_goal = (nx == state.goal_x and ny == state.goal_y)

        if door:
            if door.locked:
                neighbours[dname] = f"LOCKED DOOR (needs {door.required_item})"
            else:
                neighbours[dname] = "open doorway (passable)"
        elif tile == Tile.WALL:
            neighbours[dname] = "wall (blocked)"
        elif tile == Tile.PIT:
            neighbours[dname] = "pit — DO NOT enter"
        elif tile == Tile.WATER:
            neighbours[dname] = "water (blocked)"
        elif tile == Tile.FLOOR:
            detail = ""
            if is_goal:
                detail = " — GOAL IS HERE!"
            elif gi:
                detail = f" — {gi.item.name} is here"
            neighbours[dname] = f"open floor{detail}"
        else:
            neighbours[dname] = "unknown"

    # ── Visible entities (sorted by Manhattan distance) ───────────────────
    visible: list[dict] = []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if x == ax and y == ay:
                continue
            dx   = x - ax
            dy   = y - ay
            dist = abs(dx) + abs(dy)
            cardinal = _cardinal(dx, dy)

            gi   = state.get_ground_item(x, y)
            door = state.get_door(x, y)

            if gi:
                visible.append({
                    "type": "item",
                    "item_type": gi.item.type,
                    "name": gi.item.name,
                    "coords": f"({x},{y})",
                    "rough_direction": cardinal,
                    "distance": dist,
                })
            elif door:
                visible.append({
                    "type": "door",
                    "state": "locked" if door.locked else "open",
                    "requires": door.required_item if door.locked else None,
                    "coords": f"({x},{y})",
                    "rough_direction": cardinal,
                    "distance": dist,
                })
            elif x == state.goal_x and y == state.goal_y:
                visible.append({
                    "type": "goal",
                    "coords": f"({x},{y})",
                    "rough_direction": cardinal,
                    "distance": dist,
                })

    visible.sort(key=lambda e: e["distance"])

    # ── Current tile info ─────────────────────────────────────────────────
    gi_here   = state.get_ground_item(ax, ay)
    at_item   = ({"type": gi_here.item.type, "name": gi_here.item.name,
                  "description": gi_here.item.description}
                 if gi_here else None)
    at_goal   = (ax == state.goal_x and ay == state.goal_y)

    return {
        "step":           state.steps,
        "max_steps":      state.max_steps,
        "steps_left":     state.max_steps - state.steps,
        "goal":           goal,
        "position":       {"x": ax, "y": ay},
        "map_view":       map_view,
        "map_legend":     legend,
        "neighbours":     neighbours,
        "visible":        visible[:10],   # cap to keep prompt concise
        "at_item":        at_item,
        "at_goal":        at_goal,
        "inventory":      [{"type": i.type, "name": i.name,
                            "description": i.description}
                           for i in state.inventory],
        "event_log":      list(state.event_log[-6:]),
        "discoveries":    list(state.discoveries[-10:]),
    }


def observation_to_text(obs: dict) -> str:
    """Serialise an observation dict into the text string sent to the LLM."""
    lines: list[str] = []
    a = lines.append

    a(f"═══ STEP {obs['step']} / {obs['max_steps']}  "
      f"({obs['steps_left']} steps remaining) ═══")
    a(f"GOAL: {obs['goal']}")
    a(f"YOUR POSITION: ({obs['position']['x']}, {obs['position']['y']})")
    a("")

    a("LOCAL MAP  (you are '@', north is up):")
    a("```")
    a(obs["map_view"])
    a("```")
    a("Legend: " + "  ".join(f"[{k}]={v}" for k, v in obs["map_legend"].items()))
    a("")

    a("IMMEDIATE NEIGHBOURS:")
    for d, desc in obs["neighbours"].items():
        a(f"  {d.upper()}: {desc}")
    a("")

    if obs["visible"]:
        a("VISIBLE ENTITIES (nearest first):")
        for ent in obs["visible"]:
            if ent["type"] == "item":
                a(f"  • [{ent['item_type']}] {ent['name']} "
                  f"at {ent['coords']}  ~{ent['rough_direction']} "
                  f"({ent['distance']} steps away)")
            elif ent["type"] == "door":
                status = (f"LOCKED — needs {ent['requires']}"
                          if ent["state"] == "locked" else "OPEN")
                a(f"  • Door ({status}) "
                  f"at {ent['coords']}  ~{ent['rough_direction']} "
                  f"({ent['distance']} steps away)")
            elif ent["type"] == "goal":
                a(f"  • GOAL at {ent['coords']}  ~{ent['rough_direction']} "
                  f"({ent['distance']} steps away) ← YOUR TARGET")
        a("")

    if obs["at_item"]:
        item = obs["at_item"]
        a(f"AT YOUR FEET: {item['name']} — {item['description']}")
        a("  ↳ Use pick_up to collect it!")
        a("")

    if obs["inventory"]:
        a("INVENTORY:")
        for i in obs["inventory"]:
            a(f"  • {i['name']}: {i['description']}")
    else:
        a("INVENTORY: (empty)")
    a("")

    if obs["event_log"]:
        a("RECENT EVENTS (newest last):")
        for ev in obs["event_log"]:
            a(f"  • {ev}")
        a("")

    if obs["discoveries"]:
        a("KEY DISCOVERIES (your persistent notes):")
        for d in obs["discoveries"]:
            a(f"  ✓ {d}")
        a("")

    if obs["at_goal"]:
        a("*** YOU ARE STANDING ON THE GOAL — you win! ***")

    return "\n".join(lines)


# ── Internal helpers ───────────────────────────────────────────────────────

def _cardinal(dx: int, dy: int) -> str:
    if abs(dx) >= abs(dy):
        return "east" if dx >= 0 else "west"
    return "south" if dy >= 0 else "north"
