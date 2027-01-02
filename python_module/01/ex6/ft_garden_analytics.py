class Plant:
    class Stats:
        def __init__(self) -> None:
            self._grow_calls = 0
            self._age_calls = 0
            self._show_calls = 0

        def count_grow(self) -> None:
            self._grow_calls += 1

        def count_age(self) -> None:
            self._age_calls += 1

        def count_show(self) -> None:
            self._show_calls += 1

        def display(self) -> None:
            print(
                f"Stats: {self._grow_calls} grow, "
                f"{self._age_calls} age, "
                f"{self._show_calls} show"
            )

    def __init__(
        self,
        name: str,
        height: float,
        age: int,
        growth_rate: float = 0.8,
    ) -> None:
        self._stats = Plant.Stats()
        self._name = name
        self._height = 0.0
        self._age = 0
        self._growth_rate = 0.0
        if self._is_valid("height", height):
            self._height = height
        if self._is_valid("age", age):
            self._age = age
        if self._is_valid("growth rate", growth_rate):
            self._growth_rate = growth_rate

    @staticmethod
    def is_older_than_year(days: int) -> bool:
        return days > 365

    @classmethod
    def anonymous(cls) -> "Plant":
        return cls("Unknown plant", 0.0, 0)

    def _is_valid(self, label: str, value: float) -> bool:
        if value < 0:
            print(f"{self._name}: Error, {label} can't be negative")
            return False
        return True

    def get_name(self) -> str:
        return self._name

    def get_height(self) -> float:
        return self._height

    def get_age(self) -> int:
        return self._age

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

    def show(self) -> None:
        self._stats.count_show()
        print(
            f"{self._name}: {self._height:.1f}cm, "
            f"{self._age} days old"
        )

    def grow(self, days: int = 1) -> None:
        self._stats.count_grow()
        if self._is_valid("days", days):
            self._height += self._growth_rate * days

    def age(self, days: int = 1) -> None:
        self._stats.count_age()
        if self._is_valid("days", days):
            self._age += days

    def display_stats(self) -> None:
        self._stats.display()


class Flower(Plant):
    def __init__(
        self,
        name: str,
        height: float,
        age: int,
        color: str,
        growth_rate: float = 0.8,
    ) -> None:
        super().__init__(name, height, age, growth_rate)
        self._color = color
        self._has_bloomed = False

    def bloom(self) -> None:
        self._has_bloomed = True

    def show(self) -> None:
        super().show()
        print(f" Color: {self._color}")
        if self._has_bloomed:
            print(f" {self._name} is blooming beautifully!")
        else:
            print(f" {self._name} has not bloomed yet")


class Seed(Flower):
    def __init__(
        self,
        name: str,
        height: float,
        age: int,
        color: str,
        seeds_after_bloom: int,
        growth_rate: float = 0.8,
    ) -> None:
        super().__init__(name, height, age, color, growth_rate)
        self._seeds_after_bloom = seeds_after_bloom
        self._seeds = 0

    def bloom(self) -> None:
        super().bloom()
        self._seeds = self._seeds_after_bloom

    def show(self) -> None:
        super().show()
        print(f" Seeds: {self._seeds}")


class Tree(Plant):
    class Stats(Plant.Stats):
        def __init__(self) -> None:
            super().__init__()
            self._shade_calls = 0

        def count_shade(self) -> None:
            self._shade_calls += 1

        def display(self) -> None:
            super().display()
            print(f" {self._shade_calls} shade")

    def __init__(
        self, name: str, height: float, age: int, trunk_diameter: float
    ) -> None:
        super().__init__(name, height, age)
        self._stats: Tree.Stats = Tree.Stats()
        self._trunk_diameter = trunk_diameter

    def produce_shade(self) -> None:
        self._stats.count_shade()
        print(
            f"Tree {self._name} now produces a shade of "
            f"{self._height:.1f}cm long and "
            f"{self._trunk_diameter:.1f}cm wide."
        )

    def show(self) -> None:
        super().show()
        print(f" Trunk diameter: {self._trunk_diameter:.1f}cm")


class Vegetable(Plant):
    def __init__(
        self,
        name: str,
        height: float,
        age: int,
        harvest_season: str,
        growth_rate: float = 0.8,
    ) -> None:
        super().__init__(name, height, age, growth_rate)
        self._harvest_season = harvest_season
        self._nutritional_value = 0.0

    def grow(self, days: int = 1) -> None:
        super().grow(days)
        if days > 0:
            self._nutritional_value += 0.5 * days

    def age(self, days: int = 1) -> None:
        super().age(days)
        if days > 0:
            self._nutritional_value += 0.5 * days

    def show(self) -> None:
        super().show()
        print(f" Harvest season: {self._harvest_season}")
        print(f" Nutritional value: {round(self._nutritional_value)}")


def display_statistics(plant: Plant) -> None:
    print(f"[statistics for {plant.get_name()}]")
    plant.display_stats()


if __name__ == "__main__":
    print("=== Garden statistics ===")

    print("=== Check year-old")
    for days in [30, 400]:
        result = Plant.is_older_than_year(days)
        print(f"Is {days} days more than a year? -> {result}")

    print("\n=== Flower")
    rose = Flower("Rose", 15.0, 10, "red")
    rose.show()
    display_statistics(rose)
    print("[asking the rose to grow and bloom]")
    rose.grow(10)
    rose.bloom()
    rose.show()
    display_statistics(rose)

    print("\n=== Tree")
    oak = Tree("Oak", 200.0, 365, 5.0)
    oak.show()
    display_statistics(oak)
    print("[asking the oak to produce shade]")
    oak.produce_shade()
    display_statistics(oak)

    print("\n=== Seed")
    sunflower = Seed("Sunflower", 80.0, 45, "yellow", 42, 1.5)
    sunflower.show()
    print("[make sunflower grow, age and bloom]")
    sunflower.grow(20)
    sunflower.age(20)
    sunflower.bloom()
    sunflower.show()
    display_statistics(sunflower)

    print("\n=== Anonymous")
    unknown = Plant.anonymous()
    unknown.show()
    display_statistics(unknown)
