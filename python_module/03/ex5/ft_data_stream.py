import random
import typing


def gen_event() -> typing.Generator[tuple[str, str], None, None]:
    players = ["alice", "bob", "charlie", "dylan"]
    actions = [
        "run",
        "eat",
        "sleep",
        "grab",
        "move",
        "climb",
        "swim",
        "release",
        "use",
    ]
    while True:
        yield (random.choice(players), random.choice(actions))


def consume_event(
    events: list[tuple[str, str]],
) -> typing.Generator[tuple[str, str], None, None]:
    while len(events) > 0:
        idx = random.randrange(len(events))
        event = events[idx]
        del events[idx]
        yield event


print("=== Game Data Stream Processor ===")

stream = gen_event()
for i in range(1000):
    name, action = next(stream)
    print(f"Event {i}: Player {name} did action {action}")

stream_batch = gen_event()
event_list = [next(stream_batch) for _ in range(10)]
print(f"Built list of 10 events: {event_list}")

for event in consume_event(event_list):
    print(f"Got event from list: {event}")
    print(f"Remains in list: {event_list}")
