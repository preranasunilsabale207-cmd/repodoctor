# Contributing

Thank you for considering a contribution. Start with a small, reproducible issue or improvement.

1. Fork the public repository and create a focused branch.
2. Use Python 3.11+ and run `python -m pip install .`, or use the source-only commands in the README.
3. For changes to check logic, add tests covering both recognized and missing files.
4. Run `PYTHONPATH=src python -m unittest discover -s tests -v`.
5. In a pull request, describe what changes, why, how you tested it and any limitations.

Prefer deterministic checks that don't execute audited repository code, require external services, report file contents, or silently change projects. Discuss destructive or network-dependent proposals before implementation.

Maintainers should review the diff and CI results, request changes when necessary, and record the rationale for non-obvious decisions. Do not include secrets or private repository contents in issues. Contributions are offered under the project's MIT license.

AI-assisted contributions are welcome when the contributor understands and verifies them. Do not submit invented test results or adoption metrics.
