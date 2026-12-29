# Reporting a security issue

If a report could expose private data, affect release integrity or cause unsafe behavior in CI, [report it privately on GitHub](https://github.com/thesandeep-dev/cli-json-guard/security/advisories/new). Keep technical details out of public issues and pull requests.

If GitHub's private reporting form is unavailable, [open a contact request](https://github.com/thesandeep-dev/cli-json-guard/issues/new) titled “Request a private security contact”. Include only the request for a private channel. Wait for the maintainer to arrange one before sharing details.

## What to send privately

- The output of `cli-json-guard --version`, Python version and operating system.
- A minimal synthetic contract and report, the command used, the expected result and the observed impact.
- Whether the behavior occurs with stdin, a file or both.

Remove credentials, private paths, real reports and identifying data. If a credential was exposed, revoke or rotate it with the issuing service.

## Handling CI data

Diagnostics can contain contract keys, array indexes and types. Keep secrets out of contract keys and command arguments. Check the producer's exit status and avoid printing raw reports to shared logs. The CLI reads JSON into memory, so set resource limits appropriate to your runner.
