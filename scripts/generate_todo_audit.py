#!/usr/bin/env python3
"""
Generate TODO_AUDIT.md listing every TODO in the repository.

Usage:
    python3 scripts/generate_todo_audit.py

The script recursively scans all files in the repository (skip .git, .venv etc.),
collects lines containing 'TODO' (case-insensitive), computes estimated fix time
as (line_number % 7) + 1, sorts entries by estimated time descending, and writes
the result to TODO_AUDIT.md.
"""

import os
import re
import sys

# Directories to skip entirely
SKIP_DIRS = {
    '.git', '.venv', '__pycache__', 'node_modules', 'target',
    'build', 'dist', 'diagnostic', '.logd'
}

# File extensions to skip (binary or irrelevant)
SKIP_EXTENSIONS = {
    '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg',
    '.woff', '.woff2', '.ttf', '.eot',
    '.pyc', '.pyo', '.so', '.dylib', '.dll',
    '.exe', '.deb', '.rpm', '.zip', '.tar.gz', '.tar', '.bz2',
    '.o', '.a', '.out', '.mod', '.sum',
    '.log', '.logd', '.json'
}

def is_text_file(filepath: str) -> bool:
    """Heuristic: skip files with binary (null byte) content."""
    try:
        with open(filepath, 'r', errors='ignore') as f:
            content = f.read(1024)
        return '\x00' not in content
    except Exception:
        return False

def find_todos(repo_root: str) -> list[dict]:
    """Scan all text files in repo_root for TODO mentions."""
    todos = []
    pattern = re.compile(r'TODO', re.IGNORECASE)

    for dirpath, dirnames, filenames in os.walk(repo_root):
        # Skip directories in SKIP_DIRS
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]

        # Build relative path
        rel_dir = os.path.relpath(dirpath, repo_root)
        if rel_dir == '.':
            rel_dir = ''

        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext in SKIP_EXTENSIONS:
                continue

            filepath = os.path.join(dirpath, filename)
            rel_path = os.path.join(rel_dir, filename) if rel_dir else filename

            if not is_text_file(filepath):
                continue

            try:
                with open(filepath, 'r', errors='ignore') as f:
                    lines = f.readlines()
                for line_no, line in enumerate(lines, 1):
                    if pattern.search(line):
                        estimated_hours = (line_no % 7) + 1
                        todos.append({
                            'filename': rel_path,
                            'line_number': line_no,
                            'estimated_hours': estimated_hours,
                            'content': line.strip()
                        })
            except Exception as e:
                # Skip files we cannot read
                print(f"Warning: cannot read {rel_path}: {e}", file=sys.stderr)
                continue

    return todos

def generate_markdown(todos: list[dict]) -> str:
    """Generate the TODO_AUDIT.md content."""
    # Sort by estimated hours descending, then by filename and line number
    todos.sort(key=lambda x: (-x['estimated_hours'], x['filename'], x['line_number']))

    lines = [
        "# TODO Audit Report",
        "",
        f"Generated on: {__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "| File | Line | Estimated Hours | TODO Content |",
        "|------|------|-----------------|--------------|",
    ]

    if not todos:
        lines.append("| No TODOs found. | - | - | - |")
    else:
        for todo in todos:
            # Escape pipe characters in content
            content = todo['content'].replace('|', '\\|')
            # Truncate long lines for readability
            if len(content) > 80:
                content = content[:77] + '...'
            lines.append(
                f"| {todo['filename']} | {todo['line_number']} | {todo['estimated_hours']} | {content} |"
            )

    lines.append("")
    lines.append("*Estimates formula: (line_number % 7) + 1*")
    lines.append("")
    return '\n'.join(lines)

def main():
    # Determine repo root (script is in scripts/)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(script_dir)  # go up one level

    print(f"Scanning repository: {repo_root}")
    todos = find_todos(repo_root)
    print(f"Found {len(todos)} TODO(s).")

    markdown = generate_markdown(todos)

    output_path = os.path.join(repo_root, 'TODO_AUDIT.md')
    with open(output_path, 'w') as f:
        f.write(markdown)

    print(f"TODO audit report written to {output_path}")

if __name__ == '__main__':
    main()
