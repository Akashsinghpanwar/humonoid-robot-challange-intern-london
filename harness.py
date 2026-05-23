"""
Agent harness — the main run loop.

Responsibility: tick the world forward one step at a time, wiring the LLM
agent to the world engine and logging everything.
"""
from __future__ import annotations
import json
import time
from pathlib import Path

from engine.world   import WorldState
from engine.actions import move, pick_up, use_item, examine, wait
from engine.renderer import (
    console, render_world, render_status, render_action,
    render_result, render_reasoning, render_done,
)
from agent.observation import build_observation
from agent.llm         import get_action


# ── Action dispatcher ──────────────────────────────────────────────────────

def dispatch(state: WorldState, action_name: str, action_input: dict) -> dict:
    if action_name == "move":
        return move(state, action_input.get("direction", "north"))
    if action_name == "pick_up":
        return pick_up(state)
    if action_name == "use_item":
        return use_item(
            state,
            action_input.get("item_type", ""),
            action_input.get("target_direction", "here"),
        )
    if action_name == "examine":
        return examine(state, action_input.get("direction", "here"))
    if action_name == "wait":
        return wait(state)
    result = {"success": False, "message": f"Unknown action '{action_name}'."}
    state.log(result["message"])
    return result


# ── Main loop ──────────────────────────────────────────────────────────────

def run(
    state:         WorldState,
    goal:          str,
    scenario_name: str  = "scenario",
    delay:         float = 0.3,
    quiet:         bool  = False,
    log_path:      Path | None = None,
) -> list[dict]:
    """
    Run the agent until done (goal reached / failed / timeout).

    Returns a list of step-log dicts for post-run analysis.
    """
    history:          list[dict]  = []
    pending_tool_id:  str | None  = None
    pending_result:   str | None  = None
    run_log:          list[dict]  = []

    if not quiet:
        console.rule(f"[bold cyan]  {scenario_name}  [/]")
        console.print(f"[bold yellow]Goal:[/] {goal}\n")

    while not state.is_done():
        # ── 1. Render current world state ──────────────────────────────────
        if not quiet:
            render_world(state, title=scenario_name)
            render_status(state, goal)

        # ── 2. Build observation ───────────────────────────────────────────
        obs = build_observation(state, goal)

        # ── 3. Ask LLM for next action ─────────────────────────────────────
        try:
            action_name, action_input, reasoning, tool_use_id = get_action(
                obs, history, pending_tool_id, pending_result
            )
        except Exception as exc:
            console.print(f"[bold red]LLM error:[/] {exc}")
            break

        if not quiet:
            render_reasoning(reasoning)
            render_action(action_name, action_input)

        # ── 4. Execute action in the world ─────────────────────────────────
        result = dispatch(state, action_name, action_input)

        if not quiet:
            render_result(result)

        # ── 5. Record step ─────────────────────────────────────────────────
        run_log.append({
            "step":       state.steps,
            "action":     action_name,
            "input":      action_input,
            "result":     result,
            "reasoning":  reasoning,
            "position":   {"x": state.agent_x, "y": state.agent_y},
        })

        # ── 6. Feed result back to the conversation next turn ─────────────
        pending_tool_id = tool_use_id
        pending_result  = json.dumps(result)

        if delay > 0:
            time.sleep(delay)

    # ── Final display ──────────────────────────────────────────────────────
    if not quiet:
        render_world(state, title=f"{scenario_name} — FINAL")
        render_done(state, goal)

    # ── Save log ───────────────────────────────────────────────────────────
    if log_path:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_data = {
            "scenario": scenario_name,
            "goal":     goal,
            "outcome":  ("success" if state.goal_reached
                         else "failed" if state.failed
                         else "timeout"),
            "steps":    state.steps,
            "max_steps": state.max_steps,
            "run_log":  run_log,
        }
        log_path.write_text(json.dumps(log_data, indent=2, default=str))
        if not quiet:
            console.print(f"\n[dim]Run log saved → {log_path}[/]")

    return run_log
