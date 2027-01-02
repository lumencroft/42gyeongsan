from ex0.creatures import Creature
from ex1 import HealingCreatureFactory, TransformCreatureFactory
from ex1.capabilities import HealCapability, TransformCapability


def test_healing(stage: str, creature: Creature) -> None:
    print(f" {stage}:")
    print(creature.describe())
    print(creature.attack())
    if isinstance(creature, HealCapability):
        print(creature.heal())


def test_transform(stage: str, creature: Creature) -> None:
    print(f" {stage}:")
    print(creature.describe())
    print(creature.attack())
    if isinstance(creature, TransformCapability):
        print(creature.transform())
        print(creature.attack())
        print(creature.revert())


def main() -> None:
    healing = HealingCreatureFactory()
    print("Testing Creature with healing capability")
    test_healing("base", healing.create_base())
    test_healing("evolved", healing.create_evolved())
    print()
    transform = TransformCreatureFactory()
    print("Testing Creature with transform capability")
    test_transform("base", transform.create_base())
    test_transform("evolved", transform.create_evolved())


if __name__ == "__main__":
    main()
