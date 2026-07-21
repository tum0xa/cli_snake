"""Игровой движок — связывает мир, змею, чувства и механики."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional

from game.abilities import AbilityState
from game.constants import Direction, GamePhase
from game.entities import Snake, Vec2
from game.levels import LevelProgress, can_unlock_next_level, evaluate_goals, get_level
from game.mechanics import EventType, TickResult, process_snake_move
from game.senses import PerceptionState, SenseSystem
from game.species import SPECIES_LEVELS
from game.world import World, generate_world, move_mobile_entities


@dataclass
class UniverseRules:
  """Правила параллельной вселенной — меняются после пробития внешних стен."""

  index: int
  name: str
  food_spawn_multiplier: float
  mobile_speed_bonus: int
  poison_drift: int
  description: str


UNIVERSE_RULES: tuple[UniverseRules, ...] = (
  UniverseRules(0, "Первичная", 1.0, 0, 0, "Базовый мир"),
  UniverseRules(1, "Зеркальная", 1.2, 1, 1, "Больше движущейся добычи, слабый ядовитый дрейф"),
  UniverseRules(2, "Тёмная", 0.9, 0, -1, "Меньше еды, антияд в пище сильнее"),
  UniverseRules(3, "Хаотическая", 1.5, 2, 2, "Много агрессивной добычи"),
)


@dataclass
class GameState:
  phase: GamePhase = GamePhase.NEW
  snake: Optional[Snake] = None
  world: Optional[World] = None
  level_index: int = 0
  seed: int = 42
  direction: Direction = Direction.RIGHT
  abilities: AbilityState = field(default_factory=AbilityState)
  level_progress: LevelProgress = field(default_factory=LevelProgress)
  perception: PerceptionState = field(default_factory=PerceptionState)
  last_tick_result: Optional[TickResult] = None
  message: str = ""
  score: int = 0
  rng: random.Random = field(default_factory=random.Random)

  @property
  def universe_rules(self) -> UniverseRules:
    idx = self.snake.universe_index if self.snake else 0
    if idx >= len(UNIVERSE_RULES):
      return UNIVERSE_RULES[-1]
    return UNIVERSE_RULES[idx]


class GameEngine:
  """Главный контроллер игрового цикла."""

  def __init__(self, seed: int = 42) -> None:
    self.state = GameState(seed=seed, rng=random.Random(seed))
    self.sense_system = SenseSystem()

  def new_game(self, level_index: int = 0, seed: Optional[int] = None) -> GameState:
    if seed is not None:
      self.state.seed = seed
      self.state.rng = random.Random(seed)

    level = get_level(level_index)
    world = generate_world(level, self.state.seed, universe_index=0)
    start_pos: Vec2 = (world.width // 4, world.height // 2)
    snake = Snake.create(start_pos)

    self.state = GameState(
      phase=GamePhase.PLAYING,
      snake=snake,
      world=world,
      level_index=level_index,
      seed=self.state.seed,
      direction=Direction.RIGHT,
      abilities=AbilityState(skill_points=3),
      level_progress=LevelProgress(),
      rng=self.state.rng,
      message=f"Уровень: {level.name}",
    )
    self.sense_system = SenseSystem(self.state.abilities.to_sense_profile())
    return self.state

  def tick(self, direction: Optional[Direction] = None) -> TickResult:
    state = self.state
    if state.phase != GamePhase.PLAYING or state.snake is None or state.world is None:
      return TickResult()

    world = state.world
    snake = state.snake

    world.advance_tick()
    move_mobile_entities(world, state.rng)

    if direction is not None:
      state.direction = direction

    self.sense_system.profile = state.abilities.to_sense_profile()
    state.perception = self.sense_system.perceive(snake, world.foods, world.tick)

    tick_result = process_snake_move(
      snake, world, state.direction, state.abilities,
    )
    state.last_tick_result = tick_result

    for event in tick_result.events:
      if event.event_type == EventType.ATE:
        state.level_progress.eaten_count += 1
        state.score += event.food.definition.score if event.food else 10
        state.abilities.skill_points += 1
      elif event.event_type == EventType.WALL_BROKEN:
        state.level_progress.walls_broken += 1
      elif event.event_type == EventType.DIED:
        state.phase = GamePhase.ENDED
        state.message = event.message

    state.level_progress.ticks_survived += 1

    if not tick_result.snake_alive:
      return tick_result

    if tick_result.universe_transition:
      self._enter_parallel_universe()
      return tick_result

    level = get_level(state.level_index)
    all_done, _ = evaluate_goals(level, snake, state.level_progress)
    if all_done:
      tick_result.level_completed = True
      state.message = f"Уровень «{level.name}» пройден!"
      if can_unlock_next_level(snake, level):
        state.level_index += 1
        self._load_level(state.level_index, preserve_snake=True)

    return tick_result

  def _enter_parallel_universe(self) -> None:
    state = self.state
    if state.snake is None or state.world is None:
      return

    snake = state.snake
    snake.universe_index += 1
    rules = self._universe_rules_for(snake.universe_index)

    level = get_level(state.level_index)
    world = generate_world(level, state.seed, universe_index=snake.universe_index)

    snake.segments = snake.segments[: max(3, len(snake.segments))]
    state.world = world
    state.phase = GamePhase.PLAYING
    state.message = (
      f"Параллельная вселенная: {rules.name}. "
      f"Змея начинает заново с сохранением уровня {snake.species.name}."
    )

  def _universe_rules_for(self, index: int) -> UniverseRules:
    if index >= len(UNIVERSE_RULES):
      return UNIVERSE_RULES[-1]
    return UNIVERSE_RULES[index]

  def _load_level(self, level_index: int, preserve_snake: bool = False) -> None:
    state = self.state
    level = get_level(level_index)
    universe_index = state.snake.universe_index if state.snake else 0
    world = generate_world(level, state.seed, universe_index=universe_index)

    if preserve_snake and state.snake is not None:
      snake = state.snake
      start: Vec2 = (world.width // 4, world.height // 2)
      snake.segments = [(start[0] - i, start[1]) for i in range(min(snake.length, 20))]
    else:
      start = (world.width // 4, world.height // 2)
      snake = Snake.create(start)

    state.snake = snake
    state.world = world
    state.level_index = level_index
    state.level_progress = LevelProgress()
    state.message = f"Уровень: {level.name}"

  def get_visible_foods(self):
    if self.state.world is None:
      return []
    return self.sense_system.filter_foods_for_display(
      self.state.world.foods,
      self.state.perception,
    )

  def status_text(self) -> str:
    state = self.state
    if state.snake is None:
      return state.message

    snake = state.snake
    poison_label = "ядовитая" if snake.is_poisonous else "неядовитая"
    perceived = len(state.perception.perceived)
    lines = [
      f"Вид: {snake.species.name} (ур. {snake.level_index})",
      f"Длина: {snake.length} | Голова: {snake.head_size} | {poison_label}",
      f"Очки: {state.score} | SP: {state.abilities.skill_points}",
      f"Чувствует: {perceived} объектов",
      state.message,
    ]
    return " | ".join(lines)

  def is_max_level_reached(self) -> bool:
    if self.state.snake is None:
      return False
    return self.state.snake.level_index >= len(SPECIES_LEVELS) - 1

  def can_break_outer_world(self) -> bool:
    if self.state.snake is None:
      return False
    snake = self.state.snake
    return (
      self.is_max_level_reached()
      and snake.length >= snake.species.wall_break_min_length
    )
