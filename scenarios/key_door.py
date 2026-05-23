"""
Scenario 1 – Key & Door

Classic puzzle: the agent must find a key in its starting room, navigate to
a locked door that separates it from the goal, unlock the door, and reach
the goal.

Layout (10 × 8):
  ##########
  #@....k..#    ← agent at (1,1);  key at (6,1)
  #........#
  ####D#####    ← locked door at (4,3)
  #........#
  #........#
  #.......G#    ← goal at (8,6)
  ##########

The agent must:
  1. Walk east to pick up the golden key.
  2. Walk south-west to stand adjacent to the door.
  3. Use the key on the door.
  4. Walk through the open door and navigate to G.
"""
from engine.world import WorldState, Tile, Item, GroundItem, Door

LEVEL = [
    "##########",
    "#@....k..#",
    "#........#",
    "####D#####",
    "#........#",
    "#........#",
    "#.......G#",
    "##########",
]

GOAL = (
    "Find the golden key, use it to unlock the door (marked D), "
    "and reach the goal tile (marked G)."
)


def create() -> tuple[WorldState, str]:
    height = len(LEVEL)
    width  = max(len(row) for row in LEVEL)

    grid:         list[list[Tile]]  = []
    ground_items: list[GroundItem]  = []
    doors:        list[Door]        = []
    agent_x, agent_y                = 1, 1
    goal_x,  goal_y                 = 8, 6

    for y, row in enumerate(LEVEL):
        tiles: list[Tile] = []
        for x, ch in enumerate(row.ljust(width)):
            if ch == "#":
                tiles.append(Tile.WALL)
            elif ch == "D":
                tiles.append(Tile.DOOR_LOCKED)
                doors.append(Door(x=x, y=y, locked=True, required_item="key"))
            elif ch == "k":
                tiles.append(Tile.FLOOR)
                ground_items.append(GroundItem(
                    item=Item(
                        type="key",
                        name="Golden Key",
                        description="A heavy golden key. It must open the door ahead.",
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
        max_steps=80,
    )
    state.log("You wake in a stone corridor. A locked door blocks the path south.")
    return state, GOAL
