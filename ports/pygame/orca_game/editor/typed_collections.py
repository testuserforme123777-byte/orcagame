"""Typed collection controls for the Pygame level editor inspector.

The document remains orca-level v1. This module presents nested mechanic records
as typed rows and list actions; it never exposes JSON text as an editing surface.
"""
from __future__ import annotations

import json
import math
from typing import Any

from . import geometry


FIELD_TAGS = ("attractible", "repellible", "lureable", "flee_light", "field_immune")
BEHAVIOUR_TAGS = ("hunts", "evades", "schooling", "refuge_seeking", "field_immune")
ECOSYSTEM_ROLES = ("predator", "prey", "neutral", "scavenger")
HUNT_OUTCOMES = ("consume", "scatter", "drive_off")
RECOVERY_POLICIES = ("respawn_at_origin", "return_to_school", "remain_absent")

_SELECTED_JSON_FIELDS = {
    "movable_objects": {"bounds", "stops", "field_response_tags", "requires"},
    "movable_fields": {"object_ids", "requires"},
    "current_zones": {"requires", "exclusions"},
    "moving_platforms": {"water", "current"},
    "kelp_fields": {"gate"},
    "ecosystem_fields": {"center", "targets", "when"},
    "pressure_emitters": {"direction"},
    "pressure_relays": {"direction"},
    "puzzle_devices": {"requires", "transitions"},
    "authored_puzzle_devices": {"requires", "transitions"},
}
_LIGHT_KEYS = {"sources", "mirrors", "receivers", "obstacles", "prisms"}


def _encode(prefix: str, parts: list[Any]) -> str:
    return prefix + json.dumps(parts, separators=(",", ":"), ensure_ascii=False)


def _decode(field: str, prefix: str) -> list[Any]:
    if not field.startswith(prefix):
        raise ValueError("Invalid typed inspector field")
    parts = json.loads(field[len(prefix):])
    if not isinstance(parts, list):
        raise ValueError("Invalid typed inspector path")
    return parts


def _root_and_tail(editor, parts: list[Any]) -> tuple[Any, list[Any]]:
    if not parts:
        raise ValueError("Empty typed inspector path")
    if parts[0] == "doc":
        return editor.doc, parts[1:]
    if parts[0] != "selected" or len(parts) < 3:
        raise ValueError("Invalid typed inspector root")
    key, index = str(parts[1]), int(parts[2])
    if key == "authored_puzzle_devices":
        collection = editor.doc.get("authored_puzzle", {}).get("devices", [])
    elif key in {"light_sources", "light_mirrors", "light_receivers", "light_prisms", "light_obstacles"}:
        section = {
            "light_sources": "sources", "light_mirrors": "mirrors",
            "light_receivers": "receivers", "light_prisms": "prisms",
            "light_obstacles": "obstacles",
        }[key]
        collection = editor.doc.get("light_network", {}).get(section, [])
    elif key in {"predator_prey_roster", "predator_prey_refuges"}:
        section = "roster" if key.endswith("roster") else "refuges"
        collection = editor.doc.get("predator_prey", {}).get(section, [])
    else:
        collection = editor.doc.get(key, [])
    if not isinstance(collection, list) or not 0 <= index < len(collection):
        raise ValueError("The selected typed property no longer exists")
    return collection[index], parts[3:]


def _get_path(editor, parts: list[Any]) -> Any:
    value, tail = _root_and_tail(editor, parts)
    for part in tail:
        if isinstance(value, dict):
            if part not in value:
                raise KeyError(part)
            value = value[part]
        elif isinstance(value, list):
            value = value[int(part)]
        else:
            raise ValueError("Typed inspector path is no longer available")
    return value


def _set_path(editor, parts: list[Any], value: Any) -> None:
    root, tail = _root_and_tail(editor, parts)
    if not tail:
        raise ValueError("Cannot replace the selected record with a field value")
    parent = root
    for part in tail[:-1]:
        parent = parent[part] if isinstance(parent, dict) else parent[int(part)]
    last = tail[-1]
    if isinstance(parent, dict):
        parent[last] = value
    else:
        parent[int(last)] = value


def _label_for(key: str) -> str:
    return key.replace("_", " ").replace("Id", " ID").replace("id", "ID").title()


def _type_of(value: Any) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, (int, float)):
        return "number"
    return "text"


def _append_value(specs, path, label, value, kind=None, options=()):
    if value is None:
        kind = kind or "text"
        display = "none"
    else:
        kind = kind or _type_of(value)
        display = value
    specs.append((_encode("ep7v:", path), label, display, kind, tuple(options)))


def _append_vector(specs, path, label, value, names):
    if not isinstance(value, (list, tuple)) or len(value) != len(names):
        return
    for index, (axis, component) in enumerate(zip(names, value)):
        if type(component) in (int, float) and math.isfinite(float(component)):
            _append_value(specs, path + [index], f"{label} {axis}", component, "number")


