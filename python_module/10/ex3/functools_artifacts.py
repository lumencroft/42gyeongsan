import operator
from collections.abc import Callable
from functools import lru_cache, partial, reduce, singledispatch
from typing import Any


def spell_reducer(spells: list[int], operation: str) -> int:
    operations: dict[str, Callable] = {
        "add": operator.add,
        "multiply": operator.mul,
        "max": max,
        "min": min,
    }
    if operation not in operations:
        raise ValueError(f"Unknown operation: {operation}")
    return reduce(operations[operation], spells) if spells else 0


def partial_enchanter(base_enchantment: Callable) -> dict[str, Callable]:
    """Fill in power and element, so only the target is left."""
    return {
        "fire": partial(base_enchantment, 50, "fire"),
        "ice": partial(base_enchantment, 50, "ice"),
        "lightning": partial(base_enchantment, 50, "lightning"),
    }


@lru_cache
def memoized_fibonacci(n: int) -> int:
    return (
        n if n < 2
        else memoized_fibonacci(n - 1) + memoized_fibonacci(n - 2)
    )


def spell_dispatcher() -> Callable[[Any], str]:
    """The type of the first argument picks the function."""
    @singledispatch
    def cast(spell: Any) -> str:
        return "Unknown spell type"

    @cast.register
    def cast_damage(spell: int) -> str:
        return f"Damage spell: {spell} damage"

    @cast.register
    def cast_enchantment(spell: str) -> str:
        return f"Enchantment: {spell}"

    @cast.register
    def cast_many(spell: list) -> str:
        return f"Multi-cast: {len(spell)} spells"

    return cast


def enchant(power: int, element: str, target: str) -> str:
    return f"{target} gets {element} with {power} power"


def main() -> None:
    print("\nTesting spell reducer...")
    powers = [10, 20, 30, 40]
    print(f"Sum: {spell_reducer(powers, 'add')}")
    print(f"Product: {spell_reducer(powers, 'multiply')}")
    print(f"Max: {spell_reducer(powers, 'max')}")
    print(f"Min: {spell_reducer(powers, 'min')}")
    try:
        spell_reducer(powers, "divide")
    except ValueError as error:
        print(error)

    print("\nTesting partial enchanter...")
    for enchanter in partial_enchanter(enchant).values():
        print(enchanter("Sword"))

    print("\nTesting memoized fibonacci...")
    for n in (0, 1, 10, 15):
        print(f"Fib({n}): {memoized_fibonacci(n)}")
    print(memoized_fibonacci.cache_info())

    print("\nTesting spell dispatcher...")
    cast = spell_dispatcher()
    for spell in (42, "fireball", ["fireball", "heal", "shield"], 4.2):
        print(cast(spell))


if __name__ == "__main__":
    main()
