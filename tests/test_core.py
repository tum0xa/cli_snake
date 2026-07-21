"""Тесты ядра игры «Змейка»."""

import unittest

from game.abilities import AbilityId, AbilityState
from game.constants import Direction
from game.engine import GameEngine
from game.entities import Food, Snake
from game.food_types import FOOD_TYPES
from game.levels import LevelProgress, evaluate_goals, get_level
from game.mechanics import EventType, process_snake_move
from game.senses import SenseSystem
from game.world import World, generate_world


class SnakeEntityTests(unittest.TestCase):
  def test_growth_and_species_level(self):
    snake = Snake.create((5, 5))
    self.assertEqual(snake.length, 3)
    self.assertEqual(snake.species.name, "Червеобразная")

    for _ in range(6):
      snake.grow(1)
    self.assertTrue(snake.should_shed())
    snake.shed_skin()
    self.assertGreaterEqual(snake.level_index, 1)

  def test_poison_meter(self):
    snake = Snake.create((5, 5))
    viper = Food("viper", (6, 5))
    snake.apply_food(viper)
    self.assertGreater(snake.poison_meter, 0)

    for _ in range(5):
      berry = Food("berry", (6, 5))
      snake.apply_food(berry)
    self.assertFalse(snake.is_poisonous)

    for _ in range(10):
      snake.apply_food(Food("viper", (6, 5)))
    self.assertTrue(snake.is_poisonous)

  def test_shed_resets_length_keeps_level(self):
    snake = Snake.create((5, 5))
    snake.level_index = 2
    for _ in range(25):
      snake.grow(1)
    self.assertTrue(snake.should_shed())
    level_before = snake.level_index
    removed = snake.shed_skin()
    self.assertGreater(removed, 0)
    self.assertEqual(snake.level_index, level_before + 1)
    self.assertLess(snake.length, 25)

  def test_death_on_major_length_loss(self):
    snake = Snake.create((5, 5))
    for _ in range(17):
      snake.grow(1)
    self.assertTrue(snake.would_die_from_loss(11))
    self.assertFalse(snake.would_die_from_loss(10))

  def test_tail_survival_on_crush(self):
    snake = Snake.create((5, 5))
    for _ in range(7):
      snake.grow(1)
    self.assertTrue(snake.survives_crush_damage(3))
    self.assertFalse(snake.survives_crush_damage(6))

  def test_carcass_on_death(self):
    snake = Snake.create((5, 5))
    snake.level_index = 3
    for _ in range(10):
      snake.grow(1)
    carcass = snake.to_carcass_food()
    self.assertFalse(carcass.is_alive)
    self.assertGreater(carcass.effective_size, 0)


class MechanicsTests(unittest.TestCase):
  def _make_world(self) -> tuple[World, Snake]:
    level = get_level(0)
    world = generate_world(level, seed=123)
    snake = Snake.create((5, 5))
    return world, snake

  def test_eat_smaller_prey(self):
    world, snake = self._make_world()
    fly = Food("fly", (6, 5))
    world.foods = [fly]
    abilities = AbilityState()
    result = process_snake_move(snake, world, Direction.RIGHT, abilities)
    ate = [e for e in result.events if e.event_type == EventType.ATE]
    self.assertEqual(len(ate), 1)
    self.assertGreater(snake.length, 3)

  def test_damage_from_larger_prey(self):
    world, snake = self._make_world()
    elephant = Food("elephant", (6, 5))
    world.foods = [elephant]
    abilities = AbilityState()
    old_len = snake.length
    result = process_snake_move(snake, world, Direction.RIGHT, abilities)
    damaged = [e for e in result.events if e.event_type == EventType.DAMAGED]
    self.assertTrue(len(damaged) > 0 or snake.length < old_len)

  def test_wall_hit_death(self):
    world, snake = self._make_world()
    snake.segments[0] = (1, 5)
    snake.direction = Direction.LEFT
    abilities = AbilityState()
    result = process_snake_move(snake, world, Direction.LEFT, abilities)
    died = [e for e in result.events if e.event_type == EventType.DIED]
    self.assertEqual(len(died), 1)
    self.assertFalse(result.snake_alive)


class SensesTests(unittest.TestCase):
  def test_static_food_only_by_smell(self):
    snake = Snake.create((10, 10))
    berry = Food("berry", (13, 10))
    senses = SenseSystem()
    perception = senses.perceive(snake, [berry], tick=1)
    self.assertEqual(len(perception.perceived), 1)
    self.assertEqual(perception.perceived[0].perceived_by, "smell")

  def test_mobile_prey_visible_on_move(self):
    snake = Snake.create((10, 10))
    mouse = Food("mouse", (15, 10))
    mouse.moved_this_tick = True
    senses = SenseSystem()
    perception = senses.perceive(snake, [mouse], tick=1)
    self.assertGreater(len(perception.perceived), 0)

  def test_out_of_range_invisible(self):
    snake = Snake.create((10, 10))
    berry = Food("berry", (25, 25))
    senses = SenseSystem()
    perception = senses.perceive(snake, [berry], tick=1)
    self.assertEqual(len(perception.perceived), 0)


class WorldTests(unittest.TestCase):
  def test_deterministic_generation(self):
    level = get_level(0)
    w1 = generate_world(level, seed=42)
    w2 = generate_world(level, seed=42)
    self.assertEqual(len(w1.foods), len(w2.foods))
    self.assertEqual(w1.tiles, w2.tiles)

  def test_different_universe_differs(self):
    level = get_level(0)
    w1 = generate_world(level, seed=42, universe_index=0)
    w2 = generate_world(level, seed=42, universe_index=1)
    self.assertNotEqual(w1.tiles, w2.tiles)


class EngineTests(unittest.TestCase):
  def test_new_game_starts(self):
    engine = GameEngine(seed=99)
    state = engine.new_game()
    self.assertIsNotNone(state.snake)
    self.assertIsNotNone(state.world)
    self.assertEqual(state.phase.value, "playing")

  def test_tick_advances(self):
    engine = GameEngine(seed=99)
    engine.new_game()
    result = engine.tick(Direction.RIGHT)
    self.assertTrue(result.snake_alive)

  def test_level_goals_evaluation(self):
    snake = Snake.create((5, 5))
    for _ in range(10):
      snake.grow(1)
    level = get_level(0)
    progress = LevelProgress(eaten_count=5)
    done, goals = evaluate_goals(level, snake, progress)
    self.assertTrue(done)
    self.assertEqual(len(goals), 2)


class AbilitiesTests(unittest.TestCase):
  def test_upgrade_smell(self):
    abilities = AbilityState(skill_points=10)
    self.assertTrue(abilities.upgrade(AbilityId.SMELL))
    profile = abilities.to_sense_profile()
    self.assertGreater(profile.smell_range, 6)


if __name__ == "__main__":
  unittest.main()
