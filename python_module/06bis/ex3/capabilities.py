from abc import ABC, abstractmethod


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
