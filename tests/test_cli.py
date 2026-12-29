"""Exercise the actual module entry point, including stdout, stderr and status."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
FIXTURES = EXAMPLES / "fixtures"


class GuardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.contract = self.root / "consumer contract.json"

    def invoke(self, *args, data=b""):
        return subprocess.run(
            [sys.executable, "-m", "cli_json_guard", "check", *args],
            input=data,
            capture_output=True,
            timeout=10,
        )

    def check(self, rule, value):
        self.contract.write_text(json.dumps(rule), encoding="utf-8")
        return self.invoke(self.contract, data=json.dumps(value).encode())

    def test_compatible_file(self):
        p = self.invoke(EXAMPLES / "contract.json", EXAMPLES / "compatible.json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(b"OK", p.stdout)
        self.assertEqual(p.stderr, b"")

    def test_version(self):
        from cli_json_guard import __version__

        result = subprocess.run(
            [sys.executable, "-m", "cli_json_guard", "--version"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        self.assertEqual(result.stdout.strip(), f"cli-json-guard {__version__}")

    def test_pip_list_contract(self):
        rule = EXAMPLES / "pip-list.json"
        ok = self.invoke(rule, data=b'[{"name":"pip","version":"26.0","extra":true}]')
        self.assertEqual(ok.returncode, 0, ok.stderr)
        missing = self.invoke(rule, data=b'[{"name":"pip"}]')
        self.assertEqual(missing.returncode, 1)
        self.assertIn(b"$[0].version: missing required field", missing.stderr)

    def test_integration_fixtures_from_files_and_stdin(self):
        for name, contract in [
            ("pip", "pip-list"), ("ruff", "ruff-check"), ("tokenscope", "tokenscope-profile")
        ]:
            with self.subTest(tool=name):
                rule = EXAMPLES / f"{contract}.json"
                report = FIXTURES / f"{name}.json"
                for result in [self.invoke(rule, report), self.invoke(rule, "-", data=report.read_bytes())]:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.strip(), b"OK: JSON matches contract")
                    self.assertEqual(result.stderr, b"")

    def test_pip_pinpoints_later_package(self):
        p = self.invoke(EXAMPLES / "pip-list.json", FIXTURES / "pip-missing.json")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stderr.strip(), b"$[1].version: missing required field")

    def test_ruff_clean_run(self):
        p = self.invoke(EXAMPLES / "ruff-check.json", data=b"[]")
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_ruff_nested_row_type(self):
        p = self.invoke(EXAMPLES / "ruff-check.json", FIXTURES / "ruff-string-row.json")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stdout, b"")
        self.assertEqual(p.stderr.strip(), b"$[0].location.row: expected integer, got string")

    def test_ruff_diagnostics_omit_filename_and_message(self):
        item = json.loads((FIXTURES / "ruff.json").read_bytes())[0]
        item.update(filename="PRIVATE_PATH", message="PRIVATE_MESSAGE", location=None)
        p = self.invoke(EXAMPLES / "ruff-check.json", data=json.dumps([item]).encode())
        self.assertEqual(p.returncode, 1)
        self.assertIn(b"$[0].location: expected object, got null", p.stderr)
        self.assertNotIn(b"PRIVATE", p.stdout + p.stderr)

    def test_tokenscope_nullable_field_still_required(self):
        p = self.invoke(EXAMPLES / "tokenscope-profile.json", FIXTURES / "tokenscope-missing.json")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stderr.strip(), b"$.usage.input_tokens: missing required field")

    def test_tokenscope_measured_zero(self):
        report = json.loads((FIXTURES / "tokenscope.json").read_bytes())
        report["usage"].update(known_calls=1, unknown_usage_calls=0, input_tokens=0)
        p = self.invoke(EXAMPLES / "tokenscope-profile.json", data=json.dumps(report).encode())
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_tokenscope_rejects_string_count(self):
        report = json.loads((FIXTURES / "tokenscope.json").read_bytes())
        report["usage"]["input_tokens"] = "0"
        p = self.invoke(EXAMPLES / "tokenscope-profile.json", data=json.dumps(report).encode())
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stderr.strip(), b"$.usage.input_tokens: expected integer?, got string")

    def test_demo_contract_change_only_relaxes_null(self):
        demo = EXAMPLES / "demo"
        for name, status in [("strict", 1), ("nullable", 0)]:
            with self.subTest(contract=name):
                rule = demo / f"{name}.json"
                self.assertEqual(self.invoke(rule, demo / "zero.json").returncode, 0)
                self.assertEqual(self.invoke(rule, demo / "unknown.json").returncode, status)
                for data in (b'{}', b'{"count":false}', b'{"count":"0"}'):
                    self.assertEqual(self.invoke(rule, data=data).returncode, 1)

    def test_empty_array_is_compatible(self):
        self.assertEqual(self.check([{"id": "string"}], []).returncode, 0)

    def test_collects_failures_in_order(self):
        p = self.invoke(EXAMPLES / "contract.json", EXAMPLES / "breaking.json")
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stdout, b"")
        self.assertEqual(p.stderr.decode().splitlines(), [
            "$.usage.input_tokens: expected integer, got null",
            "$.usage.output_tokens: missing required field",
            "$.sessions[0].calls: expected integer, got string",
        ])

    def test_stdin_zero_and_extra_fields(self):
        self.assertEqual(self.check({"count": "integer"}, {"count": 0, "x": 1}).returncode, 0)

    def test_null_is_not_zero(self):
        self.assertEqual(self.check("integer", None).returncode, 1)

    def test_nullable_still_requires_key(self):
        self.assertEqual(self.check({"x": "integer?"}, {}).returncode, 1)

    def test_nullable_accepts_null_and_integer(self):
        for value in [None, 0, -2]:
            self.assertEqual(self.check("integer?", value).returncode, 0)

    def test_boolean_is_not_integer(self):
        self.assertEqual(self.check("integer", True).returncode, 1)

    def test_boolean_is_not_number(self):
        self.assertEqual(self.check("number", False).returncode, 1)

    def test_number_accepts_integers_and_fractions(self):
        for value in [42, 1.5]:
            self.assertEqual(self.check("number", value).returncode, 0)

    def test_decimal_literal_is_not_integer(self):
        self.assertEqual(self.check("integer", 2.0).returncode, 1)

    def test_nested_arrays(self):
        p = self.check([{"values": ["boolean"]}], [{"values": [True, 3]}])
        self.assertEqual(p.returncode, 1)
        self.assertIn(b"$[0].values[1]", p.stderr)

    def test_unusual_key_is_escaped(self):
        p = self.check({"x.y\n": "string"}, {})
        self.assertIn(b'$["x.y\\n"]', p.stderr)
        self.assertEqual(len(p.stderr.splitlines()), 1)

    def test_invalid_item_rule_even_on_empty_array(self):
        self.assertEqual(self.check(["unknown"], []).returncode, 2)

    def test_invalid_contract_forms(self):
        for rule in [[], [1, 2], 0, None, "null?", "bool", "string??"]:
            with self.subTest(rule=rule):
                self.assertEqual(self.check(rule, None).returncode, 2)

    def test_container_mismatches(self):
        for rule, value in [({}, []), (["string"], {}), ("array", None)]:
            self.assertEqual(self.check(rule, value).returncode, 1)

    def test_no_report_values_or_unknown_keys_in_errors(self):
        p = self.check({"age": "integer"}, {"age": "PRIVATE", "PRIVATE_KEY": 1})
        self.assertEqual(p.returncode, 1)
        self.assertNotIn(b"PRIVATE", p.stderr + p.stdout)

    def test_malformed_input_does_not_echo_data(self):
        for data in [b'{"x":PRIVATE}', b'\xffPRIVATE', b'', b'NaN', b'Infinity',
                     b'{"PRIVATE":1,"PRIVATE":2}', b'[] []', b'[' * 2000]:
            with self.subTest(data=data[:20]):
                p = self.invoke(EXAMPLES / "contract.json", "-", data=data)
                self.assertEqual(p.returncode, 2)
                self.assertNotIn(b"PRIVATE", p.stderr + p.stdout)
                self.assertNotIn(b"Traceback", p.stderr)

    def test_bad_contract_json(self):
        self.contract.write_bytes(b'{"x":"integer","x":"null"}')
        p = self.invoke(self.contract, data=b'{}')
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"contract", p.stderr)

    def test_escaped_duplicate_in_extra_field(self):
        self.contract.write_bytes(b'"object"')
        p = self.invoke(self.contract, data=br'{"extra":{"a":1,"\u0061":"PRIVATE"}}')
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b"")
        self.assertIn(b"duplicate key", p.stderr)
        self.assertNotIn(b"PRIVATE", p.stderr)

    def test_unpaired_surrogates_in_ignored_fields(self):
        self.contract.write_bytes(b'"object"')
        for data in (br'{"extra":["PRIVATE\ud800"]}', br'{"PRIVATE\udfff":0}'):
            with self.subTest(data=data):
                p = self.invoke(self.contract, data=data)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, b"")
                self.assertEqual(p.stderr.strip(), b"error: unpaired surrogate in report")

    def test_unpaired_surrogate_in_contract_key(self):
        self.contract.write_bytes(br'{"\ud800":"integer"}')
        p = self.invoke(self.contract, data=b'{}')
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b"")
        self.assertEqual(p.stderr.strip(), b"error: unpaired surrogate in contract")

    def test_paired_surrogate_and_literal_escape(self):
        self.contract.write_bytes(br'{"\ud83d\udca1":"string"}')
        p = self.invoke(self.contract, data='{"💡":"\\\\ud800"}'.encode())
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_report_nesting_limit_in_ignored_array(self):
        self.contract.write_bytes(b'"object"')
        for depth, status in [(512, 0), (513, 2)]:
            with self.subTest(depth=depth):
                data = b'{"extra":' + b'[' * (depth - 1) + b']' * (depth - 1) + b'}'
                p = self.invoke(self.contract, data=data)
                self.assertEqual(p.returncode, status, p.stderr)
                if status == 2:
                    self.assertEqual(p.stdout, b"")
                    self.assertIn(b"nesting is too deep", p.stderr)

    def test_contract_nesting_limit(self):
        self.contract.write_bytes(b'[' * 513 + b'"integer"' + b']' * 513)
        p = self.invoke(self.contract, data=b'[]')
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b"")
        self.assertIn(b"nesting is too deep", p.stderr)

    def test_utf8_bom(self):
        self.contract.write_bytes(b'\xef\xbb\xbf"object"')
        self.assertEqual(self.invoke(self.contract, data=b'\xef\xbb\xbf{}').returncode, 0)

    def test_missing_report_file(self):
        p = self.invoke(EXAMPLES / "contract.json", self.root / "missing")
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"cannot read report", p.stderr)

    def test_missing_contract_file(self):
        self.assertEqual(self.invoke(self.contract).returncode, 2)

    def test_truncates_errors(self):
        p = self.check(["null"], [1] * 21)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(len(p.stderr.splitlines()), 21)
        self.assertIn(b"additional errors omitted", p.stderr)

    def test_size_limit(self):
        p = self.invoke(EXAMPLES / "contract.json", data=b" " * (16 * 1024 * 1024 + 1))
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"16 MiB", p.stderr)
