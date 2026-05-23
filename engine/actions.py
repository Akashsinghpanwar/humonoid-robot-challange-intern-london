"""
Action implementations.  Each function takes a WorldState, mutates it, and
returns an ActionResult dict with at minimum {"success": bool, "message": str}.
"""
from engine.world import WorldState, Tile, DIRECTIONS

ActionResult = dict


# ── Helpers ────────────────────────────────────────────────────────────────

def _tile_description(state: WorldState, x: int, y: int) -> str:
    tile  = state.get_tile(x, y)
    door  = state.get_door(x, y)
    gi    = state.get_ground_item(x, y)
    is_goal = (x == state.goal_x and y == state.goal_y)

    parts = []
    if door:
        if door.locked:
            parts.append(f"locked door (needs {door.required_item})")
        else:
            parts.append("open doorway (passable)")
    elif tile == Tile.WALL:
        parts.append("solid wall")
    elif tile == Tile.PIT:
        parts.append("dangerous pit — do NOT step here")
    elif tile == Tile.WATER:
        parts.append("water — impassable")
    elif tile == Tile.FLOOR:
        if is_goal:
            parts.append("the GOAL — reach this to win!")
        else:
            parts.append("open floor")
    else:
        parts.append(str(tile.value))

    if gi:
        parts.append(f"item here: {gi.item.name} ({gi.item.description})")
    return "; ".join(parts) if parts else "unknown"


# ── Actions ────────────────────────────────────────────────────────────────

def move(state: WorldState, direction: str) -> ActionResult:
    if direction not in DIRECTIONS:
        return {"success": False, "message": f"Unknown direction '{direction}'."}

    dx, dy = DIRECTIONS[direction]
    nx, ny = state.agent_x + dx, state.agent_y + dy

    # Bounds check
    if not (0 <= nx < state.width and 0 <= ny < state.height):
        msg = f"Can't move {direction} — you'd leave the map."
        state.log(msg)
        return {"success": False, "message": msg}

    tile = state.get_tile(nx, ny)

    if tile == Tile.WALL:
        msg = f"Wall to the {direction}. Can't pass."
        state.log(msg)
        return {"success": False, "message": msg}

    door = state.get_door(nx, ny)
    if door and door.locked:
        msg = (f"Locked door to the {direction}. "
               f"You need a {door.required_item} to open it.")
        state.log(msg)
        return {"success": False, "message": msg}

    if tile == Tile.PIT:
        state.failed = True
        state.steps += 1
        msg = "You fell into a pit! Mission failed."
        state.log(msg)
        return {"success": False, "message": msg}

    if tile == Tile.WATER:
        msg = f"Water to the {direction}. Can't pass."
        state.log(msg)
        return {"success": False, "message": msg}

    # Move
    state.agent_x, state.agent_y = nx, ny
    state.steps += 1
    msg = f"Moved {direction} to ({nx},{ny})."

    gi = state.get_ground_item(nx, ny)
    if gi:
        msg += f" There is a {gi.item.name} here."

    if nx == state.goal_x and ny == state.goal_y:
        state.goal_reached = True
        msg += " GOAL REACHED!"

    state.log(msg)
    return {"success": True, "message": msg}


def pick_up(state: WorldState) -> ActionResult:
    gi = state.get_ground_item(state.agent_x, state.agent_y)
    if gi is None:
        msg = "Nothing to pick up here."
        state.log(msg)
        return {"success": False, "message": msg}

    state.inventory.append(gi.item)
    state.ground_items.remove(gi)
    state.steps += 1
    msg = f"Picked up {gi.item.name}. {gi.item.description}"
    state.log(msg, is_discovery=True)
    return {"success": True, "message": msg}


def use_item(state: WorldState, item_type: str, target_direction: str) -> ActionResult:
    item = state.get_inventory_item(item_type)
    if item is None:
        msg = f"You don't have a '{item_type}' in your inventory."
        state.log(msg)
        return {"success": False, "message": msg}

    # Key usage
    if item_type in ("key", "key2"):
        if target_direction == "here":
            tx, ty = state.agent_x, state.agent_y
        elif target_direction in DIRECTIONS:
            ddx, ddy = DIRECTIONS[target_direction]
            tx, ty = state.agent_x + ddx, state.agent_y + ddy
        else:
            return {"success": False, "message": f"Unknown direction '{target_direction}'."}

        door = state.get_door(tx, ty)
        if door is None:
            msg = f"No door to the {target_direction}."
            state.log(msg)
            return {"success": False, "message": msg}
        if not door.locked:
            msg = "That door is already open."
            state.log(msg)
            return {"success": False, "message": msg}
        if door.required_item != item_type:
            msg = (f"The {item.name} doesn't fit this door "
                   f"(door needs a {door.required_item}).")
            state.log(msg)
            return {"success": False, "message": msg}

        door.locked = False
        state.inventory.remove(item)
        state.steps += 1
        msg = f"Used {item.name} to unlock the door to the {target_direction}! You can now pass through."
        state.log(msg, is_discovery=True)
        return {"success": True, "message": msg}

    # Torch
    if item_type == "torch":
        state.steps += 1
        msg = "You hold up the torch. The surroundings are more visible."
        state.log(msg)
        return {"success": True, "message": msg, "extended_view": True}

    # Map
    if item_type == "map":
        state.steps += 1
        msg = "You study the map and gain a better sense of the layout."
        state.log(msg)
        return {"success": True, "message": msg, "reveal_map": True}

    msg = f"Not sure how to use '{item_type}' here."
    state.log(msg)
    return {"success": False, "message": msg}


def examine(state: WorldState, direction: str) -> ActionResult:
    """
    Free action (costs 0 steps). Returns a detailed description of what's
    in the given direction. Great for reasoning before committing to a move.
    """
    if direction == "here":
        x, y = state.agent_x, state.agent_y
        desc = _tile_description(state, x, y)
        gi = state.get_ground_item(x, y)
        msg = f"You look around your current position ({x},{y}): {desc}."
        if gi:
            msg += f" You should pick it up!"
    elif direction in DIRECTIONS:
        dx, dy = DIRECTIONS[direction]
        x, y = state.agent_x + dx, state.agent_y + dy
        desc = _tile_description(state, x, y)
        msg = f"To the {direction} at ({x},{y}): {desc}."
    else:
        return {"success": False, "message": f"Unknown direction '{direction}'."}

    return {"success": True, "message": msg, "free_action": True}


def wait(state: WorldState) -> ActionResult:
    state.steps += 1
    msg = "You pause and survey the area."
    state.log(msg)
    return {"success": True, "message": msg}
