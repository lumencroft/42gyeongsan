from typing import Protocol

import data_stream
from data_processor import LogProcessor, NumericProcessor, TextProcessor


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


class DataStream(data_stream.DataStream):
    """The stream of exercise 1, with an output side."""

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
