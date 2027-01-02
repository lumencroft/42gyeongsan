import random

print("=== Game Data Alchemist ===")

players = [
    "Alice",
    "bob",
    "Charlie",
    "dylan",
    "Emma",
    "Gregory",
    "john",
    "kevin",
    "Liam",
]
print(f"\nInitial list of players: {players}")

all_cap = [name.capitalize() for name in players]
print(f"New list with all names capitalized: {all_cap}")

only_cap = [name for name in players if name.istitle()]
print(f"New list of capitalized names only: {only_cap}")

scores = {name: random.randint(1, 1000) for name in all_cap}
print(f"\nScore dict: {scores}")

avg = round(sum(scores.values()) / len(scores), 2)
print(f"Score average is {avg}")

high_scores = {name: score for name, score in scores.items() if score > avg}
print(f"High scores: {high_scores}")
