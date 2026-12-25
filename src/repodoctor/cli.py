"""Command-line entry point."""
import argparse
import sys
from pathlib import Path
from . import __version__
from .audit import CHECKS, audit, exit_code, render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect conventional repository maintenance files without running repository code.")
    parser.add_argument("path", nargs="?", default=".", help="Local repository directory (default: current directory)")
    parser.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    parser.add_argument("--fail-on", choices=("never", "info", "warning", "error"), default="error", help="Exit 1 for missing checks at or above this severity.")
    parser.add_argument("--skip", action="append", default=[], metavar="ID", help="Skip a check by ID; repeat as needed.")
    parser.add_argument("--list-checks", action="store_true", help="List available check IDs.")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.list_checks:
        for check in CHECKS:
            print(f"{check.id}: {check.title} ({check.severity})")
        return 0
    try:
        findings = audit(Path(args.path), args.skip)
        print(render(findings, args.format))
        return exit_code(findings, args.fail_on)
    except (OSError, ValueError) as error:
        print(f"repodoctor: {error}", file=sys.stderr)
        return 2
