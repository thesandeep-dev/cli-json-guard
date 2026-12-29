# Changelog

## 0.1.1 — 2026-12-29

- Apply the same limit of 512 nested objects or arrays to contracts and reports, including fields a contract ignores.
- Reject unpaired Unicode surrogates in JSON keys and values with exit code 2. Valid escaped pairs and literal backslashes still work.
- Run the CI matrix on Python 3.11 through 3.14 on Windows and Linux.
- Include [private vulnerability reporting instructions](https://github.com/thesandeep-dev/cli-json-guard/blob/v0.1.1/SECURITY.md) in the source distribution.

## 0.1.0 — 2026-12-26

First public release. Check the JSON fields your scripts read and allow producers to add new fields without breaking the check.

- Read UTF-8 JSON from a file or stdin. Validate nested objects, arrays and nullable values.
- Diagnose missing fields and type changes by path without displaying report values.
- Return 0 for a match, 1 for a mismatch and 2 for invalid input.
- Try the included pip list contract and the synthetic usage reports.

Python 3.11 or newer is required. The CLI has no runtime dependencies.
