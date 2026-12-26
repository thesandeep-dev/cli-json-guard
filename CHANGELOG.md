# Changelog

## 0.1.0 — 2026-12-26

First public release. Check the JSON fields your scripts read and allow producers to add new fields without breaking the check.

- Read UTF-8 JSON from a file or stdin. Validate nested objects, arrays and nullable values.
- Diagnose missing fields and type changes by path without displaying report values.
- Return 0 for a match, 1 for a mismatch and 2 for invalid input.
- Try the included pip list contract and the synthetic usage reports.

Python 3.11 or newer is required. The CLI has no runtime dependencies.
