# RepoDoctor

**Find missing repository maintenance basics before they become contributor friction.**

RepoDoctor is an experimental, dependency-free Python CLI that checks local projects for common open-source maintenance files. It is designed for maintainers onboarding contributors and reviewing repository readiness across projects.

## Quick start

Requires Python 3.11 or newer. From this repository:

```sh
python -m pip install .
repodoctor .
```

Alternatively, run directly from source without installing:

```sh
PYTHONPATH=src python -m repodoctor .
```

On PowerShell, set `$env:PYTHONPATH = "src"` first, then run `python -m repodoctor .`.

## Reports and CI

```sh
repodoctor /path/to/project
repodoctor . --format json --fail-on never
repodoctor . --format markdown --fail-on never > readiness.md
repodoctor . --fail-on warning --skip changelog
repodoctor --list-checks
```

The default exit code is 1 when a required check (severity error) is missing, otherwise 0. Use `--fail-on warning` for stricter gating, `--fail-on never` for reporting only, or `--fail-on info` to require all checks. Invalid targets and arguments return 2. Skipped checks are explicitly included in reports.

## What it checks

| ID | Severity | Recognition |
|---|---|---|
| readme | error | conventional README files |
| license | error | LICENSE, LICENCE, COPYING |
| contributing | warning | CONTRIBUTING.md in root, docs or .github |
| security | warning | SECURITY.md in root, docs or .github |
| changelog | info | conventional history/change log files |
| ci | warning | GitHub Actions or other common CI configuration files |
| tests | warning | conventional test names in immediate tests/test/spec folders or common root patterns |
| ignore | info | .gitignore |
| manifest | info | common build or package manifests |
| conduct | info | CODE_OF_CONDUCT.md in root or .github |

A pass means a recognized file contains non-whitespace bytes within the first 256 KiB. It does not certify correctness, license compliance, test coverage, security, or adoption. File layouts vary; use `--skip` to exclude checks that do not apply.

## Design and privacy

- Performs local filesystem inspection; no network access or runtime dependencies.
- Does not run code from the audited project or alter its files.
- Ignores symbolic links within the target and skips non-regular files.
- Does not output file contents. Reports list recognized relative filenames; review reports before sharing.
- JSON output has a versioned schema (`schema_version: 1`).

This is a first release candidate, not a comprehensive security scanner. It scans only documented conventional paths; it does not recursively discover all tests, parse workflow syntax, validate licenses, or harden against hostile concurrent filesystem changes. Do not treat a clean report as certification.

## Development

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [ROADMAP.md](ROADMAP.md) and [examples](examples/).

Licensed under [MIT](LICENSE).
