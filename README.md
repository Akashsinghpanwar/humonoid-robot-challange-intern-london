# LLM Agent in a Virtual World

An **embodied LLM agent** (powered by Claude) that perceives a 2-D grid world, reasons about it, and takes goal-directed actions — all in a clean, fully-observable harness.

```
═══ STEP 9 / 80  (71 steps remaining) ═══
GOAL: Find the golden key, unlock the door, reach G.

LOCAL MAP:
  #######
  #.....k    ← key picked up earlier
  #......
  ####d##    ← door (now OPEN after agent used the key)
  #......
  #......
  #.....G    ← goal

▶ ACTION  move  (Door is open. Moving south through it.)
  ✓ Moved south to (4,3).
```

---

## Quickstart

```bash
# 1. Clone & install
git clone https://github.com/<you>/llm-agent-world
cd llm-agent-world
pip install -r requirements.txt

# 2. Set your Anthropic API key
export ANTHROPIC_API_KEY=sk-ant-...   # macOS / Linux
set ANTHROPIC_API_KEY=sk-ant-...      # Windows

# 3. Run the default scenario
python main.py

# 4. Try other scenarios
python main.py --scenario multi_room
python main.py --scenario maze

# 5. Save a run log
python main.py --scenario key_door --save-log
```

### All options

```
python main.py --help

  --scenario  -s   Scenario to run: key_door | multi_room | maze  (default: key_door)
  --list      -l   List available scenarios
  --delay     -d   Pause between steps in seconds  (default: 0.5; use 0 for fast)
  --max-steps      Override the scenario's step budget
  --save-log       Write a JSON run log to logs/<scenario>_<timestamp>.json
  --quiet     -q   Suppress Rich terminal output
```

---

## Scenarios

| Scenario | Size | Challenge | Steps |
|---|---|---|---|
| `key_door` | 10×8 | Find a key, unlock a door, reach the goal | 80 |
| `multi_room` | 21×7 | Chain two key–door interactions across three rooms | 150 |
| `maze` | 15×13 | Navigate a maze to the exit with no items | 200 |

### key_door

```
##########
#@....k..#    ← agent starts here; key is 5 steps east
#........#
####D#####    ← locked door — only the key opens it
#........#
#........#
#.......G#    ← goal
##########
```

**Required actions:** move east × 5 → pick_up → navigate to door → use_item key south → move south × 4 + east × 4 → GOAL.

### multi_room

```
#####################
#@.k....#.....#.....#    room1 | room2 | room3
#.......#.....#.....#
#.......#..k..#.....#    ← key2 is only reachable after door1 is unlocked
#.......#.....#.....#
#.......D.....D....G#    ← door1 needs key1; door2 needs key2
#####################
```

### maze

```
###############
#@..#.......#.#
#.###.#####.#.#
#.....#.....#.#
#.#####.#####.#
#.............#
  ...          
#.........#..G#
###############
```

---

## Architecture

```
main.py              ← CLI entry point
harness.py           ← agent run loop (wires world ↔ agent)
engine/
  world.py           ← WorldState, Tile, Item, Door
  actions.py         ← move / pick_up / use_item / examine / wait
  renderer.py        ← Rich terminal display
agent/
  observation.py     ← builds structured obs dict + text prompt
  llm.py             ← Claude integration (tool_use API)
scenarios/
  key_door.py        ← scenario 1
  multi_room.py      ← scenario 2
  maze.py            ← scenario 3
logs/                ← JSON run logs saved here
```

### The harness loop

```
┌─────────────────────────────────────────────┐
│  while not done:                            │
│    obs  = build_observation(world_state)    │  ← perception
│    text = observation_to_text(obs)          │
│                                             │
│    action, input, id = claude(text, tools)  │  ← reasoning
│                                             │
│    result = dispatch(action, input)         │  ← action
│                                             │
│    feed result back into next message       │  ← memory
└─────────────────────────────────────────────┘
```

---

## Design choices

### Observation representation

The agent receives a **layered observation** each step:

1. **ASCII map** — a windowed (11×11) view centred on the agent. Symbols: `@` self, `#` wall, `D`/`d` locked/open door, `k`/`K` keys, `G` goal.
2. **Immediate-neighbour descriptions** — plain English for all 4 cardinal directions. This lets the agent pre-validate moves without burning a step.
3. **Visible entities list** — sorted by Manhattan distance with direction and coords. Guides the agent's attention toward relevant objects.
4. **Inventory & persistent discoveries** — the agent's running notes on what it has found. Prevents it from re-exploring already-collected items.
5. **Rolling event log** — the last 6 world events as short sentences.

**Why not just give the full map?** A small windowed view forces the agent to reason spatially from partial information — closer to how real agents work. The entity list compensates for things just outside the window.

### Action space

| Action | Cost | Purpose |
|---|---|---|
| `move(direction)` | 1 step | Move in a cardinal direction |
| `pick_up()` | 1 step | Collect item at feet |
| `use_item(type, direction)` | 1 step | Use inventory item (keys on doors) |
| `examine(direction)` | **0 steps** | Get detailed info about a neighbour tile |
| `wait()` | 1 step | Pause and observe |

`examine` being **free** is the key design decision: it rewards the agent for thinking before acting rather than bumping into walls.

### LLM integration

- **Model:** `claude-sonnet-4-6`
- **Tool use with `tool_choice="any"`:** Claude is forced to call exactly one action tool per step, producing structured output that's trivial to dispatch.
- **Conversation history:** Each turn appends `[tool_result_from_last_step + new_observation]` as the user message. This gives the agent memory of what it tried without needing an explicit memory module.
- **History cap:** The last 20 (user, assistant) pairs are kept to stay well within the context window.

### What worked

- `tool_choice="any"` completely eliminates the "Claude writes prose instead of acting" failure mode.
- Free `examine` actions significantly reduce wasted moves — the agent routinely checks a direction before committing.
- Combining the tool result and the new observation in a single user message keeps the conversation clean and helps the agent correlate action→outcome.
- Persistent `discoveries` in the observation prevent the agent from walking back to already-collected items.

### What didn't / trade-offs

- The sliding-window map means the agent can't see locked doors it hasn't visited yet. For the maze scenario this occasionally causes backtracking. A global "explored map" overlay would help.
- No explicit pathfinding — the agent reasons in natural language about coordinates, which works well for open rooms but is less reliable in complex mazes.
- History trimming loses context in very long runs; a summarisation step would help for scenarios > 100 steps.

---

## Example output

See [`logs/example_key_door_run.json`](logs/example_key_door_run.json) for a complete 19-step successful run of the `key_door` scenario.

Key sequence:
```
Step 1–5:  move east × 5          → reach key at (6,1)
Step 6:    pick_up                 → Golden Key added to inventory
Step 7–9:  move west × 2, south   → stand at (4,2), adjacent to door
Step 9:    examine south (FREE)    → confirm door is locked
Step 10:   use_item key south      → door unlocked
Step 11:   move south              → walk through door
Step 12–18: navigate SE            → reach goal at (8,6)  ✓
```

---

## Requirements

- Python 3.11+
- `anthropic >= 0.40.0`
- `rich >= 13.0.0`
- An [Anthropic API key](https://console.anthropic.com/)
