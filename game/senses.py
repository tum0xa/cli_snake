"""Система чувств змеи: слабое зрение, сильные обоняние и слух."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from game.constants import Mobility

if TYPE_CHECKING:
  from game.entities import Food, Snake, Vec2


@dataclass
class PerceivedEntity:
  """Сущность, воспринятая змеёй."""

  food_id: str
  position: Vec2
  perceived_by: str
  symbol: str
  size: int
  distance: int


@dataclass
class SenseProfile:
  """Параметры чувств (прокачиваемые)."""

  smell_range: int = 6
  hearing_range: int = 8
  vision_range: int = 2
  smell_sensitivity: float = 1.0
  hearing_sensitivity: float = 1.0


@dataclass
class PerceptionState:
  """Результат восприятия за тик."""

  perceived: list[PerceivedEntity] = field(default_factory=list)
  visible_positions: set[Vec2] = field(default_factory=set)


def manhattan(a: Vec2, b: Vec2) -> int:
  return abs(a[0] - b[0]) + abs(a[1] - b[1])


class SenseSystem:
  """Змея плохо видит, но хорошо чувствует запах и звук."""

  def __init__(self, profile: SenseProfile | None = None) -> None:
    self.profile = profile or SenseProfile()

  def perceive(
    self,
    snake: Snake,
    foods: list[Food],
    tick: int,
  ) -> PerceptionState:
    head = snake.head
    result = PerceptionState()
    seen_ids: set[str] = set()

    for food in foods:
      if not food.is_alive and food.food_type_id == "rock":
        continue

      distance = manhattan(head, food.position)
      definition = food.definition

      smell_range = int(definition.scent_range * self.profile.smell_sensitivity)
      smell_range = min(smell_range, self.profile.smell_range + definition.scent_range // 2)

      sound_range = int(definition.sound_range * self.profile.hearing_sensitivity)
      sound_range = min(sound_range, self.profile.hearing_range + definition.sound_range // 2)

      perceived_by: str | None = None

      if distance <= self.profile.vision_range:
        perceived_by = "vision"
      elif distance <= smell_range and definition.scent_range > 0:
        perceived_by = "smell"
      elif distance <= sound_range and (
        food.squeaked_this_tick
        or (food.moved_this_tick and definition.makes_sound_on_move)
        or (definition.mobility == Mobility.MOBILE and food.moved_this_tick)
      ):
        perceived_by = "sound"
      elif (
        definition.mobility == Mobility.MOBILE
        and food.moved_this_tick
        and distance <= max(sound_range, smell_range)
      ):
        perceived_by = "movement"

      if perceived_by and food.id not in seen_ids:
        seen_ids.add(food.id)
        result.perceived.append(
          PerceivedEntity(
            food_id=food.id,
            position=food.position,
            perceived_by=perceived_by,
            symbol=food.symbol,
            size=food.effective_size,
            distance=distance,
          )
        )
        result.visible_positions.add(food.position)

    return result

  def filter_foods_for_display(
    self,
    foods: list[Food],
    perception: PerceptionState,
  ) -> list[Food]:
    visible_ids = {p.food_id for p in perception.perceived}
    return [f for f in foods if f.id in visible_ids or f.is_immovable_obstacle]
