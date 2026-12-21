"""Reusable ordered device-state machines for imported campaign mechanics.

The machine definitions are plain validated data. Progress is derived from device
states, so existing device-state checkpoints remain sufficient for save/resume.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def _requirements_met(requirements: Any, states: Mapping[str, Any]) -> bool:
    if not isinstance(requirements, (list, tuple)):
        return True
    for requirement in requirements:
        if not isinstance(requirement, Mapping):
            return False
        device_id = requirement.get("id", requirement.get("device_id"))
        if not isinstance(device_id, str) or not device_id:
            return False
        if states.get(device_id) != requirement.get("state", True):
            return False
    return True


def _apply_effects(effects: Any, states: dict[str, Any]) -> None:
    if not isinstance(effects, (list, tuple)):
        return
    for effect in effects:
        if not isinstance(effect, Mapping):
            continue
        device_id = effect.get("device_id", effect.get("id"))
        if isinstance(device_id, str) and device_id in states and "state" in effect:
            states[device_id] = effect["state"]


class DeviceStateMachines:
    """Apply ordered and cyclic device transitions without level-specific branches."""

    def __init__(self, definitions: Sequence[Mapping[str, Any]] = ()) -> None:
        self.definitions = tuple(dict(item) for item in definitions if isinstance(item, Mapping))

    def reset(self, states: dict[str, Any]) -> None:
        for machine in self.definitions:
            mode = machine.get("mode")
            if mode == "ordered":
                reset_state = machine.get("reset_state", False)
                for step in machine.get("steps", ()):
                    if isinstance(step, Mapping):
                        device_id = step.get("device_id", step.get("id"))
                        if isinstance(device_id, str) and device_id in states:
                            states[device_id] = reset_state
            elif mode == "cycle":
                device_id = machine.get("device_id")
                values = machine.get("states", ())
                if isinstance(device_id, str) and device_id in states and values:
                    states[device_id] = values[0]

    def interact(self, device_id: str, states: dict[str, Any]) -> tuple[bool, str]:
        for machine in self.definitions:
            mode = machine.get("mode")
            if mode == "ordered":
                steps = machine.get("steps", ())
                normalized = [
                    dict(step) for step in steps if isinstance(step, Mapping)
                ] if isinstance(steps, (list, tuple)) else []
                step_ids = [
                    step.get("device_id", step.get("id")) for step in normalized
                ]
                if device_id not in step_ids:
                    continue
                progress = 0
                while progress < len(normalized):
                    step = normalized[progress]
                    step_id = step.get("device_id", step.get("id"))
                    if not isinstance(step_id, str) or states.get(step_id) != step.get("state", True):
                        break
                    progress += 1
                expected = step_ids[progress] if progress < len(step_ids) else None
                if device_id != expected:
                    if machine.get("reset_on_wrong") is True:
                        self._reset_ordered(machine, states)
                    wrong_hints = machine.get("wrong_hints", {})
                    hint = (
                        wrong_hints.get(device_id)
                        if isinstance(wrong_hints, Mapping) else None
                    ) or machine.get("wrong_hint", machine.get("blocked_hint", "Complete the devices in the authored order."))
                    return True, str(hint)
                requirements = machine.get("requires", ())
                if progress == 0 and not _requirements_met(requirements, states):
                    return True, str(machine.get("blocked_hint", "Complete the prerequisite first."))
                step = normalized[progress]
                if not _requirements_met(step.get("requires", ()), states):
                    return True, str(step.get("blocked_hint", machine.get("blocked_hint", "A prerequisite is not ready.")))
                states[device_id] = step.get("state", True)
                _apply_effects(step.get("effects", ()), states)
                _apply_effects(machine.get("effects", ()), states)
                return True, str(step.get("hint", machine.get("step_hint", f"{device_id} activated.")))
            if mode == "cycle" and device_id == machine.get("device_id"):
                if not _requirements_met(machine.get("requires", ()), states):
                    return True, str(machine.get("blocked_hint", "Complete the prerequisite first."))
                values = machine.get("states", ())
                if not isinstance(values, (list, tuple)) or not values:
                    return True, "This device has no valid state cycle."
                current = states.get(device_id, values[0])
                try:
                    index = values.index(current)
                except ValueError:
                    # An unknown restored value recovers to the authored start,
                    # rather than skipping it and advancing to the second state.
                    next_state = values[0]
                else:
                    next_state = values[(index + 1) % len(values)]
                states[device_id] = next_state
                _apply_effects(machine.get("effects", ()), states)
                target = machine.get("target_state")
                if next_state == target:
                    return True, str(machine.get("aligned_hint", f"{device_id} aligned."))
                return True, str(machine.get("step_hint", f"{device_id} state {next_state}; target {target}."))
        return False, ""
    
    @staticmethod
    def _reset_ordered(machine: Mapping[str, Any], states: dict[str, Any]) -> None:
        reset_state = machine.get("reset_state", False)
        for step in machine.get("steps", ()):
            if not isinstance(step, Mapping):
                continue
            step_id = step.get("device_id", step.get("id"))
            if isinstance(step_id, str) and step_id in states:
                states[step_id] = reset_state
        _apply_effects(machine.get("recovery_effects", ()), states)
