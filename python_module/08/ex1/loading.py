import sys
from importlib import import_module, metadata

PACKAGES = {
    "pandas": "Data manipulation",
    "numpy": "Numerical computation",
    "matplotlib": "Visualization",
}


def check_dependencies() -> bool:
    """Try to import every package and say if all of them are here."""
    ready = True
    print("\nChecking dependencies:")
    for name, role in PACKAGES.items():
        try:
            version = import_module(name).__version__
            print(f"[OK] {name} ({version}) - {role} ready")
        except ImportError:
            print(f"[MISSING] {name} - {role} not ready")
            ready = False
    return ready


def show_install_help() -> None:
    print("\nSome programs are missing. Install them with pip:")
    print("pip install -r requirements.txt")
    print("python3 loading.py")
    print("\nOr with Poetry:")
    print("poetry install")
    print("poetry run python loading.py")


def compare_managers() -> None:
    """Show how pip and Poetry differ, then who installed each version."""
    rows = (
        ("", "pip", "Poetry"),
        ("File", "requirements.txt", "pyproject.toml"),
        ("Exact versions", "pip freeze, by hand", "poetry.lock, automatic"),
        ("Virtual env", "python3 -m venv, by hand", "automatic"),
        ("Install", "pip install -r requirements.txt", "poetry install"),
        ("Run", "python3 loading.py", "poetry run python loading.py"),
    )
    print("\nComparing pip and Poetry:")
    for title, pip, poetry in rows:
        print(f"{title:<16}{pip:<33}{poetry}")
    print(f"\nInstalled in {sys.prefix}:")
    for name in PACKAGES:
        package = metadata.distribution(name)
        installer = package.read_text("INSTALLER") or "unknown"
        print(f"{name} {package.version} (by {installer.strip()})")


def analyze_data() -> None:
    """Make a fake Matrix signal, find its glitches and draw them."""
    np = import_module("numpy")
    pd = import_module("pandas")
    plt = import_module("matplotlib.pyplot")

    print("\nAnalyzing Matrix data...")
    signal = np.random.default_rng(42).normal(50, 10, 1000)
    data = pd.DataFrame({"signal": signal})
    data["average"] = data["signal"].rolling(50).mean()
    glitches = data[np.abs(signal - signal.mean()) > 2.5 * signal.std()]
    print(f"Processing {len(data)} data points...")
    print(f"Found {len(glitches)} glitches")

    print("Generating visualization...")
    plt.figure(figsize=(10, 5))
    plt.plot(data["signal"], color="lightgray", label="Signal")
    plt.plot(data["average"], color="tab:blue", label="Average of last 50")
    plt.plot(glitches["signal"], "o", color="tab:red", label="Glitch")
    plt.title("Matrix signal (simulated)")
    plt.xlabel("Time")
    plt.ylabel("Strength")
    plt.legend()
    plt.savefig("matrix_analysis.png")
    print("\nAnalysis complete!")
    print("Results saved to: matrix_analysis.png")


def main() -> None:
    print("\nLOADING STATUS: Loading programs...")
    if check_dependencies():
        compare_managers()
        analyze_data()
    else:
        show_install_help()


if __name__ == "__main__":
    main()
