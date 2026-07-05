"""Конфигурация уровней и условия прохождения."""

from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from game.entities import Snake


class LevelGoalType(Enum):
  REACH_LENGTH = "reach_length"
  REACH_SPECIES = "reach_species"
  EAT_COUNT = "eat_count"
  SURVIVE_TICKS = "survive_ticks"
  BREAK_INNER_WALL = "break_inner_wall"


@dataclass(frozen=True)
class LevelGoal:
  goal_type: LevelGoalType
  target_value: int
  description: str


@dataclass(frozen=True)
class LevelConfig:
  index: int
  name: str
  field_size: tuple[int, int]
  food_spawn_table: dict[str, int]
  inner_wall_count: int
  breakable_wall_count: int
  goals: tuple[LevelGoal, ...]
  unlock_min_length: int
  unlock_min_level: int


LEVELS: tuple[LevelConfig, ...] = (
  LevelConfig(
    index=0,
    name="Луговая поляна",
    field_size=(30, 18),
    food_spawn_table={"fly": 6, "beetle": 4, "berry": 5, "mouse": 2},
    inner_wall_count=3,
    breakable_wall_count=2,
    goals=(
      LevelGoal(LevelGoalType.REACH_LENGTH, 12, "Дорасти до длины 12"),
      LevelGoal(LevelGoalType.EAT_COUNT, 5, "Съешь 5 существ или ягод"),
    ),
    unlock_min_length=0,
    unlock_min_level=0,
  ),
  LevelConfig(
    index=1,
    name="Кустарник",
    field_size=(35, 20),
    food_spawn_table={"mouse": 4, "bird": 2, "apple": 4, "viper": 1, "berry": 3},
    inner_wall_count=5,
    breakable_wall_count=3,
    goals=(
      LevelGoal(LevelGoalType.REACH_SPECIES, 1, "Достигни вида «Травяная»"),
      LevelGoal(LevelGoalType.EAT_COUNT, 8, "Съешь 8 единиц еды"),
    ),
    unlock_min_length=12,
    unlock_min_level=0,
  ),
  LevelConfig(
    index=2,
    name="Степь",
    field_size=(40, 22),
    food_spawn_table={"goat": 2, "mouse": 3, "bird": 3, "carrot": 4, "carcass_small": 2},
    inner_wall_count=6,
    breakable_wall_count=4,
    goals=(
      LevelGoal(LevelGoalType.REACH_LENGTH, 30, "Дорасти до длины 30"),
      LevelGoal(LevelGoalType.BREAK_INNER_WALL, 1, "Пробей внутреннюю стену"),
    ),
    unlock_min_length=20,
    unlock_min_level=1,
  ),
  LevelConfig(
    index=3,
    name="Саванна",
    field_size=(45, 24),
    food_spawn_table={"antelope": 2, "goat": 3, "bird": 4, "apple": 3, "elephant": 1},
    inner_wall_count=8,
    breakable_wall_count=5,
    goals=(
      LevelGoal(LevelGoalType.REACH_SPECIES, 3, "Достигни вида «Крысиная»"),
      LevelGoal(LevelGoalType.SURVIVE_TICKS, 200, "Выживи 200 тиков"),
    ),
    unlock_min_length=35,
    unlock_min_level=2,
  ),
)


def get_level(index: int) -> LevelConfig:
  if index < 0:
    return LEVELS[0]
  if index >= len(LEVELS):
    return LEVELS[-1]
  return LEVELS[index]


@dataclass
class LevelProgress:
  eaten_count: int = 0
  walls_broken: int = 0
  ticks_survived: int = 0

  def check_goals(self, snake: Snake, progress: "LevelProgress") -> list[LevelGoal]:
    completed: list[LevelGoal] = []
    return completed


def evaluate_goals(
  level: LevelConfig,
  snake: Snake,
  progress: LevelProgress,
) -> tuple[bool, list[LevelGoal]]:
  """Возвращает (все цели выполнены, список выполненных целей)."""
  completed: list[LevelGoal] = []
  for goal in level.goals:
    done = False
    if goal.goal_type == LevelGoalType.REACH_LENGTH:
      done = snake.length >= goal.target_value
    elif goal.goal_type == LevelGoalType.REACH_SPECIES:
      done = snake.level_index >= goal.target_value
    elif goal.goal_type == LevelGoalType.EAT_COUNT:
      done = progress.eaten_count >= goal.target_value
    elif goal.goal_type == LevelGoalType.SURVIVE_TICKS:
      done = progress.ticks_survived >= goal.target_value
    elif goal.goal_type == LevelGoalType.BREAK_INNER_WALL:
      done = progress.walls_broken >= goal.target_value
    if done:
      completed.append(goal)
  all_done = len(completed) == len(level.goals)
  return all_done, completed


def can_unlock_next_level(snake: Snake, current_level: LevelConfig) -> bool:
  next_index = current_level.index + 1
  if next_index >= len(LEVELS):
    return False
  next_level = LEVELS[next_index]
  return (
    snake.length >= next_level.unlock_min_length
    and snake.level_index >= next_level.unlock_min_level
  )
