<div align="center">

![LLM Agent in a Virtual World](assets/demo.svg)

<br/>

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Claude](https://img.shields.io/badge/Claude-claude--sonnet--4--6-D97706?style=for-the-badge&logo=anthropic&logoColor=white)](https://anthropic.com)
[![License](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-7c3aed?style=for-the-badge)](https://github.com/Akashsinghpanwar/humonoid-robot-challange-intern-london/pulls)

### An intelligent agent that **sees** a 2D world, **reasons** about it using Claude, and **acts** to reach goals — all through a clean, extensible harness.

[**Quickstart**](#-quickstart) · [**How It Works**](#-how-it-works) · [**Scenarios**](#-scenarios) · [**Architecture**](#-architecture) · [**Design Choices**](#-design-choices)

</div>

---

## What is this?

This project places a **Claude LLM** inside a 2D grid world where it must navigate, pick up items, unlock doors, and reach goals — demonstrating **embodied AI**: an agent that perceives its environment through structured observations and takes goal-directed actions.

```
STEP 10 / 80   GOAL: Find the key, unlock the door, reach G

  ##########        AGENT CONSOLE
  #.....@..#    ──────────────────────
  #........#    ▶  ACTION: use_item
  ####d#####        item: key
  #........#        direction: south
  #........#    ──────────────────────
  #.......G#    ✓ Door unlocked!
  ##########        Golden Key used.
```

The agent isn't hand-coded — Claude reads the observation, **thinks**, and picks the optimal action using Claude's Tool Use API.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🗺️ **2D Grid World** | Walls, floors, locked doors, keys, goals, pits |
| 🤖 **Claude-Powered** | `claude-sonnet-4-6` with forced tool-use for structured actions |
| 🧠 **Persistent Memory** | Conversation history + discovery log across the full episode |
| 🎯 **3 Scenarios** | Key & Door, Multi-Room Dungeon, Maze Explorer |
| 🆓 **Free Examine Action** | Agent can inspect surroundings at zero step cost |
| 🎨 **Rich Terminal UI** | Live animated display with colors and status panels |
| 📊 **JSON Run Logs** | Every step saved for analysis and replay |

---

## ⚡ Quickstart

### 1. Clone & Install

```bash
git clone https://github.com/Akashsinghpanwar/humonoid-robot-challange-intern-london.git
cd humonoid-robot-challange-intern-london

pip install -r requirements.txt
```

### 2. Set Your API Key

```bash
# macOS / Linux
export ANTHROPIC_API_KEY=sk-ant-your-key-here

# Windows (Command Prompt)
set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="sk-ant-your-key-here"
```

> Get your key at [console.anthropic.com](https://console.anthropic.com)

### 3. Run!

```bash
# Default scenario — Key & Door (simplest, best for first run)
python main.py

# Three-room dungeon with chained key-door puzzles
python main.py --scenario multi_room

# Pure maze navigation
python main.py --scenario maze

# List all scenarios
python main.py --list
```

### All Options

```
python main.py [OPTIONS]

  -s, --scenario   key_door | multi_room | maze     (default: key_door)
  -l, --list       List available scenarios and exit
  -d, --delay      Seconds between steps (default: 0.5, use 0 for fast)
      --max-steps  Override the scenario's step budget
      --save-log   Save a JSON run log to logs/<scenario>_<timestamp>.json
  -q, --quiet      Suppress Rich display (useful for piping/logging)
```

---

## 🎮 Scenarios

### 1. Key & Door *(recommended first run)*

```
##########      Goal: Find the golden key (k),
#@....k..#            unlock the locked door (D),
#........#            and reach the goal (G).
####D#####
#........#      Steps: 80 max
#........#      Optimal: ~19 steps
#.......G#
##########
```

**What the agent must do:**
1. Navigate east 5 steps to pick up the golden key
2. Navigate west + south to stand adjacent to door `D`
3. Call `use_item(key, south)` to unlock the door
4. Navigate through the now-open door to `G`

---

### 2. Multi-Room Dungeon *(chained puzzles)*

```
#####################
#@.k....#.....#.....#    Room 1  |  Room 2  |  Room 3
#.......#.....#.....#
#.......#..k..#.....#    ← Key 2 only reachable after Door 1 is open
#.......#.....#.....#
#.......D.....D....G#    ← Door 1 needs Key 1; Door 2 needs Key 2
#####################
```

**What the agent must do:**
1. Pick up Brass Key in Room 1
2. Unlock Door 1 (col 8) to enter Room 2
3. Pick up Iron Key in Room 2
4. Unlock Door 2 (col 14) to enter Room 3
5. Reach goal `G`

---

### 3. Maze Explorer *(pure navigation)*

```
###############
#@..#.......#.#
#.###.#####.#.#
#.....#.....#.#
#.#####.#####.#
#.............#        No keys, no doors.
#.###.#####.#.#        Just find the exit.
#.#...#.....#.#
#.#.#####.###.#        Steps: 200 max
#.#...........#
#.#####.#####.#
#.........#..G#
###############
```

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    main.py  (CLI)                        │
└─────────────────────────┬───────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────┐
│                   harness.py  (Run Loop)                  │
│                                                          │
│  while not done:                                         │
│    obs  = build_observation(world)   ← perception        │
│    text = observation_to_text(obs)                       │
│    action, id = claude(text, tools)  ← reasoning         │
│    result     = dispatch(action)     ← action            │
│    feed result into next message     ← memory            │
└──────┬──────────────────────┬────────────────────────────┘
       │                      │
┌──────▼──────┐    ┌──────────▼─────────┐
│  engine/    │    │  agent/            │
│             │    │                    │
│  world.py   │    │  observation.py    │
│  WorldState │    │  → layered obs     │
│  Tile/Item  │    │  → text prompt     │
│  Door/Grid  │    │                    │
│             │    │  llm.py            │
│  actions.py │    │  → Claude API      │
│  move       │    │  → tool_choice=any │
│  pick_up    │    │  → conv. history   │
│  use_item   │    │                    │
│  examine    │    └────────────────────┘
│  wait       │
│             │
│  renderer.py│
│  Rich UI    │
└─────────────┘
```

### File Structure

```
.
├── main.py              ← CLI entry point
├── harness.py           ← Agent run loop (world ↔ LLM interface)
├── requirements.txt
├── engine/
│   ├── world.py         ← WorldState, Tile, Item, Door, Grid
│   ├── actions.py       ← move / pick_up / use_item / examine / wait
│   └── renderer.py      ← Rich terminal display
├── agent/
│   ├── observation.py   ← Builds structured obs dict + text prompt
│   └── llm.py           ← Claude API (tool_use, history management)
├── scenarios/
│   ├── key_door.py      ← Scenario 1: Find key, unlock door
│   ├── multi_room.py    ← Scenario 2: Three rooms, two keys
│   └── maze.py          ← Scenario 3: Navigate the maze
└── logs/
    └── example_key_door_run.json   ← Sample run output
```

---

## 🧠 How It Works

### The Observation

Every step, the agent receives a structured observation:

```
═══ STEP 6 / 80  (74 steps remaining) ═══
GOAL: Find the golden key, unlock the door, reach G.
YOUR POSITION: (6, 1)

LOCAL MAP (you are '@', north is up):
```
#######
#.....@    ← you just arrived at the key
#......
####D##
```

IMMEDIATE NEIGHBOURS:
  NORTH: wall (blocked)
  SOUTH: open floor
  EAST: open floor
  WEST: open floor — Golden Key is here

AT YOUR FEET: Golden Key — A heavy golden key.
  ↳ Use pick_up to collect it!

INVENTORY: (empty)
```

### The Action

Claude receives this as a user message and **must** call one of:

| Tool | Cost | What it does |
|---|---|---|
| `move(direction)` | 1 step | Move north/south/east/west |
| `pick_up()` | 1 step | Collect item at current position |
| `use_item(type, direction)` | 1 step | Use inventory item (key → door) |
| `examine(direction)` | **0 steps** ⭐ | Get detailed info about adjacent tile |
| `wait()` | 1 step | Observe without acting |

### The Loop

```python
# harness.py (simplified)
history = []
pending_tool_id, pending_result = None, None

while not state.is_done():
    obs = build_observation(state, goal)

    # [tool_result from last step] + [new observation]  →  Claude
    action, action_input, tool_use_id = get_action(
        obs, history, pending_tool_id, pending_result
    )

    result = dispatch(action, action_input)   # execute in world

    pending_tool_id = tool_use_id
    pending_result  = json.dumps(result)      # feed back next turn
```

---

## 🎯 Design Choices

### Why `examine` is free (0 steps)

The most impactful design decision. By making `examine` cost zero steps, we reward the agent for **thinking before acting** rather than bumping into walls. In practice, Claude regularly calls `examine` to confirm what's adjacent before moving — leading to much cleaner trajectories.

### Why tool_use with `tool_choice="any"`

Forcing Claude to always call a tool eliminates the "Claude writes prose instead of acting" failure mode. The structured tool input also gives us `reasoning` fields that appear in the terminal and in run logs — making the agent's thought process fully observable.

### Why multi-turn conversation history?

Maintaining history lets Claude remember that it already tried moving west and failed, or that it already picked up the key. Without history, the agent would have no memory of its own actions and would behave inconsistently. We cap history at **20 (user, assistant) pairs** to prevent context window growth.

### The layered observation format

| Layer | Purpose |
|---|---|
| ASCII map (windowed) | Spatial awareness — where am I, what surrounds me? |
| Immediate neighbours | Action pre-validation — can I actually move there? |
| Visible entity list | Attention guide — sorted by distance, shows keys/doors/goal |
| Inventory | What do I have to work with? |
| Persistent discoveries | Long-term memory — what have I already found/done? |
| Rolling event log | Short-term memory — what just happened? |

### What worked well ✅

- `tool_choice="any"` — zero prompt-drift, always get an action
- Free `examine` — dramatically reduces wasted steps
- Combined `[tool_result + new_obs]` message — clean causal loop
- Persistent discoveries — agent doesn't re-explore collected items

### What could be improved ⚠️

- No global map — agent can't see doors it hasn't visited yet (causes occasional backtracking in maze)
- Natural-language pathfinding — works for open rooms, less reliable in complex mazes; explicit BFS hints would help
- History trimming loses context in very long runs; a summarisation step would help for > 100-step scenarios

---

## 📊 Example Run Log

See [`logs/example_key_door_run.json`](logs/example_key_door_run.json) for a complete 19-step successful run.

**Key sequence:**

```
Step 1–5:  move east × 5            → reach key at (6,1)
Step 6:    pick_up                   → Golden Key added to inventory
Step 7–9:  move west × 2, then south → stand at (4,2), adjacent to door
Step 9:    examine south (FREE)      → confirm locked door is there
Step 10:   use_item key south        → door unlocked!
Step 11:   move south                → walk through open door
Step 12–18: navigate south-east      → reach goal at (8,6) ✓

Result: SUCCESS in 19 steps (budget was 80)
```

---

## 📋 Requirements

- **Python 3.11+**
- **Anthropic API key** — [get one here](https://console.anthropic.com)
- `anthropic >= 0.40.0`
- `rich >= 13.0.0`

---

<div align="center">

**Built for the Humanoid / LLM Agent Intern Challenge**

*Akash Singh Panwar · 2025*

[![GitHub](https://img.shields.io/badge/View_on_GitHub-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Akashsinghpanwar/humonoid-robot-challange-intern-london)

</div>
