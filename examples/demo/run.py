"""Replay the README demo with the installed console command."""

import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = [
    ("strict.json", "zero.json", 0),
    ("strict.json", "unknown.json", 1),
    ("nullable.json", "unknown.json", 0),
]


def main():
    for contract, report, expected in CASES:
        command = ["cli-json-guard", "check", contract, report]
        for name in (contract, report):
            print(name, (HERE / name).read_text(encoding="utf-8").strip())
        print("$", *command)
        result = subprocess.run(
            command,
            cwd=HERE,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=10,
        )
        print(result.stdout, end="")
        print(f"exit {result.returncode}\n")
        if result.returncode != expected:
            raise SystemExit(f"Expected exit {expected} for {contract} and {report}")


if __name__ == "__main__":
    main()