def _add_row(specs, path, label, count, options=()):
    specs.append((_encode("ep7a:", path), label, f"{count} items · Add", "collection_add", tuple(options)))


def _item_row(specs, path, label, index):
    specs.append((_encode("ep7i:", path), label, index, "collection_actions", ()))


def _append_requirements(specs, path, label, items, device_options, object_options=()):
    if not isinstance(items, list):
        return
    _add_row(specs, path, f"{label} · Add prerequisite", len(items), tuple(device_options) + tuple(object_options))
    for index, entry in enumerate(items):
        if not isinstance(entry, dict):
            continue
        _item_row(specs, path, f"{label} {index + 1}", index)
        current_id = entry.get("id")
        options = tuple(dict.fromkeys((*device_options, *object_options, *((str(current_id),) if current_id else ()))))
        _append_value(specs, path + [index, "id"], f"  Device / object {index + 1}",
                      current_id or "", "enum", options)
        state = entry.get("state", True)
        _append_value(specs, path + [index, "state"], f"  Required state {index + 1}",
                      state, _type_of(state))


def _append_pair_list(specs, path, label, items, *, limit=64, axis_names=("X", "Y")):
    if not isinstance(items, list):
        return
    _add_row(specs, path, f"{label} · Add point", len(items))
    for index, item in enumerate(items):
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            continue
        _item_row(specs, path, f"{label} {index + 1}", index)
        _append_vector(specs, path + [index], f"  {label} {index + 1}", item, axis_names)


def _append_rect_list(specs, path, label, items, *, mapping=False):
    if not isinstance(items, list):
        return
    _add_row(specs, path, f"{label} · Add rectangle", len(items))
    names = ("X", "Y", "Width", "Height")
    for index, rect in enumerate(items):
        _item_row(specs, path, f"{label} {index + 1}", index)
        if isinstance(rect, dict):
            for field, part in zip(("x", "y", "w", "h"), names):
                value = rect.get(field)
                if type(value) in (int, float):
                    _append_value(specs, path + [index, field], f"  {part} {index + 1}", value, "number")
        elif isinstance(rect, (list, tuple)) and len(rect) == 4:
            _append_vector(specs, path + [index], f"  Rectangle {index + 1}", rect, names)


def _append_tag_list(specs, path, label, items, choices):
    selected = set(items) if isinstance(items, list) else set()
    for choice in choices:
        specs.append((_encode("ep7t:", [path, choice]), f"{label}: {choice.replace('_', ' ')}",
                      choice in selected, "bool", ()))


