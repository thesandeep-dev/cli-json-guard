# cli-json-guard

[![CI](https://github.com/thesandeep-dev/cli-json-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/thesandeep-dev/cli-json-guard/actions/workflows/ci.yml)

Catch breaking changes in command-line JSON before they reach your scripts. Describe the fields you read, pipe in a report, and get an exit code for CI. Additional fields are welcome.

For example, a token count of `0` means something different from an unknown count of `null`. If your script expects an integer, the second report should stop the pipeline.

## Try it

Requires Python 3.11 or newer. The validator has no runtime dependencies and makes no network requests. Install the [0.1.0 wheel](https://github.com/thesandeep-dev/cli-json-guard/releases/tag/v0.1.0) and check a real command's output in Bash or PowerShell.

```sh
python -m pip install https://github.com/thesandeep-dev/cli-json-guard/releases/download/v0.1.0/cli_json_guard-0.1.0-py3-none-any.whl
cli-json-guard --version
echo '[{"name":"string","version":"string"}]' > packages.json
python -m pip list --format=json --disable-pip-version-check | cli-json-guard check packages.json
```

Use UTF-8 for the contract file. In Windows PowerShell 5.1, write the line with `Set-Content -Encoding UTF8` instead of `>`. If you prefer to try the bundled fixtures, install from the repository.

```sh
git clone https://github.com/thesandeep-dev/cli-json-guard.git
cd cli-json-guard
python -m pip install .
cli-json-guard check examples/contract.json examples/compatible.json
```

The first check prints `OK: JSON matches contract`. Now try the incompatible fixture.

```sh
cli-json-guard check examples/contract.json examples/breaking.json
```

```text
$.usage.input_tokens: expected integer, got null
$.usage.output_tokens: missing required field
$.sessions[0].calls: expected integer, got string
```

## Write a contract

Save the following JSON as `contract.json`.

```json
{
  "usage": {"input_tokens": "integer", "output_tokens": "integer?"},
  "sessions": [{"id": "string", "calls": "integer"}]
}
```

Each object key is required. A trailing `?` permits a null value while keeping the key required. Omit fields that your script does not use.

| Rule | Meaning |
| --- | --- |
| `"string"`, `"boolean"`, `"null"` | Match the specified JSON type |
| `"integer"` | An integer literal such as `0` or `-1`. Booleans, decimals and exponent notation fail. |
| `"number"` | An integer, decimal or exponent literal |
| `"integer?"` | An integer or null. Any type name except `null` can take the suffix. |
| `"object"`, `"array"` | Check the container type only |
| `{"id": "string"}` | Require a string field named `id` |
| `["integer"]` | Check every array item. Empty arrays pass. |

A contract can itself be an object, a single-item array rule or a type name. It uses a small project-specific format. Use a JSON Schema validator if you need standard JSON Schema keywords, numeric bounds or cross-field constraints.

## Use in a pipeline

Omit the report filename or use `-` to read one JSON document from standard input. In Bash, enable `pipefail` so a failure in the producing command also fails the pipeline.

```bash
set -o pipefail
cat examples/compatible.json | cli-json-guard check examples/contract.json
```

For a real command, replace `cat examples/compatible.json` with the tool that produces the report and adjust the contract. In PowerShell, use `Get-Content -Raw examples/compatible.json | cli-json-guard check examples/contract.json`.

| Exit | Meaning | Stream |
| --- | --- | --- |
| 0 | All required fields match | stdout |
| 1 | At least one compatibility failure | stderr |
| 2 | Invalid contract, malformed input, read failure or usage error | stderr |

Both inputs must be UTF-8 JSON, up to 16 MiB each. A UTF-8 BOM is accepted. Duplicate keys, non-finite numbers, excessive nesting and numbers beyond the Python parser's limits are rejected. The report is loaded in memory. Only the first 20 mismatches are shown.

Diagnostics show contract field names, array indexes and types. Report values and extra report keys are omitted. Keep secrets out of contract keys, filenames and shell commands. Use synthetic fixtures in public issues.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

The [workflow](.github/workflows/ci.yml) checks installation and runs the CLI on Linux and Windows with Python 3.11 and 3.14. Bug reports are welcome. Include a minimal synthetic contract and report, Python version, expected status and actual status.

Released under the [MIT license](LICENSE).
