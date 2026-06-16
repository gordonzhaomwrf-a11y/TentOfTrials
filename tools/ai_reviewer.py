# tools/ai_reviewer.py
"""AI-powered code reviewer for Tent of Trials."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Protocol, Set, Tuple, Union


class Reviewable(Protocol):
    """Any object that can be reviewed by the AI reviewer."""
    def review(self) -> List[Issue]: ...


@dataclass
class Issue:
    line: int
    message: str
    severity: str  # 'error', 'warning', 'info'


@dataclass
class ReviewResult:
    file: Path
    issues: List[Issue]
    score: float


def parse_issues_from_json(output: str) -> List[Issue]:
    """Parse JSON output from linter."""
    data: List[dict] = json.loads(output)
    return [
        Issue(
            line=item.get("line", 0),
            message=item["message"],
            severity=item.get("severity", "warning"),
        )
        for item in data
    ]


def run_linter(path: Path) -> List[Issue]:
    """Run an external linter on the given file."""
    result = subprocess.run(
        ["python3", "-m", "pylint", "--output-format=json", str(path)],
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 1, 2, 4, 8):
        # pylint returns non-zero for warnings/errors
        pass
    return parse_issues_from_json(result.stdout)


def review_code(path: Path, linter: bool = True) -> ReviewResult:
    """Review a single file."""
    issues: List[Issue] = []
    if linter:
        issues.extend(run_linter(path))
    score = max(0.0, 10.0 - 0.5 * len(issues))
    return ReviewResult(file=path, issues=issues, score=score)


def review_directory(directory: Path, pattern: str = "*.py") -> Iterator[ReviewResult]:
    """Review all files matching pattern in directory."""
    for file in directory.rglob(pattern):
        yield review_code(file)


if __name__ == "__main__":
    import sys
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    if target.is_file():
        result = review_code(target)
        print(json.dumps({"file": str(result.file), "issues": [i.__dict__ for i in result.issues], "score": result.score}))
    else:
        results = list(review_directory(target))
        print(json.dumps([{"file": str(r.file), "issues": [i.__dict__ for i in r.issues], "score": r.score} for r in results]))
