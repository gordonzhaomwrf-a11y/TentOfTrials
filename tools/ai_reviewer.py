#!/usr/bin/env python3
"""AI-powered code reviewer for Tent of Trials."""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Sequence, Set, Tuple


class ReviewCallback(Protocol):
    """Protocol for callback functions used during review."""

    def __call__(self, file_path: str, issues: List[str]) -> None:
        ...


@dataclass
class ReviewResult:
    """Result from a single file review."""

    file_path: str
    issues: List[str]
    score: float


class CodeReviewer:
    """Reviewer that checks code quality and style."""

    def __init__(self, project_root: str) -> None:
        self.project_root: str = project_root
        self.ignore_patterns: Set[str] = {".git", "__pycache__", "node_modules", "target"}

    def collect_python_files(self, directory: Optional[str] = None) -> List[str]:
        """Recursively collect all .py files under a directory.

        Args:
            directory: Root directory to search. Defaults to project_root.

        Returns:
            List of absolute file paths.
        """
        if directory is None:
            directory = self.project_root
        py_files: List[str] = []
        for root, dirs, files in os.walk(directory):
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns]
            for f in files:
                if f.endswith(".py"):
                    full_path: str = os.path.join(root, f)
                    py_files.append(full_path)
        return py_files

    def lint_file(self, file_path: str) -> List[str]:
        """Run a simplified lint check on a single Python file.

        Args:
            file_path: Path to the file to lint.

        Returns:
            List of lint issues found.
        """
        issues: List[str] = []
        try:
            with open(file_path, "r", encoding="utf-8") as fh:
                lines: List[str] = fh.readlines()
        except (OSError, UnicodeDecodeError) as exc:
            issues.append(f"Cannot read file: {exc}")
            return issues

        for idx, line in enumerate(lines, start=1):
            stripped: str = line.rstrip("\n")
            if len(stripped) > 200:
                issues.append(f"Line {idx} exceeds 200 characters")
            if stripped.strip() == "":
                continue
            # Check for trailing whitespace
            if stripped != stripped.rstrip():
                issues.append(f"Line {idx} has trailing whitespace")
            # Check for missing newline at end of file
            if idx == len(lines) and not line.endswith("\n"):
                issues.append("File does not end with a newline")
        return issues

    def review_file(self, file_path: str, callback: Optional[ReviewCallback] = None) -> ReviewResult:
        """Review a single file and return results.

        Args:
            file_path: Path to the file to review.
            callback: Optional callback invoked with file path and issues.

        Returns:
            A ReviewResult with issues and a score.
        """
        issues: List[str] = self.lint_file(file_path)
        score: float = max(0.0, 1.0 - (len(issues) * 0.1))
        result = ReviewResult(file_path=file_path, issues=issues, score=score)
        if callback is not None:
            callback(file_path, issues)
        return result

    def review_all(self, directory: Optional[str] = None) -> List[ReviewResult]:
        """Review all Python files in a directory.

        Args:
            directory: Directory to review. Defaults to project_root.

        Returns:
            List of ReviewResult for each file found.
        """
        py_files: List[str] = self.collect_python_files(directory)
        results: List[ReviewResult] = []
        for file_path in py_files:
            result: ReviewResult = self.review_file(file_path)
            results.append(result)
        return results

    def generate_report(self, results: List[ReviewResult]) -> str:
        """Generate a human-readable report from review results.

        Args:
            results: List of ReviewResult objects.

        Returns:
            A formatted string report.
        """
        lines: List[str] = ["# AI Code Review Report", ""]
        total_issues: int = 0
        for result in results:
            lines.append(f"## {result.file_path}")
            lines.append(f"Score: {result.score:.2f}")
            if result.issues:
                total_issues += len(result.issues)
                for issue in result.issues:
                    lines.append(f"- {issue}")
            else:
                lines.append("- No issues found.")
            lines.append("")
        lines.append(f"**Total issues: {total_issues}**")
        return "\n".join(lines)

    def run_build(self) -> Dict[str, object]:
        """Run the project build script and return diagnostics.

        Returns:
            Dictionary with status and log content.
        """
        try:
            result: subprocess.CompletedProcess[str] = subprocess.run(
                ["python3", "build.py"],
                capture_output=True,
                text=True,
                check=False,
                cwd=self.project_root,
            )
            return {
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        except (FileNotFoundError) as exc:
            return {"error": str(exc)}


def main() -> None:
    """Entry point when run as script."""
    import sys

    project_root: str = os.path.dirname(os.path.abspath(__file__))
    reviewer: CodeReviewer = CodeReviewer(project_root)
    results: List[ReviewResult] = reviewer.review_all()
    report: str = reviewer.generate_report(results)
    print(report)
    sys.exit(0 if all(r.score >= 0.7 for r in results) else 1)


if __name__ == "__main__":
    main()
