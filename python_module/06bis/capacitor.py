from ex3 import TransformCreatureFactory
from ex3.capabilities import TransformCapability
from ex3.creatures import Creature


def test_transform(stage: str, creature: Creature) -> None:
    print(f" {stage}:")
    print(creature.describe())
    print(creature.attack())
    if isinstance(creature, TransformCapability):
        print(creature.transform())
        print(creature.attack())
        print(creature.revert())


def main() -> None:
    transform = TransformCreatureFactory()
    print("Testing Creature with transform capability")
    test_transform("base", transform.create_base())
    test_transform("evolved", transform.create_evolved())


if __name__ == "__main__":
    main()
