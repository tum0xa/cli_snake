"""Типы еды и их характеристики."""

from dataclasses import dataclass

from game.constants import FoodCategory, Mobility


@dataclass(frozen=True)
class FoodTypeDef:
  """Шаблон сущности еды."""

  id: str
  name: str
  category: FoodCategory
  mobility: Mobility
  size: int
  growth_segments: int
  poison_value: int
  scent_range: int
  sound_range: int
  symbol: str
  speed: int = 0
  crush_size: int = 0
  score: int = 10
  makes_sound_on_move: bool = False


FOOD_TYPES: dict[str, FoodTypeDef] = {
  "fly": FoodTypeDef(
    "fly", "Муха", FoodCategory.INSECT, Mobility.MOBILE,
    size=1, growth_segments=1, poison_value=0,
    scent_range=2, sound_range=4, symbol="·", speed=2, makes_sound_on_move=True,
  ),
  "beetle": FoodTypeDef(
    "beetle", "Жук", FoodCategory.INSECT, Mobility.MOBILE,
    size=1, growth_segments=1, poison_value=-1,
    scent_range=1, sound_range=2, symbol="b", speed=1,
  ),
  "mouse": FoodTypeDef(
    "mouse", "Мышь", FoodCategory.RODENT, Mobility.MOBILE,
    size=2, growth_segments=2, poison_value=0,
    scent_range=4, sound_range=6, symbol="m", speed=1, makes_sound_on_move=True,
  ),
  "bird": FoodTypeDef(
    "bird", "Птица", FoodCategory.BIRD, Mobility.MOBILE,
    size=3, growth_segments=2, poison_value=0,
    scent_range=5, sound_range=8, symbol="v", speed=2, makes_sound_on_move=True,
  ),
  "berry": FoodTypeDef(
    "berry", "Ягода", FoodCategory.BERRY, Mobility.STATIC,
    size=1, growth_segments=1, poison_value=-2,
    scent_range=3, sound_range=0, symbol="*",
  ),
  "apple": FoodTypeDef(
    "apple", "Яблоко", FoodCategory.FRUIT, Mobility.STATIC,
    size=2, growth_segments=1, poison_value=-1,
    scent_range=4, sound_range=0, symbol="o",
  ),
  "carrot": FoodTypeDef(
    "carrot", "Морковь", FoodCategory.VEGETABLE, Mobility.STATIC,
    size=2, growth_segments=1, poison_value=-2,
    scent_range=2, sound_range=0, symbol="c",
  ),
  "carcass_small": FoodTypeDef(
    "carcass_small", "Тушка мелкая", FoodCategory.CARCASS, Mobility.STATIC,
    size=2, growth_segments=2, poison_value=0,
    scent_range=6, sound_range=0, symbol="%",
  ),
  "goat": FoodTypeDef(
    "goat", "Коза", FoodCategory.HERBIVORE, Mobility.MOBILE,
    size=5, growth_segments=4, poison_value=0,
    scent_range=8, sound_range=10, symbol="G", speed=1,
    crush_size=6, makes_sound_on_move=True,
  ),
  "antelope": FoodTypeDef(
    "antelope", "Антилопа", FoodCategory.HERBIVORE, Mobility.MOBILE,
    size=6, growth_segments=5, poison_value=0,
    scent_range=10, sound_range=12, symbol="A", speed=2,
    crush_size=7, makes_sound_on_move=True,
  ),
  "viper": FoodTypeDef(
    "viper", "Гадюка", FoodCategory.PREDATOR, Mobility.MOBILE,
    size=4, growth_segments=3, poison_value=5,
    scent_range=5, sound_range=4, symbol="s", speed=1,
  ),
  "elephant": FoodTypeDef(
    "elephant", "Слон", FoodCategory.PREDATOR, Mobility.MOBILE,
    size=10, growth_segments=0, poison_value=0,
    scent_range=15, sound_range=20, symbol="E", speed=1,
    crush_size=12,
  ),
  "snake_carcass": FoodTypeDef(
    "snake_carcass", "Тело змеи", FoodCategory.SNAKE_CARCASS, Mobility.STATIC,
    size=3, growth_segments=0, poison_value=0,
    scent_range=8, sound_range=0, symbol="S",
  ),
  "rock": FoodTypeDef(
    "rock", "Камень", FoodCategory.CARCASS, Mobility.STATIC,
    size=8, growth_segments=0, poison_value=0,
    scent_range=0, sound_range=0, symbol="#",
    crush_size=0,
  ),
}


def food_type_for_size(size: int) -> str:
  """Подбор типа еды по размеру (для трупа змеи)."""
  if size <= 2:
    return "carcass_small"
  if size <= 5:
    return "snake_carcass"
  return "carcass_small"
