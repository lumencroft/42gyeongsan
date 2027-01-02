import os
import site
import sys


def package_path(prefix: str) -> str:
    """Return the first package folder that really exists under prefix."""
    folders = site.getsitepackages([prefix])
    return next(filter(os.path.isdir, folders), "not found")


def show_outside() -> None:
    print("\nMATRIX STATUS: You're still plugged in")
    print(f"\nCurrent Python: {sys.executable}")
    print("Virtual Environment: None detected")
    print("\nWARNING: You're in the global environment!")
    print("The machines can see everything you install.")
    print("\nTo enter the construct, run:")
    print("python -m venv matrix_env")
    print("source matrix_env/bin/activate # On Unix")
    print("matrix_env\\Scripts\\activate  # On Windows")
    print("\nThen run this program again.")


def show_inside() -> None:
    print("\nMATRIX STATUS: Welcome to the construct")
    print(f"\nCurrent Python: {sys.executable}")
    print(f"Virtual Environment: {os.path.basename(sys.prefix)}")
    print(f"Environment Path: {sys.prefix}")
    print("\nSUCCESS: You're in an isolated environment!")
    print("Safe to install packages without affecting")
    print("the global system.")
    print("\nPackage installation path:")
    print(package_path(sys.prefix))


def main() -> None:
    # A virtual environment moves prefix, but base_prefix never moves.
    if sys.prefix == sys.base_prefix:
        show_outside()
    else:
        show_inside()
    print("\nGlobal package path:")
    print(package_path(sys.base_prefix))


if __name__ == "__main__":
    main()
