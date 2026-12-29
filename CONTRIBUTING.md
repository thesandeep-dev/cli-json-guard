# Contributing

For suspected vulnerabilities, follow [SECURITY.md](SECURITY.md) before opening a public issue.

## Reproduce a problem

[Open an issue](https://github.com/thesandeep-dev/cli-json-guard/issues/new/choose) with your operating system, Python version, `cli-json-guard --version`, command, expected exit code and actual result. Use a small synthetic contract and report. Remove tokens, paths, project names and private field names from examples and screenshots.

## Run the checks

From the repository root in a virtual environment, run the following commands.

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
python examples/demo/run.py
```

The demo deliberately shows one failed check. The script exits 0 when all three results match the documented behavior. The [optional integration checks](examples/README.md) require Ruff and TokenScope.

## Propose a change

- For a bug, add a regression test that exercises the CLI. Verify the exit code, output stream and diagnostic path. Check that report values stay private.
- For an integration, describe the consumer, include a minimal contract and add one valid and one breaking synthetic fixture. Show a reproducible command and consider the producer's exit status.
- Keep the validator free of runtime dependencies. Mention any changes to the contract format or exit codes in the pull request.
- Include the commands you ran and the results. Use a focused pull request so reviewers can reproduce the change.
