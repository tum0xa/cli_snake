"""Игровые сущности: змея, еда, позиции."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Optional

from game.constants import (
  BASE_HEAD_SIZE,
  DEATH_LENGTH_LOSS_RATIO,
  Direction,
  INITIAL_SNAKE_LENGTH,
  POISON_THRESHOLD,
  WALL_BREAK_LENGTH_LOSS_RATIO,
)
from game.food_types import FOOD_TYPES, FoodTypeDef, food_type_for_size
from game.species import SPECIES_LEVELS, SpeciesLevel, get_species


Vec2 = tuple[int, int]


@dataclass
class Food:
  """Сущность еды или препятствия на поле."""

  food_type_id: str
  position: Vec2
  id: str = field(default_factory=lambda: str(uuid.uuid4()))
  size: Optional[int] = None
  is_alive: bool = True
  direction: Optional[Direction] = None
  moved_this_tick: bool = False
  squeaked_this_tick: bool = False
  is_immovable_obstacle: bool = False

  @property
  def definition(self) -> FoodTypeDef:
    return FOOD_TYPES[self.food_type_id]

  @property
  def effective_size(self) -> int:
    return self.size if self.size is not None else self.definition.size

  @property
  def mobility(self):
    return self.definition.mobility

  @property
  def crush_size(self) -> int:
    return self.definition.crush_size

  @property
  def symbol(self) -> str:
    return self.definition.symbol

  def can_be_eaten_by(self, head_size: int) -> bool:
    if not self.is_alive or self.is_immovable_obstacle:
      return False
    return head_size >= self.effective_size

  def damages_snake_on_pass(self, head_size: int) -> bool:
    if self.is_immovable_obstacle:
      return False
    return self.effective_size > head_size


@dataclass
class Snake:
  """Главный герой — бесконечно растущая змея."""

  segments: list[Vec2]
  direction: Direction
  level_index: int = 0
  poison_meter: int = 0
  length_at_last_shed: int = INITIAL_SNAKE_LENGTH
  shed_count: int = 0
  universe_index: int = 0

  @classmethod
  def create(cls, start: Vec2, direction: Direction = Direction.RIGHT) -> Snake:
    x, y = start
    segments = [(x - i, y) for i in range(INITIAL_SNAKE_LENGTH)]
    return cls(segments=list(segments), direction=direction)

  @property
  def head(self) -> Vec2:
    return self.segments[0]

  @property
  def length(self) -> int:
    return len(self.segments)

  @property
  def species(self) -> SpeciesLevel:
    return get_species(self.level_index)

  @property
  def head_size(self) -> int:
    return self.species.head_size

  @property
  def is_poisonous(self) -> bool:
    return self.poison_meter >= POISON_THRESHOLD

  @property
  def tail_length(self) -> int:
    return self.length - 1

  @property
  def tail_ratio(self) -> float:
    if self.length <= 1:
      return 0.0
    return self.tail_length / self.length

  def move(self, direction: Optional[Direction] = None) -> Vec2:
    if direction is not None:
      self.direction = direction
    head_x, head_y = self.head
    if self.direction == Direction.RIGHT:
      new_head = (head_x + 1, head_y)
    elif self.direction == Direction.LEFT:
      new_head = (head_x - 1, head_y)
    elif self.direction == Direction.UP:
      new_head = (head_x, head_y - 1)
    else:
      new_head = (head_x, head_y + 1)
    self.segments.insert(0, new_head)
    self.segments.pop()
    return new_head

  def grow(self, amount: int = 1) -> None:
    if amount <= 0:
      return
    tail = self.segments[-1]
    for _ in range(amount):
      self.segments.append(tail)

  def apply_food(self, food: Food) -> None:
    self.grow(food.definition.growth_segments)
    self.poison_meter += food.definition.poison_value

  def should_shed(self) -> bool:
    threshold = self.species.shed_length_threshold
    return self.length >= threshold

  def shed_skin(self) -> int:
    """Линька: сброс длины, повышение вида (уровень сохраняется и растёт)."""
    target = max(INITIAL_SNAKE_LENGTH, self.species.shed_length_threshold // 2)
    removed = max(0, self.length - target)
    if removed > 0:
      self.segments = self.segments[:target]
      self.length_at_last_shed = self.length
      self.shed_count += 1
      if self.level_index + 1 < len(SPECIES_LEVELS):
        self.level_index += 1
    return removed

  def lose_segments(self, count: int) -> int:
    count = max(0, min(count, self.length - 1))
    if count <= 0:
      return 0
    self.segments = self.segments[:-count]
    return count

  def would_die_from_loss(self, segments_lost: int) -> bool:
    if segments_lost <= 0 or self.length <= 0:
      return False
    return segments_lost / self.length > DEATH_LENGTH_LOSS_RATIO

  def survives_crush_damage(self, crush_damage: int) -> bool:
    """Если потеря при раздавливании не более половины длины — змея выживает."""
    return not self.would_die_from_loss(crush_damage)

  def can_break_wall(self) -> bool:
    species = self.species
    return (
      self.length >= species.wall_break_min_length
      and species.wall_break_min_length > 0
    )

  def break_wall_cost(self) -> int:
    return max(1, int(self.length * WALL_BREAK_LENGTH_LOSS_RATIO))

  def apply_wall_break(self) -> int:
    lost = self.lose_segments(self.break_wall_cost())
    return lost

  def to_carcass_food(self) -> Food:
    carcass_size = max(BASE_HEAD_SIZE, min(self.head_size + self.length // 5, 8))
    return Food(
      food_type_id=food_type_for_size(carcass_size),
      position=self.head,
      size=carcass_size,
      is_alive=False,
    )

  def body_positions(self) -> set[Vec2]:
    return set(self.segments[1:])

  def collides_with_self(self) -> bool:
    return self.head in self.body_positions()
