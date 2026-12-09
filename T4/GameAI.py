#!/usr/bin/env python

#############################################################
# Copyright 2020 Augusto Baffa
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.
#############################################################

import random
from typing import List

from Map.Position import Position


class GameAI(object):
    WIDTH = 59
    HEIGHT = 34
    DIRECTIONS = ("north", "east", "south", "west")
    DELTAS = {
        "north": (0, -1),
        "east": (1, 0),
        "south": (0, 1),
        "west": (-1, 0),
    }

    def __init__(self):
        self.player = Position()
        self.state = "ready"
        self.dir = "north"
        self.score = 0
        self.energy = 100
        self.position_known = False

        self.visited = set()
        self.blocked = set()
        self.risk = set()
        self.uncertain = set()
        self.breeze_sources = set()
        self._breeze_constraints = []
        self.items = {}
        self.picked = set()

        self.observations = set()
        self._status_serial = 0
        self._observation_serial = 0
        self._wait_status_serial = None
        self._wait_observation_serial = None
        self._last_action = None
        self._last_origin = None
        self._last_target = None
        self._last_heading = None

        self.plan = []
        self.plan_kind = None
        self.last_pattern_kind = None
        self._evading = False
        self._scan_headings = set()
        self._steps_active = False
        self._enemy_distance = None

    def SetStatus(self, x: int, y: int, direction: str, state: str,
                  score: int, energy: int):
        old_position = self._position()
        self.player.x = int(x)
        self.player.y = int(y)
        self.position_known = True

        new_direction = str(direction).lower()
        if new_direction in self.DIRECTIONS:
            self.dir = new_direction
        self.state = state
        self.score = int(score)
        self.energy = int(energy)
        self._status_serial += 1

        current = self._position()
        self.visited.add(current)
        self._refresh_risk()

        if old_position is not None and current != old_position:
            distance = abs(current[0] - old_position[0]) + abs(current[1] - old_position[1])
            if distance > 1:
                self._clear_plan()
                self._evading = False

    def GetCurrentObservableAdjacentPositions(self) -> List[Position]:
        return self.GetObservableAdjacentPositions(self.player)

    def GetObservableAdjacentPositions(self, pos) -> List[Position]:
        return [
            Position(pos.x - 1, pos.y), Position(pos.x + 1, pos.y),
            Position(pos.x, pos.y - 1), Position(pos.x, pos.y + 1),
        ]

    def GetAllAdjacentPositions(self) -> List[Position]:
        return [
            Position(self.player.x - 1, self.player.y - 1),
            Position(self.player.x, self.player.y - 1),
            Position(self.player.x + 1, self.player.y - 1),
            Position(self.player.x - 1, self.player.y),
            Position(self.player.x + 1, self.player.y),
            Position(self.player.x - 1, self.player.y + 1),
            Position(self.player.x, self.player.y + 1),
            Position(self.player.x + 1, self.player.y + 1),
        ]

    def NextPositionAhead(self, steps):
        dx, dy = self.DELTAS.get(self.dir, (0, 0))
        return Position(self.player.x + dx * steps, self.player.y + dy * steps)

    def NextPosition(self) -> Position:
        return self.NextPositionAhead(1)

    def GetPlayerPosition(self):
        return Position(self.player.x, self.player.y)

    def SetPlayerPosition(self, x: int, y: int):
        self.player.x = int(x)
        self.player.y = int(y)
        self.position_known = True
        self.visited.add(self._position())
        self._refresh_risk()

    def GetObservations(self, observations):
        clean = set()
        for observation in observations:
            value = str(observation).strip()
            if value:
                clean.add(value)

        self.observations = clean
        self._observation_serial += 1
        current = self._position()

        if "steps" in clean:
            self._steps_active = True
            if not self._evading:
                self._clear_plan()
        else:
            self._steps_active = False
            self._scan_headings.clear()

        self._enemy_distance = None
        for value in clean:
            if value.startswith("enemy#"):
                try:
                    distance = int(value.split("#", 1)[1])
                    if distance >= 0:
                        self._enemy_distance = distance
                except (TypeError, ValueError):
                    pass

        if "blocked" in clean:
            if self._last_target is not None:
                self.blocked.add(self._last_target)
                self._refresh_risk()
            self._clear_plan()
            self._evading = False

        if "breeze" in clean:
            self._remember_breeze(current)
            self._clear_plan()
            self._evading = False

        if "blueLight" in clean:
            self.items[current] = "treasure"
        elif "redLight" in clean:
            self.items[current] = "powerup"
        elif "weakLight" in clean:
            self.items[current] = "unknown_item"
        elif "greenLight" in clean:
            self.items[current] = "poison"

    def GetObservationsClean(self):
        self.observations = set()
        self._enemy_distance = None
        self._steps_active = False
        self._observation_serial += 1

    def _remember_breeze(self, source):
        if source is not None and source not in self.breeze_sources:
            self.breeze_sources.add(source)
            candidates = set()
            for neighbor in self._neighbors(source):
                if self._inside(neighbor):
                    candidates.add(neighbor)
            self._breeze_constraints.append(candidates)
        self._refresh_risk()

    def _refresh_risk(self):
        # Brisa nao identifica a casa perigosa; so um candidato restante e confirmado.
        constraints = getattr(self, "_breeze_constraints", [])
        confirmed = set()
        uncertain = set()
        for constraint in constraints:
            candidates = {
                cell for cell in constraint
                if cell not in self.visited and cell not in self.blocked
            }
            if len(candidates) == 1:
                confirmed.update(candidates)
            elif len(candidates) > 1:
                uncertain.update(candidates)
        self.risk = confirmed
        self.uncertain = uncertain - confirmed

    def _pattern_candidates(self):
        candidates = []
        for start_direction in self.DIRECTIONS:
            align = self._turns_to(start_direction)
            for side_turn in ("virar_esquerda", "virar_direita"):
                opposite_turn = ("virar_direita" if side_turn == "virar_esquerda"
                                 else "virar_esquerda")

                l_actions = align + ["andar", "andar", side_turn, "andar"]
                candidates.append(("L", l_actions))

                # S compact: two cells, side step, return, side step, two cells.
                s_actions = align + [
                    "andar", "andar", side_turn, "andar",
                    side_turn, "andar", "andar",
                    opposite_turn, "andar",
                    opposite_turn, "andar", "andar",
                ]
                candidates.append(("S", s_actions))
        return candidates

    def _turns_to(self, target_direction):
        current = self.DIRECTIONS.index(self.dir)
        target = self.DIRECTIONS.index(target_direction)
        difference = (target - current) % 4
        if difference == 1:
            return ["virar_direita"]
        if difference == 2:
            return [random.choice(("virar_direita", "virar_esquerda"))] * 2
        if difference == 3:
            return ["virar_esquerda"]
        return []

    def _choose_exploration_plan(self):
        evaluated = []
        for kind, actions in self._pattern_candidates():
            result = self._evaluate(actions, kind)
            if result is not None:
                evaluated.append(result)

        if not any(item["new_cells"] > 0 for item in evaluated):
            evaluated = []
            for kind, actions in self._pattern_candidates():
                result = self._evaluate(actions, kind, allow_uncertain=True)
                if result is not None:
                    evaluated.append(result)
        if not evaluated:
            return None

        best_score = max(item["score"] for item in evaluated)
        best = [item for item in evaluated if item["score"] == best_score]
        if len(best) > 1 and self.last_pattern_kind is not None:
            alternate = [item for item in best if item["kind"] != self.last_pattern_kind]
            if alternate:
                best = alternate
        return random.choice(best)

    def _choose_evasion_plan(self, enemy_direction=None):
        if enemy_direction not in self.DIRECTIONS:
            enemy_direction = self.dir

        # Evasive L: two cells perpendicular to the enemy, then one away.
        candidates = []
        for side_turn in ("virar_esquerda", "virar_direita"):
            actions = [side_turn, "andar", "andar", side_turn, "andar"]
            result = self._evaluate(actions, "L", allow_uncertain=False)
            if result is not None:
                candidates.append(result)

        if not candidates:
            return None
        best_score = max(item["score"] for item in candidates)
        best = [item for item in candidates if item["score"] == best_score]
        return random.choice(best)

    def _evaluate(self, actions, kind, allow_uncertain=False):
        position = self._position()
        if position is None:
            return None
        direction = self.dir
        executed = []
        traversed = []
        turns = 0

        for action in actions:
            if action == "virar_direita":
                direction = self.DIRECTIONS[(self.DIRECTIONS.index(direction) + 1) % 4]
                turns += 1
                executed.append(action)
                continue
            if action == "virar_esquerda":
                direction = self.DIRECTIONS[(self.DIRECTIONS.index(direction) - 1) % 4]
                turns += 1
                executed.append(action)
                continue

            dx, dy = self.DELTAS[direction]
            target = (position[0] + dx, position[1] + dy)
            if not self._inside(target) or target in self.blocked:
                break
            if target in self.risk:
                break
            if target in self.uncertain and not allow_uncertain:
                break
            position = target
            traversed.append(position)
            executed.append(action)

        if not traversed:
            return None

        new_cells = len({cell for cell in traversed
                         if cell not in self.visited and cell not in self.risk
                         and cell not in self.uncertain})
        revisits = len(traversed) - new_cells
        uncertain_cells = len({cell for cell in traversed if cell in self.uncertain})
        score = new_cells * 10 - revisits * 2 - turns - uncertain_cells * 12
        if kind != self.last_pattern_kind:
            score += 1
        return {"kind": kind, "actions": executed, "score": score,
                "new_cells": new_cells,
                "cells": traversed}

    def GetDecision(self) -> str:
        # Wait for status and observations before advancing the maneuver.
        if self._wait_status_serial is not None:
            if (self._status_serial <= self._wait_status_serial or
                    self._observation_serial <= self._wait_observation_serial):
                return ""
            self._wait_status_serial = None
            self._wait_observation_serial = None

        current = self._position()
        if current is None:
            return ""

        if str(self.state).lower() in ("dead", "gameover", "finished"):
            return ""

        item = self.items.get(current)
        if (item in ("treasure", "powerup", "unknown_item") and
                current not in self.picked):
            self.picked.add(current)
            self.items[current] = "collected"
            self._clear_plan()
            return self._issue("pegar_ouro")

        enemy_detected = self._enemy_distance is not None
        if enemy_detected:
            self._scan_headings.clear()
            if not self._evading or not self.plan:
                plan = self._choose_evasion_plan(self.dir)
                self._set_plan(plan, evading=True)
                if not self.plan:
                    return self._issue(random.choice(("virar_esquerda",
                                                      "virar_direita")))
        elif self._steps_active:
            if not (self._evading and self.plan):
                self._scan_headings.add(self.dir)
                if len(self._scan_headings) < 4:
                    return self._issue("virar_direita")
                plan = self._choose_evasion_plan(None)
                self._set_plan(plan, evading=True)
                if not self.plan:
                    return self._issue(random.choice(("virar_esquerda",
                                                      "virar_direita")))
        elif self._evading and self.plan:
            pass
        else:
            self._evading = False

        if self.energy <= 35 and not self._evading:
            plan = self._choose_evasion_plan(None)
            self._set_plan(plan, evading=True)

        if self.plan:
            action = self.plan.pop(0)
            if not self.plan:
                self.last_pattern_kind = self.plan_kind
                self._evading = False
            return self._issue(action)

        plan = self._choose_exploration_plan()
        self._set_plan(plan, evading=False)
        if self.plan:
            action = self.plan.pop(0)
            if not self.plan:
                self.last_pattern_kind = self.plan_kind
            return self._issue(action)

        return self._issue("virar_direita")

    def _set_plan(self, plan, evading):
        if plan is None:
            self.plan = []
            self.plan_kind = None
            self._evading = False
            return
        self.plan = list(plan["actions"])
        self.plan_kind = plan["kind"]
        self._evading = evading

    def _issue(self, action):
        if not action:
            return ""
        self._last_action = action
        self._last_origin = self._position()
        self._last_heading = self.dir
        self._last_target = None
        if action in ("andar", "andar_re") and self._last_origin is not None:
            dx, dy = self.DELTAS[self.dir]
            sign = 1 if action == "andar" else -1
            self._last_target = (self._last_origin[0] + dx * sign,
                                 self._last_origin[1] + dy * sign)
        self._wait_status_serial = self._status_serial
        self._wait_observation_serial = self._observation_serial
        return action

    def _position(self):
        if not self.position_known:
            return None
        return (int(self.player.x), int(self.player.y))

    def _inside(self, cell):
        return 0 <= cell[0] < self.WIDTH and 0 <= cell[1] < self.HEIGHT

    def _neighbors(self, cell):
        return [
            (cell[0] - 1, cell[1]), (cell[0] + 1, cell[1]),
            (cell[0], cell[1] - 1), (cell[0], cell[1] + 1),
        ]

    def _clear_plan(self):
        self.plan = []
        self.plan_kind = None
