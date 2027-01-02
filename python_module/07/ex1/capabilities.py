from abc import ABC, abstractmethod


class HealCapability(ABC):
    """Something that can heal. It does not have to be a Creature."""

    @abstractmethod
    def heal(self) -> str:
        pass


class TransformCapability(ABC):
    """Something that can change form. It remembers its current form."""

    def __init__(self) -> None:
        self.transformed = False

    @abstractmethod
    def transform(self) -> str:
        pass

    @abstractmethod
    def revert(self) -> str:
        pass
