class Plant:
    class Stats:
        def __init__(self):
            self._grow_count = 0
            self._age_count = 0
            self._show_count = 0

        def record_grow(self):
            self._grow_count += 1

        def record_age(self):
            self._age_count += 1

        def record_show(self):
            self._show_count += 1

        def display(self):
            print(
                f"Stats: {self._grow_count} grow, "
                f"{self._age_count} age, {self._show_count} show"
            )

    def __init__(self, name, height, age, growth_rate=0.8):
        self._name = name
        self._growth_rate = growth_rate
        if height < 0:
            print(f"{self._name}: Error, height can't be negative")
            self._height = 0.0
        else:
            self._height = float(height)
        if age < 0:
            print(f"{self._name}: Error, age can't be negative")
            self._age = 0
        else:
            self._age = age
        self._stats = self._create_stats()

    def _create_stats(self):
        return self.Stats()

    @staticmethod
    def is_older_than_year(days):
        return days > 365

    @classmethod
    def create_anonymous(cls):
        return cls("Unknown plant", 0, 0)

    def get_name(self):
        return self._name

    def get_height(self):
        return self._height

    def get_age(self):
        return self._age

    def set_height(self, height):
        if height < 0:
            print(f"{self._name}: Error, height can't be negative")
            print("Height update rejected")
            return
        self._height = float(height)
        print(f"Height updated: {height}cm")

    def set_age(self, age):
        if age < 0:
            print(f"{self._name}: Error, age can't be negative")
            print("Age update rejected")
            return
        self._age = age
        print(f"Age updated: {age} days")

    def display_stats(self):
        self._stats.display()

    def show(self):
        self._stats.record_show()
        print(
            f"{self._name}: {self._height:.1f}cm, "
            f"{self._age} days old"
        )

    def grow(self, amount=None):
        if amount is None:
            self._height += self._growth_rate
        else:
            self._height += amount
        self._stats.record_grow()

    def age(self, days=1):
        self._age += days
        self._stats.record_age()


class Flower(Plant):
    def __init__(self, name, height, age, color, growth_rate=0.8):
        super().__init__(name, height, age, growth_rate)
        self._color = color
        self._bloomed = False

    def bloom(self):
        self._bloomed = True

    def show(self):
        super().show()
        print(f"Color: {self._color}")
        if self._bloomed:
            print(f"{self._name} is blooming beautifully!")
        else:
            print(f"{self._name} has not bloomed yet")


class Tree(Plant):
    class Stats(Plant.Stats):
        def __init__(self):
            super().__init__()
            self._shade_count = 0

        def record_shade(self):
            self._shade_count += 1

        def display(self):
            super().display()
            print(f"{self._shade_count} shade")

    def __init__(self, name, height, age, trunk_diameter, growth_rate=0.8):
        super().__init__(name, height, age, growth_rate)
        self._trunk_diameter = float(trunk_diameter)

    def _create_stats(self):
        return self.Stats()

    def produce_shade(self):
        self._stats.record_shade()
        print(
            f"Tree {self._name} now produces a shade of "
            f"{self._height:.1f}cm long and "
            f"{self._trunk_diameter:.1f}cm wide."
        )

    def show(self):
        super().show()
        print(f"Trunk diameter: {self._trunk_diameter:.1f}cm")


class Seed(Flower):
    def __init__(self, name, height, age, color, seeds=42, growth_rate=0.8):
        super().__init__(name, height, age, color, growth_rate)
        self._seeds = 0
        self._potential_seeds = seeds

    def bloom(self):
        super().bloom()
        self._seeds = self._potential_seeds

    def show(self):
        super().show()
        print(f"Seeds: {self._seeds}")


def display_plant_stats(plant):
    print(f"[statistics for {plant.get_name()}]")
    plant.display_stats()


if __name__ == "__main__":
    print("=== Garden statistics ===")

    print("=== Check year-old")
    print(
        f"Is 30 days more than a year? -> "
        f"{Plant.is_older_than_year(30)}"
    )
    print(
        f"Is 400 days more than a year? -> "
        f"{Plant.is_older_than_year(400)}"
    )

    print("=== Flower")
    rose = Flower("Rose", 15, 10, "red")
    rose.show()
    display_plant_stats(rose)
    print("[asking the rose to grow and bloom]")
    rose.grow(8)
    rose.bloom()
    rose.show()
    display_plant_stats(rose)

    print("=== Tree")
    oak = Tree("Oak", 200, 365, 5)
    oak.show()
    display_plant_stats(oak)
    print("[asking the oak to produce shade]")
    oak.produce_shade()
    display_plant_stats(oak)

    print("=== Seed")
    sunflower = Seed("Sunflower", 80, 45, "yellow", 42)
    sunflower.show()
    print("[make sunflower grow, age and bloom]")
    sunflower.grow(30)
    sunflower.age(20)
    sunflower.bloom()
    sunflower.show()
    display_plant_stats(sunflower)

    print("=== Anonymous")
    anon = Plant.create_anonymous()
    anon.show()
    display_plant_stats(anon)
