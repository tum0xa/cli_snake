#!/usr/bin/env python3
"""Запускаемый CLI-прототип на игровом ядре."""

from __future__ import annotations

import argparse
import os
import random
import sys
import time
from typing import Optional

from game.constants import Direction, GamePhase, TileType
from game.engine import GameEngine
from game.entities import Vec2
from game.mechanics import EventType


WALL = "█"
INNER = "▓"
BREAK = "░"
WATER = "~"
EMPTY = " "
SNAKE_BODY = "▒"
SNAKE_HEAD = "○"
FOG = "·"


def clear_screen() -> None:
  if os.name == "posix":
    os.system("clear")
  else:
    os.system("cls")


def direction_from_char(ch: str) -> Optional[Direction]:
  mapping = {
    "w": Direction.UP,
    "W": Direction.UP,
    "s": Direction.DOWN,
    "S": Direction.DOWN,
    "a": Direction.LEFT,
    "A": Direction.LEFT,
    "d": Direction.RIGHT,
    "D": Direction.RIGHT,
  }
  return mapping.get(ch)


def tile_char(tile: TileType) -> str:
  if tile == TileType.OUTER_WALL:
    return WALL
  if tile == TileType.INNER_WALL:
    return INNER
  if tile == TileType.BREAKABLE_WALL:
    return BREAK
  if tile == TileType.WATER:
    return WATER
  return EMPTY


