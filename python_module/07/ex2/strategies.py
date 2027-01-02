from abc import ABC, abstractmethod

from ex0.creatures import Creature
from ex1.capabilities import HealCapability, TransformCapability


class StrategyError(Exception):
    """Raised when a strategy is used with the wrong Creature."""

    def __init__(self, creature: Creature, strategy: str) -> None:
        super().__init__(
            f"Invalid Creature '{creature.name}' for this {strategy} strategy"
        )


class BattleStrategy(ABC):
    """How a Creature plays its turn."""

    @abstractmethod
    def is_valid(self, creature: Creature) -> bool:
        pass

    @abstractmethod
    def act(self, creature: Creature) -> None:
        pass


class NormalStrategy(BattleStrategy):
    def is_valid(self, creature: Creature) -> bool:
        return True

    def act(self, creature: Creature) -> None:
        print(creature.attack())


class AggressiveStrategy(BattleStrategy):
    def is_valid(self, creature: Creature) -> bool:
        return isinstance(creature, TransformCapability)

    def act(self, creature: Creature) -> None:
        if not self.is_valid(creature):
            raise StrategyError(creature, "aggressive")
        assert isinstance(creature, TransformCapability)  # only for mypy
        print(creature.transform())
        print(creature.attack())
        print(creature.revert())


class DefensiveStrategy(BattleStrategy):
    def is_valid(self, creature: Creature) -> bool:
        return isinstance(creature, HealCapability)

    def act(self, creature: Creature) -> None:
        if not self.is_valid(creature):
            raise StrategyError(creature, "defensive")
        assert isinstance(creature, HealCapability)  # only for mypy
        print(creature.attack())
        print(creature.heal())
