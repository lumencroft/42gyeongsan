import random

ALL_ACHIEVEMENTS = [
    "Crafting Genius",
    "Strategist",
    "World Savior",
    "Speed Runner",
    "Survivor",
    "Master Explorer",
    "Treasure Hunter",
    "Unstoppable",
    "First Steps",
    "Collector Supreme",
    "Untouchable",
    "Sharp Mind",
    "Boss Slayer",
    "Hidden Path Finder",
]


def gen_player_achievements() -> set[str]:
    count = random.randint(6, 9)
    picked = random.sample(ALL_ACHIEVEMENTS, count)
    return set(picked)


print("=== Achievement Tracker System ===")

alice = gen_player_achievements()
bob = gen_player_achievements()
charlie = gen_player_achievements()
dylan = gen_player_achievements()

print(f"\nPlayer Alice: {alice}")
print(f"Player Bob: {bob}")
print(f"Player Charlie: {charlie}")
print(f"Player Dylan: {dylan}")

all_distinct = alice.union(bob, charlie, dylan)
common = alice.intersection(bob, charlie, dylan)

print(f"\nAll distinct achievements: {all_distinct}")
print(f"\nCommon achievements: {common}")

print(f"\nOnly Alice has: {alice.difference(bob, charlie, dylan)}")
print(f"Only Bob has: {bob.difference(alice, charlie, dylan)}")
print(f"Only Charlie has: {charlie.difference(alice, bob, dylan)}")
print(f"Only Dylan has: {dylan.difference(alice, bob, charlie)}")

all_set = set(ALL_ACHIEVEMENTS)
print(f"\nAlice is missing: {all_set.difference(alice)}")
print(f"Bob is missing: {all_set.difference(bob)}")
print(f"Charlie is missing: {all_set.difference(charlie)}")
print(f"Dylan is missing: {all_set.difference(dylan)}")