def render(engine: GameEngine, view_w: int = 48, view_h: int = 22) -> str:
  state = engine.state
  world = state.world
  snake = state.snake
  if world is None or snake is None:
    return "Нет активной игры"

  head = snake.head
  hx, hy = head
  x0 = max(0, hx - view_w // 2)
  y0 = max(0, hy - view_h // 2)
  x1 = min(world.width, x0 + view_w)
  y1 = min(world.height, y0 + view_h)
  if x1 - x0 < view_w:
    x0 = max(0, x1 - view_w)
  if y1 - y0 < view_h:
    y0 = max(0, y1 - view_h)

  visible_foods = {f.position: f for f in engine.get_visible_foods()}
  snake_set = set(snake.segments)

  lines: list[str] = []
  for y in range(y0, y1):
    row: list[str] = []
    for x in range(x0, x1):
      pos = (x, y)
      if pos == head:
        row.append(SNAKE_HEAD)
      elif pos in snake_set:
        row.append(SNAKE_BODY)
      elif pos in visible_foods:
        row.append(visible_foods[pos].symbol)
      else:
        row.append(tile_char(world.tile_at(pos)))
    lines.append("".join(row))

  hud = [
    engine.status_text(),
    "Управление: WASD, q — выход, p — пауза",
    f"Seed: {state.seed} | Тик: {world.tick} | Фаза: {state.phase.value}",
  ]
  if state.last_tick_result:
    events = ", ".join(e.event_type.value for e in state.last_tick_result.events)
    if events:
      hud.append(f"События: {events}")

  return "\n".join(hud) + "\n\n" + "\n".join(lines)


def simple_ai_direction(engine: GameEngine) -> Direction:
  """Ищет ближайшую видимую еду; иначе держит курс или случайный поворот."""
  state = engine.state
  snake = state.snake
  if snake is None:
    return Direction.RIGHT

  head = snake.head
  perceived = state.perception.perceived
  if not perceived:
    return state.direction

  target = min(perceived, key=lambda p: p.distance)
  tx, ty = target.position
  hx, hy = head
  candidates: list[Direction] = []
  if tx > hx:
    candidates.append(Direction.RIGHT)
  elif tx < hx:
    candidates.append(Direction.LEFT)
  if ty > hy:
    candidates.append(Direction.DOWN)
  elif ty < hy:
    candidates.append(Direction.UP)

  if not candidates:
    return state.direction

  for direction in candidates:
    if direction == state.direction:
      return direction

  return candidates[0]


def run_demo(
  engine: GameEngine,
  ticks: int,
  fps: float,
  seed: int,
  *,
  quiet_end: bool = False,
) -> None:
  engine.new_game(seed=seed)
  delay = 1.0 / max(fps, 1.0)

  for _ in range(ticks):
    if engine.state.phase != GamePhase.PLAYING:
      break
    direction = simple_ai_direction(engine)
    engine.tick(direction)
    clear_screen()
    print(render(engine), flush=True)
    time.sleep(delay)

  if quiet_end:
    return

  if engine.state.phase == GamePhase.PLAYING:
    print("\nДемо завершено (лимит тиков). Змейка жива.")
  else:
    print("\nДемо завершено. Игра окончена.")


def run_demo_loop(
  ticks: int,
  fps: float,
  seed: int,
  loop_delay: float,
  randomize_seed: bool,
) -> None:
  """Бесконечный auto-demo: экран обновляется сам, команды не нужны."""
  round_num = 0
  current_seed = seed

  while True:
    round_num += 1
    if randomize_seed and round_num > 1:
      current_seed = random.randint(1, 999999)

    engine = GameEngine(seed=current_seed)
    run_demo(
      engine,
      ticks=ticks,
      fps=fps,
      seed=current_seed,
      quiet_end=True,
    )

    if loop_delay > 0:
      clear_screen()
      print(
        f"Раунд {round_num} завершён. Следующий старт через {loop_delay:.0f} c…",
        flush=True,
      )
      time.sleep(loop_delay)


def read_key_blocking() -> str:
  """Чтение одной клавиши без зависимости keyboard."""
  if os.name == "nt":
    import msvcrt

    while True:
      if not msvcrt.kbhit():
        time.sleep(0.01)
        continue
      ch = msvcrt.getwch()
      if ch in ("\x00", "\xe0"):
        ch = msvcrt.getwch()
        arrows = {"H": "w", "P": "s", "M": "d", "K": "a"}
        return arrows.get(ch, " ")
      return ch

  if os.name != "posix":
    return sys.stdin.readline().strip()[:1] or " "

  import termios
  import tty

  fd = sys.stdin.fileno()
  old = termios.tcgetattr(fd)
  try:
    tty.setraw(fd)
    ch = sys.stdin.read(1)
    if ch == "\x1b":
      ch2 = sys.stdin.read(1)
      if ch2 == "[":
        ch3 = sys.stdin.read(1)
        arrows = {"A": "w", "B": "s", "C": "d", "D": "a"}
        return arrows.get(ch3, " ")
    return ch
  finally:
    termios.tcsetattr(fd, termios.TCSADRAIN, old)


def run_interactive(engine: GameEngine, fps: float, seed: int) -> None:
  engine.new_game(seed=seed)
  delay = 1.0 / max(fps, 1.0)
  paused = False

  print("Интерактивный режим. WASD / стрелки, p — пауза, q — выход.")
  time.sleep(1)

  while engine.state.phase == GamePhase.PLAYING:
    direction = engine.state.direction
    if not paused:
      try:
        if sys.stdin.isatty():
          ch = read_key_blocking()
        else:
          ch = sys.stdin.readline().strip()[:1] or "d"
      except (EOFError, KeyboardInterrupt):
        break

      if ch in ("q", "Q"):
        break
      if ch in ("p", "P"):
        paused = not paused
        continue

      mapped = direction_from_char(ch)
      if mapped is not None:
        direction = mapped

      engine.tick(direction)
    else:
      time.sleep(0.05)

    clear_screen()
    print(render(engine))
    if paused:
      print("\n[ПАУЗА]")
    time.sleep(delay)

  clear_screen()
  print(render(engine))
  print("\nВыход из прототипа.")


def main() -> None:
  parser = argparse.ArgumentParser(description="CLI-прототип змейки на игровом ядре")
  parser.add_argument("--demo", action="store_true", help="Авто-режим (AI + анимация)")
  parser.add_argument(
    "--loop",
    action="store_true",
    help="Бесконечно перезапускать demo (не нужно вводить команду снова)",
  )
  parser.add_argument("--ticks", type=int, default=120, help="Число тиков в demo")
  parser.add_argument("--fps", type=float, default=8.0, help="Скорость кадров")
  parser.add_argument("--seed", type=int, default=None, help="Seed мира")
  parser.add_argument(
    "--loop-delay",
    type=float,
    default=1.5,
    help="Пауза между раундами в --loop",
  )
  parser.add_argument(
    "--random-seed",
    action="store_true",
    help="Новый seed на каждый раунд (--loop)",
  )
  args = parser.parse_args()

  seed = args.seed if args.seed is not None else random.randint(1, 999999)
  engine = GameEngine(seed=seed)

  auto_mode = args.demo or args.loop or not sys.stdin.isatty()

  if args.loop:
    run_demo_loop(
      ticks=args.ticks,
      fps=args.fps,
      seed=seed,
      loop_delay=args.loop_delay,
      randomize_seed=args.random_seed,
    )
  elif auto_mode:
    run_demo(engine, ticks=args.ticks, fps=args.fps, seed=seed)
  else:
    run_interactive(engine, fps=args.fps, seed=seed)


if __name__ == "__main__":
  main()
