from abc import ABC, abstractmethod
from typing import Any, Protocol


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


class ExportPlugin(Protocol):
    """Any class with this method is a plugin, without inheriting."""

    def process_output(self, data: list[tuple[int, str]]) -> None:
        pass


class CsvPlugin:
    """Print one line, with a comma between the texts."""

    def escape(self, text: str) -> str:
        """A text with a comma, a quote or a newline goes inside quotes."""
        quoted = '"' + text.replace('"', '""') + '"'
        return quoted if any(char in text for char in ',"\r\n') else text

    def process_output(self, data: list[tuple[int, str]]) -> None:
        print("CSV Output:")
        print(",".join(self.escape(text) for _, text in data))


class JsonPlugin:
    """Print one object. The key of each text comes from its rank."""

    def escape(self, text: str) -> str:
        """A quote, a backslash or a control character becomes a code."""
        return "".join(
            f"\\u{ord(char):04x}" if char < " " or char in '"\\' else char
            for char in text
        )

    def process_output(self, data: list[tuple[int, str]]) -> None:
        pairs = [
            f'"item_{rank}": "{self.escape(text)}"' for rank, text in data
        ]
        print("JSON Output:")
        print("{" + ", ".join(pairs) + "}")


class DataStream:
    """Send each element to the first processor that accepts it."""

    def __init__(self) -> None:
        self.processors: list[DataProcessor] = []

    def register_processor(self, proc: DataProcessor) -> None:
        self.processors.append(proc)

    def process_stream(self, stream: list[Any]) -> None:
        for element in stream:
            ready = [p for p in self.processors if p.validate(element)]
            if ready:
                ready[0].ingest(element)
            else:
                print("DataStream error - "
                      f"Can't process element in stream: {element}")

    def print_processors_stats(self) -> None:
        print("== DataStream statistics ==")
        if not self.processors:
            print("No processor found, no data")
        for proc in self.processors:
            print(f"{proc.name}: total {proc.total} items processed, "
                  f"remaining {len(proc.items)} on processor")

    def output_pipeline(self, nb: int, plugin: ExportPlugin) -> None:
        for proc in self.processors:
            count = min(nb, len(proc.items))
            plugin.process_output([proc.output() for _ in range(count)])


def main() -> None:
    batch1 = [
        "Hello world",
        [3.14, -1, 2.71],
        [
            {
                "log_level": "WARNING",
                "log_message": "Telnet access! Use ssh instead",
            },
            {"log_level": "INFO", "log_message": "User wil is connected"},
        ],
        42,
        ["Hi", "five"],
    ]
    batch2 = [
        21,
        ["I love AI", "LLMs are wonderful", "Stay healthy"],
        [
            {"log_level": "ERROR", "log_message": "500 server crash"},
            {
                "log_level": "NOTICE",
                "log_message": "Certificate expires in 10 days",
            },
        ],
        [32, 42, 64, 84, 128, 168],
        "World hello",
    ]
    stream = DataStream()

    print("=== Code Nexus - Data Pipeline ===")
    print("\nInitialize Data Stream...\n")
    stream.print_processors_stats()

    print("\nRegistering Processors")
    stream.register_processor(NumericProcessor())
    stream.register_processor(TextProcessor())
    stream.register_processor(LogProcessor())

    print(f"\nSend first batch of data on stream: {batch1}\n")
    stream.process_stream(batch1)
    stream.print_processors_stats()

    print("\nSend 3 processed data from each processor to a CSV plugin:")
    stream.output_pipeline(3, CsvPlugin())
    print()
    stream.print_processors_stats()

    print(f"\nSend another batch of data: {batch2}\n")
    stream.process_stream(batch2)
    stream.print_processors_stats()

    print("\nSend 5 processed data from each processor to a JSON plugin:")
    stream.output_pipeline(5, JsonPlugin())
    print()
    stream.print_processors_stats()


if __name__ == "__main__":
    main()
