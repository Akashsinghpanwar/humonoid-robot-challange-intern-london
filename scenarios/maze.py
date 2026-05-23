"""
Scenario 3 – Maze Explorer

A maze the agent must navigate from start to exit with no items or doors —
pure spatial reasoning and pathfinding.

Layout (15 × 13):
  ###############
  #@..#.......#.#
  #.###.#####.#.#
  #.....#.....#.#
  #.#####.#####.#
  #.............#
  #.###.#####.#.#
  #.#...#.....#.#
  #.#.#####.###.#
  #.#...........#
  #.#####.#####.#
  #.........#..G#
  ###############

The agent must navigate from (1,1) to the goal at (13,11).
There are multiple dead-ends and only one correct path.
"""
from engine.world import WorldState, Tile, Door

LEVEL = [
    "###############",
    "#@..#.......#.#",
    "#.###.#####.#.#",
    "#.....#.....#.#",
    "#.#####.#####.#",
    "#.............#",
    "#.###.#####.#.#",
    "#.#...#.....#.#",
    "#.#.#####.###.#",
    "#.#...........#",
    "#.#####.#####.#",
    "#.........#..G#",
    "###############",
]

GOAL = (
    "Navigate through the maze from your starting position to the exit (G). "
    "There are many dead ends — think ahead before moving."
)


def create() -> tuple[WorldState, str]:
    height = len(LEVEL)
    width  = max(len(row) for row in LEVEL)

    grid:    list[list[Tile]] = []
    agent_x, agent_y          = 1, 1
    goal_x,  goal_y           = 13, 11

    for y, row in enumerate(LEVEL):
        tiles: list[Tile] = []
        for x, ch in enumerate(row.ljust(width)):
            if ch == "#":
                tiles.append(Tile.WALL)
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
        max_steps=200,
    )
    state.log("You stand at the entrance of a winding maze.")
    state.log("Find the exit marked G.")
    return state, GOAL


def validate_solvable(state: WorldState) -> bool:
    """BFS to confirm goal is reachable from start."""
    from collections import deque
    visited = set()
    queue   = deque([(state.agent_x, state.agent_y)])
    visited.add((state.agent_x, state.agent_y))

    while queue:
        x, y = queue.popleft()
        if x == state.goal_x and y == state.goal_y:
            return True
        for dx, dy in [(0, -1), (0, 1), (1, 0), (-1, 0)]:
            nx, ny = x + dx, y + dy
            if (nx, ny) not in visited and state.is_passable(nx, ny):
                visited.add((nx, ny))
                queue.append((nx, ny))
    return False
