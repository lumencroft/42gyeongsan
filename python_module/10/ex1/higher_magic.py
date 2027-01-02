from collections.abc import Callable


def spell_combiner(spell1: Callable, spell2: Callable) -> Callable:
    def combined(target: str, power: int) -> tuple:
        return spell1(target, power), spell2(target, power)

    return combined


def power_amplifier(base_spell: Callable, multiplier: int) -> Callable:
    def amplified(target: str, power: int) -> str:
        return base_spell(target, power * multiplier)

    return amplified


def conditional_caster(condition: Callable, spell: Callable) -> Callable:
    def conditional(target: str, power: int) -> str:
        return (
            spell(target, power) if condition(target, power)
            else "Spell fizzled"
        )

    return conditional


def spell_sequence(spells: list[Callable]) -> Callable:
    def sequence(target: str, power: int) -> list:
        return [spell(target, power) for spell in spells]

    return sequence


def fireball(target: str, power: int) -> str:
    return f"Fireball hits {target}"


def heal(target: str, power: int) -> str:
    return f"Heals {target}"


def show_power(target: str, power: int) -> str:
    """A spell that only shows the power it received."""
    return str(power)


def is_strong(target: str, power: int) -> bool:
    return power >= 10


def main() -> None:
    print("\nTesting spell combiner...")
    combined = spell_combiner(fireball, heal)
    print("Combined spell result:", ", ".join(combined("Dragon", 10)))

    print("\nTesting power amplifier...")
    mega = power_amplifier(show_power, 3)
    print(f"Original: {show_power('Dragon', 10)}, "
          f"Amplified: {mega('Dragon', 10)}")

    print("\nTesting conditional caster...")
    careful = conditional_caster(is_strong, fireball)
    print(f"Power 10: {careful('Dragon', 10)}")
    print(f"Power 5: {careful('Dragon', 5)}")

    print("\nTesting spell sequence...")
    sequence = spell_sequence([fireball, heal])
    print(sequence("Dragon", 10))


if __name__ == "__main__":
    main()
