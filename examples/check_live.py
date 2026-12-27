"""Check real reports without relying on a user's project or agent history."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def check(contract, command, *, source=None):
    report = subprocess.run(
        command,
        input=source,
        stdout=subprocess.PIPE,
        check=True,
        timeout=60,
    ).stdout
    print(contract, flush=True)
    subprocess.run(
        ["cli-json-guard", "check", HERE / contract],
        input=report,
        check=True,
        timeout=10,
    )
    # An empty array meets the contract but would skip all item checks.
    return json.loads(report)


def main():
    packages = check(
        "pip-list.json",
        [
            sys.executable,
            "-m",
            "pip",
            "list",
            "--format=json",
            "--disable-pip-version-check",
        ],
    )
    if not packages:
        raise SystemExit("Expected at least one installed package")

    findings = check(
        "ruff-check.json",
        [
            "ruff",
            "check",
            "--isolated",
            "--select",
            "F401",
            "--output-format=json",
            "--exit-zero",
            "--stdin-filename",
            "example.py",
            "-",
        ],
        source=b"import os\n",
    )
    if [item["code"] for item in findings] != ["F401"]:
        raise SystemExit("Expected exactly one unused import")

    with TemporaryDirectory() as home:
        subprocess.run(["tokenscope", "demo", "--out", home], check=True, timeout=30)
        profile = check(
            "tokenscope-profile.json",
            [
                "tokenscope",
                "profile",
                "--json",
                "--source",
                "hermes",
                "--home",
                home,
            ],
        )
        if profile["calls"] < 1:
            raise SystemExit("Expected a nonempty synthetic profile")


if __name__ == "__main__":
    main()
