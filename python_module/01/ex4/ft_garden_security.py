class Plant:
    def __init__(
        self,
        name: str,
        height: float,
        age: int,
        growth_rate: float = 0.8,
    ) -> None:
        self._name = name
        self._growth_rate = growth_rate
        self._height = 0.0
        self._age = 0
        if self._is_valid("height", height):
            self._height = height
        if self._is_valid("age", age):
            self._age = age

    def _is_valid(self, label: str, value: float) -> bool:
        if value < 0:
            print(f"{self._name}: Error, {label} can't be negative")
            return False
        return True

    def set_height(self, height: float) -> None:
        if self._is_valid("height", height):
            self._height = height
            print(f"Height updated: {height}cm")
        else:
            print("Height update rejected")

    def set_age(self, age: int) -> None:
        if self._is_valid("age", age):
            self._age = age
            print(f"Age updated: {age} days")
        else:
            print("Age update rejected")
