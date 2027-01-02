import os
import sys

try:
    from dotenv import dotenv_values, load_dotenv
except ImportError:
    sys.exit("python-dotenv is missing. Run: pip install -r requirements.txt")

FOLDER = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(FOLDER, ".env")

# Only for development. A secret must never have a default in the code.
DEFAULTS = {
    "MATRIX_MODE": "development",
    "DATABASE_URL": "sqlite:///matrix.db",
    "API_KEY": "",
    "LOG_LEVEL": "DEBUG",
    "ZION_ENDPOINT": "",
}


def load_config() -> dict[str, str]:
    """The environment wins over .env, and .env wins over the defaults."""
    load_dotenv(ENV_FILE)
    config = {name: os.getenv(name) or DEFAULTS[name] for name in DEFAULTS}
    missing = [name for name in DEFAULTS if not os.getenv(name)]
    mode = config["MATRIX_MODE"]
    if mode not in ("development", "production"):
        sys.exit("[ERROR] MATRIX_MODE must be development or production")
    if mode == "production" and missing:
        sys.exit(f"[ERROR] Production needs {', '.join(missing)}")
    for name in missing:
        print(f"[WARNING] {name} is missing, "
              f"using {DEFAULTS[name] or 'nothing'}")
    return config


def show_config(config: dict[str, str]) -> None:
    """Show what each value does, but never the secret itself."""
    mode = config["MATRIX_MODE"]
    place = "local" if mode == "development" else "production"
    access = "Authenticated" if config["API_KEY"] else "Denied"
    network = "Online" if config["ZION_ENDPOINT"] else "Offline"
    print("\nConfiguration loaded:")
    print(f"Mode: {mode}")
    print(f"Database: Connected to {place} instance")
    print(f"API Access: {access}")
    print(f"Log Level: {config['LOG_LEVEL']}")
    print(f"Zion Network: {network}")


def read_file(name: str) -> str:
    """Return the text of a file in this folder, or nothing."""
    try:
        with open(os.path.join(FOLDER, name)) as file:
            return file.read()
    except OSError:
        return ""


def check_security(key: str) -> None:
    """Look inside the real files instead of always saying OK."""
    print("\nEnvironment security check:")
    if key and f'"{key}"' in read_file("oracle.py"):
        print("[WARNING] API_KEY is written in the code")
    else:
        print("[OK] No hardcoded secrets detected")

    saved = dotenv_values(ENV_FILE)
    if saved and ".env" in read_file(".gitignore").splitlines():
        print("[OK] .env file properly configured")
    else:
        print("[WARNING] No .env file, or it is not in .gitignore")

    changed = [name for name in saved if saved[name] != os.getenv(name)]
    if changed:
        print(f"[OK] Production overrides used: {', '.join(changed)}")
    else:
        print("[OK] Production overrides available")


def main() -> None:
    print("\nORACLE STATUS: Reading the Matrix...")
    config = load_config()
    show_config(config)
    check_security(config["API_KEY"])
    print("\nThe Oracle sees all configurations.")


if __name__ == "__main__":
    main()
