"""
Claude-powered agent.

Design:
  • Uses tool_use with tool_choice="any" — Claude MUST pick an action.
  • Conversation history is maintained across the whole episode so the agent
    can remember past steps and avoid repeating failures.
  • Each turn: user sends [tool_result from last step] + new observation.
    This is the canonical multi-turn tool-use pattern for Anthropic's API.
  • History is capped at MAX_HISTORY_PAIRS (user+assistant pairs) to keep
    the context window manageable.
"""
from __future__ import annotations
import json
import os
from anthropic import Anthropic
from agent.observation import observation_to_text

client = Anthropic()

MAX_HISTORY_PAIRS = 20   # keep last N (user, assistant) pairs in history

# ── System prompt ──────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are an intelligent embodied agent navigating a 2D grid world.
Your single objective is to accomplish the stated goal as efficiently as possible.

## World rules
- Grid uses (x, y) coordinates: x increases east, y increases south.
- '#' walls and locked doors 'D' are impassable.
- Open doors 'd' and '.' floor tiles are passable.
- Items on the floor (keys, coins, etc.) must be picked up before use.
- To unlock a door: stand adjacent to it, then call use_item targeting that direction.
- 'G' is your goal tile — step onto it to win.

## Strategy
1. Orient first: find your position '@', identify the goal 'G', spot items and doors.
2. If the goal is blocked by a locked door, find the matching key first.
3. Navigate toward your sub-goal efficiently — don't wander aimlessly.
4. `examine` costs ZERO steps — use it to check what's in a direction before moving.
5. Pick up items when you walk past them if they might be useful.
6. If a move fails, don't retry the exact same direction — find a different path.
7. Plan ahead: if you need a key for a door, pick it up before reaching the door.

## Action discipline
- Choose EXACTLY ONE action per turn by calling the appropriate tool.
- Always include a brief `reasoning` field explaining WHY you chose this action.
- Prefer moves that make clear progress toward the current sub-goal.
- If stuck, use `examine` to gather info; don't waste steps on failed moves.\
"""

# ── Tool definitions ───────────────────────────────────────────────────────

TOOLS: list[dict] = [
    {
        "name": "move",
        "description": (
            "Move one step in a cardinal direction. "
            "Fails silently if a wall or locked door blocks the way "
            "(so check neighbours first!)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["north", "south", "east", "west"],
                },
                "reasoning": {"type": "string",
                              "description": "Why move this direction now"},
            },
            "required": ["direction", "reasoning"],
        },
    },
    {
        "name": "pick_up",
        "description": (
            "Pick up the item at your current position. "
            "Only works when you are standing on an item."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reasoning": {"type": "string"},
            },
            "required": ["reasoning"],
        },
    },
    {
        "name": "use_item",
        "description": (
            "Use an item from your inventory. "
            "For a key: use it to unlock an adjacent door. "
            "Specify the direction the door is in."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "item_type": {
                    "type": "string",
                    "description": "Type of item to use: 'key', 'key2', 'torch', 'map', …",
                },
                "target_direction": {
                    "type": "string",
                    "enum": ["north", "south", "east", "west", "here"],
                },
                "reasoning": {"type": "string"},
            },
            "required": ["item_type", "target_direction", "reasoning"],
        },
    },
    {
        "name": "examine",
        "description": (
            "FREE action (costs 0 steps). "
            "Get a detailed description of what's in a specific direction. "
            "Use this before committing to a move when you're unsure."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "direction": {
                    "type": "string",
                    "enum": ["north", "south", "east", "west", "here"],
                },
                "reasoning": {"type": "string",
                              "description": "What you want to learn"},
            },
            "required": ["direction", "reasoning"],
        },
    },
    {
        "name": "wait",
        "description": (
            "Skip a step and observe. "
            "Use sparingly — only when you genuinely need to think."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "reasoning": {"type": "string"},
            },
            "required": ["reasoning"],
        },
    },
]


# ── Public API ─────────────────────────────────────────────────────────────

def get_action(
    obs: dict,
    history: list,
    pending_tool_id: str | None,
    pending_result:  str | None,
) -> tuple[str, dict, str, str]:
    """
    Call Claude to pick the next action.

    Args:
        obs             - current observation dict
        history         - mutable conversation history list (modified in place)
        pending_tool_id - tool_use_id from the previous step (to close the loop)
        pending_result  - JSON string of the previous action's result

    Returns:
        (action_name, action_input, reasoning, tool_use_id)
    """
    obs_text = observation_to_text(obs)

    # Build user content: wrap previous tool result + fresh observation
    if pending_tool_id and pending_result is not None:
        user_content: list | str = [
            {
                "type": "tool_result",
                "tool_use_id": pending_tool_id,
                "content": pending_result,
            },
            {
                "type": "text",
                "text": obs_text,
            },
        ]
    else:
        user_content = obs_text

    history.append({"role": "user", "content": user_content})

    # Trim history to avoid context-window blow-up
    _trim_history(history)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        tools=TOOLS,
        tool_choice={"type": "any"},   # force a tool call
        messages=history,
    )

    # Extract tool use block
    action_name  = "wait"
    action_input: dict = {"reasoning": "fallback — no tool call found"}
    tool_use_id  = ""

    for block in response.content:
        if block.type == "tool_use":
            action_name  = block.name
            action_input = dict(block.input)
            tool_use_id  = block.id
            break

    history.append({"role": "assistant", "content": response.content})

    reasoning = action_input.get("reasoning", "")
    return action_name, action_input, reasoning, tool_use_id


# ── Helpers ────────────────────────────────────────────────────────────────

def _trim_history(history: list) -> None:
    """Keep only the latest MAX_HISTORY_PAIRS (user, assistant) pairs."""
    # Count pairs from the end; always keep the last user message
    pairs: list[tuple[int, int]] = []
    i = 0
    while i < len(history) - 1:
        if history[i]["role"] == "user" and history[i + 1]["role"] == "assistant":
            pairs.append((i, i + 1))
            i += 2
        else:
            i += 1

    if len(pairs) > MAX_HISTORY_PAIRS:
        # Drop the oldest pairs
        cutoff = pairs[-MAX_HISTORY_PAIRS][0]
        del history[:cutoff]
