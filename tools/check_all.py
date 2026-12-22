from pathlib import Path
import subprocess
import tomllib


def main():
    tasks = tomllib.loads(Path("mise.toml").read_text())["tasks"]
    checks = ["test", "oracle"]
    checks.extend(name for name in tasks if name.startswith("test-") and name != "test-all")
    for name in checks:
        subprocess.run(["mise", "run", name], check=True)
    print(f"Passed all {len(checks)} verification tasks.")


if __name__ == "__main__":
    main()
