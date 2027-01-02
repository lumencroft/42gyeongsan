import sys
import typing


def transform_data(content: str) -> str:
    transformed: str = ""
    for char in content:
        if char == "\n":
            transformed += "#\n"
        else:
            transformed += char
    if len(content) > 0 and content[-1] != "\n":
        transformed += "#"
    return transformed


def read_user_input(prompt: str) -> str:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return ""


def save_archive(new_filename: str, data: str) -> None:
    print(f"Saving data to '{new_filename}'")
    try:
        out_file: typing.IO[str] = open(new_filename, "w")
    except OSError as error:
        print(f"Error opening file '{new_filename}': {error}")
        return

    try:
        out_file.write(data)
        out_file.close()
        print(f"Data saved in file '{new_filename}'.")
    except OSError as error:
        print(f"Error writing to file '{new_filename}': {error}")
    finally:
        out_file.close()


def process_archive(filename: str) -> None:
    print("=== Cyber Archives Recovery & Preservation ===")
    print(f"Accessing file '{filename}'")
    try:
        file: typing.IO[str] = open(filename, "r")
    except OSError as error:
        print(f"Error opening file '{filename}': {error}")
        return

    try:
        content: str = file.read()
        print("---\n")
        print(content)
        print("---")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Error reading file '{filename}': {error}")
        return
    finally:
        file.close()
    print(f"File '{filename}' closed.\n")

    transformed: str = transform_data(content)
    print("Transform data:")
    print("---\n")
    print(transformed)
    print("---")

    new_filename: str = read_user_input("Enter new file name (or empty): ")
    if len(new_filename) == 0:
        print("Not saving data.")
        return
    save_archive(new_filename, transformed)


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: ft_archive_creation.py <file>")
        return
    process_archive(sys.argv[1])


if __name__ == "__main__":
    main()