def _device_options(editor, include_objects=False):
    result = [
        str(item.get("id")) for item in editor.doc.get("puzzle_devices", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("id")
    ]
    authored = editor.doc.get("authored_puzzle", {})
    if isinstance(authored, dict):
        result.extend(
            str(item.get("id")) for item in authored.get("devices", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("id")
        )
    result = list(dict.fromkeys(result))
    if include_objects:
        result.extend(
            f"object:{item['id']}" for item in editor.doc.get("movable_objects", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("id")
        )
    return tuple(result)


def _object_options(editor):
    return tuple(
        str(item.get("id")) for item in editor.doc.get("movable_objects", [])
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("id")
    )


def _species_options(editor, role=None):
    records = editor.doc.get("predator_prey", {}).get("species", [])
    return tuple(
        str(item.get("species_id")) for item in records
        if isinstance(item, dict) and isinstance(item.get("species_id"))
        and (role is None or item.get("ecosystem_role") == role)
    )


def _append_generic_record(specs, editor, path, label, record, section, *, skip=()):
    if not isinstance(record, dict):
        return
    for field, value in record.items():
        if field in {"id", *skip}:
            continue
        field_path = path + [field]
        field_label = f"  {label} {_label_for(field)}"
        if field in {"bounds"} and isinstance(value, list) and len(value) == 4:
            _append_vector(specs, field_path[:-1], field_label, value, ("Min X", "Max X", "Min Y", "Max Y"))
        elif field in {"center", "direction"} and isinstance(value, (list, tuple)) and len(value) == 2:
            _append_vector(specs, field_path[:-1], field_label, value, ("X", "Y"))
        elif field == "normals" and isinstance(value, list):
            _append_pair_list(specs, field_path, field_label, value, axis_names=("X", "Y"))
        elif field == "requires":
            _append_requirements(specs, field_path, field_label, value, _device_options(editor))
        elif field in {"targets", "field_response_tags", "behavior_tags", "puzzle_tags"}:
            choices = FIELD_TAGS if field in {"targets", "field_response_tags"} else (
                BEHAVIOUR_TAGS if field == "behavior_tags" else _device_options(editor)
            )
            _append_tag_list(specs, field_path, field_label, value, choices)
        elif field in {"species_id", "predator_species", "prey_species"}:
            choices = _species_options(editor)
            _append_value(specs, field_path, field_label, value, "enum", choices)
        elif field == "ecosystem_role":
            _append_value(specs, field_path, field_label, value, "enum", ECOSYSTEM_ROLES)
        elif field == "outcome":
            _append_value(specs, field_path, field_label, value, "enum", HUNT_OUTCOMES)
        elif field == "prey_recovery":
            _append_value(specs, field_path, field_label, value, "enum", RECOVERY_POLICIES)
        elif field in {"enabled", "active", "protected", "huntable", "harmful", "blocksLight", "required"}:
            _append_value(specs, field_path, field_label, value, "bool")
        elif field in {"deviceId", "id"}:
            options = _device_options(editor)
            _append_value(specs, field_path, field_label, value, "enum", options)
        elif field in {"object_id"}:
            _append_value(specs, field_path, field_label, value, "enum", _object_options(editor))
        elif field == "color":
            _append_value(specs, field_path, field_label, value, "color")
        elif isinstance(value, (int, float, str, bool)) or value is None:
            _append_value(specs, field_path, field_label, value)


def _append_movable_objects(specs, editor, path, item):
    _append_vector(specs, path + ["bounds"], "Bounds", item.get("bounds"), ("Min X", "Max X", "Min Y", "Max Y"))
    _append_pair_list(specs, path + ["stops"], "Movement stops", item.get("stops", []))
    _append_tag_list(specs, path + ["field_response_tags"], "Field response", item.get("field_response_tags", []), FIELD_TAGS)
    _append_requirements(specs, path + ["requires"], "Movement prerequisite", item.get("requires", []), _device_options(editor))


def _append_movable_fields(specs, editor, path, item):
    _append_tag_list(specs, path + ["object_ids"], "Affected object", item.get("object_ids", []), _object_options(editor))
    _append_requirements(specs, path + ["requires"], "Activation prerequisite", item.get("requires", []), _device_options(editor))


def _append_current_zones(specs, editor, path, item):
    _append_requirements(specs, path + ["requires"], "Current prerequisite", item.get("requires", []), _device_options(editor))
    _append_rect_list(specs, path + ["exclusions"], "Excluded region", item.get("exclusions", []))


def _append_optional_record(specs, path, label, item, default, editor, *, kind="dict"):
    enabled = item is not None
    specs.append((_encode("ep7o:", [path, default]), f"{label} enabled", enabled, "bool", ()))
    if not enabled or not isinstance(item, dict):
        return
    for field, value in item.items():
        field_path = path + [field]
        if field in {"device_id", "valve_device", "emitter_id"}:
            _append_value(specs, field_path, f"{label} {_label_for(field)}", value or "none",
                          "enum", ("none", *_device_options(editor)))
        elif field in {"device_value"}:
            _append_value(specs, field_path, f"{label} device state", value, _type_of(value))
        elif type(value) in (int, float, str, bool):
            _append_value(specs, field_path, f"{label} {_label_for(field)}", value)


def _append_moving_platform(specs, editor, path, item):
    water_default = {
        "x": item.get("x", 0), "y": item.get("y", 0), "w": item.get("w", 64),
        "h": 120.0, "surface_y": item.get("y", 0), "active_surface_y": item.get("y", 0),
        "transition_speed": 90.0, "buoyancy": 105.0, "drag": 1.6,
        "valve_device": None, "device_value": True,
    }
    current_default = {
        "x": item.get("x", 0), "y": item.get("y", 0), "w": item.get("w", 64),
        "h": item.get("h", 64), "flow_x": 0.0, "flow_y": 0.0,
        "device_id": None, "device_value": True,
    }
    _append_optional_record(specs, path + ["water"], "Basin water", item.get("water"), water_default, editor)
    _append_optional_record(specs, path + ["current"], "Floe current", item.get("current"), current_default, editor)


def _append_kelp_gate(specs, path, item):
    gate = item.get("gate")
    specs.append((_encode("ep7o:", [path + ["gate"], [item.get("x", 0), item.get("y", 0), 28.0, item.get("h", 120.0)]]),
                  "Growth gate enabled", gate is not None, "bool", ()))
    if isinstance(gate, (list, tuple)) and len(gate) == 4:
        _append_vector(specs, path + ["gate"], "Growth gate", gate, ("X", "Y", "Width", "Height"))


def _append_ecosystem_field(specs, editor, path, item):
    _append_vector(specs, path + ["center"], "Field center", item.get("center"), ("X", "Y"))
    _append_tag_list(specs, path + ["targets"], "Target response", item.get("targets", []), FIELD_TAGS)
    default_when = {"deviceId": _device_options(editor)[0] if _device_options(editor) else "", "value": True}
    _append_optional_record(specs, path + ["when"], "Activation condition", item.get("when"), default_when, editor)


def _append_device(specs, editor, path, item):
    _append_requirements(specs, path + ["requires"], "Device prerequisite", item.get("requires", []),
                         _device_options(editor, include_objects=True))
    transitions = item.get("transitions", [])
    _add_row(specs, path + ["transitions"], "Timed transitions · Add", len(transitions) if isinstance(transitions, list) else 0)
    if not isinstance(transitions, list):
        return
    for index, transition in enumerate(transitions):
        if not isinstance(transition, dict):
            continue
        _item_row(specs, path + ["transitions"], f"Transition {index + 1}", index)
        for field in ("from_state", "to_state"):
            value = transition.get(field, False)
            _append_value(specs, path + ["transitions", index, field],
                          f"  Transition {index + 1} {_label_for(field)}", value, _type_of(value))
        _append_value(specs, path + ["transitions", index, "after_seconds"],
                      f"  Transition {index + 1} Delay (s)", transition.get("after_seconds", 1.0), "number")


def _light_default(editor, section, index):
    devices = _device_options(editor)
    objects = _object_options(editor)
    device = devices[0] if devices else "add-device-first"
    object_id = objects[0] if objects else "add-object-first"
    suffix = index + 1
    if section == "sources":
        return {"id": f"light-source-{suffix}", "x": 180.0, "y": 180.0,
                "direction": [1.0, 0.0], "maxDistance": 700.0, "color": "#9feaff",
                "harmful": False, "hazardWidth": 18.0, "requires": []}
    if section == "mirrors":
        return {"deviceId": device, "x": 240.0, "y": 180.0, "radius": 26.0, "normals": [[1.0, 0.0]]}
    if section == "receivers":
        return {"id": device, "x": 600.0, "y": 180.0, "radius": 24.0}
    if section == "obstacles":
        return {"object_id": object_id, "blocksLight": True}
    return {"id": f"light-prism-{suffix}", "x": 300.0, "y": 180.0, "radius": 24.0,
            "outputs": [{"angle": 0.0, "color": "#9feaff", "intensity": 1.0}]}


def _append_light_section(specs, editor, path, section, items):
    options = _device_options(editor) if section in {"mirrors", "receivers"} else (
        _object_options(editor) if section == "obstacles" else ()
    )
    _add_row(specs, path, f"Light {section} · Add", len(items) if isinstance(items, list) else 0, options)
    if not isinstance(items, list):
        return
    for index, record in enumerate(items):
        if not isinstance(record, dict):
            continue
        _item_row(specs, path, f"Light {section[:-1].title()} {index + 1}", index)
        _append_generic_record(specs, editor, path + [index], f"Light {section[:-1]}", record, section)


def _append_species(specs, editor, path, records):
    role_defaults = {"ecosystem_role": "prey"}
    _add_row(specs, path, "Species · Add", len(records) if isinstance(records, list) else 0, ("predator", "prey", "neutral", "scavenger"))
    if not isinstance(records, list):
        return
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue
        _item_row(specs, path, f"Species {index + 1}", index)
        for field, value in record.items():
            fpath = path + [index, field]
            label = f"  Species {index + 1} {_label_for(field)}"
            if field == "ecosystem_role":
                _append_value(specs, fpath, label, value, "enum", ECOSYSTEM_ROLES)
            elif field in {"behavior_tags", "field_response_tags"}:
                _append_tag_list(specs, fpath, label, value,
                                 BEHAVIOUR_TAGS if field == "behavior_tags" else FIELD_TAGS)
            elif field == "group_id":
                _append_value(specs, fpath, label, value or "", "text")
            elif field == "preferred_distance":
                specs.append((_encode("ep7o:", [fpath, 0.0]), label + " enabled", value is not None, "bool", ()))
                if value is not None:
                    _append_value(specs, fpath, label, value, "number")
            elif field != "species_id":
                _append_value(specs, fpath, label, value)


def _append_relationships(specs, editor, path, records):
    predator_options = _species_options(editor, "predator")
    prey_options = _species_options(editor, "prey")
    _add_row(specs, path, "Hunt relationships · Add", len(records) if isinstance(records, list) else 0,
             (*predator_options, *prey_options))
    if not isinstance(records, list):
        return
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            continue
        _item_row(specs, path, f"Hunt relationship {index + 1}", index)
        for field, value in record.items():
            fpath = path + [index, field]
            label = f"  Relationship {index + 1} {_label_for(field)}"
            if field == "predator_species":
                _append_value(specs, fpath, label, value, "enum", predator_options)
            elif field == "prey_species":
                _append_value(specs, fpath, label, value, "enum", prey_options)
            elif field == "outcome":
                _append_value(specs, fpath, label, value, "enum", HUNT_OUTCOMES)
            elif field == "prey_recovery":
                _append_value(specs, fpath, label, value, "enum", RECOVERY_POLICIES)
            elif field == "puzzle_tags":
                _append_tag_list(specs, fpath, label, value, _device_options(editor))
            elif field == "cooldown_seconds":
                specs.append((_encode("ep7o:", [fpath, 0.0]), label + " enabled", value is not None, "bool", ()))
                if value is not None:
                    _append_value(specs, fpath, label, value, "number")
            else:
                _append_value(specs, fpath, label, value)


def _append_predator_profile(specs, editor):
    profile = editor.doc.get("predator_prey")
    specs.append(("ep7p:enabled", "Predator/prey profile enabled", isinstance(profile, dict), "bool", ()))
    if not isinstance(profile, dict):
        return
    for field, value in profile.items():
        path = ["doc", "predator_prey", field]
        if field == "schema_version":
            continue
        if field == "bounds":
            _append_vector(specs, path, "Predator/prey bounds", value, ("Min X", "Min Y", "Max X", "Max Y"))
        elif field == "recovery_speed":
            _append_value(specs, path, "Prey recovery speed", value, "number")
        elif field == "species":
            _append_species(specs, editor, path, value)
        elif field == "relationships":
            _append_relationships(specs, editor, path, value)
        elif field == "puzzle_tags":
            _append_tag_list(specs, path, "Predator/prey puzzle gate", value, _device_options(editor))
        elif field in {"refuges", "occluders"}:
            _append_rect_list(specs, path, "Prey refuge" if field == "refuges" else "Hunt occluder", value, mapping=True)
        elif field == "roster":
            if isinstance(value, list):
                _add_row(specs, path, "Creature roster · Add", len(value), _species_options(editor))
                for index, actor in enumerate(value):
                    if not isinstance(actor, dict):
                        continue
                    _item_row(specs, path, f"Creature {index + 1}", index)
                    _append_generic_record(specs, editor, path + [index], f"Creature {index + 1}", actor, "roster")
        elif field == "recovery_targets":
            actors = [
                actor for actor in profile.get("roster", [])
                if isinstance(actor, dict) and any(
                    species.get("species_id") == actor.get("species_id") and species.get("ecosystem_role") == "prey"
                    for species in profile.get("species", []) if isinstance(species, dict)
                )
            ]
            _add_row(specs, path, "Recovery target · Add prey", len(value) if isinstance(value, dict) else 0,
                     tuple(str(actor.get("id")) for actor in actors))
            if isinstance(value, dict):
                for actor_id, target in value.items():
                    _append_value(specs, path + [actor_id, "x"], f"  {actor_id} recovery X",
                                  target.get("x", 0.0), "number")
                    _append_value(specs, path + [actor_id, "y"], f"  {actor_id} recovery Y",
                                  target.get("y", 0.0), "number")


def _append_companion_prerequisites(specs, editor):
    task = editor.doc.get("objective", {}).get("companion", {}).get("task")
    if not isinstance(task, dict) or not isinstance(task.get("prerequisites", []), list):
        return
    path = ["doc", "objective", "companion", "task", "prerequisites"]
    _append_requirements(specs, path, "Companion prerequisite", task.get("prerequisites", []), _device_options(editor))


def _append_selected_specs(specs, editor):
    if not editor.selected:
        return
    key, index = editor.selected
    item = editor._property_item()
    if not isinstance(item, dict):
        return
    path = ["selected", key, index]
    if key == "movable_objects":
        _append_movable_objects(specs, editor, path, item)
    elif key == "movable_fields":
        _append_movable_fields(specs, editor, path, item)
    elif key == "current_zones":
        _append_current_zones(specs, editor, path, item)
    elif key == "moving_platforms":
        _append_moving_platform(specs, editor, path, item)
    elif key == "kelp_fields":
        _append_kelp_gate(specs, path, item)
    elif key == "ecosystem_fields":
        _append_ecosystem_field(specs, editor, path, item)
    elif key in {"pressure_emitters", "pressure_relays"}:
        _append_vector(specs, path + ["direction"], "Pressure direction", item.get("direction"), ("X", "Y"))
    elif key in {"puzzle_devices", "authored_puzzle_devices"}:
        _append_device(specs, editor, path, item)
    elif key in {"light_sources", "light_mirrors", "light_receivers", "light_prisms", "light_obstacles"}:
        section = {
            "light_sources": "sources", "light_mirrors": "mirrors",
            "light_receivers": "receivers", "light_prisms": "prisms",
            "light_obstacles": "obstacles",
        }[key]
        if section == "mirrors":
            _append_vector(specs, path + ["normals", 0], "Mirror normal", item.get("normals", [[1.0, 0.0]])[0], ("X", "Y"))
            _append_pair_list(specs, path + ["normals"], "Mirror normals", item.get("normals", []))
        elif section == "sources":
            _append_vector(specs, path + ["direction"], "Light direction", item.get("direction"), ("X", "Y"))
            _append_requirements(specs, editor, path + ["requires"], "Light prerequisite", item.get("requires", []), _device_options(editor))
        else:
            _append_generic_record(specs, editor, path, section, item, section)


def _typed_specs(editor, original):
    specs = original(editor)
    filtered = []
    selected_key = editor.selected[0] if editor.selected else None
    for row in specs:
        field, label = row[0], row[1]
        if selected_key in _SELECTED_JSON_FIELDS and field in _SELECTED_JSON_FIELDS[selected_key]:
            continue
        if not editor.selected and (
            field.startswith("predator_prey.")
            or field == "predator_prey"
            or field == "light_network.sources" or field == "light_network.mirrors"
            or field == "light_network.receivers" or field == "light_network.obstacles"
            or field == "light_network.prisms"
            or field == "objective.companion.task.prerequisites"
            or field.startswith("objective.companion.task.prerequisite_state.")
        ):
            continue
        filtered.append(row)
    if editor.selected:
        _append_selected_specs(filtered, editor)
    else:
        network = editor.doc.get("light_network")
        if isinstance(network, dict):
            for section in ("sources", "mirrors", "receivers", "obstacles", "prisms"):
                if section in network:
                    _append_light_section(filtered, editor, ["doc", "light_network", section],
                                          section, network.get(section, []))
        _append_predator_profile(filtered, editor)
        _append_companion_prerequisites(filtered, editor)
    return filtered


def _default_species(editor, role):
    suffix = len(editor.doc.get("predator_prey", {}).get("species", [])) + 1
    predator = role == "predator"
    return {
        "species_id": f"{role}-{suffix}",
        "ecosystem_role": role,
        "behavior_tags": ["hunts"] if predator else ["evades"],
        "perception_radius": 360.0,
        "preferred_distance": 180.0 if predator else None,
        "cruise_speed": 100.0,
        "pursuit_speed": 150.0 if predator else 110.0,
        "escape_speed": 130.0,
        "turn_rate": 3.0,
        "capture_radius": 28.0 if predator else 0.0,
        "cooldown_seconds": 1.0,
        "group_id": None,
        "field_response_tags": [],
    }


def _default_record(editor, path):
    key = str(path[-1]) if path else ""
    if key in {"stops", "normals"}:
        return [float(editor._property_item().get("x", 0.0)), float(editor._property_item().get("y", 0.0))]
    if key == "exclusions":
        item = editor._property_item()
        return [float(item.get("x", 0.0)), float(item.get("y", 0.0)), 40.0, 40.0]
    if key == "requires":
        return None
    if key == "transitions":
        return {"from_state": False, "to_state": True, "after_seconds": 1.0}
    if key == "sources":
        return _light_default(editor, key, len(_get_path(editor, path)))
    if key == "mirrors":
        return _light_default(editor, key, len(_get_path(editor, path)))
    if key == "receivers":
        return _light_default(editor, key, len(_get_path(editor, path)))
    if key == "obstacles":
        return _light_default(editor, key, len(_get_path(editor, path)))
    if key == "prisms":
        return _light_default(editor, key, len(_get_path(editor, path)))
    if key == "species":
        role = "prey"
        return _default_species(editor, role)
    if key == "relationships":
        predators, prey = _species_options(editor, "predator"), _species_options(editor, "prey")
        if not predators or not prey:
            raise ValueError("Add one predator and one prey species before creating a hunt relationship")
        return {
            "id": f"hunt-{len(_get_path(editor, path)) + 1}",
            "predator_species": predators[0], "prey_species": prey[0],
            "enabled": True, "min_predator_count": 1, "max_active_hunts": None,
            "outcome": "consume", "prey_recovery": "respawn_at_origin",
            "cooldown_seconds": None, "puzzle_tags": [],
        }
    if key == "roster":
        species = _species_options(editor)
        if not species:
            raise ValueError("Add a species before adding a creature")
        profile = editor.doc["predator_prey"]
        suffix = len(profile.get("roster", [])) + 1
        return {"id": f"creature-{suffix}", "species_id": species[0],
                "x": float(editor.doc.get("start", {}).get("x", 100.0)),
                "y": float(editor.doc.get("start", {}).get("y", 100.0)),
                "active": True, "protected": False, "huntable": True}
    if key in {"refuges", "occluders"}:
        return {"x": 100.0, "y": 100.0, "w": 80.0, "h": 60.0}
    raise ValueError(f"No typed default exists for {key}")


def _max_items(path):
    key = str(path[-1]) if path else ""
    return {"stops": 64, "requires": 32, "transitions": 16, "exclusions": 32,
            "sources": 32, "mirrors": 64, "receivers": 64, "obstacles": 64,
            "prisms": 32, "species": 24, "relationships": 32, "roster": 256,
            "refuges": 32, "occluders": 32}.get(key, 128)


def _add_item(editor, field, choice=None):
    path = _decode(field, "ep7a:")
    items = _get_path(editor, path)
    if path[-1] == "recovery_targets":
        if not isinstance(items, dict) or not isinstance(choice, str):
            raise ValueError("Choose a prey creature for its recovery target")
        actor = next((entry for entry in editor.doc.get("predator_prey", {}).get("roster", [])
                      if isinstance(entry, dict) and entry.get("id") == choice), None)
        if actor is None:
            raise ValueError("Choose an existing prey creature")
        if choice in items:
            raise ValueError("That creature already has a recovery target")
        editor.snapshot()
        items[choice] = {"x": float(actor.get("x", 0.0)), "y": float(actor.get("y", 0.0))}
        editor.message = f"Added recovery target for {choice}"
        return
    if not isinstance(items, list):
        raise ValueError("The typed collection is no longer available")
    limit = _max_items(path)
    if len(items) >= limit:
        raise ValueError(f"This collection supports at most {limit} items")
    key = str(path[-1])
    if key in {"object_ids", "field_response_tags", "targets", "puzzle_tags", "behavior_tags"}:
        if not isinstance(choice, str) or not choice:
            raise ValueError("Choose a valid item")
        if choice in items:
            return
        editor.snapshot()
        items.append(choice)
    elif key == "requires":
        if not isinstance(choice, str) or not choice:
            raise ValueError("Choose a device or object prerequisite")
        if any(isinstance(entry, dict) and entry.get("id") == choice for entry in items):
            return
        editor.snapshot()
        items.append({"id": choice, "state": 1 if choice.startswith("object:") else True})
    elif key == "species":
        role = str(choice) if choice in ECOSYSTEM_ROLES else "prey"
        editor.snapshot()
        items.append(_default_species(editor, role))
    else:
        editor.snapshot()
        items.append(_default_record(editor, path))
    editor.dirty = True
    editor.message = f"Added item to {key.replace('_', ' ')}"


def _item_action(editor, field, index, action):
    path = _decode(field, "ep7i:")
    items = _get_path(editor, path)
    if not isinstance(items, list) or type(index) is not int or not 0 <= index < len(items):
        return
    if action == "remove":
        editor.snapshot()
        items.pop(index)
        editor.message = f"Removed item {index + 1}"
    elif action in {"up", "down"}:
        target = index + (-1 if action == "up" else 1)
        if not 0 <= target < len(items):
            return
        editor.snapshot()
        items[index], items[target] = items[target], items[index]
        editor.message = f"Moved item to position {target + 1}"
    editor.dirty = True


def _apply_typed_value(editor, field, value):
    path = _decode(field, "ep7v:")
    old = _get_path(editor, path)
    if isinstance(old, bool):
        if type(value) is not bool:
            if isinstance(value, str) and value.lower() in {"true", "false"}:
                value = value.lower() == "true"
            else:
                raise ValueError("This field requires a boolean value")
    elif isinstance(old, (int, float)) and not isinstance(old, bool):
        try:
            number = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError("This field requires a number") from error
        if not math.isfinite(number):
            raise ValueError("Numbers must be finite")
        value = int(number) if isinstance(old, int) and number.is_integer() else number
    elif isinstance(old, str) or old is None:
        value = str(value)
    editor.snapshot()
    _set_path(editor, path, value)
    # A two-component vector must never become a zero direction.
    if len(path) >= 2 and path[-2] in {"direction", "normal"}:
        parent = _get_path(editor, path[:-1])
        if isinstance(parent, list) and len(parent) == 2 and math.hypot(float(parent[0]), float(parent[1])) <= 1e-6:
            _set_path(editor, path, old)
            editor.history.undo.pop() if editor.history.undo else None
            editor.dirty = bool(editor.history.undo)
            raise ValueError("A direction vector must not be zero")
    editor.message = f"Updated {str(path[-1]).replace('_', ' ')}"


def _toggle_tag(editor, field, checked):
    path, tag = _decode(field, "ep7t:")
    values = _get_path(editor, path)
    if not isinstance(values, list):
        raise ValueError("The typed tag list is no longer available")
    editor.snapshot()
    if checked and tag not in values:
        values.append(tag)
    elif not checked and tag in values:
        values.remove(tag)
    editor.message = f"Updated {tag.replace('_', ' ')}"


def _toggle_optional(editor, field, checked):
    path, default = _decode(field, "ep7o:")
    if checked:
        editor.snapshot()
        _set_path(editor, path, default)
    else:
        editor.snapshot()
        _set_path(editor, path, None)
    editor.message = "Enabled optional settings" if checked else "Disabled optional settings"


def _toggle_profile(editor, enabled):
    editor.snapshot()
    if enabled:
        if not isinstance(editor.doc.get("predator_prey"), dict):
            editor._ensure_predator_prey_profile()
    else:
        editor.doc.pop("predator_prey", None)
    editor.message = "Enabled predator/prey profile" if enabled else "Disabled predator/prey profile"


def _apply_ep7(editor, field, value):
    if field.startswith("ep7v:"):
        _apply_typed_value(editor, field, value)
        return True
    if field.startswith("ep7a:"):
        _add_item(editor, field, value if value != "Add" else None)
        return True
    if field.startswith("ep7t:"):
        _toggle_tag(editor, field, bool(value))
        return True
    if field.startswith("ep7o:"):
        _toggle_optional(editor, field, bool(value))
        return True
    if field == "ep7p:enabled":
        _toggle_profile(editor, bool(value))
        return True
    return False


def _install_ep7(Editor):
    original_specs = Editor._inspector_specs
    original_apply = Editor._apply_inspector_value
    original_click = Editor._handle_inspector_click
    original_choose = Editor._choose_inspector_popup
    original_activate = Editor._activate_inspector_focus

    def inspector_specs(self):
        return _typed_specs(self, original_specs)

    def apply_inspector_value(self, field, value):
        try:
            if _apply_ep7(self, field, value):
                return
        except (TypeError, ValueError, KeyError, IndexError) as error:
            self.message = str(error)
            return
        original_apply(self, field, value)

    def choose_inspector_popup(self, index):
        if self.inspector_popup and self.inspector_popup.get("field", "").startswith("ep7a:"):
            options = self.inspector_popup.get("options", [])
            if 0 <= index < len(options):
                apply_inspector_value(self, self.inspector_popup["field"], options[index])
            self.inspector_popup = None
            self.inspector_popup_rect = None
            return
        original_choose(self, index)

    def handle_inspector_click(self, pos):
        for row in self.inspector_rows:
            if not row["rect"].collidepoint(pos):
                continue
            kind, field = row["kind"], row["field"]
            if kind == "collection_add":
                if row["options"]:
                    self._open_inspector_popup(field, row["options"], "enum")
                else:
                    apply_inspector_value(self, field, None)
                return True
            if kind == "collection_actions":
                action = next((name for name, rect in row.get("actions", {}).items()
                               if rect.collidepoint(pos)), None)
                if action:
                    try:
                        _item_action(self, field, int(row["value"]), action)
                    except (TypeError, ValueError, KeyError, IndexError) as error:
                        self.message = str(error)
                return True
            if kind == "text" and field.startswith("ep7v:"):
                self.dialog = "ep7_value"
                self.dialog_field = field
                self.dialog_text = str(row["value"])
                self.dialog_cursor = len(self.dialog_text)
                return True
        return original_click(self, pos)

    def activate_inspector_focus(self):
        row = next((item for item in self.inspector_rows if item["index"] == self.inspector_focus_index), None)
        if row and row["kind"] == "collection_add":
            if row["options"]:
                self._open_inspector_popup(row["field"], row["options"], "enum")
            else:
                apply_inspector_value(self, row["field"], None)
            return
        if row and row["kind"] == "collection_actions":
            self.message = "Use Up/Down to reorder this item, or Delete to remove it"
            return
        if row and row["kind"] == "text" and row["field"].startswith("ep7v:"):
            self.dialog = "ep7_value"
            self.dialog_field = row["field"]
            self.dialog_text = str(row["value"])
            self.dialog_cursor = len(self.dialog_text)
            return
        original_activate(self)

    def finish_dialog(self):
        if self.dialog == "ep7_value":
            field = self.dialog_field
            value = self.dialog_text
            try:
                apply_inspector_value(self, field, value)
            finally:
                self.dialog = ""
                self.dialog_field = ""
                self.dialog_text = ""
            return
        return original_finish(self)

    original_finish = Editor.finish_dialog
    Editor._inspector_specs = inspector_specs
    Editor._apply_inspector_value = apply_inspector_value
    Editor._choose_inspector_popup = choose_inspector_popup
    Editor._handle_inspector_click = handle_inspector_click
    Editor._activate_inspector_focus = activate_inspector_focus
    Editor.finish_dialog = finish_dialog


def install_typed_collection_inspector(Editor):
    """Install EP-7 typed collection rows and the matching edit handlers."""
    _install_ep7(Editor)
