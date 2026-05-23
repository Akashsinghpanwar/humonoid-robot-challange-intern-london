from scenarios.key_door   import create as key_door
from scenarios.multi_room import create as multi_room
from scenarios.maze       import create as maze

REGISTRY: dict = {
    "key_door":   key_door,
    "multi_room": multi_room,
    "maze":       maze,
}
