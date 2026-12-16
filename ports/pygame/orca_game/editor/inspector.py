"""Inspector, property editing and layer-panel controller."""
from __future__ import annotations

# Shared editor state remains on Editor; these mixins isolate cohesive workflows.
from .shared import *  # noqa: F401,F403


class EditorInspectorMixin:
    def _property_item(self):
        if not self.selected: return None
        key, index = self.selected
        if key in geometry.PROFILE_SINGLE_PATHS or key in geometry.PROFILE_ARRAY_PATHS or key in geometry.PROFILE_ZONE_KEYS:
            return geometry.profile_item(self.doc, key, index)
        if key == "authored_puzzle_devices":
            devices = self.doc.get("authored_puzzle", {}).get("devices", [])
            return devices[index] if index < len(devices) else None
        if key in {"predator_prey_roster", "predator_prey_refuges"}:
            profile = self.doc.get("predator_prey", {})
            collection = "roster" if key == "predator_prey_roster" else "refuges"
            items = profile.get(collection, []) if isinstance(profile, dict) else []
            return items[index] if 0 <= index < len(items) else None
        if key == "boss_station":
            return self.doc.get("objective", {}).get("boss_station")
        if key == "surface_profile":
            return self.doc.get("surface_profile")
        if key == "surface_openings":
            holes = self.doc.get("surface_profile", {}).get("holes", [])
            return holes[index] if isinstance(holes, list) and 0 <= index < len(holes) else None
        if key in {"light_sources", "light_mirrors", "light_receivers"}:
            section = {"light_sources": "sources", "light_mirrors": "mirrors",
                       "light_receivers": "receivers"}[key]
            items = self.doc.get("light_network", {}).get(section, [])
            return items[index] if 0 <= index < len(items) else None
        if isinstance(self.doc.get(key), list):
            return self.doc.get(key, [])[index] if index < len(self.doc.get(key, [])) else None
        return self.doc.get(key)

    def _reference_options(self, key: str, field: str) -> tuple[str, ...]:
        platforms = tuple(str(item.get("id")) for item in self.doc.get("platforms", [])
                          if isinstance(item, dict) and item.get("id"))
        devices = tuple(str(item.get("id")) for item in self.doc.get("puzzle_devices", [])
                        if isinstance(item, dict) and item.get("id"))
        objects = tuple(str(item.get("id")) for item in self.doc.get("movable_objects", [])
                        if isinstance(item, dict) and item.get("id"))
        if key == "enemies" and field == "platform":
            return platforms
        if key == "movable_fields" and field == "controller_id":
            return devices
        if key == "ecosystem_fields" and field == "source_id":
            return ("none", *devices)
        if key == "gravity_fields" and field in {"gate_device", "polarity_device"}:
            return ("none", *devices)
        if key == "kelp_fields" and field == "device_id":
            return devices
        if key == "moving_platforms" and field == "mooring_device":
            return devices
        if key == "movable_fields" and field == "object_ids":
            return objects
        if key in {"movable_fields", "current_zones"} and field == "requires":
            return devices
        if key in {"shade_plates", "pressure_domes", "pressure_fields", "pressure_emitters"} and field == "device_id":
            return devices
        if key == "pressure_relays" and field == "emitter_id":
            profile = self.doc.get("pressure_profile", {})
            return tuple(str(item.get("id")) for item in profile.get("emitters", [])
                         if isinstance(item, dict) and item.get("id"))
        if key == "puzzle_devices" and field == "requires":
            return (*(item for item in devices if not self.selected or item != self._property_item().get("id")), *(f"object:{item}" for item in objects))
        if key in {
            "campaign_sequences", "campaign_fans", "campaign_deflectors",
            "campaign_frost_zones", "campaign_phased_currents",
            "campaign_pressure_pulses", "campaign_thermal_fields",
            "campaign_root_weights", "campaign_anchors",
        }:
            if field in {"steps", "requires", "gate", "device_id", "requires_device_id", "receiver_id", "plate_id"}:
                return devices
            if field == "object_id":
                return objects
        if key in {"school_route", "school_lure", "school_plate",
                   "school_entity_current", "diver_plates"} and field in {"device_id", "cache_device_id"}:
            return devices
        if key == "companion_task" and field == "prerequisites":
            return devices
        if key == "school_route" and field == "state":
            return ()
        return ()

    def _toggle_reference_option(self, field: str, option: str) -> None:
        if not self.selected:
            if field == "objective.campaign_runtime.mirror_requirements":
                objective = self.doc.setdefault("objective", {})
                runtime = objective.setdefault("campaign_runtime", {})
                current = runtime.setdefault("mirror_requirements", [])
                updated = [dict(entry) for entry in current if isinstance(entry, dict)] if isinstance(current, list) else []
                existing = next((entry for entry in updated if entry.get("id") == option), None)
                if existing is not None:
                    updated.remove(existing)
                else:
                    updated.append({"id": option, "state": 2})
                self.snapshot()
                runtime["mirror_requirements"] = updated
                self.dirty = True
                self.message = "Updated campaign mirror gate"
                return
            if field in {"objective.shade.interactions", "objective.acoustic_memory.required_surface_ids",
                         "objective.school.field_tags"}:
                if field == "objective.shade.interactions":
                    section = self.doc.setdefault("objective", {}).setdefault("shade", {})
                    collection = "interactions"
                elif field == "objective.acoustic_memory.required_surface_ids":
                    section = self.doc.setdefault("objective", {}).setdefault("acoustic_memory", {})
                    collection = "required_surface_ids"
                else:
                    section = self.doc.setdefault("objective", {}).setdefault("school", {})
                    collection = "field_tags"
                current = section.get(collection, [])
                updated = [value for value in current if isinstance(value, str)] if isinstance(current, list) else []
                if option in updated:
                    updated.remove(option)
                else:
                    updated.append(option)
                self.snapshot()
                section[collection] = updated
                self.dirty = True
                self.message = f"Updated {collection.replace('_', ' ')}"
                return
            if field == "objective.companion.task.prerequisites":
                task = self.doc.setdefault("objective", {}).setdefault("companion", {}).setdefault("task", {})
                current = task.get("prerequisites", [])
                updated = [dict(value) for value in current if isinstance(value, dict)] if isinstance(current, list) else []
                existing = next((value for value in updated if value.get("id") == option), None)
                if existing is not None:
                    updated.remove(existing)
                else:
                    updated.append({"id": option, "state": True})
                self.snapshot()
                task["prerequisites"] = updated
                self.dirty = True
                self.message = "Updated companion prerequisite devices"
                return
            return
        key, _ = self.selected
        item = self._property_item()
        if not isinstance(item, dict):
            return
        current = item.get(field, [])
        if not isinstance(current, list):
            current = []
        if field in {"object_ids", "steps"}:
            updated = [value for value in current if isinstance(value, str)]
            if option in updated:
                updated.remove(option)
            else:
                updated.append(option)
        else:
            updated = [dict(value) for value in current if isinstance(value, dict)]
            existing = next((entry for entry in updated if entry.get("id") == option), None)
            if existing is not None:
                updated.remove(existing)
            else:
                state: object = 1 if option.startswith("object:") else True
                updated.append({"id": option, "state": state})
        self.snapshot()
        item[field] = updated
        self.message = f"Updated {field} references"

    def _inspector_specs(self) -> list[tuple[str, str, object, str, tuple[str, ...]]]:
        enum_values = {
            "objective": ("reach_exit", "collect_all_badges", "collect_n", "defeat_boss", "defeat_all_enemies", "complete_devices", "sequence_devices", "complete_sequence"),
            "objective.target": ("badge", "powerup", "either"),
            "boss": ("none", *sorted(BOSS_IDS)),
            "id": tuple(sorted(BOSS_IDS)),
            "type": tuple(sorted(ENEMY_TYPES)),
            "power_up": ("sea-berry", "golden-krill", "bubble-shell", "double-shot"),
            "theme.style": ("coral", "ruins", "trench", "kelp", "arctic", "hadal", "nordic"),
        }
        specs: list[tuple[str, str, object, str, tuple[str, ...]]] = []
        if self.selected:
            key, _ = self.selected
            item = self._property_item()
            if not isinstance(item, dict): return specs
            if key == "companion_start":
                companion = self.doc.get("objective", {}).get("companion", {})
                if not isinstance(companion, dict):
                    return specs
                for field, label in (
                    ("enabled", "Companion enabled"),
                    ("recover_to_start", "Companion recover to start"),
                    ("recover_during_assist", "Companion recover during assist"),
                ):
                    specs.append((f"objective.companion.{field}", label,
                                  companion.get(field, True), "bool", ()))
                for field, label, default in (
                    ("command_radius", "Companion command radius", 118.0),
                    ("speed", "Companion speed", 195.0),
                    ("follow_distance", "Companion follow distance", 98.0),
                    ("recover_distance", "Companion recover distance", 1500.0),
                    ("task_range", "Companion task range", 48.0),
                ):
                    specs.append((f"objective.companion.{field}", label,
                                  companion.get(field, default), "number", ()))
                start = companion.get("start", {})
                if isinstance(start, dict):
                    for part in ("x", "y"):
                        specs.append((f"objective.companion.start.{part}",
                                      f"Companion start {part.upper()}",
                                      start.get(part, 0.0), "number", ()))
                bounds = companion.get("bounds")
                if not isinstance(bounds, list) or len(bounds) != 4:
                    bounds = [
                        0.0, float(self.doc.get("width", 4800)),
                        0.0, float(self.doc.get("height", 840)),
                    ]
                for index, label in enumerate(("min X", "max X", "min Y", "max Y")):
                    specs.append((f"objective.companion.bounds.{index}",
                                  f"Companion bounds {label}", bounds[index], "number", ()))
                specs.append(("objective.companion.name", "Companion name",
                              companion.get("name", "Companion"), "text", ()))
                return specs
            if key in geometry.PROFILE_ZONE_KEYS:
                zone = item.get("zone", [])
                if isinstance(zone, list) and len(zone) == 4:
                    for part, label, value in zip(("x", "y", "w", "h"),
                                                  ("Zone X", "Zone Y", "Zone width", "Zone height"), zone):
                        specs.append((f"zone.{part}", label, value, "number", ()))
                return specs
            for field, value in item.items():
                if field == "id" and key != "boss": continue
                if key == "companion_task" and field == "prerequisites":
                    value = [
                        str(entry.get("id")) for entry in value
                        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
                    ] if isinstance(value, list) else []
                if key == "boss_station" and field == "safe_recovery_bounds":
                    # Expanded into four numeric controls below.
                    continue
                if key == "school_entity_current" and field in {"members", "exclusions"}:
                    continue
                if key == "surface_profile" and field in {"schema_version", "holes"}:
                    # Schema metadata is implicit; openings are edited on-canvas.
                    continue
                kind, options = "text", ()
                reference_options = self._reference_options(key, field)
                if reference_options and field in {"object_ids", "requires", "gate", "steps", "prerequisites"}:
                    kind, options = "refs", reference_options
                elif reference_options and field in {"device_id", "cache_device_id"} and key in {
                    "school_route", "school_lure", "school_plate", "school_entity_current",
                    "diver_plates", "companion_task",
                }:
                    kind, options = "enum", reference_options
                elif key == "diver_plates" and field == "actor_index":
                    kind, options = "enum", ("any", "player 1", "player 2")
                elif reference_options and key.startswith("campaign_") and field in {"device_id", "requires_device_id", "receiver_id", "plate_id", "object_id"}:
                    kind, options = "enum", ("none", *reference_options) if field in {"requires_device_id", "receiver_id"} else reference_options
                elif key == "campaign_root_weights" and field == "position_key":
                    kind, options = "enum", ("west", "east")
                if isinstance(value, bool): kind = "bool"
                elif isinstance(value, (int, float)): kind = "number"
                if key == "diver_plates" and field == "actor_index":
                    value = "any" if value is None else "player 1" if value == 0 else "player 2"
                    kind, options = "enum", ("any", "player 1", "player 2")
                elif key == "predator_prey_roster" and field == "species_id":
                    profile = self.doc.get("predator_prey", {})
                    kind, options = "enum", tuple(
                        str(species.get("species_id")) for species in profile.get("species", [])
                        if isinstance(species, dict) and species.get("species_id")
                    )
                elif key == "boss_station" and field == "trigger":
                    kind, options = "enum", ("sonar", "device")
                elif key == "boss_station" and field == "device_id":
                    kind, options = "enum", tuple(
                        str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                        if isinstance(device, dict) and device.get("id")
                    )
                elif key in {"shade_plates", "pressure_domes", "pressure_fields", "pressure_emitters"} and field == "device_id":
                    kind, options = "enum", ("none", *self._reference_options(key, field))
                elif key == "companion_task" and field == "device_id":
                    device_ids = tuple(
                        str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                        if isinstance(device, dict) and device.get("id")
                    )
                    kind, options = "enum", device_ids
                elif key == "pressure_relays" and field == "emitter_id":
                    kind, options = "enum", self._reference_options(key, field)
                elif key == "echo_surfaces" and field == "material":
                    kind, options = "enum", ("stone", "hollow", "absorbing", "crystal", "soft")
                elif key == "current_zones" and field == "mode":
                    kind, options = "enum", ("center", "overlap")
                elif key == "gravity_fields" and field in {"gate_device", "polarity_device"}:
                    kind, options = "enum", self._reference_options(key, field)
                elif key == "kelp_fields" and field == "device_id":
                    kind, options = "enum", self._reference_options(key, field)
                elif key == "moving_platforms" and field == "mooring_device":
                    kind, options = "enum", tuple(device["id"] for device in self.doc.get("puzzle_devices", []))
                elif key == "ecosystem_fields" and field == "type":
                    kind, options = "enum", ("attract", "repel", "flee_light", "lure")
                elif key == "ecosystem_fields" and field == "falloff":
                    kind, options = "enum", ("linear", "smoothstep", "constant")
                elif field == "type": kind, options = "enum", enum_values["type"]
                elif field == "kind":
                    options = (("spikes", "vent") if key == "hazards" else
                               ("powerup", "life", "checkpoint", "badge") if key == "collectibles" else
                               tuple(_decoration_kinds()))
                    kind = "enum"
                elif field == "power_up": kind, options = "enum", enum_values["power_up"]
                elif field == "platform": kind, options = "enum", tuple(p["id"] for p in self._required_doc_value("platforms"))
                elif key == "movable_fields" and field == "controller_id":
                    kind, options = "enum", tuple(device["id"] for device in self.doc.get("puzzle_devices", []))
                elif key == "ecosystem_fields" and field == "source_id":
                    kind, options = "enum", ("none", *(device["id"] for device in self.doc.get("puzzle_devices", [])))
                elif field == "id" and key == "boss": kind, options = "enum", enum_values["id"]
                elif field in {"terrain", "trim", "accent", "detail"}: kind = "color"
                if key == "movable_objects" and field in {"bounds", "stops", "field_response_tags"}:
                    value = json.dumps(value, separators=(",", ":"))
                if key == "movable_fields" and field in {"object_ids", "requires"}:
                    value = json.dumps(value, separators=(",", ":"))
                if key == "current_zones" and field in {"requires", "exclusions"}:
                    value = json.dumps(value, separators=(",", ":"))
                if key == "moving_platforms" and field in {"water", "current"}:
                    value = json.dumps(value, separators=(",", ":"))
                if key == "kelp_fields" and field == "gate":
                    value = (
                        json.dumps(value, separators=(",", ":"))
                        if value is not None else "null"
                    )
                if key == "ecosystem_fields" and field in {"center", "targets", "when"}:
                    value = json.dumps(value, separators=(",", ":"))
                if key in {"pressure_emitters", "pressure_relays"} and field == "direction":
                    value = json.dumps(value, separators=(",", ":"))
                if key == "pressure_fields" and field in {"device_id"} and value is None:
                    value = "none"
                if key in {"pressure_domes", "pressure_fields", "pressure_emitters"} and field == "device_id" and value is None:
                    value = "none"
                if key in {"puzzle_devices", "authored_puzzle_devices"} and field in {"requires", "transitions"}:
                    value = json.dumps(value, separators=(",", ":"))
                specs.append((field, field.replace("_", " ").title(), value, kind, options))
            if key == "boss_station":
                recovery_bounds = item.get("safe_recovery_bounds")
                if isinstance(recovery_bounds, (list, tuple)) and len(recovery_bounds) == 4:
                    for part, label, value in zip(
                        range(4), ("Safe region min X", "Safe region max X",
                                   "Safe region min Y", "Safe region max Y"),
                        recovery_bounds,
                    ):
                        specs.append((
                            f"safe_recovery_bounds.{part}", label, value, "number", (),
                        ))
            if key == "companion_task":
                requirements = item.get("prerequisites", [])
                for requirement in requirements if isinstance(requirements, list) else []:
                    if not isinstance(requirement, dict) or not isinstance(requirement.get("id"), str):
                        continue
                    expected = requirement.get("state", True)
                    specs.append((
                        "prerequisite_state." + requirement["id"],
                        f"Requires {requirement['id']} state",
                        expected,
                        "bool" if isinstance(expected, bool) else "number",
                        (),
                    ))
            if key == "kelp_fields":
                gate = item.get("gate")
                gate_values = (
                    tuple(float(part) for part in gate)
                    if isinstance(gate, (tuple, list)) and len(gate) == 4
                    else (float(item.get("x", 0.0)), float(item.get("y", 0.0)), 28.0, float(item.get("h", item.get("height", 120.0))))
                )
                specs.extend([
                    ("gate.enabled", "Gate enabled", gate is not None, "bool", ()),
                    ("gate.x", "Gate X", gate_values[0], "number", ()),
                    ("gate.y", "Gate Y", gate_values[1], "number", ()),
                    ("gate.w", "Gate width", gate_values[2], "number", ()),
                    ("gate.h", "Gate height", gate_values[3], "number", ()),
                    ("gate_threshold", "Gate growth threshold", float(item.get("gate_threshold", 0.94)), "number", ()),
                ])
            return specs
        objective = self.doc.get("objective", {"type": "reach_exit"})
        # Keep the primary objective selector at the top of the level inspector.
        # The panel has a fixed-height viewport; placing it after optional JSON
        # profiles can clip it at common window sizes (for example 720p).
        specs.extend([
            ("objective", "Objective", objective.get("type", "reach_exit"), "enum", enum_values["objective"]),
            ("name", "Name", self.doc.get("name", ""), "text", ()),
            ("author", "Author", self.doc.get("author", ""), "text", ()),
            ("description", "Description", self.doc.get("description", ""), "text", ()),
            ("width", "Width", self.doc.get("width", 4800), "number", ()),
            ("height", "Height", self.doc.get("height", 840), "number", ()),
            ("realm", "Realm", self.doc.get("realm", ""), "text", ()),
        ])
        school = objective.get("school")
        if isinstance(school, dict):
            for field, label, default in (
                ("speed", "School route speed", 145.0),
                ("scatter_speed", "School scatter speed", 92.0),
                ("scatter_seconds", "School scatter duration", 1.5),
                ("reform_seconds", "School reform duration", 1.0),
                ("member_count", "School member count", 5),
                ("call_radius", "School call radius", 900.0),
                ("follow_seconds", "School follow duration", 8.0),
            ):
                specs.append((f"objective.school.{field}", label,
                              school.get(field, default), "number", ()))
            specs.append((
                "objective.school.field_tags", "School field-response tags",
                list(school.get("field_tags", [])) if isinstance(school.get("field_tags"), list) else [],
                "refs", ("attractible", "repellible", "lureable", "flee_light"),
            ))
            bounds = school.get("bounds", [0.0, 0.0, self.doc.get("width", 4800), self.doc.get("height", 840)])
            if isinstance(bounds, (list, tuple)) and len(bounds) == 4:
                for index, label in enumerate(("min X", "min Y", "max X", "max Y")):
                    specs.append((f"objective.school.bounds.{index}",
                                  f"School bounds {label}", bounds[index], "number", ()))
            offsets = school.get("member_offsets", [])
            if isinstance(offsets, list):
                for index, offset in enumerate(offsets):
                    specs.append((f"objective.school.member_offsets.{index}",
                                  f"School member {index + 1} offset", offset, "number", ()))
        duet = objective.get("duet")
        if isinstance(duet, dict):
            device_ids = tuple(str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                               if isinstance(device, dict) and device.get("id"))
            specs.append(("objective.duet.min_players", "Duet minimum players",
                          duet.get("min_players", 2), "number", ()))
            for field, label in (
                ("dawn_device", "Dawn role device"),
                ("dusk_device", "Dusk role device"),
                ("solo_switch_device", "Solo release device"),
                ("cache_device", "Duet cache device"),
            ):
                specs.append((f"objective.duet.{field}", label,
                              duet.get(field, ""), "enum", device_ids))
        companion = objective.get("companion")
        if isinstance(companion, dict):
            for field, label in (
                ("enabled", "Companion enabled"),
                ("recover_to_start", "Companion recover to start"),
                ("recover_during_assist", "Companion recover during assist"),
            ):
                specs.append((f"objective.companion.{field}", label, companion.get(field, True), "bool", ()))
            for field, label, default in (
                ("command_radius", "Companion command radius", 118.0),
                ("speed", "Companion speed", 195.0),
                ("follow_distance", "Companion follow distance", 98.0),
                ("recover_distance", "Companion recover distance", 1500.0),
                ("task_range", "Companion task range", 48.0),
            ):
                specs.append((f"objective.companion.{field}", label, companion.get(field, default), "number", ()))
            start = companion.get("start", {})
            if isinstance(start, dict):
                for part in ("x", "y"):
                    specs.append((f"objective.companion.start.{part}", f"Companion start {part.upper()}",
                                  start.get(part, 0.0), "number", ()))
            bounds = companion.get("bounds", [])
            if isinstance(bounds, list) and len(bounds) == 4:
                for index, label in enumerate(("min X", "max X", "min Y", "max Y")):
                    specs.append((f"objective.companion.bounds.{index}",
                                  f"Companion bounds {label}", bounds[index], "number", ()))
            task = companion.get("task", {})
            if isinstance(task, dict) and task:
                for part in ("x", "y"):
                    specs.append((f"objective.companion.task.{part}",
                                  f"Companion task {part.upper()}", task.get(part, 0.0), "number", ()))
                device_ids = tuple(str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                                   if isinstance(device, dict) and device.get("id"))
                specs.append(("objective.companion.task.device_id", "Companion task device",
                              task.get("device_id", ""), "enum", device_ids))
                specs.append((
                    "objective.companion.task.prerequisites", "Companion prerequisite devices",
                    [str(entry.get("id")) for entry in task.get("prerequisites", [])
                     if isinstance(entry, dict) and isinstance(entry.get("id"), str)],
                    "refs", device_ids,
                ))
                state = task.get("state", True)
                specs.append(("objective.companion.task.state", "Companion task state",
                              state, "bool" if isinstance(state, bool) else "number", ()))
                specs.append(("objective.companion.task.hint", "Companion task hint",
                              task.get("hint", ""), "text", ()))
            prerequisites = task.get("prerequisites", []) if isinstance(task, dict) else []
            for requirement in prerequisites if isinstance(prerequisites, list) else []:
                if not isinstance(requirement, dict) or not isinstance(requirement.get("id"), str):
                    continue
                required_state = requirement.get("state", True)
                specs.append((
                    f"objective.companion.task.prerequisite_state.{requirement['id']}",
                    f"Requires {requirement['id']} state",
                    required_state,
                    "bool" if isinstance(required_state, bool) else "number",
                    (),
                ))
            specs.append(("objective.companion.name", "Companion name", companion.get("name", "Companion"), "text", ()))
        shade = objective.get("shade")
        if isinstance(shade, dict):
            shade_devices = tuple(
                str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                if isinstance(device, dict) and device.get("id")
            )
            specs.append((
                "objective.shade.interactions", "Norn's Shade interactions",
                json.dumps(shade.get("interactions", []), separators=(",", ":")),
                "refs", shade_devices,
            ))
        campaign_runtime = objective.get("campaign_runtime") if isinstance(objective, dict) else None
        if isinstance(campaign_runtime, dict) and campaign_runtime.get("schema_version") == 1:
            if campaign_runtime.get("kind") == "aurora_vault":
                specs.append((
                    "objective.campaign_runtime.aligned_orientation",
                    "Aurora prism alignment", campaign_runtime.get("aligned_orientation", 2),
                    "number", (),
                ))
            mirror_requirements = campaign_runtime.get("mirror_requirements", [])
            specs.append((
                "objective.campaign_runtime.mirror_requirements",
                "Campaign mirror gate",
                list(mirror_requirements) if isinstance(mirror_requirements, list) else [],
                "refs",
                tuple(str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                      if isinstance(device, dict) and device.get("id")),
            ))
        light_network = self.doc.get("light_network")
        if isinstance(light_network, dict):
            specs.extend([
                ("light_network.maxBounces", "Light max bounces", light_network.get("maxBounces", 0), "number", ()),
                ("light_network.maxSegments", "Light max segments", light_network.get("maxSegments", 64), "number", ()),
            ])
            for section in ("sources", "mirrors", "receivers", "obstacles"):
                specs.append((
                    f"light_network.{section}", f"Light {section}",
                    json.dumps(light_network.get(section, []), separators=(",", ":")), "text", (),
                ))
        for profile_key, numeric_fields in (
            ("breath_profile", (
                ("max_air", "Breath max air", 100.0),
                ("drain_per_second", "Breath drain per second", 4.0),
                ("refill_per_second", "Breath refill per second", 40.0),
                ("warning_at", "Breath warning threshold", 30.0),
                ("grace_seconds", "Breath grace seconds", 5.0),
                ("damage_interval_seconds", "Breath damage interval", 2.5),
            )),
            ("pressure_profile", (
                ("max_exposure", "Pressure max exposure", 100.0),
                ("exposure_per_second", "Pressure exposure per second", 16.0),
                ("recovery_per_second", "Pressure recovery per second", 32.0),
                ("warning_at", "Pressure warning threshold", 60.0),
                ("grace_seconds", "Pressure grace seconds", 3.0),
                ("damage_interval_seconds", "Pressure damage interval", 2.0),
            )),
        ):
            profile = self.doc.get(profile_key)
            if not isinstance(profile, dict):
                continue
            zone = profile.get("zone")
            if isinstance(zone, list) and len(zone) == 4:
                for part, label_part, value in zip(
                    ("x", "y", "w", "h"),
                    ("X", "Y", "width", "height"), zone,
                ):
                    specs.append((
                        f"{profile_key}.zone.{part}",
                        f"{profile_key.replace('_profile', '').title()} zone {label_part}",
                        value, "number", (),
                    ))
            for field, field_label, default in numeric_fields:
                specs.append((
                    f"{profile_key}.{field}", field_label,
                    profile.get(field, default), "number", (),
                ))

        if objective.get("type") in {"sequence_devices", "complete_sequence"}:
            device_options = tuple(
                str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                if isinstance(device, dict) and isinstance(device.get("id"), str)
            )
            steps = objective.get("steps", [])
            steps = steps if isinstance(steps, list) else []
            for index, step in enumerate(steps):
                if not isinstance(step, dict):
                    continue
                step_id = str(step.get("id", ""))
                specs.append((
                    f"objective.steps.{index}.id", f"Step {index + 1} device",
                    step_id, "enum", device_options,
                ))
                state = step.get("state", True)
                state_kind = "bool" if isinstance(state, bool) else (
                    "number" if isinstance(state, (int, float)) else "text"
                )
                specs.append((
                    f"objective.steps.{index}.state", f"Step {index + 1} target state",
                    state, state_kind, (),
                ))
                specs.append((
                    f"objective.steps.actions.{index}",
                    f"Reorder, insert or remove step {index + 1}",
                    index, "sequence_actions", device_options,
                ))
            specs.append((
                "objective.steps.add", "Add sequence step",
                "Choose a puzzle device…", "sequence_add", device_options,
            ))
            specs.append((
                "objective.timeout_seconds", "Sequence timeout (seconds)",
                objective.get("timeout_seconds", 0), "number", (),
            ))
        if objective.get("boss_station") or objective.get("type") == "defeat_boss":
            station = objective.get("boss_station")
            station = station if isinstance(station, dict) else {}
            specs.extend([
                ("objective.boss_station.trigger", "Boss station trigger",
                 station.get("trigger", "device"), "enum", ("device", "sonar")),
                ("objective.boss_station.requires_complete", "Require objective completion",
                 station.get("requires_complete", False), "bool", ()),
                ("objective.boss_station.window_seconds", "Weakness window (seconds)",
                 station.get("window_seconds", 3.0), "number", ()),
                ("objective.boss_station.cooldown_seconds", "Weakness cooldown (seconds)",
                 station.get("cooldown_seconds", 2.0), "number", ()),
                ("objective.boss_station.x", "Boss station X",
                 station.get("x", self.doc.get("start", {}).get("x", 160.0)), "number", ()),
                ("objective.boss_station.y", "Boss station Y",
                 station.get("y", self.doc.get("start", {}).get("y", 160.0)), "number", ()),
                ("objective.boss_station.radius", "Boss station radius",
                 station.get("radius", 32.0), "number", ()),
            ])
            if station.get("trigger", "device") == "device":
                specs.extend([
                    ("objective.boss_station.device_id", "Boss station device",
                     station.get("device_id", "none"), "enum",
                     ("none", *(str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                                if isinstance(device, dict) and device.get("id")))),
                    ("objective.boss_station.active_state", "Boss station active state",
                     station.get("active_state", True),
                     "bool" if isinstance(station.get("active_state", True), bool) else "number", ()),
                ])
            for field, label, default in (
                ("min_safe_seconds", "Minimum safe recovery (seconds)", 0.0),
                ("min_boss_recovery_seconds", "Minimum boss recovery (seconds)", 0.0),
            ):
                if field in station:
                    specs.append((
                        f"objective.boss_station.{field}", label,
                        station.get(field, default), "number", (),
                    ))
            if "requires_boss_recovery" in station:
                specs.append((
                    "objective.boss_station.requires_boss_recovery",
                    "Require boss recovery", station.get("requires_boss_recovery", False),
                    "bool", (),
                ))
            recovery_bounds = station.get("safe_recovery_bounds")
            if isinstance(recovery_bounds, (list, tuple)) and len(recovery_bounds) == 4:
                for index, label in enumerate((
                    "Safe region min X", "Safe region max X",
                    "Safe region min Y", "Safe region max Y",
                )):
                    specs.append((
                        f"objective.boss_station.safe_recovery_bounds.{index}",
                        label, recovery_bounds[index], "number", (),
                    ))
            if "hint" in station:
                specs.append((
                    "objective.boss_station.hint", "Boss station hint",
                    station["hint"], "text", (),
                ))
        acoustic_memory = objective.get("acoustic_memory")
        if isinstance(acoustic_memory, dict):
            bounds = acoustic_memory.get("bounds", {})
            console = acoustic_memory.get("console", {})
            for section, fields, label in (
                ("bounds", ("x", "y", "w", "h"), "Acoustic chamber"),
                ("console", ("x", "y", "radius"), "Acoustic console"),
            ):
                values = bounds if section == "bounds" else console
                if isinstance(values, dict):
                    for field in fields:
                        specs.append((
                            f"objective.acoustic_memory.{section}.{field}",
                            f"{label} {field.upper()}",
                            values.get(field, 0.0), "number", (),
                        ))
            for field, label, default in (
                ("max_pulses", "Acoustic max pulses", 4),
                ("max_echoes_per_pulse", "Acoustic max echoes per pulse", 12),
                ("min_pulses", "Acoustic minimum pulses", 2),
                ("replay_interval_seconds", "Acoustic replay interval", 0.65),
                ("reveal_duration_seconds", "Acoustic reveal duration", 9.0),
                ("min_origin_separation", "Acoustic origin separation", 220.0),
            ):
                specs.append((
                    f"objective.acoustic_memory.{field}", label,
                    acoustic_memory.get(field, default), "number", (),
                ))
            specs.append((
                "objective.acoustic_memory.reveal_device_id", "Acoustic reveal device",
                acoustic_memory.get("reveal_device_id", ""), "enum",
                tuple(str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                      if isinstance(device, dict) and device.get("id")),
            ))
            surface_options = tuple(
                str(surface.get("id")) for surface in self.doc.get("echo_surfaces", [])
                if isinstance(surface, dict) and surface.get("id")
            )
            specs.append((
                "objective.acoustic_memory.required_surface_ids",
                "Acoustic required surfaces",
                json.dumps(acoustic_memory.get("required_surface_ids", []), separators=(",", ":")),
                "refs", surface_options,
            ))
        if objective.get("type") == "collect_n":
            specs.extend([
                ("objective.count", "Objective count", objective.get("count", 1), "number", ()),
                ("objective.target", "Objective target", objective.get("target", "either"), "enum", enum_values["objective.target"]),
            ])
        specs.append(("boss", "Boss", (self.doc.get("boss") or {}).get("id", "none"), "enum", enum_values["boss"]))
        for group, fields in (("background", ("top", "bottom")), ("theme", ("terrain", "trim", "accent", "detail"))):
            for field in fields:
                name = f"{group}.{field}"
                specs.append((name, name.replace(".", " ").title(), self.doc.get(group, {}).get(field, ""), "color", ()))
        specs.append(("theme.style", "Theme style", self._required_doc_value("theme").get("style", "coral"), "enum", enum_values["theme.style"]))
        authored = self.doc.get("authored_puzzle")
        if isinstance(authored, dict):
            for section in ("settings", "module_constants"):
                values = authored.get(section, {})
                if not isinstance(values, dict):
                    continue
                for setting_name, setting_value in sorted(values.items()):
                    field = f"authored_puzzle.{section}.{setting_name}"
                    label = f"{section[:-1].title()}: {setting_name}"
                    if isinstance(setting_value, bool):
                        kind = "bool"
                        display_value = setting_value
                    elif isinstance(setting_value, (int, float)):
                        kind = "number"
                        display_value = setting_value
                    elif isinstance(setting_value, (dict, list)):
                        kind = "text"
                        display_value = json.dumps(setting_value, separators=(",", ":"), sort_keys=True)
                    else:
                        kind = "text"
                        display_value = setting_value
                    specs.append((field, label, display_value, kind, ()))
        return specs

    def _set_inspector_value(self, field: str, value: object) -> None:
        if self.selected:
            key, _ = self.selected
            item = self._property_item()
            if isinstance(item, dict):
                if key == "boss_station" and field.startswith("safe_recovery_bounds."):
                    try:
                        index = int(field.rsplit(".", 1)[1])
                        bounds = item.get("safe_recovery_bounds")
                        numeric = float(value)
                    except (TypeError, ValueError):
                        self.message = "Boss station safe-region bounds must be numeric"
                        return
                    if isinstance(bounds, list) and 0 <= index < 4 and math.isfinite(numeric):
                        bounds[index] = numeric
                    return
                if key == "companion_start" and field.startswith("objective.companion."):
                    parts = field.split(".")[2:]
                    companion = self.doc.setdefault("objective", {}).setdefault("companion", {})
                    numeric_fields = {
                        "command_radius", "speed", "follow_distance", "recover_distance", "task_range",
                    }
                    if len(parts) == 1 and parts[0] in numeric_fields:
                        try:
                            companion[parts[0]] = float(value)
                        except (TypeError, ValueError):
                            self.message = f"Companion {parts[0].replace('_', ' ')} must be numeric"
                        return
                    if len(parts) == 1:
                        companion[parts[0]] = value
                        return
                    if len(parts) == 2 and parts[0] == "start" and parts[1] in {"x", "y"}:
                        try:
                            companion.setdefault("start", {})[parts[1]] = float(value)
                        except (TypeError, ValueError):
                            self.message = f"Companion start {parts[1].upper()} must be numeric"
                        return
                    if len(parts) == 2 and parts[0] == "bounds" and parts[1] in {"0", "1", "2", "3"}:
                        bounds = companion.setdefault("bounds", [
                            0.0, float(self.doc.get("width", 4800)),
                            0.0, float(self.doc.get("height", 840)),
                        ])
                        try:
                            bounds[int(parts[1])] = float(value)
                        except (TypeError, ValueError):
                            self.message = "Companion bounds must be numeric"
                        return
                if key == "companion_task" and field == "device_id":
                    item[field] = None if value == "none" else str(value)
                    return
                if key == "companion_task" and field.startswith("prerequisite_state."):
                    device_id = field[len("prerequisite_state."):]
                    prerequisites = item.get("prerequisites", [])
                    requirement = next((entry for entry in prerequisites
                                        if isinstance(entry, dict) and entry.get("id") == device_id), None)
                    if requirement is not None:
                        if type(value) is not bool:
                            try:
                                numeric = float(value)
                                value = int(numeric) if numeric.is_integer() else numeric
                            except (TypeError, ValueError):
                                self.message = "Companion prerequisite state must be boolean or numeric"
                                return
                        self.snapshot()
                        requirement["state"] = value
                        self.message = f"Updated companion prerequisite {device_id}"
                    return
                if key in geometry.PROFILE_ZONE_KEYS and field.startswith("zone."):
                    zone = item.get("zone")
                    component = field.split(".", 1)[1]
                    index = {"x": 0, "y": 1, "w": 2, "h": 3}.get(component)
                    if index is None or not isinstance(zone, list) or len(zone) != 4:
                        return
                    zone[index] = float(value)
                    return
                if key in {"shade_plates", "pressure_domes", "pressure_fields", "pressure_emitters"} and field == "device_id" and value == "none":
                    item[field] = None
                    return
                if key in {"pressure_emitters", "pressure_relays"} and field == "direction":
                    try:
                        parsed = value if isinstance(value, list) else json.loads(str(value))
                    except (TypeError, json.JSONDecodeError):
                        self.message = "Pressure direction must be a JSON [x,y] vector"
                        return
                    if not isinstance(parsed, list) or len(parsed) != 2 or any(
                        isinstance(number, bool) or not isinstance(number, (int, float))
                        or not math.isfinite(float(number)) for number in parsed
                    ):
                        self.message = "Pressure direction must be a finite numeric [x,y] vector"
                        return
                    vector = [float(parsed[0]), float(parsed[1])]
                    if math.hypot(*vector) <= 1e-6:
                        self.message = "Pressure direction must be non-zero"
                        return
                    item[field] = vector
                    return
                if key == "surface_profile":
                    item.setdefault("schema_version", 1)
                if key == "kelp_fields" and field.startswith("gate."):
                    gate = item.get("gate")
                    if isinstance(gate, (tuple, list)) and len(gate) == 4:
                        values = [float(part) for part in gate]
                    else:
                        values = [
                            float(item.get("x", 0.0)), float(item.get("y", 0.0)),
                            28.0, float(item.get("h", item.get("height", 120.0))),
                        ]
                    component = field.split(".", 1)[1]
                    if component == "enabled":
                        item["gate"] = values if bool(value) else None
                    else:
                        index = {"x": 0, "y": 1, "w": 2, "h": 3}.get(component)
                        if index is None:
                            return
                        try:
                            numeric = float(value)
                        except (TypeError, ValueError):
                            self.message = "Kelp gate geometry must be numeric"
                            return
                        if not math.isfinite(numeric) or (index >= 2 and numeric <= 0):
                            self.message = "Kelp gate width and height must be positive"
                            return
                        values[index] = numeric
                        item["gate"] = values
                    return
                if key == "kelp_fields" and field == "gate_threshold":
                    try:
                        threshold = float(value)
                    except (TypeError, ValueError):
                        self.message = "Kelp gate threshold must be between 0 and 1"
                        return
                    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
                        self.message = "Kelp gate threshold must be between 0 and 1"
                        return
                    item[field] = threshold
                    return
                if key == "ecosystem_fields" and field == "source_id" and value == "none":
                    item[field] = None
                elif key == "gravity_fields" and field in {"gate_device", "polarity_device"} and value == "none":
                    item[field] = None
                elif key in {"puzzle_devices", "authored_puzzle_devices"} and field in {"requires", "transitions"}:
                    try:
                        parsed = value if isinstance(value, list) else json.loads(str(value))
                    except (TypeError, json.JSONDecodeError):
                        self.message = f"{field.replace('_', ' ').title()} must be a valid JSON array"
                        return
                    if not isinstance(parsed, list) or any(not isinstance(entry, dict) for entry in parsed):
                        self.message = f"{field.replace('_', ' ').title()} must be a JSON array of objects"
                        return
                    item[field] = parsed
                else:
                    item[field] = value
            return
        if field.startswith("authored_puzzle.settings.") or field.startswith("authored_puzzle.module_constants."):
            _, section, name = field.split(".", 2)
            authored = self.doc.setdefault("authored_puzzle", {})
            authored.setdefault(section, {})[name] = value
        elif field.startswith("background.") or field.startswith("theme."):
            group, name = field.split(".", 1)
            self._required_doc_value(group)[name] = value
        elif field == "objective":
            previous = self.doc.get("objective", {})
            self.doc["objective"] = {"type": value}
            if value == "collect_n":
                self.doc.get("objective", {}).update({"count": previous.get("count", 1), "target": previous.get("target", "either")})
        elif field == "objective.count":
            self.doc.setdefault("objective", {})["count"] = int(value)
        elif field == "objective.target":
            self.doc.setdefault("objective", {})["target"] = value
        elif field.startswith("objective.school."):
            parts = field.split(".")[2:]
            school = self.doc.setdefault("objective", {}).setdefault("school", {})
            if len(parts) == 1:
                school[parts[0]] = value
            elif len(parts) == 2 and parts[0] == "bounds" and parts[1] in {"0", "1", "2", "3"}:
                bounds = school.setdefault("bounds", [
                    0.0, 0.0, float(self.doc.get("width", 4800)),
                    float(self.doc.get("height", 840)),
                ])
                bounds[int(parts[1])] = float(value)
            elif len(parts) == 2 and parts[0] == "member_offsets" and parts[1].isdigit():
                offsets = school.setdefault("member_offsets", [])
                index = int(parts[1])
                while len(offsets) <= index:
                    offsets.append(0.0)
                offsets[index] = float(value)
        elif field.startswith("objective.duet."):
            name = field.split(".", 2)[2]
            self.doc.setdefault("objective", {}).setdefault("duet", {})[name] = value
        elif field.startswith("objective.companion.task.prerequisite_state."):
            device_id = field[len("objective.companion.task.prerequisite_state."):]
            prerequisites = self.doc.setdefault("objective", {}).setdefault("companion", {}).setdefault("task", {}).setdefault("prerequisites", [])
            requirement = next((entry for entry in prerequisites
                                if isinstance(entry, dict) and entry.get("id") == device_id), None)
            if requirement is not None:
                requirement["state"] = value
        elif field.startswith("light_network."):
            network = self.doc.setdefault("light_network", {
                "maxBounces": 0, "maxSegments": 64,
                "sources": [], "mirrors": [], "receivers": [], "obstacles": [],
            })
            name = field.split(".", 1)[1]
            if name in {"maxBounces", "maxSegments"}:
                network[name] = int(value)
            elif name in {"sources", "mirrors", "receivers", "obstacles"}:
                network[name] = value
        elif field.startswith("objective.steps.") and field != "objective.steps.add":
            parts = field.split(".")
            if len(parts) == 4 and parts[2].isdigit() and parts[3] in {"id", "state"}:
                steps = self.doc.setdefault("objective", {}).setdefault("steps", [])
                index = int(parts[2])
                if 0 <= index < len(steps) and isinstance(steps[index], dict):
                    steps[index][parts[3]] = value
        elif field == "objective.timeout_seconds":
            self.doc.setdefault("objective", {})["timeout_seconds"] = float(value)
        elif field == "objective.campaign_runtime.aligned_orientation":
            runtime = self.doc.setdefault("objective", {}).setdefault("campaign_runtime", {})
            runtime["aligned_orientation"] = int(value)
        elif field.startswith("objective.boss_station."):
            name = field.split(".", 2)[2]
            station = self.doc.setdefault("objective", {}).setdefault("boss_station", {})
            if name.startswith("safe_recovery_bounds."):
                index = int(name.rsplit(".", 1)[1])
                bounds = station.setdefault("safe_recovery_bounds", [0.0, 0.0, 0.0, 0.0])
                if isinstance(bounds, list) and 0 <= index < 4:
                    bounds[index] = float(value)
            else:
                station[name] = value
        elif field.startswith("objective.companion."):
            parts = field.split(".")[2:]
            companion = self.doc.setdefault("objective", {}).setdefault("companion", {})
            if parts[0] == "bounds" and len(parts) == 2:
                bounds = companion.setdefault("bounds", [
                    0.0, float(self.doc.get("width", 4800)),
                    0.0, float(self.doc.get("height", 840)),
                ])
                index = int(parts[1])
                if isinstance(bounds, list) and 0 <= index < 4:
                    bounds[index] = value
            elif parts[0] in {"start", "task"} and len(parts) == 2:
                companion.setdefault(parts[0], {})[parts[1]] = (
                    None if parts[1] == "device_id" and value == "none" else value
                )
            elif len(parts) == 1:
                companion[parts[0]] = value
        elif field == "objective.shade.interactions":
            self.doc.setdefault("objective", {}).setdefault("shade", {})["interactions"] = value
        elif field.startswith("breath_profile.") or field.startswith("pressure_profile."):
            profile_key, rest = field.split(".", 1)
            profile = self.doc.setdefault(profile_key, {})
            if rest.startswith("zone."):
                zone = profile.get("zone")
                component = rest.split(".", 1)[1]
                index = {"x": 0, "y": 1, "w": 2, "h": 3}.get(component)
                if index is not None and isinstance(zone, list) and len(zone) == 4:
                    zone[index] = value
            else:
                profile[rest] = value
        elif field.startswith("objective.acoustic_memory."):
            parts = field.split(".")[2:]
            memory = self.doc.setdefault("objective", {}).setdefault("acoustic_memory", {})
            if len(parts) == 1:
                memory[parts[0]] = value
            elif len(parts) == 2:
                section = memory.setdefault(parts[0], {})
                if not isinstance(section, dict):
                    section = {}
                    memory[parts[0]] = section
                section[parts[1]] = value
        elif field == "boss":
            self.doc["boss"] = None if value == "none" else {"id": value}
        else:
            self.doc[field] = value

    def _sequence_step_action(self, index: int, action: str) -> bool:
        objective = self.doc.get("objective", {})
        steps = objective.get("steps", []) if isinstance(objective, dict) else []
        if not isinstance(steps, list) or not 0 <= index < len(steps):
            return False
        destination = index
        if action == "up":
            destination = index - 1
        elif action == "down":
            destination = index + 1
        elif action == "remove":
            self.snapshot()
            steps.pop(index)
            self.dirty = True
            self.message = f"Removed sequence step {index + 1}"
            return True
        else:
            return False
        if not 0 <= destination < len(steps):
            return False
        self.snapshot()
        steps[index], steps[destination] = steps[destination], steps[index]
        self.dirty = True
        self.message = f"Moved sequence step to position {destination + 1}"
        return True

    def _inspector_step(self, field: str) -> float:
        if field in {"width", "height", "x", "y", "w", "h"}: return 10.0
        if field == "angle": return math.radians(5)
        if field == "scale": return 0.1
        return 1.0

    def _apply_inspector_value(self, field: str, value: object) -> None:
        previous_message = self.message
        if not self.selected and field.startswith("light_network."):
            name = field.split(".", 1)[1]
            if name in {"maxBounces", "maxSegments"}:
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    self.message = f"Light {name} must be an integer"
                    return
                limits = {"maxBounces": (0, 32), "maxSegments": (1, 128)}
                minimum, maximum = limits[name]
                if not minimum <= value <= maximum:
                    self.message = f"Light {name} must be from {minimum} to {maximum}"
                    return
            elif name in {"sources", "mirrors", "receivers", "obstacles"}:
                try:
                    parsed = value if isinstance(value, list) else json.loads(str(value))
                except (TypeError, json.JSONDecodeError):
                    self.message = f"Light {name} must be valid JSON"
                    return
                if not isinstance(parsed, list) or any(not isinstance(item, dict) for item in parsed):
                    self.message = f"Light {name} must be a JSON array of objects"
                    return
                value = parsed
            else:
                self.message = f"Unknown light network property: {name}"
                return
        if self.selected and self.selected[0] == "campaign_sequences" and field == "requires_device_id":
            if value in {"none", ""}:
                value = None
        if self.selected and self.selected[0] == "diver_plates" and field == "actor_index":
            value = {"any": None, "player 1": 0, "player 2": 1}.get(str(value), value)
        if self.selected and self.selected[0] == "diver_plates" and field == "required_dwell_seconds":
            try:
                value = float(value)
            except (TypeError, ValueError):
                self.message = "Diver plate dwell time must be numeric"
                return
        if not self.selected and field.startswith("objective.school."):
            name = field.split(".")[2:]
            try:
                if name == ["member_count"]:
                    value = int(value)
                elif name and name[0] in {"speed", "scatter_speed", "scatter_seconds", "reform_seconds", "call_radius", "follow_seconds"}:
                    value = float(value)
                elif len(name) == 2 and name[0] in {"bounds", "member_offsets"}:
                    value = float(value)
            except (TypeError, ValueError):
                self.message = "School profile values must be numeric"
                return
        if not self.selected and field == "objective.duet.min_players":
            try:
                value = int(value)
            except (TypeError, ValueError):
                self.message = "Duet minimum players must be 2"
                return
            if value != 2:
                self.message = "Duet minimum players must be 2"
                return
        if not self.selected and field.startswith("objective.companion.task.prerequisite_state.") and type(value) is not bool:
            try:
                numeric = float(value)
                value = int(numeric) if numeric.is_integer() else numeric
            except (TypeError, ValueError):
                self.message = "Companion prerequisite state must be boolean or numeric"
                return
        if not self.selected and field == "objective.campaign_runtime.aligned_orientation":
            try:
                value = int(value)
            except (TypeError, ValueError):
                self.message = "Aurora prism alignment must be an integer from 0 to 3"
                return
            if value not in range(4):
                self.message = "Aurora prism alignment must be an integer from 0 to 3"
                return
        if not self.selected and field == "objective.shade.interactions":
            try:
                parsed = value if isinstance(value, list) else json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = "Norn's Shade interactions must be valid JSON"
                return
            if not isinstance(parsed, list) or any(not isinstance(item, str) or not item.strip() for item in parsed):
                self.message = "Norn's Shade interactions must be an array of non-empty IDs"
                return
            value = parsed
        if not self.selected and field.startswith("objective.companion."):
            name = field.split(".")[2:]
            numeric_names = {
                "command_radius", "speed", "follow_distance", "recover_distance", "task_range",
            }
            if len(name) == 1 and name[0] in numeric_names:
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = f"Companion {name[0].replace('_', ' ')} must be numeric"
                    return
            elif len(name) == 2 and name[0] in {"start", "task"} and name[1] in {"x", "y"}:
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = f"Companion {name[0]} {name[1].upper()} must be numeric"
                    return
            elif len(name) == 2 and name[0] == "bounds" and name[1] in {"0", "1", "2", "3"}:
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = "Companion bounds must be numeric"
                    return
            elif len(name) == 2 and name[0] == "task" and name[1] == "device_id":
                value = None if value == "none" else str(value)
        if not self.selected and field in {"objective.steps.add", "objective.steps.insert"}:
            device_id = str(value)
            device_ids = {
                str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                if isinstance(device, dict) and isinstance(device.get("id"), str)
            }
            steps = self.doc.setdefault("objective", {}).setdefault("steps", [])
            if device_id not in device_ids:
                self.message = "Choose an existing puzzle device for the new sequence step"
                return
            if len(steps) >= 64:
                self.message = "A sequence can contain at most 64 steps"
                return
            self.snapshot()
            if field == "objective.steps.insert":
                insert_at = getattr(self, "sequence_insert_index", len(steps))
                insert_at = max(0, min(len(steps), int(insert_at)))
                steps.insert(insert_at, {"id": device_id, "state": True})
                self.message = f"Inserted sequence step {insert_at + 1}"
            else:
                steps.append({"id": device_id, "state": True})
                self.message = f"Added sequence step {len(steps)}"
            self.dirty = True
            return
        if not self.selected and field.startswith("objective.steps.") and field != "objective.steps.actions":
            parts = field.split(".")
            if len(parts) == 4 and parts[2].isdigit() and parts[3] == "state":
                steps = self.doc.get("objective", {}).get("steps", [])
                index = int(parts[2])
                if not isinstance(steps, list) or not 0 <= index < len(steps):
                    self.message = "Sequence step no longer exists"
                    return
                current = steps[index].get("state", True) if isinstance(steps[index], dict) else True
                if isinstance(current, bool):
                    value = bool(value)
                else:
                    try:
                        numeric = float(value)
                    except (TypeError, ValueError):
                        self.message = "Sequence target state must be boolean or numeric"
                        return
                    if not math.isfinite(numeric):
                        self.message = "Sequence target state must be finite"
                        return
                    value = int(numeric) if numeric.is_integer() else numeric
            elif len(parts) == 4 and parts[2].isdigit() and parts[3] == "id":
                value = str(value)
                device_ids = {
                    str(device.get("id")) for device in self.doc.get("puzzle_devices", [])
                    if isinstance(device, dict) and isinstance(device.get("id"), str)
                }
                if value not in device_ids:
                    self.message = "Sequence steps must reference an existing puzzle device"
                    return
        if not self.selected and field.startswith("objective.boss_station."):
            name = field.split(".", 2)[2]
            if name.startswith("safe_recovery_bounds."):
                try:
                    index = int(name.rsplit(".", 1)[1])
                    if index not in range(4):
                        raise ValueError
                    value = float(value)
                    if not math.isfinite(value):
                        raise ValueError
                except (TypeError, ValueError):
                    self.message = "Boss station safe-region bounds must be finite numbers"
                    return
            elif name in {
                "window_seconds", "cooldown_seconds", "x", "y", "radius",
                "min_safe_seconds", "min_boss_recovery_seconds",
            }:
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = f"Boss station {name.replace('_', ' ')} must be numeric"
                    return
                if not math.isfinite(value):
                    self.message = "Boss station numeric values must be finite"
                    return
                if name in {"radius", "window_seconds"} and value <= 0:
                    self.message = f"Boss station {name.replace('_', ' ')} must be positive"
                    return
                if name in {"cooldown_seconds", "min_safe_seconds", "min_boss_recovery_seconds"} and value < 0:
                    self.message = f"Boss station {name.replace('_', ' ')} cannot be negative"
                    return
            elif name in {"requires_complete", "requires_boss_recovery"}:
                value = bool(value)
            elif name == "active_state":
                if type(value) not in (bool, int):
                    try:
                        numeric = float(value)
                    except (TypeError, ValueError):
                        self.message = "Boss station active state must be boolean or integer"
                        return
                    if not math.isfinite(numeric) or not numeric.is_integer():
                        self.message = "Boss station active state must be a boolean or integer"
                        return
                    value = int(numeric)
            elif name == "device_id":
                value = None if value == "none" else str(value)
            elif name in {"trigger", "hint"}:
                value = str(value)
            else:
                self.message = f"Unknown boss-station property: {name}"
                return
        if not self.selected and (field.startswith("breath_profile.") or field.startswith("pressure_profile.")):
            profile_key, rest = field.split(".", 1)
            numeric_fields = {
                "max_air", "drain_per_second", "refill_per_second", "warning_at",
                "grace_seconds", "damage_interval_seconds", "max_exposure",
                "exposure_per_second", "recovery_per_second",
            }
            if rest in numeric_fields or rest.startswith("zone."):
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = f"{profile_key.replace('_', ' ').title()} values must be numeric"
                    return
        if not self.selected and field.startswith("objective.acoustic_memory."):
            parts = field.split(".")[2:]
            memory = self.doc.get("objective", {}).get("acoustic_memory")
            if not isinstance(memory, dict) or not parts:
                self.message = "Acoustic memory is not configured in this level"
                return
            name = parts[0]
            if len(parts) == 2 and name in {"bounds", "console"}:
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    self.message = f"Acoustic {name} values must be numeric"
                    return
            elif name == "required_surface_ids":
                try:
                    value = value if isinstance(value, list) else json.loads(str(value))
                except (TypeError, json.JSONDecodeError):
                    self.message = "Acoustic required surfaces must be a JSON array"
                    return
                if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                    self.message = "Acoustic required surfaces must be an array of IDs"
                    return
            elif name == "reveal_device_id":
                value = str(value)
            elif name in {
                "max_pulses", "max_echoes_per_pulse", "min_pulses",
                "replay_interval_seconds", "reveal_duration_seconds",
                "min_origin_separation",
            }:
                try:
                    value = int(value) if name in {
                        "max_pulses", "max_echoes_per_pulse", "min_pulses"
                    } else float(value)
                except (TypeError, ValueError):
                    self.message = f"Acoustic {name.replace('_', ' ')} must be numeric"
                    return
            else:
                self.message = f"Unknown acoustic-memory property: {name}"
                return
        # Imported authored devices are editable in place. The raw campaign
        # mechanics snapshot remains preserved independently for provenance.
        if self.selected and self.selected[0] == "movable_objects" and field in {"bounds", "stops", "field_response_tags"}:
            try:
                parsed = json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = f"{field} must be valid JSON"
                return
            if field == "bounds" and (not isinstance(parsed, list) or len(parsed) != 4):
                self.message = "Bounds must be [min_x,max_x,min_y,max_y]"
                return
            if field == "stops" and (not isinstance(parsed, list) or any(not isinstance(stop, list) or len(stop) != 2 for stop in parsed)):
                self.message = "Stops must be an array of [x,y] pairs"
                return
            if field == "field_response_tags" and (not isinstance(parsed, list) or any(not isinstance(tag, str) or not tag.strip() for tag in parsed)):
                self.message = "Field response tags must be an array of non-empty strings"
                return
            value = parsed
        if self.selected and self.selected[0] in geometry.PROFILE_ZONE_KEYS and field.startswith("zone."):
            try:
                value = float(value)
            except (TypeError, ValueError):
                self.message = "Profile zone values must be numeric"
                return
        if self.selected:
            key, _ = self.selected
            item = self._property_item()
            if isinstance(item, dict):
                if field == "direction" and key in {"pressure_emitters", "pressure_relays"}:
                    try:
                        parsed = value if isinstance(value, list) else json.loads(str(value))
                    except (TypeError, json.JSONDecodeError):
                        self.message = "Pressure direction must be a JSON [x,y] vector"
                        return
                    if not isinstance(parsed, list) or len(parsed) != 2 or any(
                        type(number) not in (int, float) or not math.isfinite(float(number)) for number in parsed
                    ):
                        self.message = "Pressure direction must be a finite [x,y] vector"
                        return
                    value = parsed
                elif field == "device_id" and key in {"shade_plates", "pressure_domes", "pressure_fields", "pressure_emitters"} and value == "none":
                    value = None
                elif isinstance(item.get(field), (int, float)) and not isinstance(item.get(field), bool):
                    try:
                        numeric = float(value)
                    except (TypeError, ValueError):
                        self.message = f"{field.replace('_', ' ').title()} must be numeric"
                        return
                    value = int(numeric) if isinstance(item.get(field), int) else numeric
        if self.selected and self.selected[0] == "kelp_fields" and field == "gate":
            try:
                parsed = value if value is None or isinstance(value, list) else json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = "Kelp gate must be valid JSON"
                return
            if parsed is not None and (
                not isinstance(parsed, list) or len(parsed) != 4
                or any(type(number) not in (int, float) or not math.isfinite(float(number)) for number in parsed)
                or parsed[2] <= 0 or parsed[3] <= 0
            ):
                self.message = "Kelp gate must be null or [x,y,width,height] with positive dimensions"
                return
            value = parsed
        if self.selected and self.selected[0] == "moving_platforms" and field in {"water", "current"}:
            try:
                parsed = json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = f"{field.title()} must be valid JSON"
                return
            if parsed is not None and not isinstance(parsed, dict):
                self.message = f"{field.title()} must be a JSON object or null"
                return
            value = parsed
        if self.selected and self.selected[0] == "current_zones" and field in {"requires", "exclusions"}:
            try:
                parsed = json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = f"{field.title()} must be valid JSON"
                return
            if field == "requires":
                valid = isinstance(parsed, list) and all(
                    isinstance(item, dict) and isinstance(item.get("id"), str)
                    and item.get("id") and type(item.get("state", True)) in (bool, int)
                    for item in parsed
                )
                if not valid:
                    self.message = 'Current dependencies must be an array of {"id","state"} objects'
                    return
            else:
                valid = isinstance(parsed, list) and all(
                    isinstance(item, list) and len(item) == 4
                    and all(type(number) in (int, float) and math.isfinite(float(number)) for number in item)
                    and item[2] > 0 and item[3] > 0 for item in parsed
                )
                if not valid:
                    self.message = "Current exclusions must be an array of [x,y,w,h] rectangles"
                    return
            value = parsed
        if self.selected and self.selected[0] == "movable_fields" and field in {"object_ids", "requires"}:
            try:
                parsed = json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = f"{'Object IDs' if field == 'object_ids' else 'Field activation dependencies'} must be a valid JSON array"
                return
            if field == "object_ids":
                if not isinstance(parsed, list) or any(not isinstance(item, str) or not item.strip() for item in parsed):
                    self.message = "Object IDs must be an array of non-empty strings"
                    return
            elif not isinstance(parsed, list) or any(
                not isinstance(item, dict)
                or not isinstance(item.get("id"), str) or not item["id"].strip()
                or type(item.get("state", True)) not in (bool, int)
                for item in parsed
            ):
                self.message = 'Field activation dependencies must be an array of {"id","state"} objects'
                return
            value = parsed
        if self.selected and self.selected[0] in {"puzzle_devices", "authored_puzzle_devices"} and field == "requires":
            try:
                parsed = json.loads(str(value))
            except (TypeError, json.JSONDecodeError):
                self.message = "Dependencies must be a valid JSON array"
                return
            if not isinstance(parsed, list) or any(not isinstance(entry, dict) for entry in parsed):
                self.message = "Dependencies must be a JSON array of objects"
                return
            value = parsed
        self.snapshot()
        self._set_inspector_value(field, value)
        if self.message == previous_message:
            self.message = f"Updated {field}"

    def _adjust_inspector_number(self, field: str, delta: float) -> None:
        row = next((item for item in self.inspector_rows if item["field"] == field), None)
        if row is None: return
        value = float(row["value"]) + delta
        if field in {"width", "height", "w", "h", "objective.count"}: value = max(10 if field != "objective.count" else 1, value)
        if field == "scale": value = max(0.1, min(5.0, value))
        if field == "angle": value = max(-math.pi, min(math.pi, value))
        if field == "width": value = min(20000, value)
        if field == "height": value = min(2000, value)
        if field in {"x", "y"}: value = max(0, value)
        cast_value = int(round(value)) if isinstance(row["value"], int) else value
        self._apply_inspector_value(field, cast_value)

    def _open_inspector_popup(
        self, field: str, options: tuple[str, ...], kind: str, *,
        anchor_field: str | None = None,
    ) -> None:
        value = next((row["value"] for row in self.inspector_rows if row["field"] == field), None)
        self.inspector_popup = {"field": field, "options": options, "kind": kind,
                                "index": options.index(str(value)) if str(value) in options else 0, "scroll": 0}
        row = next((
            item for item in self.inspector_rows
            if item["field"] == (anchor_field or field)
        ), None)
        if row:
            control = row["control"]
            self.inspector_popup_rect = pygame.Rect(control.x, control.bottom+2, max(120, control.width), min(180, max(1, len(options))*23+8))
        else:
            self.inspector_popup_rect = None

    def _choose_inspector_popup(self, index: int) -> None:
        if not self.inspector_popup: return
        options = self.inspector_popup["options"]
        if 0 <= index < len(options):
            if self.inspector_popup["kind"] == "refs":
                self._toggle_reference_option(self.inspector_popup["field"], options[index])
            else:
                self._apply_inspector_value(self.inspector_popup["field"], options[index])
        self.inspector_popup = None
        self.inspector_popup_rect = None

    def _handle_inspector_click(self, pos: tuple[int, int]) -> bool:
        if self.inspector_popup and self.inspector_popup_rect:
            rect = self.inspector_popup_rect
            if rect.collidepoint(pos):
                if self.inspector_popup["kind"] == "color":
                    col = max(1, rect.width//26)
                    index = ((pos[1]-rect.y-4)//24)*col + (pos[0]-rect.x-4)//24
                else:
                    index = self.inspector_popup.get("scroll", 0) + (pos[1]-rect.y-4)//23
                self._choose_inspector_popup(index)
                return True
            self.inspector_popup = None
            self.inspector_popup_rect = None
        for index, row in enumerate(self.inspector_rows):
            if row["rect"].collidepoint(pos):
                self.inspector_focus_index = index
                field, kind = row["field"], row["kind"]
                if kind == "bool":
                    self._apply_inspector_value(field, not bool(row["value"]))
                elif kind == "enum":
                    self._open_inspector_popup(field, row["options"], kind)
                elif kind == "refs":
                    self._open_inspector_popup(field, row["options"], kind)
                elif kind == "color":
                    self._open_inspector_popup(field, ("#0b7189", "#43c6ac", "#a94f54", "#ffb36b", "#ff6f91", "#ffe0a8", "#ffffff", "#202b3c", "#4d7894", "#70b59a", "#c77d5d", "#8c75b8"), "color")
                elif kind == "sequence_add":
                    if row["options"]:
                        self._open_inspector_popup(field, row["options"], "enum")
                    else:
                        self.message = "Add a puzzle device before adding a sequence step"
                elif kind == "sequence_actions":
                    action = next((name for name, rect in row.get("actions", {}).items()
                                   if rect.collidepoint(pos)), None)
                    if action == "insert":
                        if not row["options"]:
                            self.message = "Add a puzzle device before inserting a sequence step"
                        else:
                            self.sequence_insert_index = min(
                                len(self.doc.get("objective", {}).get("steps", [])),
                                int(row["value"]) + 1,
                            )
                            self._open_inspector_popup(
                                "objective.steps.insert", row["options"], "enum",
                                anchor_field=row["field"],
                            )
                    elif action:
                        self._sequence_step_action(int(row["value"]), action)
                elif kind == "number":
                    if row["minus"].collidepoint(pos): self._adjust_inspector_number(field, -self._inspector_step(field))
                    elif row["plus"].collidepoint(pos): self._adjust_inspector_number(field, self._inspector_step(field))
                    else:
                        self.inspector_drag = (field, pos[0], float(row["value"]))
                        self.inspector_drag_snapshotted = False
                else:
                    self.dialog = "property" if self.selected else "level"
                    self.dialog_text = f"{field}={row['value']}"
                return True
        return False

    def _activate_inspector_focus(self) -> None:
        row = next((item for item in self.inspector_rows if item["index"] == self.inspector_focus_index), None)
        if row is None: return
        if row["kind"] == "bool": self._apply_inspector_value(row["field"], not bool(row["value"]))
        elif row["kind"] == "sequence_actions":
            self.message = "Use Up/Down to reorder, Insert to add after this step, or Delete to remove it"
        elif row["kind"] == "sequence_add":
            if row["options"]:
                self._open_inspector_popup(row["field"], row["options"], "enum")
            else:
                self.message = "Add a puzzle device before adding a sequence step"
        elif row["kind"] in {"enum", "color", "refs"}:
            options = row["options"] if row["kind"] in {"enum", "refs"} else ("#0b7189", "#43c6ac", "#a94f54", "#ffb36b", "#ff6f91", "#ffe0a8", "#ffffff", "#202b3c", "#4d7894", "#70b59a", "#c77d5d", "#8c75b8")
            self._open_inspector_popup(row["field"], options, row["kind"])
        elif row["kind"] == "number":
            self.dialog = "property" if self.selected else "level"
            self.dialog_text = f"{row['field']}={row['value']}"
        else:
            self.dialog = "property" if self.selected else "level"
            self.dialog_text = f"{row['field']}={row['value']}"

    def _move_inspector_focus(self, delta: int) -> None:
        specs = self._inspector_specs()
        if not specs: self.inspector_focus_index = None; return
        if self.inspector_focus_index is None:
            self.inspector_focus_index = 0
        else:
            self.inspector_focus_index = (self.inspector_focus_index+delta) % len(specs)
        visible_height = max(0, self.screen.get_height()-330-158)
        top = self.inspector_focus_index*24
        if top < self.inspector_scroll: self.inspector_scroll = top
        elif top+24 > self.inspector_scroll+visible_height: self.inspector_scroll = max(0,top+24-visible_height)

    def reorder_draw_order(self, key: str, source_index: int, destination_index: int) -> None:
        if not isinstance(self.doc.get(key), list): return
        items = self.doc.get(key, [])
        if not (0 <= source_index < len(items) and 0 <= destination_index < len(items)) or source_index == destination_index: return
        self.snapshot()
        item = items.pop(source_index)
        if source_index < destination_index: destination_index -= 1
        destination_index = max(0,min(destination_index,len(items)))
        items.insert(destination_index, item)
        self.selected = (key, destination_index)
        self.selected_items = {self.selected}
        self.message = f"Reordered {key[:-1]} draw order"

    def _layer_items(self) -> list[tuple[str, int, dict]]:
        return [(key, index, obj) for key in ("platforms", "hazards", "decorations", "enemies", "collectibles")
                for index, obj in enumerate(self.doc.get(key, []))]

    def _move_layer_focus(self, delta: int) -> bool:
        items = self._layer_items()
        if not items:
            self.layer_focus_index = None
            self.layer_scroll = 0
            return False
        current = self.layer_focus_index
        self.layer_focus_index = 0 if current is None else (current + delta) % len(items)
        visible = max(1, (min(300, self.screen.get_height()-STATUS-120)-40)//24)
        if self.layer_focus_index < self.layer_scroll:
            self.layer_scroll = self.layer_focus_index
        elif self.layer_focus_index >= self.layer_scroll + visible:
            self.layer_scroll = self.layer_focus_index - visible + 1
        return True

    def _activate_layer_focus(self) -> bool:
        items = self._layer_items()
        if self.layer_focus_index is None or not 0 <= self.layer_focus_index < len(items):
            return False
        key, index, _ = items[self.layer_focus_index]
        self.selected = (key, index)
        self.selected_items = {self.selected}
        self.message = f"Selected {key[:-1]} from draw order"
        return True

    def _draw_layer_panel(self, sw: int, sh: int) -> None:
        self.layer_rows = []
        if not self.layer_panel_open: return
        rect = pygame.Rect(sw-INSPECTOR-210, 100, 200, min(300, sh-STATUS-120))
        pygame.draw.rect(self.screen, (18,30,47), rect, border_radius=6)
        pygame.draw.rect(self.screen, (128,191,205), rect, 1, border_radius=6)
        self.screen.blit(self.small.render("Draw order · ↑/↓ focus · Enter select · Esc close",True,(245,248,250)),(rect.x+8,rect.y+8))
        items = self._layer_items()
        visible = max(1,(rect.height-40)//24)
        self.layer_scroll = max(0,min(self.layer_scroll,max(0,len(items)-visible)))
        for row_index,(key,index,obj) in enumerate(items[self.layer_scroll:self.layer_scroll+visible]):
            y = rect.y+32+row_index*24
            row = pygame.Rect(rect.x+6,y,rect.width-12,22)
            absolute_index = self.layer_scroll + row_index
            if self.selected == (key,index): pygame.draw.rect(self.screen,(54,105,130),row,border_radius=3)
            elif self.layer_drag == (key,index): pygame.draw.rect(self.screen,(79,115,93),row,border_radius=3)
            if self.layer_focus_index == absolute_index:
                pygame.draw.rect(self.screen,(255,220,135),row,2,border_radius=3)
            label = str(obj.get("id",obj.get("kind",obj.get("type",key[:-1]))))
            self.screen.blit(self.small.render(f"{key[:-1]} · {label}"[:25],True,(225,233,238)),(row.x+5,row.y+4))
            self.layer_rows.append((row,key,index))
            if self.layer_drop_index == row_index and self.layer_drag:
                pygame.draw.line(self.screen,(255,220,135),(row.x,row.y),(row.right,row.y),2)
        if not items: self.screen.blit(self.small.render("No drawable objects",True,(190,205,215)),(rect.x+8,rect.y+40))

    def _draw_inspector(self, sw: int, sh: int) -> None:
        x = sw - INSPECTOR + 14
        self.boss_fix_rect = None
        self.inspector_rows = []
        self.screen.blit(self.font.render("Properties", True, (240, 244, 247)), (x, 56))
        self.screen.blit(self.small.render(self.doc.get("name", "Untitled"), True, (191, 213, 226)), (x, 84))
        self.screen.blit(self.small.render(f"World: {self._required_doc_value('width')} × {self._required_doc_value('height')}", True, (191, 213, 226)), (x, 104))
        if self.selected and self.selected[0] == "authored_puzzle_devices":
            badge = self.small.render("PRESERVED · READ ONLY  |  Ctrl+E: convert simple device", True, (255, 205, 125))
            self.screen.blit(badge, (x, 132))
        if len(self.selected_items) > 1:
            self.screen.blit(self.small.render(f"{len(self.selected_items)} objects selected", True, (255, 220, 135)), (x, 132))
            actions = (("Align L", "left"), ("Align R", "right"), ("Align T", "top"),
                       ("Align B", "bottom"), ("Center X", "center-x"), ("Center Y", "center-y"),
                       ("Dist X", "dist-x"), ("Dist Y", "dist-y"))
            for index, (label, action) in enumerate(actions):
                row, col = divmod(index, 2)
                rect = pygame.Rect(x + col*108, 158 + row*30, 100, 24)
                pygame.draw.rect(self.screen, (49, 83, 105), rect, border_radius=4)
                self.screen.blit(self.small.render(label, True, (245, 248, 250)), (rect.x+8, rect.y+5))
        else:
            if self.selected:
                key, index = self.selected
                self.screen.blit(self.small.render(f"Selected: {key} {index+1}", True, (255, 220, 135)), (x, 132))
            else:
                self.screen.blit(self.small.render("Level properties · Ctrl+L", True, (255, 220, 135)), (x, 132))
            specs = self._inspector_specs()
            row_height = 24
            clip_rect = pygame.Rect(x, 158, INSPECTOR-28, max(0, sh-330-158))
            old_clip = self.screen.get_clip()
            self.screen.set_clip(clip_rect)
            for n, (field, label, value, kind, options) in enumerate(specs):
                y = 158+n*row_height-self.inspector_scroll
                if y < 158-row_height or y > sh-330: continue
                rect = pygame.Rect(x, y, INSPECTOR-28, 22)
                control = pygame.Rect(x+94, y+2, INSPECTOR-28-98, 18)
                selected = self.inspector_focus_index == n
                pygame.draw.rect(self.screen, (44, 66, 84) if selected else (38, 55, 73), rect, border_radius=3)
                if selected:
                    pygame.draw.rect(self.screen, (255, 220, 135), rect, 2, border_radius=3)
                self.screen.blit(self.small.render(label[:13], True, (210, 221, 229)), (x+5, y+4))
                minus = pygame.Rect(control.x, control.y, 18, 18)
                plus = pygame.Rect(control.right-18, control.y, 18, 18)
                action_rects = {}
                if kind == "number":
                    pygame.draw.rect(self.screen, (62, 91, 112), minus, border_radius=3)
                    pygame.draw.rect(self.screen, (62, 91, 112), plus, border_radius=3)
                    self.screen.blit(self.small.render("−", True, (245,245,245)), (minus.x+5, minus.y+2))
                    self.screen.blit(self.small.render("+", True, (245,245,245)), (plus.x+5, plus.y+2))
                    text = f"{value:.2f}" if isinstance(value, float) else str(value)
                    self.screen.blit(self.small.render(text[:8], True, (250, 230, 170)), (minus.right+5, control.y+2))
                elif kind == "bool":
                    box = pygame.Rect(control.x+3, control.y+2, 14, 14)
                    pygame.draw.rect(self.screen, (225, 230, 232), box, 1, border_radius=2)
                    if value: pygame.draw.line(self.screen, (130, 225, 175), box.topleft, box.bottomright, 2)
                    self.screen.blit(self.small.render("On" if value else "Off", True, (235,240,245)), (box.right+7, control.y+2))
                elif kind == "enum":
                    pygame.draw.rect(self.screen, (54, 82, 103), control, border_radius=3)
                    self.screen.blit(self.small.render(str(value)[:12], True, (245, 235, 190)), (control.x+5, control.y+2))
                    self.screen.blit(self.small.render("▾", True, (220,230,240)), (control.right-14, control.y+1))
                elif kind == "color":
                    colour_rect = pygame.Rect(control.x+3, control.y+2, 24, 14)
                    try: pygame.draw.rect(self.screen, pygame.Color(str(value)), colour_rect)
                    except ValueError: pygame.draw.rect(self.screen, (120,120,120), colour_rect)
                    pygame.draw.rect(self.screen, (220,230,235), colour_rect, 1)
                    self.screen.blit(self.small.render(str(value)[:9], True, (235,240,245)), (colour_rect.right+5, control.y+2))
                elif kind == "sequence_actions":
                    action_rects = {}
                    button_width = min(38, max(25, (control.width - 9) // 4))
                    total_width = button_width * 4 + 9
                    action_x = control.right - total_width
                    for action, glyph in (("up", "↑"), ("down", "↓"), ("insert", "+"), ("remove", "×")):
                        action_rect = pygame.Rect(action_x, control.y, button_width, 18)
                        pygame.draw.rect(
                            self.screen, (132, 67, 69) if action == "remove" else (62, 91, 112),
                            action_rect, border_radius=3,
                        )
                        glyph_surface = self.small.render(glyph, True, (248, 248, 248))
                        self.screen.blit(glyph_surface, glyph_surface.get_rect(center=action_rect.center))
                        action_rects[action] = action_rect
                        action_x += button_width + 3
                elif kind == "sequence_add":
                    action_rects = {}
                    pygame.draw.rect(self.screen, (46, 104, 91), control, border_radius=3)
                    self.screen.blit(self.small.render("＋ Add step", True, (225, 250, 237)),
                                     (control.x+6, control.y+2))
                elif kind == "collection_add":
                    action_rects = {}
                    pygame.draw.rect(self.screen, (46, 104, 91), control, border_radius=3)
                    self.screen.blit(self.small.render("＋ Add", True, (225, 250, 237)),
                                     (control.x+6, control.y+2))
                elif kind == "collection_actions":
                    action_rects = {}
                    button_width = min(42, max(28, (control.width - 6) // 3))
                    total_width = button_width * 3 + 6
                    action_x = control.right - total_width
                    for action, glyph in (("up", "↑"), ("down", "↓"), ("remove", "×")):
                        action_rect = pygame.Rect(action_x, control.y, button_width, 18)
                        pygame.draw.rect(
                            self.screen, (132, 67, 69) if action == "remove" else (62, 91, 112),
                            action_rect, border_radius=3,
                        )
                        glyph_surface = self.small.render(glyph, True, (248, 248, 248))
                        self.screen.blit(glyph_surface, glyph_surface.get_rect(center=action_rect.center))
                        action_rects[action] = action_rect
                        action_x += button_width + 3
                else:
                    action_rects = {}
                    pygame.draw.rect(self.screen, (54, 82, 103), control, border_radius=3)
                    self.screen.blit(self.small.render(str(value)[:13], True, (245, 235, 190)), (control.x+5, control.y+2))
                self.inspector_rows.append({"rect": rect, "control": control, "minus": minus,
                                            "plus": plus, "field": field, "label": label,
                                            "kind": kind, "options": options, "value": value,
                                            "actions": action_rects,
                                            "index": n})
                if selected:
                    pygame.draw.rect(self.screen, (255, 220, 135), rect, 1, border_radius=3)
            self.screen.set_clip(old_clip)
        if self.validation_visible:
            issues = validate_level(self.doc)
            y = max(450, sh - 270)
            self.screen.blit(self.font.render("Validation", True, (240, 244, 247)), (x, y))
            self.validation_fix_rect = None
            self.validation_fix_action = None
            start_problem = any(issue.severity == "error" and issue.object_id == "start"
                                and "supports the start position" in issue.message for issue in issues)
            selected_enemies = self.doc.get("enemies", [])
            enemy_problem = (
                self.selected is not None and self.selected[0] == "enemies"
                and 0 <= self.selected[1] < len(selected_enemies)
                and any(issue.severity == "error" and issue.object_id == selected_enemies[self.selected[1]].get("id")
                        and "references missing platform" in issue.message for issue in issues)
            )
            if start_problem or enemy_problem:
                self.validation_fix_rect = pygame.Rect(x+116, y-2, 112, 22)
                self.validation_fix_action = "start" if start_problem else "enemy"
                pygame.draw.rect(self.screen, (62, 112, 101), self.validation_fix_rect, border_radius=4)
                caption = "Fix start" if start_problem else "Attach enemy"
                self.screen.blit(self.small.render(caption, True, (250, 250, 245)),
                                 (self.validation_fix_rect.x+6, self.validation_fix_rect.y+5))
            if self.doc.get("boss") and any(
                issue.severity == "error" and (
                    "boss arena rule" in issue.message or "last non-one-way arena platform" in issue.message
                ) for issue in issues
            ):
                self.boss_fix_rect = pygame.Rect(x+116, y-2, 112, 22)
                pygame.draw.rect(self.screen, (62, 112, 101), self.boss_fix_rect, border_radius=4)
                self.screen.blit(self.small.render("Fix boss arena", True, (250, 250, 245)),
                                 (self.boss_fix_rect.x+6, self.boss_fix_rect.y+5))
            for i, issue in enumerate(visible_issues(issues)):
                colour = (255, 150, 150) if issue_is_error(issue) else (255, 220, 135)
                self.screen.blit(self.small.render(issue_label(issue), True, colour), (x, y+25+i*18))
        if self.inspector_popup and self.inspector_popup_rect:
            rect = self.inspector_popup_rect
            pygame.draw.rect(self.screen, (17, 29, 43), rect, border_radius=4)
            pygame.draw.rect(self.screen, (128, 191, 205), rect, 1, border_radius=4)
            if self.inspector_popup["kind"] == "color":
                for i, colour in enumerate(self.inspector_popup["options"]):
                    col, row = i%4, i//4
                    swatch = pygame.Rect(rect.x+6+col*28, rect.y+6+row*24, 22, 18)
                    pygame.draw.rect(self.screen, pygame.Color(colour), swatch)
                    if i == self.inspector_popup["index"]: pygame.draw.rect(self.screen, (255,255,255), swatch, 2)
            else:
                options = self.inspector_popup["options"]
                visible = max(1, (rect.height-8)//23)
                scroll = self.inspector_popup.get("scroll", 0)
                selected_refs: set[str] = set()
                if self.inspector_popup["kind"] == "refs":
                    field = self.inspector_popup["field"]
                    if not self.selected and field == "objective.shade.interactions":
                        current_values = self.doc.get("objective", {}).get("shade", {}).get("interactions", [])
                        selected_refs = {str(value) for value in current_values if isinstance(value, str)}
                    elif not self.selected and field == "objective.acoustic_memory.required_surface_ids":
                        current_values = self.doc.get("objective", {}).get("acoustic_memory", {}).get("required_surface_ids", [])
                        selected_refs = {str(value) for value in current_values if isinstance(value, str)}
                    elif self.selected:
                        current_item = self._property_item()
                        current_values = current_item.get(field, []) if isinstance(current_item, dict) else []
                        if field in {"object_ids", "interactions", "required_surface_ids"}:
                            selected_refs = {str(value) for value in current_values if isinstance(value, str)}
                        else:
                            selected_refs = {str(value.get("id")) for value in current_values
                                             if isinstance(value, dict) and value.get("id")}
                for i, option in enumerate(options[scroll:scroll+visible]):
                    row_y = rect.y+4+i*23
                    if scroll+i == self.inspector_popup["index"]:
                        pygame.draw.rect(self.screen, (54,105,130), (rect.x+3,row_y,rect.width-6,22), border_radius=3)
                    prefix = "✓ " if option in selected_refs else "  "
                    self.screen.blit(self.small.render((prefix + str(option))[:20], True, (242,247,250)), (rect.x+8,row_y+4))

    def reorder_selection(self, direction: str) -> bool:
        """Reorder selected objects within their own draw-order collections."""
        targets = set(self.selected_items) or ({self.selected} if self.selected else set())
        grouped: dict[str, set[int]] = {}
        for key, index in targets:
            if isinstance(self.doc.get(key), list) and 0 <= index < len(self.doc.get(key, [])):
                grouped.setdefault(key, set()).add(index)
        if not grouped or direction not in {"front", "back", "forward", "backward"}:
            return False

        changes: dict[str, tuple[list[dict], set[int]]] = {}
        changed = False
        for key, indices in grouped.items():
            items = self.doc.get(key, [])
            reordered_items = list(items)
            selected_indices = set(indices)
            if direction in {"front", "back"}:
                moving = [items[index] for index in sorted(indices)]
                remaining = [item for index, item in enumerate(items) if index not in indices]
                if direction == "front":
                    reordered_items = remaining + moving
                    new_indices = set(range(len(remaining), len(items)))
                else:
                    reordered_items = moving + remaining
                    new_indices = set(range(len(moving)))
            elif direction == "forward":
                for index in range(len(reordered_items)-2, -1, -1):
                    if index in selected_indices and index+1 not in selected_indices:
                        reordered_items[index], reordered_items[index+1] = reordered_items[index+1], reordered_items[index]
                        selected_indices.remove(index)
                        selected_indices.add(index+1)
                new_indices = selected_indices
            else:
                for index in range(1, len(reordered_items)):
                    if index in selected_indices and index-1 not in selected_indices:
                        reordered_items[index], reordered_items[index-1] = reordered_items[index-1], reordered_items[index]
                        selected_indices.remove(index)
                        selected_indices.add(index-1)
                new_indices = selected_indices

            changed = changed or any(before is not after for before, after in zip(items, reordered_items))
            changes[key] = (reordered_items, new_indices)

        if not changed:
            return False
        self.snapshot()
        reordered: set[tuple[str, int]] = set()
        for key, (items, indices) in changes.items():
            self.doc.setdefault(key, [])[:] = items
            reordered.update((key, index) for index in indices)
        self.selected_items = reordered
        self.selected = min(reordered) if reordered else None
        self.message = {
            "front": "Moved selection to front",
            "back": "Moved selection to back",
            "forward": "Moved selection forward",
            "backward": "Moved selection backward",
        }[direction]
        return True
