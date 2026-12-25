"""Deterministic, bounded checks of conventional repository files."""
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
import json

MAX_READ = 256 * 1024


@dataclass(frozen=True)
class Check:
    id: str
    severity: str
    title: str
    candidates: tuple[str, ...]
    recommendation: str
    pattern: str = ""


@dataclass(frozen=True)
class Finding:
    id: str
    severity: str
    status: str
    title: str
    evidence: str
    recommendation: str


CHECKS = (
    Check("readme", "error", "README", ("README.md", "README.rst", "README.txt", "README"), "Explain purpose, installation and a minimal example."),
    Check("license", "error", "License file", ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE", "COPYING"), "Choose a suitable open-source license with the rights holder."),
    Check("contributing", "warning", "Contribution guide", ("CONTRIBUTING.md", "docs/CONTRIBUTING.md", ".github/CONTRIBUTING.md"), "Document setup, tests and how to submit changes."),
    Check("security", "warning", "Security policy", ("SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md"), "Provide a private vulnerability reporting route."),
    Check("changelog", "info", "Change log", ("CHANGELOG.md", "CHANGELOG", "CHANGES.md", "HISTORY.md"), "Record notable changes and version history."),
    Check("ci", "warning", "CI configuration", (".gitlab-ci.yml", "Jenkinsfile", ".circleci/config.yml", "azure-pipelines.yml"), "Automate relevant build and test checks.", ".github/workflows/*.y*ml"),
    Check("tests", "warning", "Test files", (), "Add meaningful automated tests for critical behavior.", "tests/*"),
    Check("ignore", "info", "Ignore rules", (".gitignore",), "Ignore local caches, build output and private configuration."),
    Check("manifest", "info", "Build or package manifest", ("pyproject.toml", "setup.py", "setup.cfg", "package.json", "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts", "composer.json", "Gemfile", "CMakeLists.txt", "Makefile"), "Document reproducible build or installation steps, as appropriate."),
    Check("conduct", "info", "Code of conduct", ("CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md"), "Define expectations and a reporting route for community conduct."),
)


def _safe_file(root: Path, candidate: Path) -> bool:
    """Ignore symbolic links, hidden external paths, and non-regular files."""
    try:
        rel = candidate.relative_to(root)
        current = root
        for part in rel.parts:
            current = current / part
            if current.is_symlink():
                return False
        return candidate.is_file()
    except (ValueError, OSError):
        return False


def _nonempty(root: Path, candidate: Path) -> bool:
    if not _safe_file(root, candidate):
        return False
    try:
        with candidate.open("rb") as handle:
            return bool(handle.read(MAX_READ).strip())
    except OSError:
        return False


def _pattern_matches(root: Path, pattern: str) -> Iterable[Path]:
    # These patterns only use fixed, immediate directories, not recursive globs.
    parent, _, file_pattern = pattern.rpartition("/")
    directory = root / parent
    current = root
    for part in Path(parent).parts:
        current /= part
        if current.is_symlink():
            return []
    if not directory.is_dir():
        return []
    return sorted(directory.glob(file_pattern))


def _test_file(path: Path) -> bool:
    name = path.name.lower()
    return (name.startswith("test_") or name.endswith(("_test.py", ".test.js", ".test.ts", ".spec.js", ".spec.ts", "_test.go", "_test.rs", "test.java")))


def audit(root: Path, skipped: Iterable[str] = ()) -> list[Finding]:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Audit target must be a directory.")
    skip = set(skipped)
    unknown = skip - {check.id for check in CHECKS}
    if unknown:
        raise ValueError("Unknown check ID(s): " + ", ".join(sorted(unknown)))
    results = []
    for check in CHECKS:
        if check.id in skip:
            results.append(Finding(check.id, check.severity, "skipped", check.title, "Skipped by request.", check.recommendation))
            continue
        candidates = [root / name for name in check.candidates]
        if check.pattern:
            candidates.extend(_pattern_matches(root, check.pattern))
        if check.id == "tests":
            for pattern in ("test/*", "spec/*", "test_*.py", "*_test.go"):
                candidates.extend(_pattern_matches(root, pattern))
            candidates = [path for path in candidates if _test_file(path)]
        present = sorted({path.relative_to(root).as_posix() for path in candidates if _nonempty(root, path)})
        results.append(Finding(
            check.id, check.severity, "pass" if present else "missing", check.title,
            ", ".join(present) if present else "No recognized non-empty regular file found.",
            check.recommendation,
        ))
    return results


def summary(findings: list[Finding]) -> dict[str, int]:
    return {status: sum(f.status == status for f in findings) for status in ("pass", "missing", "skipped")}


def render(findings: list[Finding], output: str) -> str:
    totals = summary(findings)
    if output == "json":
        return json.dumps({"schema_version": 1, "summary": totals, "findings": [asdict(f) for f in findings]}, indent=2, ensure_ascii=True)
    headline = f"{totals['pass']} passed | {totals['missing']} missing | {totals['skipped']} skipped"
    if output == "markdown":
        lines = ["# RepoDoctor readiness report", "", headline, "", "| Check | Status | Severity | Evidence |", "|---|---|---|---|"]
        def cell(value: str) -> str:
            return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", " ").replace("<", "&lt;").replace(">", "&gt;")
        for f in findings:
            lines.append("| " + " | ".join(cell(v) for v in (f.title, f.status, f.severity, f.evidence)) + " |")
        lines.extend(["", "## Recommendations", ""])
        lines.extend(f"- **{f.id}:** {f.recommendation}" for f in findings if f.status == "missing")
        return "\n".join(lines)
    lines = ["RepoDoctor readiness report", headline, ""]
    for f in findings:
        evidence = ascii(f.evidence)[1:-1]
        lines.append(f"[{f.status.upper():7}] {f.id:13} ({f.severity}) {evidence}")
        if f.status == "missing":
            lines.append(f"          {f.recommendation}")
    return "\n".join(lines)


def exit_code(findings: list[Finding], fail_on: str) -> int:
    levels = {"info": 0, "warning": 1, "error": 2}
    if fail_on == "never":
        return 0
    return int(any(f.status == "missing" and levels[f.severity] >= levels[fail_on] for f in findings))
