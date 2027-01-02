from abc import ABC, abstractmethod
from typing import Any


def as_list(data: Any) -> list[Any]:
    """Turn one item into a list of one item."""
    return data if isinstance(data, list) else [data]


class DataProcessor(ABC):
    """Base of every processor. It keeps data as texts, oldest first."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.total = 0
        self.items: list[tuple[int, str]] = []

    @abstractmethod
    def validate(self, data: Any) -> bool:
        pass

    @abstractmethod
    def ingest(self, data: Any) -> None:
        pass

    def store(self, texts: list[str]) -> None:
        """Give each text its rank. The first new rank is the old total."""
        self.items += enumerate(texts, self.total)
        self.total += len(texts)

    def output(self) -> tuple[int, str]:
        """Take out the oldest text with its rank."""
        return self.items.pop(0)


class NumericProcessor(DataProcessor):
    def __init__(self) -> None:
        super().__init__("Numeric Processor")

    def validate(self, data: Any) -> bool:
        # Not isinstance(), because True would also be an int.
        return all(type(item) in (int, float) for item in as_list(data))

    def ingest(self, data: int | float | list[int | float]) -> None:
        if not self.validate(data):
            raise ValueError("Improper numeric data")
        self.store([str(item) for item in as_list(data)])


class TextProcessor(DataProcessor):
    def __init__(self) -> None:
        super().__init__("Text Processor")

    def validate(self, data: Any) -> bool:
        return all(isinstance(item, str) for item in as_list(data))

    def ingest(self, data: str | list[str]) -> None:
        if not self.validate(data):
            raise ValueError("Improper text data")
        self.store(as_list(data))


class LogProcessor(DataProcessor):
    def __init__(self) -> None:
        super().__init__("Log Processor")

    def validate(self, data: Any) -> bool:
        return all(
            isinstance(item, dict)
            and all(isinstance(text, str) for text in [*item, *item.values()])
            for item in as_list(data)
        )

    def ingest(self, data: dict[str, str] | list[dict[str, str]]) -> None:
        if not self.validate(data):
            raise ValueError("Improper log data")
        self.store([": ".join(item.values()) for item in as_list(data)])


def show_validate(proc: DataProcessor, data: Any) -> None:
    print(f" Trying to validate input '{data}': {proc.validate(data)}")


def show_output(proc: DataProcessor, label: str, count: int) -> None:
    print(f" Extracting {count} value{'s' if count > 1 else ''}...")
    for _ in range(count):
        rank, text = proc.output()
        print(f" {label} {rank}: {text}")


def test_numeric() -> None:
    numeric = NumericProcessor()
    data: list[int | float] = [1, 2, 3, 4, 5]
    print("\nTesting Numeric Processor...")
    show_validate(numeric, 42)
    show_validate(numeric, "Hello")
    print(" Test invalid ingestion of string 'foo' without prior validation:")
    try:
        numeric.ingest("foo")  # mypy error on purpose
    except ValueError as error:
        print(f" Got exception: {error}")
    print(f" Processing data: {data}")
    numeric.ingest(data)
    show_output(numeric, "Numeric value", 3)


def test_text() -> None:
    text = TextProcessor()
    data = ["Hello", "Nexus", "World"]
    print("\nTesting Text Processor...")
    show_validate(text, 42)
    show_validate(text, "Hello")
    print(f" Processing data: {data}")
    text.ingest(data)
    show_output(text, "Text value", 1)


def test_log() -> None:
    log = LogProcessor()
    data = [
        {"log_level": "NOTICE", "log_message": "Connection to server"},
        {"log_level": "ERROR", "log_message": "Unauthorized access!!"},
    ]
    print("\nTesting Log Processor...")
    show_validate(log, "Hello")
    show_validate(log, data[0])
    print(f" Processing data: {data}")
    log.ingest(data)
    show_output(log, "Log entry", 2)


def main() -> None:
    print("=== Code Nexus - Data Processor ===")
    test_numeric()
    test_text()
    test_log()


if __name__ == "__main__":
    main()
