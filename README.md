# cli-json-guard

[![PyPI](https://img.shields.io/pypi/v/cli-json-guard)](https://pypi.org/project/cli-json-guard/)
[![CI](https://github.com/thesandeep-dev/cli-json-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/thesandeep-dev/cli-json-guard/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776ab)](https://pypi.org/project/cli-json-guard/)
[![PyPI downloads per month](https://img.shields.io/pypi/dm/cli-json-guard)](https://pypistats.org/packages/cli-json-guard)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](https://github.com/thesandeep-dev/cli-json-guard/blob/main/LICENSE)

Catch breaking changes in CLI JSON before they break your scripts. Describe the fields you read, pipe in a report, and get the exact path of any missing field or changed type. Extra fields are fine.

```sh
python -m pip install cli-json-guard
```

Python 3.11+ · No runtime dependencies · Local validation · No report values in diagnostics

## Try it in 30 seconds

Your script adds up counts. A count of `0` is valid. What happens if the next release sends `null`?

```sh
echo '{"count": "integer"}' > strict.json
echo '{"count": 0}' | cli-json-guard check strict.json
# OK: JSON matches contract

echo '{"count": null}' | cli-json-guard check strict.json
# $.count: expected integer, got null
```

The first check exits **0**. The second exits **1**, so CI can stop before the script runs. In Windows PowerShell 5.1, create the file with `'{"count": "integer"}' | Set-Content -Encoding UTF8 strict.json`.

If your script handles unknown counts, change the rule to `{"count": "integer?"}`. Now `null` passes, while `{}` still fails with `$.count: missing required field` and exit **1**.

[![Demo showing zero passing, null failing, then null passing with an explicit nullable rule](https://raw.githubusercontent.com/thesandeep-dev/cli-json-guard/main/docs/demo.gif)](https://github.com/thesandeep-dev/cli-json-guard/tree/main/examples/demo)

Replay the three checks from a checkout with `python examples/demo/run.py`.

## Check a real command

Try this in a new directory after installation. The first check reads every package's name and version from pip. The second uses a synthetic package with its version removed.

```sh
echo '[{"name":"string","version":"string"}]' > packages.json
python -m pip list --format=json --disable-pip-version-check | cli-json-guard check packages.json
echo '[{"name":"demo"}]' | cli-json-guard check packages.json
```

In Windows PowerShell 5.1, replace the first line with `'[{"name":"string","version":"string"}]' | Set-Content -Encoding UTF8 packages.json`.

Expect exit **0** for the installed packages and exit **1** with `$[0].version: missing required field` for the synthetic package. The last line fails on purpose, so leave it out of your CI job.

**Tried it on your own command?** [Share a result or suggest an integration](https://github.com/thesandeep-dev/cli-json-guard/issues/new?template=integration.md). A tool version, one field and the outcome are enough. Use synthetic examples and leave out private data.

| Example | What your script needs | Example failure |
| --- | --- | --- |
| [pip list](https://github.com/thesandeep-dev/cli-json-guard/blob/main/examples/README.md#pip-list) | Name and version strings | `$[1].version: missing required field` |
| [Ruff check](https://github.com/thesandeep-dev/cli-json-guard/blob/main/examples/README.md#ruff-check) | A filename, diagnostic and numeric position | `$[0].location.row: expected integer, got string` |
| [TokenScope profile](https://github.com/thesandeep-dev/cli-json-guard/blob/main/examples/README.md#tokenscope-profile) | Call counts and nullable input tokens | `$.usage.input_tokens: missing required field` |

Each [integration](https://github.com/thesandeep-dev/cli-json-guard/tree/main/examples) includes a contract, synthetic passing and failing inputs, and a live command.

## Fail CI on a breaking change

Commit `packages.json` alongside your code. Add this step to a GitHub Actions job after checkout and Python setup. Replace the pip command and contract with your own producer and the fields you rely on.

```yaml
- name: Check package report
  shell: bash
  run: |
    set -eo pipefail
    python -m pip install cli-json-guard==0.1.1
    python -m pip list --format=json --disable-pip-version-check | cli-json-guard check packages.json
```

`pipefail` propagates a producer failure even if the command printed valid JSON. For files, use `cli-json-guard check packages.json report.json`. Omit the second filename or pass `-` to read one JSON document from stdin.

| Exit | Meaning | Stream |
| --- | --- | --- |
| 0 | All required fields match | stdout |
| 1 | At least one compatibility failure | stderr |
| 2 | Invalid contract, malformed input, read failure or usage error | stderr |

Both inputs must be UTF-8 JSON, up to 16 MiB each. A UTF-8 BOM is accepted. The limit is 512 nested arrays or objects, counting the outermost container. This limit applies even to extra fields. Duplicate keys, unpaired Unicode surrogates, non-finite numbers and numbers beyond the Python parser's limits are rejected. The report is loaded in memory. Only the first 20 mismatches are shown.

Diagnostics show contract field names, array indexes and types. Report values and extra report keys are omitted. Keep secrets out of contract keys, filenames and shell commands. Use synthetic fixtures in public issues.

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

## Development

```sh
git clone https://github.com/thesandeep-dev/cli-json-guard.git
cd cli-json-guard
python -m pip install -e .
python -m unittest discover -s tests -v
```

[CI](https://github.com/thesandeep-dev/cli-json-guard/blob/main/.github/workflows/ci.yml) runs the suite and demo on Linux and Windows with Python 3.11 through 3.14. A separate Linux job exercises the [three live integrations](https://github.com/thesandeep-dev/cli-json-guard/blob/main/examples/README.md).

[Contribute an example](https://github.com/thesandeep-dev/cli-json-guard/blob/main/CONTRIBUTING.md) or [report a bug](https://github.com/thesandeep-dev/cli-json-guard/issues/new/choose) with a small synthetic input, expected result and actual exit code.

For possible vulnerabilities, follow the [security reporting instructions](https://github.com/thesandeep-dev/cli-json-guard/blob/main/SECURITY.md).

Released under the [MIT license](https://github.com/thesandeep-dev/cli-json-guard/blob/main/LICENSE).
