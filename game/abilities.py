"""Прокачка способностей змеи."""

from dataclasses import dataclass, field
from enum import Enum

from game.senses import SenseProfile


class AbilityId(Enum):
  SMELL = "smell"
  HEARING = "hearing"
  VISION = "vision"
  TOUGHNESS = "toughness"
  DIGESTION = "digestion"
  VENOM = "venom"


@dataclass
class AbilityDef:
  id: AbilityId
  name: str
  description: str
  max_level: int
  cost_per_level: int


ABILITY_DEFS: dict[AbilityId, AbilityDef] = {
  AbilityId.SMELL: AbilityDef(
    AbilityId.SMELL, "Обоняние", "Увеличивает дальность запаха", 5, 3,
  ),
  AbilityId.HEARING: AbilityDef(
    AbilityId.HEARING, "Слух", "Усиливает восприятие звуков добычи", 5, 3,
  ),
  AbilityId.VISION: AbilityDef(
    AbilityId.VISION, "Зрение", "Немного улучшает ближнее зрение", 3, 5,
  ),
  AbilityId.TOUGHNESS: AbilityDef(
    AbilityId.TOUGHNESS, "Прочность", "Снижает урон при прохождении через крупную добычу", 5, 4,
  ),
  AbilityId.DIGESTION: AbilityDef(
    AbilityId.DIGESTION, "Пищеварение", "Бонус к росту от еды", 5, 4,
  ),
  AbilityId.VENOM: AbilityDef(
    AbilityId.VENOM, "Яд", "Усиливает эффект ядовитой пищи", 5, 4,
  ),
}


@dataclass
class AbilityState:
  levels: dict[AbilityId, int] = field(default_factory=dict)
  skill_points: int = 0

  def level_of(self, ability: AbilityId) -> int:
    return self.levels.get(ability, 0)

  def can_upgrade(self, ability: AbilityId) -> bool:
    current = self.level_of(ability)
    definition = ABILITY_DEFS[ability]
    return current < definition.max_level and self.skill_points >= definition.cost_per_level

  def upgrade(self, ability: AbilityId) -> bool:
    if not self.can_upgrade(ability):
      return False
    cost = ABILITY_DEFS[ability].cost_per_level
    self.skill_points -= cost
    self.levels[ability] = self.level_of(ability) + 1
    return True

  def to_sense_profile(self) -> SenseProfile:
    return SenseProfile(
      smell_range=6 + self.level_of(AbilityId.SMELL) * 2,
      hearing_range=8 + self.level_of(AbilityId.HEARING) * 2,
      vision_range=2 + self.level_of(AbilityId.VISION),
      smell_sensitivity=1.0 + self.level_of(AbilityId.SMELL) * 0.15,
      hearing_sensitivity=1.0 + self.level_of(AbilityId.HEARING) * 0.15,
    )

  def damage_reduction(self) -> float:
    return self.level_of(AbilityId.TOUGHNESS) * 0.1

  def growth_bonus(self) -> int:
    return self.level_of(AbilityId.DIGESTION)

  def poison_bonus(self) -> int:
    return self.level_of(AbilityId.VENOM)
