"""
Core world state: grid, entities, items, doors.
Coordinates: (0,0) = top-left, x increases east, y increases south.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


DIRECTIONS: dict[str, tuple[int, int]] = {
    "north": (0, -1),
    "south": (0,  1),
    "east":  (1,  0),
    "west":  (-1, 0),
}

OPPOSITE: dict[str, str] = {
    "north": "south", "south": "north",
    "east":  "west",  "west":  "east",
}


class Tile(Enum):
    FLOOR       = "."
    WALL        = "#"
    DOOR_LOCKED = "D"
    DOOR_OPEN   = "d"
    WATER       = "~"
    PIT         = "^"


# Display metadata for items
ITEM_META: dict[str, dict] = {
    "key":    {"symbol": "k", "color": "yellow",     "display": "Golden Key"},
    "torch":  {"symbol": "t", "color": "orange3",    "display": "Torch"},
    "coin":   {"symbol": "$", "color": "gold1",      "display": "Coin"},
    "potion": {"symbol": "p", "color": "red",        "display": "Health Potion"},
    "map":    {"symbol": "m", "color": "cyan",       "display": "Map"},
    "sword":  {"symbol": "s", "color": "bright_white","display": "Sword"},
    "key2":   {"symbol": "K", "color": "bright_yellow","display": "Silver Key"},
}


@dataclass
class Item:
    type: str           # e.g. "key", "coin"
    name: str
    description: str


@dataclass
class GroundItem:
    item: Item
    x: int
    y: int


@dataclass
class Door:
    x: int
    y: int
    locked: bool = True
    required_item: str = "key"


@dataclass
class WorldState:
    grid:         list[list[Tile]]
    width:        int
    height:       int
    agent_x:      int
    agent_y:      int
    goal_x:       int
    goal_y:       int
    ground_items: list[GroundItem]     = field(default_factory=list)
    doors:        list[Door]           = field(default_factory=list)
    inventory:    list[Item]           = field(default_factory=list)
    steps:        int                  = 0
    max_steps:    int                  = 150
    goal_reached: bool                 = False
    failed:       bool                 = False
    event_log:    list[str]            = field(default_factory=list)
    # Persistent discoveries for agent memory
    discoveries:  list[str]            = field(default_factory=list)

    # ── Accessors ──────────────────────────────────────────────────────────

    def get_tile(self, x: int, y: int) -> Tile:
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        return Tile.WALL

    def get_door(self, x: int, y: int) -> Optional[Door]:
        return next((d for d in self.doors if d.x == x and d.y == y), None)

    def get_ground_item(self, x: int, y: int) -> Optional[GroundItem]:
        return next((g for g in self.ground_items if g.x == x and g.y == y), None)

    def has_item(self, item_type: str) -> bool:
        return any(i.type == item_type for i in self.inventory)

    def get_inventory_item(self, item_type: str) -> Optional[Item]:
        return next((i for i in self.inventory if i.type == item_type), None)

    def is_passable(self, x: int, y: int) -> bool:
        tile = self.get_tile(x, y)
        if tile in (Tile.WALL, Tile.PIT):
            return False
        door = self.get_door(x, y)
        if door and door.locked:
            return False
        return True

    def is_done(self) -> bool:
        return self.goal_reached or self.failed or self.steps >= self.max_steps

    # ── Logging ────────────────────────────────────────────────────────────

    def log(self, event: str, is_discovery: bool = False):
        """Add an event to the rolling log. Discoveries are also stored permanently."""
        self.event_log.append(event)
        if len(self.event_log) > 10:
            self.event_log.pop(0)
        if is_discovery and event not in self.discoveries:
            self.discoveries.append(event)
