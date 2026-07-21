"""Уровни змеи — названия видов и параметры роста."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SpeciesLevel:
  """Один уровень (вид) змеи."""

  index: int
  name: str
  head_size: int
  shed_length_threshold: int
  max_prey_size: int
  wall_break_min_length: int


# Уровни подписываются названиями видов; рост бесконечен через линьку.
SPECIES_LEVELS: tuple[SpeciesLevel, ...] = (
  SpeciesLevel(0, "Червеобразная", 1, 8, 1, 0),
  SpeciesLevel(1, "Травяная", 2, 14, 2, 20),
  SpeciesLevel(2, "Полоз", 3, 22, 3, 35),
  SpeciesLevel(3, "Крысиная", 4, 32, 4, 55),
  SpeciesLevel(4, "Удав", 5, 45, 5, 80),
  SpeciesLevel(5, "Королевская кобра", 6, 60, 6, 110),
  SpeciesLevel(6, "Анаконда", 7, 80, 7, 150),
  SpeciesLevel(7, "Титанобоа", 8, 105, 8, 200),
  SpeciesLevel(8, "Мифическая", 9, 135, 9, 260),
  SpeciesLevel(9, "Космическая", 10, 170, 10, 330),
)


def get_species(level_index: int) -> SpeciesLevel:
  if level_index < 0:
    return SPECIES_LEVELS[0]
  if level_index >= len(SPECIES_LEVELS):
    return SPECIES_LEVELS[-1]
  return SPECIES_LEVELS[level_index]


def species_for_length(length: int, current_level: int) -> int:
  """Повышение уровня при достижении порога линьки предыдущего вида."""
  level = current_level
  while level + 1 < len(SPECIES_LEVELS):
    next_species = SPECIES_LEVELS[level + 1]
    if length >= next_species.shed_length_threshold:
      level += 1
    else:
      break
  return level
