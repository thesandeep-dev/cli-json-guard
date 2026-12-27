# Check JSON from pip, Ruff and TokenScope

Run these examples from the repository root in an activated Python environment. Install the guard with `python -m pip install cli-json-guard`. Each pair of fixture commands works offline. The first should exit 0 and the second should exit 1. The fixtures are synthetic excerpts.

To run **all three live checks** in Bash or PowerShell, use the same optional tool versions as CI.

```sh
python -m pip install ruff==0.17.8 tokenscope-ai==0.10.0
python examples/check_live.py
```

The [runner](check_live.py) checks that each command succeeded and produced nonempty data. It keeps reports in memory and creates a temporary home for TokenScope. For the individual Bash pipelines below, use `set -o pipefail` so a failed producer stops the pipeline too.

## pip list

An inventory script reads each package's name and version. The [contract](pip-list.json) tolerates extra fields such as the path of an editable install.

```sh
python -m pip list --format=json --disable-pip-version-check | cli-json-guard check examples/pip-list.json
```

Try a report where only the second package loses its version.

```sh
cli-json-guard check examples/pip-list.json examples/fixtures/pip.json
cli-json-guard check examples/pip-list.json examples/fixtures/pip-missing.json
# $[1].version: missing required field
```

## Ruff check

A pull request annotator uses the diagnostic code, message, filename, row and column. The [contract](ruff-check.json) checks each finding. A clean run returns `[]`, so feed Ruff an unused import to exercise the item rule.

```sh
echo 'import os' | ruff check --isolated --select F401 --output-format=json --exit-zero --stdin-filename example.py - | cli-json-guard check examples/ruff-check.json
```

`--exit-zero` lets this example inspect the intentional finding. Keep your normal lint step separate and omit that flag there. A valid JSON report can still contain lint errors.

```sh
cli-json-guard check examples/ruff-check.json examples/fixtures/ruff.json
cli-json-guard check examples/ruff-check.json examples/fixtures/ruff-string-row.json
# $[0].location.row: expected integer, got string
```

## TokenScope profile

A dashboard distinguishes a measured zero from unknown token usage. The [contract](tokenscope-profile.json) requires integer call counts and permits `null` for `usage.input_tokens`. It targets the aggregate profile. Use a separate contract for a session timeline.

Install the `tokenscope-ai` distribution. In Bash, create a fresh demo home and point both commands at it. The runner above handles temporary directory cleanup automatically on both platforms.

```bash
demo_home=$(mktemp -d) &&
  tokenscope demo --out "$demo_home" &&
  tokenscope profile --json --source hermes --home "$demo_home" | cli-json-guard check examples/tokenscope-profile.json
```

This manual example leaves the synthetic home at `"$demo_home"`. Keep `--home` in the command to avoid reading your own history.

```sh
cli-json-guard check examples/tokenscope-profile.json examples/fixtures/tokenscope.json
cli-json-guard check examples/tokenscope-profile.json examples/fixtures/tokenscope-missing.json
# $.usage.input_tokens: missing required field
```

These rules check the fields a consumer reads. For the full report format, see [TokenScope's profile schema](https://github.com/bdaly3412/tokenscope/blob/main/schemas/profile.json).
