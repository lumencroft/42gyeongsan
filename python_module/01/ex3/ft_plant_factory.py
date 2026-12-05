class Plant:
    def __init__(self, name, height, days, growth_rate=0.8):
        self.name = name
        self.height = float(height)
        self.days = days
        self.growth_rate = growth_rate

    def show(self):
        print(
            f"{self.name}: {self.height:.1f}cm, "
            f"{self.days} days old"
        )

    def grow(self):
        self.height += self.growth_rate

    def age(self):
        self.days += 1


if __name__ == "__main__":
    print("=== Plant Factory Output ===")
    plants = [
        Plant("Rose", 25.0, 30),
        Plant("Oak", 200.0, 365),
        Plant("Cactus", 5.0, 90),
        Plant("Sunflower", 80.0, 45),
        Plant("Fern", 15.0, 120),
    ]
    for plant in plants:
        print("Created: ", end="")
        plant.show()
