"""Collect and index local Qubot markdown reports (solo-scale PR artifact workflow)."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parents[2] / "reports" / "qubot"
INDEX_PATH = REPORT_DIR / "index.md"

_QUESTION_RE = re.compile(r"^\*\*Question:\*\*\s*(.+)$", re.MULTILINE)
_ROUTE_RE = re.compile(r"- \*\*route\*\*:\s*\w+\s*/\s*`([^`]+)`")
_DATA_AS_OF_RE = re.compile(r"- \*\*data_as_of\*\*:\s*(\S+)")
_CTX_RE = re.compile(r"- \*\*context_version\*\*:\s*`([^`]+)`")


@dataclass
class ReportEntry:
    path: Path
    name: str
    question: str
    route: str
    data_as_of: str
    context_version: str
    mtime: float


def _escape_md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def parse_report(path: Path, *, text: str | None = None) -> ReportEntry | None:
    try:
        text = text if text is not None else path.read_text(encoding="utf-8")
    except OSError:
        return None
    qm = _QUESTION_RE.search(text)
    rm = _ROUTE_RE.search(text)
    dm = _DATA_AS_OF_RE.search(text)
    cm = _CTX_RE.search(text)
    if not qm:
        return None
    stat = path.stat()
    return ReportEntry(
        path=path,
        name=path.name,
        question=qm.group(1).strip(),
        route=rm.group(1) if rm else "unknown",
        data_as_of=dm.group(1) if dm else "",
        context_version=cm.group(1) if cm else "",
        mtime=stat.st_mtime,
    )


_EMPTY_CTX = "e3b0c44298fc"
_EVAL_MARKERS = ("context off", "context on", "[eval]", "parity probe")


def _is_curated_report(entry: ReportEntry) -> bool:
    """User-facing reports for PR bundles — skip eval harness noise by default."""
    if entry.route == "unknown":
        return False
    if entry.context_version.startswith(_EMPTY_CTX):
        return False
    ql = entry.question.lower()
    if any(m in ql for m in _EVAL_MARKERS):
        return False
    return True


def collect_reports(
    limit: int = 50,
    *,
    include_eval: bool = False,
    surface: str | None = None,
) -> list[ReportEntry]:
    if not REPORT_DIR.exists():
        return []
    entries: list[ReportEntry] = []
    for path in sorted(REPORT_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        if path.name == "index.md":
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        entry = parse_report(path, text=raw)
        if not entry:
            continue
        if not include_eval and not _is_curated_report(entry):
            continue
        if surface and f"surface: {surface}" not in raw:
            continue
        entries.append(entry)
        if len(entries) >= limit:
            break
    return entries


def write_index(
    entries: list[ReportEntry] | None = None,
    *,
    include_eval: bool = False,
) -> str:
    entries = (
        entries
        if entries is not None
        else collect_reports(include_eval=include_eval)
    )
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if not entries:
        body = f"""# Qubot report index

_Updated: {now}_

_No reports yet. Run `make ask Q="..."` or use the API to generate reports._
"""
    else:
        rows = "\n".join(
            f"| [{e.name}]({e.name}) | {_escape_md_cell(e.question[:80])} | `{e.route}` | "
            f"{e.data_as_of} | `{e.context_version[:12]}` |"
            for e in entries
        )
        body = f"""# Qubot report index

_Updated: {now} · {len(entries)} report(s)_

| report | question | route | data_as_of | context_version |
|--------|----------|-------|------------|-----------------|
{rows}
"""
    INDEX_PATH.write_text(body, encoding="utf-8")
    return str(INDEX_PATH)


def bundle_reports(limit: int = 50, *, include_eval: bool = False) -> str:
    """Regenerate index from recent reports (curated by default)."""
    return write_index(
        collect_reports(limit=limit, include_eval=include_eval),
        include_eval=include_eval,
    )


def _git_dirty() -> bool:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        return bool(out.stdout.strip())
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _gh_available() -> bool:
    try:
        subprocess.run(["gh", "--version"], capture_output=True, check=True, timeout=5)
        return True
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


def create_report_pr(
    *,
    dry_run: bool = False,
    allow_dirty: bool = False,
    branch: str = "qubot-report-bundle",
) -> int:
    """Optional PR workflow — never auto-commits to main or auto-merges."""
    if not _gh_available():
        print("REFUSED: GitHub CLI (gh) is not installed.")
        return 1

    dirty = _git_dirty()
    if dirty and not allow_dirty and not dry_run:
        print(
            "REFUSED: working tree is dirty. Commit or stash first, "
            "or pass ALLOW_DIRTY=1 / allow_dirty=True."
        )
        return 1
    if dirty and dry_run:
        print("NOTE: working tree is dirty — non-dry-run would refuse without ALLOW_DIRTY=1.")

    bundle_reports()
    cmds = [
        ["git", "checkout", "-b", branch],
        ["git", "add", "reports/qubot/index.md"],
        ["git", "commit", "-m", "chore: refresh Qubot report index"],
        ["git", "push", "-u", "origin", branch],
        ["gh", "pr", "create", "--title", "Qubot report bundle", "--body", "Automated report index refresh."],
        ["git", "checkout", "-"],
    ]
    for cmd in cmds:
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            continue
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            print(f"FAILED: {' '.join(cmd)} (exit {result.returncode})")
            return result.returncode
    if dry_run:
        print("DRY-RUN complete — no git/gh commands executed.")
    else:
        print("PR workflow finished (not auto-merged); restored previous branch.")
    return 0