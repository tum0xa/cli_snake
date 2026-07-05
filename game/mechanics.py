"""Игровые механики: поедание, урон, линька, смерть, раздавливание."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from game.abilities import AbilityState
from game.constants import Direction
from game.entities import Food, Snake, Vec2
from game.world import World


class EventType(Enum):
  ATE = "ate"
  DAMAGED = "damaged"
  CRUSHED = "crushed"
  SHED = "shed"
  DIED = "died"
  WALL_HIT = "wall_hit"
  WALL_BROKEN = "wall_broken"
  LEVEL_COMPLETE = "level_complete"
  UNIVERSE_ENTERED = "universe_entered"
  SELF_COLLISION = "self_collision"


@dataclass
class GameEvent:
  event_type: EventType
  message: str
  segments_lost: int = 0
  food: Optional[Food] = None


@dataclass
class TickResult:
  events: list[GameEvent] = field(default_factory=list)
  snake_alive: bool = True
  level_completed: bool = False
  universe_transition: bool = False


def process_snake_move(
  snake: Snake,
  world: World,
  direction: Optional[Direction],
  abilities: AbilityState,
) -> TickResult:
  result = TickResult()
  old_length = snake.length

  if direction is not None and not _is_reverse(snake.direction, direction):
    snake.direction = direction

  new_head = _compute_new_head(snake.head, snake.direction)
  target_tile = world.tile_at(new_head)
  food = world.food_at(new_head)

  if world.is_immovable_obstacle(new_head) and not (
    world.is_breakable_wall(new_head) and snake.can_break_wall()
  ):
    if world.is_outer_wall(new_head) and snake.can_break_wall():
      return _handle_outer_wall_break(snake, world, new_head, result)
    result.events.append(
      GameEvent(EventType.WALL_HIT, "Удар головой о неподвижное препятствие")
    )
    return _handle_death(snake, world, result, "Смерть от удара о препятствие")

  if world.is_breakable_wall(new_head) and snake.can_break_wall():
    world.break_tile(new_head)
    lost = snake.apply_wall_break()
    snake.move()
    result.events.append(
      GameEvent(EventType.WALL_BROKEN, f"Пробита стена, потеряно {lost} сегментов", lost)
    )
    return result

  snake.move()

  if food is not None:
    _resolve_food_interaction(snake, world, food, abilities, result)
  else:
    _check_pass_through_damage(snake, world, abilities, result)

  if snake.collides_with_self():
    result.events.append(GameEvent(EventType.SELF_COLLISION, "Самопересечение"))
    if snake.would_die_from_loss(2):
      return _handle_death(snake, world, result, "Смерть от самопересечения")

  _check_crush_from_heavy_entities(snake, world, result)

  if snake.should_shed():
    removed = snake.shed_skin()
    result.events.append(
      GameEvent(EventType.SHED, f"Линька: сброшено {removed} сегментов", removed)
    )

  segments_lost = max(0, old_length - snake.length)
  if segments_lost > 0 and snake.would_die_from_loss(segments_lost):
    return _handle_death(
      snake, world, result,
      f"Потеряно более половины длины ({segments_lost} сегментов)",
    )

  if not result.snake_alive:
    return result

  result.snake_alive = snake.length >= 1
  return result


def _resolve_food_interaction(
  snake: Snake,
  world: World,
  food: Food,
  abilities: AbilityState,
  result: TickResult,
) -> None:
  if food.is_immovable_obstacle:
    result.events.append(GameEvent(EventType.WALL_HIT, "Удар о камень"))
    _handle_death(snake, world, result, "Смерть от удара о камень")
    return

  if snake.head_size >= food.effective_size:
    growth = food.definition.growth_segments + abilities.growth_bonus()
    if growth > 0:
      snake.grow(growth)
    snake.apply_food(food)
    if food.definition.poison_value > 0:
      snake.poison_meter += abilities.poison_bonus()
    world.remove_food(food.id)
    result.events.append(
      GameEvent(EventType.ATE, f"Съедено: {food.definition.name}", food=food)
    )
  elif food.damages_snake_on_pass(snake.head_size):
    damage = max(1, food.effective_size - snake.head_size)
    damage = max(1, int(damage * (1.0 - abilities.damage_reduction())))
    lost = snake.lose_segments(damage)
    result.events.append(
      GameEvent(
        EventType.DAMAGED,
        f"Повреждение при прохождении через {food.definition.name}",
        lost,
        food,
      )
    )


def _check_pass_through_damage(
  snake: Snake,
  world: World,
  abilities: AbilityState,
  result: TickResult,
) -> None:
  for food in world.foods:
    if food.position != snake.head or not food.is_alive:
      continue
    if food.damages_snake_on_pass(snake.head_size):
      damage = max(1, food.effective_size - snake.head_size)
      damage = max(1, int(damage * (1.0 - abilities.damage_reduction())))
      lost = snake.lose_segments(damage)
      result.events.append(
        GameEvent(EventType.DAMAGED, "Повреждение от крупной добычи", lost, food)
      )


def _check_crush_from_heavy_entities(
  snake: Snake,
  world: World,
  result: TickResult,
) -> None:
  for food in world.foods:
    if not food.is_alive or food.crush_size <= 0:
      continue
    if food.position not in snake.segments[1:]:
      continue
    if food.crush_size <= snake.head_size + 2:
      continue

    crush_damage = max(2, food.crush_size - snake.head_size)
    if snake.survives_crush_damage(crush_damage):
      lost = snake.lose_segments(crush_damage)
      result.events.append(
        GameEvent(
          EventType.CRUSHED,
          f"Раздавлено {food.definition.name}, змея теряет длину",
          lost,
          food,
        )
      )
    else:
      result.events.append(
        GameEvent(EventType.CRUSHED, f"Раздавлено {food.definition.name}", crush_damage, food)
      )
      _handle_death(snake, world, result, f"Раздавлена {food.definition.name}")
      return


def _handle_outer_wall_break(
  snake: Snake,
  world: World,
  pos: Vec2,
  result: TickResult,
) -> TickResult:
  if not snake.can_break_wall():
    return _handle_death(snake, world, result, "Не хватает сил пробить внешнюю стену")

  world.break_tile(pos)
  lost = snake.apply_wall_break()
  snake.move()
  result.events.append(
    GameEvent(EventType.WALL_BROKEN, f"Пробита внешняя стена, потеряно {lost} сегментов", lost)
  )
  result.universe_transition = True
  result.events.append(
    GameEvent(EventType.UNIVERSE_ENTERED, "Переход в параллельную вселенную")
  )
  return result


def _handle_death(
  snake: Snake,
  world: World,
  result: TickResult,
  message: str,
) -> TickResult:
  carcass = snake.to_carcass_food()
  world.add_food(carcass)
  result.events.append(GameEvent(EventType.DIED, message))
  result.snake_alive = False
  return result


def _compute_new_head(head: Vec2, direction: Direction) -> Vec2:
  x, y = head
  if direction == Direction.RIGHT:
    return (x + 1, y)
  if direction == Direction.LEFT:
    return (x - 1, y)
  if direction == Direction.UP:
    return (x, y - 1)
  return (x, y + 1)


def _is_reverse(current: Direction, new: Direction) -> bool:
  pairs = {
    (Direction.LEFT, Direction.RIGHT),
    (Direction.RIGHT, Direction.LEFT),
    (Direction.UP, Direction.DOWN),
    (Direction.DOWN, Direction.UP),
  }
  return (current, new) in pairs
