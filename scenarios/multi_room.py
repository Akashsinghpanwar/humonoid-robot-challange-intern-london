"""
Scenario 2 – Multi-Room Dungeon

Three rooms separated by vertical walls. Each wall has one locked door.
The agent must chain two key-door interactions to traverse all three rooms.

Layout (21 × 7):
  #####################
  #@.k....#.....#.....#    ← agent(1,1), key1(3,1) | room2 | room3
  #.......#.....#.....#
  #.......#..k..#.....#    ← key2 in room2 at (11,3)
  #.......#.....#.....#
  #.......D.....D....G#    ← door1(8,5), door2(14,5), goal(19,5)
  #####################

Rooms:
  Room 1 (cols 1–7):   agent starts here, key1 is here.
  Room 2 (cols 9–13):  reachable via door1; contains key2.
  Room 3 (cols 15–19): reachable via door2; contains the goal.

The agent must:
  1. Pick up key1.
  2. Navigate to door1 and unlock it with key1.
  3. Enter room 2, pick up key2.
  4. Navigate to door2 and unlock it with key2.
  5. Enter room 3 and reach the goal.
"""
from engine.world import WorldState, Tile, Item, GroundItem, Door

LEVEL = [
    "#####################",
    "#@.k....#.....#.....#",
    "#.......#.....#.....#",
    "#.......#..k..#.....#",
    "#.......#.....#.....#",
    "#.......D.....D....G#",
    "#####################",
]

GOAL = (
    "Navigate through the three-room dungeon. "
    "Find key1 in room 1 to unlock door1 (D). "
    "Then find key2 in room 2 to unlock door2. "
    "Finally reach the goal (G) in room 3."
)


def create() -> tuple[WorldState, str]:
    height = len(LEVEL)
    width  = max(len(row) for row in LEVEL)

    grid:         list[list[Tile]] = []
    ground_items: list[GroundItem] = []
    doors:        list[Door]       = []
    agent_x, agent_y               = 1, 1
    goal_x,  goal_y                = 19, 5
    key_count                      = 0

    for y, row in enumerate(LEVEL):
        tiles: list[Tile] = []
        for x, ch in enumerate(row.ljust(width)):
            if ch == "#":
                tiles.append(Tile.WALL)
            elif ch == "D":
                tiles.append(Tile.DOOR_LOCKED)
                # first door needs key, second needs key2
                key_count_at_door = len(doors)
                req = "key" if key_count_at_door == 0 else "key2"
                doors.append(Door(x=x, y=y, locked=True, required_item=req))
            elif ch == "k":
                tiles.append(Tile.FLOOR)
                key_count += 1
                if key_count == 1:
                    ground_items.append(GroundItem(
                        item=Item(
                            type="key",
                            name="Brass Key",
                            description="A sturdy brass key. Opens the first locked door.",
                        ),
                        x=x, y=y,
                    ))
                else:
                    ground_items.append(GroundItem(
                        item=Item(
                            type="key2",
                            name="Iron Key",
                            description="A heavy iron key. Opens the second locked door.",
                        ),
                        x=x, y=y,
                    ))
            elif ch == "G":
                tiles.append(Tile.FLOOR)
                goal_x, goal_y = x, y
            elif ch == "@":
                tiles.append(Tile.FLOOR)
                agent_x, agent_y = x, y
            else:
                tiles.append(Tile.FLOOR)
        grid.append(tiles)

    state = WorldState(
        grid=grid, width=width, height=height,
        agent_x=agent_x, agent_y=agent_y,
        goal_x=goal_x,   goal_y=goal_y,
        ground_items=ground_items,
        doors=doors,
        max_steps=150,
    )
    state.log("You stand in a long dungeon corridor with doors blocking the way forward.")
    state.log("You need two keys to pass through two locked doors.")
    return state, GOAL
