class GardenError(Exception):
    def __init__(self, message: str = "Unknown garden error") -> None:
        Exception.__init__(self, message)


class PlantError(GardenError):
    def __init__(self, message: str = "Unknown plant error") -> None:
        GardenError.__init__(self, message)


class WaterError(GardenError):
    def __init__(self, message: str = "Unknown water error") -> None:
        GardenError.__init__(self, message)


def check_plant(name: str, is_wilting: bool) -> None:
    if is_wilting:
        raise PlantError(f"The {name} plant is wilting!")


def check_water(liters: int) -> None:
    if liters < 10:
        raise WaterError("Not enough water in the tank!")


def test_plant_error() -> None:
    print("\nTesting PlantError...")
    try:
        check_plant("tomato", True)
    except PlantError as error:
        print(f"Caught PlantError: {error}")


def test_water_error() -> None:
    print("\nTesting WaterError...")
    try:
        check_water(5)
    except WaterError as error:
        print(f"Caught WaterError: {error}")


def test_garden_errors() -> None:
    print("\nTesting catching all garden errors...")
    try:
        check_plant("tomato", True)
    except GardenError as error:
        print(f"Caught GardenError: {error}")
    try:
        check_water(5)
    except GardenError as error:
        print(f"Caught GardenError: {error}")


if __name__ == "__main__":
    print("=== Custom Garden Errors Demo ===")
    test_plant_error()
    test_water_error()
    test_garden_errors()
    print("\nAll custom error types work correctly!")
