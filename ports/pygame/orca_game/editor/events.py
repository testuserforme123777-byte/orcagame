"""Keyboard and pointer event routing for the standalone editor."""
from __future__ import annotations

from .shared import *  # noqa: F401,F403


class EditorEventMixin:
    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            mods = getattr(event, "mod", 0)
            if mods & pygame.KMOD_CTRL and mods & pygame.KMOD_ALT and event.key == pygame.K_n:
                self.set_narration_enabled(not self.narration_enabled)
                return
        if (event.type == pygame.MOUSEBUTTONDOWN and getattr(event, "button", 0) == 1
                and self.screen is not None
                and event.pos[0] < self.screen.get_width() - INSPECTOR):
            self.inspector_focus_index = None
        before = self._editor_focus_announcement()
        self._handle_event(event)
        after = self._editor_focus_announcement()
        if after != before:
            self._announce_editor_focus()

    def _handle_event(self, event: pygame.event.Event) -> None:
        errors = self._document_errors()
        if errors and event.type == pygame.QUIT:
            self.running = False
            return
        if event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
            if self.space_pan_held:
                self.drag_start = None
            self.space_pan_held = False
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and not self.dialog:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            on_canvas = SIDEBAR <= mouse_x < self.screen.get_width() - INSPECTOR and mouse_y >= 42
            if on_canvas and not self.palette_search_focus and self.inspector_focus_index is None:
                self.space_pan_held = True
                return
        if event.type == pygame.QUIT:
            if self.dirty: self._request_action("quit")
            else: self.running = False
        elif self.dialog and event.type == pygame.KEYDOWN:
            if self.dialog == "delete_references":
                if event.key == pygame.K_d:
                    targets = set(self.pending_delete_targets)
                    self.pending_delete_targets.clear()
                    self.pending_delete_dependents.clear()
                    self.dialog = ""
                    self._delete_selection_now(targets, detach=True)
                elif event.key in (pygame.K_c, pygame.K_ESCAPE):
                    self.pending_delete_targets.clear()
                    self.pending_delete_dependents.clear()
                    self.dialog = ""
                return
            if self.dialog == "unsaved":
                if event.key == pygame.K_s: self._resolve_unsaved("s")
                elif event.key == pygame.K_d: self._resolve_unsaved("d")
                elif event.key in (pygame.K_c, pygame.K_ESCAPE): self._resolve_unsaved("c")
                return
            if self.dialog == "open" and event.key == pygame.K_F2 and self.browser_entries:
                self.dialog = "rename"
                self.dialog_text = self.browser_entries[self.browser_index]
                return
            if self.dialog == "open" and event.key == pygame.K_DELETE and self.browser_entries:
                self.dialog = "delete_confirm"
                self.dialog_text = "no"
                return
            if self.dialog == "recover" and event.key == pygame.K_DELETE and self.recovery_candidates:
                self.dialog = "recovery_delete_confirm"
                self.dialog_text = "no"
                return
            if self.dialog == "recover" and event.key == pygame.K_c:
                self.dialog = "recovery_cleanup_confirm"
                self.dialog_text = "no"
                return
            if self.dialog == "import" and event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                delta = -1 if event.key in (pygame.K_UP, pygame.K_LEFT) else 1
                self.import_index = (self.import_index + delta) % 21
            elif self.dialog in {"property_text", "level_text"} and self._dialog_key(event):
                return
            elif event.key == pygame.K_ESCAPE:
                self.dialog = ""
                self.dialog_field = ""
                self.dialog_anchor = None
                pygame.key.stop_text_input()
                if self.save_then_continue: self.save_then_continue = False; self.pending_action = None
            elif event.mod & pygame.KMOD_CTRL and event.key == pygame.K_a: self.dialog_text = ""
            elif self.dialog == "open" and event.key in (pygame.K_UP, pygame.K_DOWN):
                if self.browser_entries:
                    delta = -1 if event.key == pygame.K_UP else 1
                    self.browser_index = (self.browser_index + delta) % len(self.browser_entries)
                    self.browser_scroll = max(0,min(self.browser_scroll,self.browser_index))
                    if self.browser_index >= self.browser_scroll+10: self.browser_scroll = self.browser_index-9
            elif self.dialog == "recover" and event.key in (pygame.K_UP, pygame.K_DOWN):
                if self.recovery_candidates:
                    delta = -1 if event.key == pygame.K_UP else 1
                    self.recovery_index = (self.recovery_index + delta) % len(self.recovery_candidates)
            elif event.key == pygame.K_RETURN: self.finish_dialog()
            elif event.key == pygame.K_BACKSPACE: self.dialog_text = self.dialog_text[:-1]
            elif event.unicode and event.unicode.isprintable() and self.dialog not in {"property_text", "level_text"}:
                self.dialog_text += event.unicode
                self.dialog_cursor = len(self.dialog_text)
            return
        elif event.type == pygame.TEXTINPUT and self.dialog in {"property_text", "level_text"}:
            self._dialog_insert_text(event.text)
            return
        elif event.type == pygame.TEXTINPUT and self.palette_search_focus:
            self.palette_search += event.text
            entries = self.filtered_palette()
            self.palette_focus_tool = entries[0][1] if entries else None
            return
        elif event.type == pygame.KEYDOWN:
            mods = getattr(event, "mod", pygame.key.get_mods())
            if self.inspector_popup:
                options = self.inspector_popup["options"]
                if event.key == pygame.K_ESCAPE:
                    self.inspector_popup = None; self.inspector_popup_rect = None
                elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                    delta = -1 if event.key in (pygame.K_UP, pygame.K_LEFT) else 1
                    self.inspector_popup["index"] = (self.inspector_popup["index"]+delta) % max(1,len(options))
                    if self.inspector_popup["kind"] in {"enum", "refs"}:
                        visible = max(1,(self.inspector_popup_rect.height-8)//23)
                        index = self.inspector_popup["index"]
                        scroll = self.inspector_popup.get("scroll",0)
                        if index < scroll: self.inspector_popup["scroll"] = index
                        elif index >= scroll+visible: self.inspector_popup["scroll"] = index-visible+1
                elif event.key == pygame.K_RETURN: self._choose_inspector_popup(self.inspector_popup["index"])
                return
            if mods & pygame.KMOD_CTRL and event.key == pygame.K_TAB:
                self._move_inspector_focus(-1 if mods & pygame.KMOD_SHIFT else 1)
                return
            if self.inspector_focus_index is not None:
                row = next((item for item in self.inspector_rows if item["index"] == self.inspector_focus_index), None)
                if event.key == pygame.K_ESCAPE: self.inspector_focus_index = None; return
                if event.key == pygame.K_TAB:
                    self._move_inspector_focus(-1 if mods & pygame.KMOD_SHIFT else 1); return
                if row and row["kind"] in {"sequence_actions", "collection_actions"}:
                    step_index = int(row["value"])
                    if row["kind"] == "collection_actions":
                        if event.key in (pygame.K_LEFT, pygame.K_UP):
                            self._ep7_item_action(row["field"], step_index, "up")
                        elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                            self._ep7_item_action(row["field"], step_index, "down")
                        elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                            self._ep7_item_action(row["field"], step_index, "remove")
                    else:
                        if event.key in (pygame.K_LEFT, pygame.K_UP):
                            self._sequence_step_action(step_index, "up")
                        elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                            self._sequence_step_action(step_index, "down")
                        elif event.key in (pygame.K_DELETE, pygame.K_BACKSPACE):
                            self._sequence_step_action(step_index, "remove")
                        elif event.key == pygame.K_INSERT:
                            self.sequence_insert_index = min(
                                len(self.doc.get("objective", {}).get("steps", [])),
                                step_index + 1,
                            )
                            if row["options"]:
                                self._open_inspector_popup(
                                    "objective.steps.insert", row["options"], "enum",
                                    anchor_field=row["field"],
                                )
                            else:
                                self.message = "Add a puzzle device before inserting a sequence step"
                    return
                if row and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    delta = -1 if event.key == pygame.K_LEFT else 1
                    if row["kind"] == "number": self._adjust_inspector_number(row["field"],delta*self._inspector_step(row["field"]))
                    elif row["kind"] == "enum" and row["options"]:
                        current = str(row["value"]); index = row["options"].index(current) if current in row["options"] else 0
                        self._apply_inspector_value(row["field"],row["options"][(index+delta)%len(row["options"])])
                    return
                if row and event.key == pygame.K_SPACE and row["kind"] == "bool":
                    self._apply_inspector_value(row["field"],not bool(row["value"])); return
                if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    self._activate_inspector_focus(); return
            if self.context_open:
                if event.key == pygame.K_ESCAPE: self.context_open = False
                elif event.key in (pygame.K_UP, pygame.K_DOWN): self.context_index = (self.context_index + (-1 if event.key == pygame.K_UP else 1)) % len(self._context_actions())
                elif event.key == pygame.K_RETURN: self._activate_context_item(self.context_index)
                return
            if self.menu_open:
                items = self._menu_definitions()[self.menu_open]
                if event.key == pygame.K_ESCAPE: self.menu_open = None
                elif event.key in (pygame.K_UP, pygame.K_DOWN): self.menu_index = (self.menu_index + (-1 if event.key == pygame.K_UP else 1)) % len(items)
                elif event.key == pygame.K_RETURN: self._activate_menu_item(items[self.menu_index][1])
                return
            if self.layer_panel_open:
                if event.key == pygame.K_ESCAPE:
                    self.layer_panel_open = False
                    self.layer_focus_index = None
                    return
                if event.key in (pygame.K_UP, pygame.K_DOWN):
                    self._move_layer_focus(-1 if event.key == pygame.K_UP else 1)
                    return
                if event.key == pygame.K_RETURN:
                    self._activate_layer_focus()
                    return
            if event.key == pygame.K_F10:
                self.menu_open = "File" if self.menu_open is None else None
                self.menu_index = 0
                return
            if mods & pygame.KMOD_ALT:
                menu_key = {pygame.K_f: "File", pygame.K_e: "Edit", pygame.K_v: "View", pygame.K_l: "Level", pygame.K_p: "Play", pygame.K_h: "Help"}.get(event.key)
                if menu_key:
                    self.menu_open = menu_key
                    self.menu_index = 0
                    return
            if self.palette_search_focus:
                if event.key == pygame.K_ESCAPE:
                    self.palette_search_focus = False
                    pygame.key.stop_text_input()
                elif event.key == pygame.K_RETURN:
                    entries = self.filtered_palette()
                    if entries:
                        self.tool = entries[0][1]
                        self.palette_focus_tool = self.tool
                    self.palette_search_focus = False
                    pygame.key.stop_text_input()
                elif event.mod & pygame.KMOD_CTRL and event.key == pygame.K_a: self.palette_search = ""
                elif event.key == pygame.K_BACKSPACE: self.palette_search = self.palette_search[:-1]
                return
            if mods & pygame.KMOD_CTRL and event.key == pygame.K_s and mods & pygame.KMOD_SHIFT:
                self.dialog, self.dialog_text = "save", "my-level.orcalevel.json"
            elif mods & pygame.KMOD_CTRL and event.key in (pygame.K_EQUALS, pygame.K_PLUS): self.set_ui_scale(self.ui_scale+0.1)
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_MINUS: self.set_ui_scale(self.ui_scale-0.1)
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_0: self.set_ui_scale(1.0)
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_s: self.save()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_o: self.open_dialog()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_i:
                self.import_index = 0
                self.dialog = "import"
                self.dialog_text = ""
                pygame.key.stop_text_input()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_n:
                self._request_action("new")
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_l:
                self._begin_text_dialog("level_text", str(self.doc.get("name", "")), "name")
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_k:
                self.palette_search_focus = True
                self.inspector_focus_index = None
                pygame.key.start_text_input()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_z:
                restored = self.history.undo_document(self.doc)
                if restored is not None:
                    self.doc = restored
                    self.dirty = True
            elif (mods & pygame.KMOD_CTRL and event.key == pygame.K_y or
                  mods & pygame.KMOD_CTRL and mods & pygame.KMOD_SHIFT and event.key == pygame.K_z):
                restored = self.history.redo_document(self.doc)
                if restored is not None:
                    self.doc = restored
                    self.dirty = True
            elif event.key == pygame.K_DELETE or event.key == pygame.K_BACKSPACE:
                self.delete_selection()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_a:
                self.select_all()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_c:
                self.copy_selection()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_x:
                self.copy_selection(); self.delete_selection()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_v:
                self.paste_selection()
            elif mods & pygame.KMOD_CTRL and event.key == pygame.K_d:
                self.duplicate_selection()
            elif mods & pygame.KMOD_CTRL and event.key in (pygame.K_UP, pygame.K_DOWN) and self.selected:
                delta = -1 if event.key == pygame.K_UP else 1
                destination = self.selected[1] + delta if delta < 0 else self.selected[1] + 2
                self.reorder_draw_order(self.selected[0], self.selected[1], destination)
            elif event.key in (pygame.K_i, pygame.K_j, pygame.K_k, pygame.K_l):
                step = self.grid * (10 if mods & pygame.KMOD_SHIFT else 1)
                dx = -step if event.key == pygame.K_j else step if event.key == pygame.K_l else 0
                dy = -step if event.key == pygame.K_i else step if event.key == pygame.K_k else 0
                cursor_x = max(0.0, min(float(self._required_doc_value('width')), self.cursor_world[0] + dx))
                cursor_y = max(0.0, min(float(self._required_doc_value('height')), self.cursor_world[1] + dy))
                self.cursor_world = (cursor_x, cursor_y)
                canvas = pygame.Rect(SIDEBAR, 42, self.screen.get_width()-SIDEBAR-INSPECTOR, self.screen.get_height()-STATUS-42)
                screen_x = SIDEBAR + (cursor_x-self.camera_x)*self.zoom
                screen_y = 42 + (cursor_y-self.camera_y)*self.zoom
                if screen_x < canvas.left+32: self.camera_x = max(0.0, cursor_x-32/self.zoom)
                elif screen_x > canvas.right-32: self.camera_x = min(self._required_doc_value('width'), cursor_x-(canvas.width-32)/self.zoom)
                if screen_y < canvas.top+32: self.camera_y = max(0.0, cursor_y-32/self.zoom)
                elif screen_y > canvas.bottom-32: self.camera_y = min(self._required_doc_value('height'), cursor_y-(canvas.height-32)/self.zoom)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                step = 1 if mods & pygame.KMOD_ALT else self.grid * (10 if mods & pygame.KMOD_SHIFT else 1)
                dx = -step if event.key == pygame.K_LEFT else step if event.key == pygame.K_RIGHT else 0
                dy = -step if event.key == pygame.K_UP else step if event.key == pygame.K_DOWN else 0
                self.nudge_selection(dx, dy)
            elif event.key == pygame.K_PAGEUP:
                self.reorder_selection("forward")
            elif event.key == pygame.K_PAGEDOWN:
                self.reorder_selection("backward")
            elif event.key == pygame.K_TAB:
                self.cycle_selection(reverse=bool(mods & pygame.KMOD_SHIFT))
            elif event.key == pygame.K_RETURN:
                self.place(self.cursor_world)
            elif event.key == pygame.K_s and not (mods & pygame.KMOD_CTRL):
                self.snap = not self.snap
            elif event.key == pygame.K_HOME:
                self.camera_x = max(0, self._required_doc_value("start")["x"] - 200)
                self.camera_y = max(0, self._required_doc_value("start")["y"] - 150)
            elif event.key == pygame.K_END:
                self.camera_x = max(0, self._required_doc_value("exit")["x"] - 200)
                self.camera_y = max(0, self._required_doc_value("exit")["y"] - 150)
            elif event.key == pygame.K_p and self.selected:
                self.open_property_dialog()
            elif event.key == pygame.K_g and mods & pygame.KMOD_SHIFT:
                self.grid = {10: 20, 20: 40, 40: 80, 80: 10}[self.grid]
            elif event.key == pygame.K_g: self.show_grid = not self.show_grid
            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS): self.zoom = min(2.0, self.zoom * 1.15)
            elif event.key == pygame.K_MINUS: self.zoom = max(.25, self.zoom / 1.15)
            elif event.key == pygame.K_0: self.zoom = 1.0
            elif event.key == pygame.K_F1 or event.unicode == "?": self.help_open = not self.help_open
            elif event.key == pygame.K_F5: self.playtest(from_cursor=bool(mods & pygame.KMOD_SHIFT))
            elif event.key == pygame.K_F6: self.validation_visible = not self.validation_visible
            elif event.key == pygame.K_F7: self.show_overlays = not self.show_overlays
            elif event.key == pygame.K_F8: self.show_minimap = not self.show_minimap
            elif event.key == pygame.K_F9:
                self.layer_panel_open = not self.layer_panel_open
                if self.layer_panel_open:
                    self.palette_search_focus = False
                    self.inspector_focus_index = None
                    self.layer_focus_index = 0 if self._layer_items() else None
                else:
                    self.layer_focus_index = None
            elif pygame.K_1 <= event.key <= pygame.K_8:
                self.palette_group = event.key - pygame.K_1
                self.palette_scroll = 0
                entries = self.filtered_palette()
                self.palette_focus_tool = entries[0][1] if entries else None
                if self.palette_focus_tool: self.tool = self.palette_focus_tool
            elif event.key == pygame.K_LEFTBRACKET:
                self._cycle_palette_tool(-1)
            elif event.key == pygame.K_RIGHTBRACKET:
                self._cycle_palette_tool(1)
            elif event.key == pygame.K_a and mods & pygame.KMOD_SHIFT: self.align_selection("left")
            elif event.key == pygame.K_d and mods & pygame.KMOD_SHIFT: self.distribute_selection("x")
            elif event.key == pygame.K_ESCAPE:
                self.selected = None
                self.selected_items.clear()
        elif event.type == pygame.MOUSEWHEEL:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if mouse_x < SIDEBAR:
                max_scroll = max(0, len(self.filtered_palette()) * 27 - (self.screen.get_height() - STATUS - 110))
                self.palette_scroll = max(0, min(max_scroll, self.palette_scroll - event.y * 54))
            elif self.layer_panel_open and pygame.Rect(self.screen.get_width()-INSPECTOR-210,100,200,min(300,self.screen.get_height()-STATUS-120)).collidepoint((mouse_x,mouse_y)):
                count = sum(len(self.doc.get(key,[])) for key in ("platforms","hazards","decorations","enemies","collectibles"))
                visible = max(1,(min(300,self.screen.get_height()-STATUS-120)-40)//24)
                self.layer_scroll = max(0,min(max(0,count-visible),self.layer_scroll-event.y))
            elif mouse_x >= self.screen.get_width()-INSPECTOR and mouse_y >= 150:
                if self.inspector_popup and self.inspector_popup_rect and self.inspector_popup_rect.collidepoint((mouse_x,mouse_y)) and self.inspector_popup["kind"] == "enum":
                    visible = max(1, (self.inspector_popup_rect.height-8)//23)
                    maximum = max(0, len(self.inspector_popup["options"])-visible)
                    self.inspector_popup["scroll"] = max(0, min(maximum, self.inspector_popup.get("scroll",0)-event.y))
                else:
                    visible_height = max(0, self.screen.get_height()-330-158)
                    maximum = max(0, len(self._inspector_specs())*24-visible_height)
                    self.inspector_scroll = max(0, min(maximum, self.inspector_scroll-event.y*30))
            elif pygame.key.get_mods() & pygame.KMOD_CTRL:
                self.camera_x = max(0, self.camera_x - event.y * 80)
            elif pygame.key.get_mods() & pygame.KMOD_SHIFT:
                self.camera_y = max(0, min(self._required_doc_value('height'), self.camera_y - event.y * 80))
            else:
                anchor_x = self.camera_x + (mouse_x - SIDEBAR) / self.zoom
                anchor_y = self.camera_y + (mouse_y - 42) / self.zoom
                self.zoom = max(.25, min(2.0, self.zoom * (1.12 if event.y > 0 else .89)))
                self.camera_x = max(0, anchor_x - (mouse_x - SIDEBAR) / self.zoom)
                self.camera_y = max(0, anchor_y - (mouse_y - 42) / self.zoom)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.space_pan_held and SIDEBAR <= event.pos[0] < self.screen.get_width() - INSPECTOR and event.pos[1] >= 42:
                self.drag_start = event.pos
                return
            if event.button == 1 and self.layer_panel_open:
                for row_index, (row_rect,key,index) in enumerate(self.layer_rows):
                    if row_rect.collidepoint(event.pos):
                        self.layer_focus_index = self.layer_scroll + row_index
                        self.layer_drag = (key,index)
                        self.layer_drop_index = row_index
                        self.layer_drop_target = (key,index)
                        return
            if event.button == 1 and self.inspector_popup and self.inspector_popup_rect and not self.inspector_popup_rect.collidepoint(event.pos):
                self.inspector_popup = None
                self.inspector_popup_rect = None
            if event.button == 1 and not (event.pos[0] < SIDEBAR and 48 <= event.pos[1] <= 73):
                if self.palette_search_focus:
                    pygame.key.stop_text_input()
                self.palette_search_focus = False
            if event.button == 1 and self.context_open:
                x, y = self.context_pos
                context_height = len(self._context_actions()) * 25 + 8
                rect = pygame.Rect(min(self.screen.get_width()-170, x), min(self.screen.get_height()-context_height-6, y), 160, context_height)
                if rect.collidepoint(event.pos):
                    self.context_index = max(0, min(len(self._context_actions())-1, (event.pos[1]-rect.y-4)//25))
                    self._activate_context_item(self.context_index)
                    return
                self.context_open = False
            if event.button == 1 and self.menu_open:
                menu_x = {"File":12,"Edit":70,"View":126,"Level":188,"Play":254,"Help":312}[self.menu_open]-5
                menu_rect = pygame.Rect(menu_x, 42, 190, len(self._menu_definitions()[self.menu_open])*25+8)
                top_menu = event.pos[1] < 42 and any(x-5 <= event.pos[0] <= x+50 for x in (12,70,126,188,254,312))
                if not top_menu and not menu_rect.collidepoint(event.pos): self.menu_open = None
            if event.button == 3:
                self.context_open = False
            if event.button == 3 and SIDEBAR <= event.pos[0] < self.screen.get_width()-INSPECTOR and event.pos[1] >= 42:
                target = self.hit_test(self.world_pos(event.pos))
                self.selected = target
                self.selected_items = {target} if target else set()
                if target:
                    self.context_open = True
                    self.context_pos = event.pos
                    self.context_index = 0
                return
            if event.button == 1 and event.pos[1] < 42:
                menu_positions = {"File": 12, "Edit": 70, "View": 126, "Level": 188, "Play": 254, "Help": 312}
                clicked = next((name for name, x in menu_positions.items() if x-5 <= event.pos[0] <= x+50), None)
                if clicked:
                    self.menu_open = None if self.menu_open == clicked else clicked
                    self.menu_index = 0
            elif event.button == 1 and self.menu_open and 42 <= event.pos[1] < 42+len(self._menu_definitions()[self.menu_open])*25+8 and {"File": 12, "Edit": 70, "View": 126, "Level": 188, "Play": 254, "Help": 312}[self.menu_open]-5 <= event.pos[0] <= {"File": 12, "Edit": 70, "View": 126, "Level": 188, "Play": 254, "Help": 312}[self.menu_open]+185:
                index = (event.pos[1]-46)//25
                items = self._menu_definitions()[self.menu_open]
                if 0 <= index < len(items): self._activate_menu_item(items[index][1])
            elif event.button == 1 and event.pos[0] >= self.screen.get_width()-INSPECTOR:
                x = self.screen.get_width()-INSPECTOR+14
                if self.inspector_popup and self.inspector_popup_rect and self.inspector_popup_rect.collidepoint(event.pos):
                    self._handle_inspector_click(event.pos)
                    return
                if self.boss_fix_rect and self.boss_fix_rect.collidepoint(event.pos):
                    self.fix_boss_arena()
                elif getattr(self, "validation_fix_rect", None) and self.validation_fix_rect.collidepoint(event.pos):
                    if self.validation_fix_action == "start":
                        self.fix_start_onto_platform()
                    elif self.validation_fix_action == "enemy":
                        self.fix_enemy_platform()
                elif len(self.selected_items) > 1 and 158 <= event.pos[1] < 278:
                    actions = ("left", "right", "top", "bottom", "center-x", "center-y", "dist-x", "dist-y")
                    index = (event.pos[1]-158)//30*2 + (1 if event.pos[0] >= x+108 else 0)
                    if 0 <= index < len(actions):
                        action = actions[index]
                        self.distribute_selection(action[-1] if action.startswith("dist-") else "x") if action.startswith("dist-") else self.align_selection(action)
                elif self.validation_visible and event.pos[1] >= max(450, self.screen.get_height()-270):
                    issue_index = (event.pos[1] - max(450, self.screen.get_height()-270) - 25) // 18
                    issues = validate_level(self.doc)
                    if 0 <= issue_index < min(8, len(issues)):
                        issue = issues[issue_index]
                        self.selected = self._selection_for_issue(issue.object_id)
                        self.selected_items = {self.selected} if self.selected else set()
                        bounds = self.object_bounds(*self.selected) if self.selected else None
                        if bounds:
                            self.camera_x = max(0, bounds.centerx - 250)
                            self.camera_y = max(0, bounds.centery - 180)
                else:
                    self._handle_inspector_click(event.pos)
            elif event.button == 1:
                if event.pos[0] < SIDEBAR and 48 <= event.pos[1] <= 73:
                    self.palette_search_focus = True
                    self.palette_scroll = 0
                elif event.pos[0] < SIDEBAR and event.pos[1] >= 100:
                    self.palette_search_focus = False
                    self.hovered_tool = None
                    idx = (event.pos[1] - 104 + self.palette_scroll) // 27
                    entries = self.filtered_palette()
                    if 0 <= idx < len(entries):
                        self.tool = entries[idx][1]
                        self.palette_focus_tool = self.tool
                elif SIDEBAR <= event.pos[0] < self.screen.get_width()-INSPECTOR and event.pos[1] >= 42:
                    self.palette_search_focus = False
                    if self.show_minimap:
                        mini = pygame.Rect(self.screen.get_width()-INSPECTOR-150, self.screen.get_height()-STATUS-55, 140, 45)
                        if mini.collidepoint(event.pos):
                            self.camera_x = max(0, min(self._required_doc_value('width'), (event.pos[0]-mini.x)/mini.width*self._required_doc_value('width')))
                            self.camera_y = max(0, min(self._required_doc_value('height'), (event.pos[1]-mini.y)/mini.height*self._required_doc_value('height')))
                            return
                    world = self.world_pos(event.pos)
                    self.cursor_world = world
                    if self.tool == "pan":
                        self.drag_start = event.pos
                    elif self.tool == "erase":
                        target = self.hit_test(world)
                        self.selected = target
                        self.selected_items = {target} if target else set()
                        self.delete_selection()
                    elif self.tool in {"platform", "one_way", "slope", "spikes", "vent", "exit", "predator_prey_refuge", "acoustic_chamber", "shade_plate", "breath_zone", "air_pocket", "pressure_zone", "pressure_dome", "pressure_field", "campaign_sequence", "campaign_frost_zone", "campaign_phased_current", "campaign_thermal_field", "school_entity_current", "diver_plate", "duet_role_plate"}:
                        self.placement_start = world
                        self.placement_end = world
                    elif self.tool == "select":
                        self.palette_search_focus = False
                        normal_handle = self.light_normal_handle_at(event.pos)
                        if normal_handle:
                            self.snapshot()
                            self.light_normal_drag = normal_handle
                            return
                        handle = self.resize_handle_at(event.pos) if self.selected else None
                        if handle and self.selected:
                            bounds = self.object_bounds(*self.selected)
                            self.resize_state = (self.selected, handle, bounds.copy(), world)
                            self.resize_snapshotted = False
                            self.drag_world = None
                            return
                        target = self.hit_test(world)
                        mods = pygame.key.get_mods()
                        if mods & pygame.KMOD_SHIFT and target:
                            if target in self.selected_items:
                                self.selected_items.remove(target)
                            else:
                                self.selected_items.add(target)
                            self.selected = target if target in self.selected_items else (next(iter(self.selected_items)) if self.selected_items else None)
                        else:
                            self.selected = target
                            self.selected_items = {target} if target else set()
                        if self.selected:
                            self.drag_world = world
                            self.box_start = self.box_end = None
                        else:
                            self.box_start = world
                            self.box_end = world
                    else:
                        self.place(world)
            elif event.button == 2:
                self.drag_start = event.pos
        elif event.type == pygame.MOUSEMOTION and self.layer_drag:
            self.layer_drop_index = None
            self.layer_drop_target = None
            for row_index, (row_rect,key,index) in enumerate(self.layer_rows):
                if row_rect.collidepoint(event.pos):
                    self.layer_drop_index = row_index
                    self.layer_drop_target = (key,index)
                    break
        elif event.type == pygame.MOUSEMOTION and self.inspector_drag:
            field, start_x, original = self.inspector_drag
            delta = round((event.pos[0]-start_x)/5)
            if delta:
                value = original + delta*self._inspector_step(field)
                if field in {"width","height","w","h","objective.count"}: value = max(1 if field == "objective.count" else 10, value)
                if field == "scale": value = max(0.1, min(5.0, value))
                if field == "angle": value = max(-math.pi, min(math.pi, value))
                if field == "width": value = min(20000, value)
                if field == "height": value = min(2000, value)
                if field in {"x","y"}: value = max(0, value)
                row = next((item for item in self.inspector_rows if item["field"] == field), None)
                if row and isinstance(row["value"], int): value = int(round(value))
                if not self.inspector_drag_snapshotted:
                    self.snapshot()
                    self.inspector_drag_snapshotted = True
                self._set_inspector_value(field, value)
                self.dirty = True
        elif event.type == pygame.MOUSEMOTION and self.drag_start:
            self.camera_x = max(0, self.camera_x - event.rel[0] / self.zoom)
            self.camera_y = max(0, min(self._required_doc_value('height'), self.camera_y - event.rel[1] / self.zoom))
        elif event.type == pygame.MOUSEMOTION and self.light_normal_drag:
            self._apply_light_normal_drag(event.pos)
        elif event.type == pygame.MOUSEMOTION and self.resize_state:
            self._apply_resize(self.world_pos(event.pos))
        elif event.type == pygame.MOUSEMOTION and self.box_start:
            self.box_end = self.world_pos(event.pos)
        elif event.type == pygame.MOUSEMOTION and self.placement_start:
            self.placement_end = self.world_pos(event.pos)
        elif event.type == pygame.MOUSEMOTION and event.pos[0] < SIDEBAR:
            idx = (event.pos[1] - 104 + self.palette_scroll) // 27
            entries = self.filtered_palette()
            self.hovered_tool = entries[idx][1] if 0 <= idx < len(entries) else None
            self.hover_started = pygame.time.get_ticks()
        elif event.type == pygame.MOUSEMOTION:
            self.hovered_tool = None
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button in (1, 2): self.drag_start = None
            if event.button == 1 and self.layer_drag:
                source_key, source_index = self.layer_drag
                if self.layer_drop_target and self.layer_drop_target[0] == source_key:
                    self.reorder_draw_order(source_key,source_index,self.layer_drop_target[1])
                self.layer_drag = None
                self.layer_drop_index = None
                self.layer_drop_target = None
            if event.button == 1 and self.inspector_drag:
                self.inspector_drag = None
                self.inspector_drag_snapshotted = False
            if event.button == 1 and self.light_normal_drag:
                self.light_normal_drag = None
            if event.button == 1 and self.resize_state:
                self.resize_state = None
                self.resize_snapshotted = False
            if event.button == 1 and self.placement_start:
                self.placement_end = self.world_pos(event.pos)
                self.place_rectangle(self.placement_start, self.placement_end)
                self.placement_start = self.placement_end = None
            if event.button == 1 and self.box_start:
                self.box_end = self.world_pos(event.pos)
                left, right = sorted((self.box_start[0], self.box_end[0]))
                top, bottom = sorted((self.box_start[1], self.box_end[1]))
                box = pygame.Rect(left, top, right-left or 1, bottom-top or 1)
                found = set()
                # Keep rectangle selection in sync with Select All: every
                # copyable canvas collection, including nested mechanics, must
                # participate in the same multi-object editing operations.
                collection_keys = (
                    "platforms", "hazards", "enemies", "collectibles", "decorations",
                    "puzzle_devices", "movable_objects", "movable_fields",
                    "ecosystem_fields", "gravity_fields", "current_zones",
                    "echo_surfaces", "kelp_fields", "moving_platforms",
                )
                for key in collection_keys:
                    for index, _ in enumerate(self.doc.get(key, [])):
                        bounds = self.object_bounds(key, index)
                        if bounds and bounds.colliderect(box):
                            found.add((key, index))
                authored = self.doc.get("authored_puzzle", {})
                if isinstance(authored, dict):
                    for index, _ in enumerate(authored.get("devices", [])):
                        bounds = self.object_bounds("authored_puzzle_devices", index)
                        if bounds and bounds.colliderect(box):
                            found.add(("authored_puzzle_devices", index))
                surface_profile = self.doc.get("surface_profile", {})
                if isinstance(surface_profile, dict):
                    for index, _ in enumerate(surface_profile.get("holes", [])):
                        bounds = self.object_bounds("surface_openings", index)
                        if bounds and bounds.colliderect(box):
                            found.add(("surface_openings", index))
                predator_profile = self.doc.get("predator_prey", {})
                if isinstance(predator_profile, dict):
                    for key, collection in (("predator_prey_roster", "roster"), ("predator_prey_refuges", "refuges")):
                        for index, _ in enumerate(predator_profile.get(collection, [])):
                            bounds = self.object_bounds(key, index)
                            if bounds and bounds.colliderect(box):
                                found.add((key, index))
                for key in (*geometry.PROFILE_SINGLE_PATHS.keys(), *geometry.PROFILE_ARRAY_PATHS.keys(),
                            *geometry.PROFILE_ZONE_KEYS.keys()):
                    for index in range(len(geometry.profile_collection(self.doc, key))):
                        bounds = self.object_bounds(key, index)
                        if bounds and bounds.colliderect(box):
                            found.add((key, index))
                network = self.doc.get("light_network", {})
                if isinstance(network, dict):
                    for key, section in (
                        ("light_sources", "sources"),
                        ("light_mirrors", "mirrors"),
                        ("light_receivers", "receivers"),
                        ("light_prisms", "prisms"),
                    ):
                        for index, _ in enumerate(network.get(section, [])):
                            bounds = self.object_bounds(key, index)
                            if bounds and bounds.colliderect(box):
                                found.add((key, index))
                for key in ("start", "exit", "boss", "boss_station"):
                    bounds = self.object_bounds(key, 0)
                    if bounds and bounds.colliderect(box):
                        found.add((key, 0))
                self.selected_items = found
                self.selected = next(iter(found)) if found else None
                self.box_start = self.box_end = None
            if event.button == 1 and self.drag_world and self.selected:
                now = self.world_pos(event.pos)
                dx, dy = now[0]-self.drag_world[0], now[1]-self.drag_world[1]
                targets = set(self.selected_items) or {self.selected}
                if dx or dy:
                    self.snapshot()
                    for key, index in targets:
                        if key in {"light_sources", "light_mirrors", "light_receivers"}:
                            section = {"light_sources": "sources", "light_mirrors": "mirrors",
                                       "light_receivers": "receivers"}[key]
                            items = self.doc.get("light_network", {}).get(section, [])
                            if 0 <= index < len(items):
                                items[index]["x"] = float(items[index].get("x", 0)) + dx
                                items[index]["y"] = float(items[index].get("y", 0)) + dy
                                if key != "light_sources":
                                    ref_key = "deviceId" if key == "light_mirrors" else "id"
                                    device_id = items[index].get(ref_key)
                                    device = next((entry for entry in self.doc.get("puzzle_devices", [])
                                                   if entry.get("id") == device_id), None)
                                    if device is not None:
                                        device["x"], device["y"] = items[index]["x"], items[index]["y"]
                        elif key in {"predator_prey_roster", "predator_prey_refuges"}:
                            profile = self.doc.get("predator_prey", {})
                            collection = "roster" if key == "predator_prey_roster" else "refuges"
                            items = profile.get(collection, []) if isinstance(profile, dict) else []
                            if 0 <= index < len(items):
                                items[index]["x"] = float(items[index].get("x", 0)) + dx
                                items[index]["y"] = float(items[index].get("y", 0)) + dy
                        elif key == "boss_station" and index == 0:
                            self._move_boss_station_by(dx, dy)
                        elif key in {"acoustic_chamber", "acoustic_console", "shade_plates",
                                     "companion_start", "companion_task", "breath_zone",
                                     "breath_pockets", "pressure_zone", "pressure_domes",
                                     "pressure_fields", "pressure_emitters", "pressure_relays", "campaign_sequences", "campaign_fans", "campaign_deflectors", "campaign_frost_zones", "campaign_phased_currents", "campaign_pressure_pulses", "campaign_thermal_fields", "campaign_root_weights", "campaign_anchors", "light_prisms", "school_start", "school_route", "school_lure", "school_plate", "school_entity_current", "diver_plates", "duet_cache"}:
                            self._translate_profile_canvas_object(key, index, dx, dy)
                        elif key in {"movable_fields", "ecosystem_fields", "gravity_fields"}:
                            items = self.doc.get(key, [])
                            if 0 <= index < len(items):
                                item = items[index]
                                centre = item.get("center", (item.get("x", 0), item.get("y", 0)))
                                item["center"] = [float(centre[0]) + dx, float(centre[1]) + dy]
                        elif isinstance(self.doc.get(key), list) and 0 <= index < len(self.doc.get(key, [])):
                            item = self.doc.get(key, [])[index]
                            item["x"] += dx
                            item["y"] += dy
                            if key == "movable_objects":
                                item["bounds"] = [
                                    float(item["bounds"][0]) + dx, float(item["bounds"][1]) + dx,
                                    float(item["bounds"][2]) + dy, float(item["bounds"][3]) + dy,
                                ]
                                item["stops"] = [[float(stop[0]) + dx, float(stop[1]) + dy] for stop in item.get("stops", [])]
                        elif key in ("start", "exit"):
                            self._required_doc_value(key)["x"] += dx
                            self._required_doc_value(key)["y"] += dy
                self.drag_world = None
