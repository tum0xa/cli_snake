"""Ядро игры «Змейка» — растущая змея с уровнями видов, чувствами и процедурным миром."""

from game.engine import GameEngine, GameState
from game.entities import Food, Snake, Vec2
from game.world import World

__all__ = [
    "Food",
    "GameEngine",
    "GameState",
    "Snake",
    "Vec2",
    "World",
]
