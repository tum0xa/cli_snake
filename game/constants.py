"""Общие константы ядра игры."""

from enum import Enum, IntEnum


class Direction(IntEnum):
  LEFT = 10
  RIGHT = 11
  UP = 12
  DOWN = 13


class GamePhase(Enum):
  NEW = "new"
  PLAYING = "playing"
  PAUSED = "paused"
  ENDED = "ended"
  UNIVERSE_TRANSITION = "universe_transition"


class TileType(Enum):
  EMPTY = "empty"
  WALL = "wall"
  INNER_WALL = "inner_wall"
  OUTER_WALL = "outer_wall"
  BREAKABLE_WALL = "breakable_wall"
  WATER = "water"


class Mobility(Enum):
  STATIC = "static"
  MOBILE = "mobile"


class FoodCategory(Enum):
  INSECT = "insect"
  RODENT = "rodent"
  BIRD = "bird"
  FRUIT = "fruit"
  BERRY = "berry"
  VEGETABLE = "vegetable"
  CARCASS = "carcass"
  HERBIVORE = "herbivore"
  PREDATOR = "predator"
  SNAKE_CARCASS = "snake_carcass"


# Порог потери длины за одно событие — смерть
DEATH_LENGTH_LOSS_RATIO = 0.5

# Доля хвоста от общей длины — выживание при раздавливании
TAIL_SURVIVAL_RATIO = 0.5

# Порог яда/антияда для определения ядовитости
POISON_THRESHOLD = 3

# Базовый размер головы новорождённой змеи
BASE_HEAD_SIZE = 1

# Начальная длина змеи
INITIAL_SNAKE_LENGTH = 3

# Доля длины, теряемая при пробитии стены / переходе вселенной
WALL_BREAK_LENGTH_LOSS_RATIO = 0.5
