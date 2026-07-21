"""Процедурная генерация мира по зерну."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from game.constants import Direction, TileType
from game.entities import Food, Snake, Vec2
from game.food_types import FOOD_TYPES
from game.levels import LevelConfig


@dataclass
class World:
  """Игровой мир: сетка тайлов и сущности."""

  width: int
  height: int
  seed: int
  universe_index: int
  tiles: list[list[TileType]]
  foods: list[Food] = field(default_factory=list)
  tick: int = 0

  def in_bounds(self, pos: Vec2) -> bool:
    x, y = pos
    return 0 <= x < self.width and 0 <= y < self.height

  def tile_at(self, pos: Vec2) -> TileType:
    x, y = pos
    if not self.in_bounds(pos):
      return TileType.OUTER_WALL
    return self.tiles[y][x]

  def is_passable(self, pos: Vec2) -> bool:
    tile = self.tile_at(pos)
    return tile in (TileType.EMPTY, TileType.WATER)

  def is_outer_wall(self, pos: Vec2) -> bool:
    return self.tile_at(pos) == TileType.OUTER_WALL

  def is_breakable_wall(self, pos: Vec2) -> bool:
    return self.tile_at(pos) == TileType.BREAKABLE_WALL

  def is_immovable_obstacle(self, pos: Vec2) -> bool:
    tile = self.tile_at(pos)
    return tile in (TileType.WALL, TileType.INNER_WALL, TileType.OUTER_WALL)

  def food_at(self, pos: Vec2) -> Optional[Food]:
    for food in self.foods:
      if food.position == pos and food.is_alive:
        return food
    return None

  def remove_food(self, food_id: str) -> None:
    self.foods = [f for f in self.foods if f.id != food_id]

  def add_food(self, food: Food) -> None:
    self.foods.append(food)

  def occupied_positions(self, snake: Snake) -> set[Vec2]:
    occupied = set(snake.segments)
    for food in self.foods:
      if food.is_alive:
        occupied.add(food.position)
    return occupied

  def break_tile(self, pos: Vec2) -> None:
    x, y = pos
    if self.in_bounds(pos):
      self.tiles[y][x] = TileType.EMPTY

  def advance_tick(self) -> None:
    self.tick += 1
    for food in self.foods:
      food.moved_this_tick = False
      food.squeaked_this_tick = False


def generate_world(
  level: LevelConfig,
  seed: int,
  universe_index: int = 0,
) -> World:
  rng = random.Random(seed + universe_index * 9973)
  width, height = level.field_size
  tiles = _generate_tiles(width, height, level, rng, universe_index)
  world = World(
    width=width,
    height=height,
    seed=seed,
    universe_index=universe_index,
    tiles=tiles,
  )
  world.foods = _spawn_food_entities(level, world, rng)
  return world


def _generate_tiles(
  width: int,
  height: int,
  level: LevelConfig,
  rng: random.Random,
  universe_index: int,
) -> list[list[TileType]]:
  tiles = [[TileType.EMPTY for _ in range(width)] for _ in range(height)]

  for x in range(width):
    tiles[0][x] = TileType.OUTER_WALL
    tiles[height - 1][x] = TileType.OUTER_WALL
  for y in range(height):
    tiles[y][0] = TileType.OUTER_WALL
    tiles[y][width - 1] = TileType.OUTER_WALL

  inner_wall_count = level.inner_wall_count + universe_index * 2
  for _ in range(inner_wall_count):
    x = rng.randint(2, width - 3)
    y = rng.randint(2, height - 3)
    length = rng.randint(2, 6)
    horizontal = rng.choice([True, False])
    for i in range(length):
      px = x + i if horizontal else x
      py = y if horizontal else y + i
      if 1 < px < width - 2 and 1 < py < height - 2:
        tiles[py][px] = TileType.INNER_WALL

  breakable_count = level.breakable_wall_count
  for _ in range(breakable_count):
    x = rng.randint(1, width - 2)
    y = rng.randint(1, height - 2)
    if tiles[y][x] == TileType.EMPTY:
      tiles[y][x] = TileType.BREAKABLE_WALL

  if universe_index > 0 and universe_index % 2 == 1:
    water_patches = 3 + universe_index
    for _ in range(water_patches):
      x = rng.randint(2, width - 3)
      y = rng.randint(2, height - 3)
      tiles[y][x] = TileType.WATER

  return tiles


def _spawn_food_entities(
  level: LevelConfig,
  world: World,
  rng: random.Random,
) -> list[Food]:
  foods: list[Food] = []
  occupied: set[Vec2] = set()

  for food_id, count in level.food_spawn_table.items():
    for _ in range(count):
      pos = _random_empty_position(world, occupied, rng)
      if pos is None:
        continue
      occupied.add(pos)
      definition = FOOD_TYPES[food_id]
      direction = None
      if definition.speed > 0:
        direction = Direction(rng.choice([Direction.LEFT, Direction.RIGHT, Direction.UP, Direction.DOWN]))
      foods.append(
        Food(
          food_type_id=food_id,
          position=pos,
          direction=direction,
          is_immovable_obstacle=(food_id == "rock"),
        )
      )

  return foods


def _random_empty_position(
  world: World,
  occupied: set[Vec2],
  rng: random.Random,
) -> Optional[Vec2]:
  for _ in range(100):
    x = rng.randint(1, world.width - 2)
    y = rng.randint(1, world.height - 2)
    pos = (x, y)
    if world.is_passable(pos) and pos not in occupied:
      return pos
  return None


def move_mobile_entities(world: World, rng: random.Random) -> None:
  for food in world.foods:
    if not food.is_alive or food.definition.speed <= 0:
      continue
    if rng.randint(0, max(1, 3 - food.definition.speed)) != 0:
      continue

    directions = [Direction.LEFT, Direction.RIGHT, Direction.UP, Direction.DOWN]
    if food.direction is not None:
      directions.insert(0, food.direction)

    moved = False
    for direction in directions:
      new_pos = _offset(food.position, direction)
      if world.is_passable(new_pos) and world.food_at(new_pos) is None:
        food.position = new_pos
        food.direction = direction
        food.moved_this_tick = True
        if food.definition.makes_sound_on_move and rng.random() < 0.4:
          food.squeaked_this_tick = True
        moved = True
        break
    if not moved and food.definition.makes_sound_on_move and rng.random() < 0.2:
      food.squeaked_this_tick = True


def _offset(pos: Vec2, direction: Direction) -> Vec2:
  x, y = pos
  if direction == Direction.RIGHT:
    return (x + 1, y)
  if direction == Direction.LEFT:
    return (x - 1, y)
  if direction == Direction.UP:
    return (x, y - 1)
  return (x, y + 1)
