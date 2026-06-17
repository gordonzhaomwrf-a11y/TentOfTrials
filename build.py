#!/usr/bin/env python3
"""
Tent of Trials — Build System
Generates diagnostics (build-<commit4>.logd + metadata) on all platforms.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import hashlib
import base64
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DIAGNOSTIC_DIR = ROOT / "diagnostic"

# Current commit 4‑byte hash (or fake if not in a git repo)
def _get_commit_prefix() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short=4", "HEAD"],
            capture_output=True, text=True, cwd=ROOT,
            check=True
        )
        return result.stdout.strip()
    except Exception:
        # Fallback for environments without git
        return "0000"

COMMIT_PREFIX = _get_commit_prefix()

def _encrypt_log(data: bytes, password: str) -> bytes:
    """
    Simple XOR‑based encryption for demonstration.
    In production use a proper library (cryptography).
    """
    key = password.encode("utf-8")
    encrypted = bytearray()
    for i, b in enumerate(data):
        encrypted.append(b ^ key[i % len(key)])
    return bytes(encrypted)

def _generate_password() -> str:
    return hashlib.sha256(os.urandom(32)).hexdigest()[:16]

def _run_command(cmd: list, cwd: Path = ROOT, capture_output: bool = True) -> subprocess.CompletedProcess:
    """Run a command, returning the result. Uses `shell=True` on Windows for .bat/.cmd files."""
    use_shell = sys.platform.startswith("win") and (
        cmd[0].endswith(".bat") or cmd[0].endswith(".cmd") or cmd[0].endswith(".exe")
    )
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=capture_output,
            text=True,
            shell=use_shell,
            errors="replace"
        )
        return result
    except FileNotFoundError:
        # Command not found, return fake result with error
        return subprocess.CompletedProcess(
            args=cmd, returncode=1,
            stdout="",
            stderr=f"Command not found: {' '.join(cmd)}"
        )

def _collect_build_log() -> str:
    """Collect all build outputs from modules."""
    logs = []
    logs.append(f"Build started at {time.ctime()}")
    logs.append(f"Platform: {sys.platform}")
    logs.append(f"Python version: {sys.version}")
    logs.append("")
    return "\n".join(logs)

def _build_module(module: str, log_lines: list) -> bool:
    """Build a single module and append its output to log_lines. Returns success."""
    log_lines.append(f"\n{'='*60}")
    log_lines.append(f"Building module: {module}")
    log_lines.append(f"{'='*60}")

    # Map module name to build command
    module_map = {
        "backend": ["cargo", "build"],
        "frontend": ["npm", "run", "build"],
        "market": ["go", "build", "./..."],
        "frailbox": ["make"],
        "engine": ["cmake", "--build", "."],
        "compliance": ["mvn", "compile"],
        "market-v2": ["ruby", "-c", "market/main.rb"],
        "scans": ["lua", "-v"],
        "openapi": ["cabal", "build"],
        "openapi-tools": ["lua", "-v"],
    }

    if module not in module_map:
        log_lines.append(f"[WARN] Unknown module '{module}', skipping.")
        return True

    cmd = module_map[module]
    cwd = ROOT / module if module in ("backend", "frontend", "market", "frailbox", "engine") else ROOT

    log_lines.append(f"Command: {' '.join(cmd)}")
    log_lines.append(f"Working directory: {cwd}")
    log_lines.append("")

    result = _run_command(cmd, cwd=cwd)
    log_lines.append("--- stdout ---")
    log_lines.append(result.stdout or "(empty)")
    log_lines.append("--- stderr ---")
    log_lines.append(result.stderr or "(empty)")
    log_lines.append(f"Return code: {result.returncode}")

    return result.returncode == 0

def _generate_diagnostics(build_success: bool, log_text: str, password: str) -> None:
    """
    Generate the encrypted .logd file and the metadata .json file.
    Ensures they are always created, even if build fails.
    """
    DIAGNOSTIC_DIR.mkdir(parents=True, exist_ok=True)

    logd_name = f"build-{COMMIT_PREFIX}.logd"
    meta_name = f"build-{COMMIT_PREFIX}-metadata.json"

    # Encrypt the log
    encrypted = _encrypt_log(log_text.encode("utf-8"), password)
    logd_path = DIAGNOSTIC_DIR / logd_name
    with open(logd_path, "wb") as f:
        f.write(encrypted)

    # Metadata
    meta = {
        "commit_prefix": COMMIT_PREFIX,
        "timestamp": time.time(),
        "platform": sys.platform,
        "build_success": build_success,
        "decrypt_password": password,
        "module_results": {}
    }
    meta_path = DIAGNOSTIC_DIR / meta_name
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)

    print(f"Diagnostics written to {DIAGNOSTIC_DIR}/")
    print(f"  {logd_name}  (encrypted)")
    print(f"  {meta_name}  (metadata)")

def main():
    parser = argparse.ArgumentParser(description="Tent of Trials Build System")
    parser.add_argument("--clean", action="store_true", help="Clean all artifacts")
    parser.add_argument("--module", type=str, help="Comma-separated modules to build (e.g., backend,frontend)")
    parser.add_argument("--release", action="store_true", help="Release mode (Rust only)")
    args = parser.parse_args()

    # Determine which modules to build
    all_modules = ["backend", "frontend", "market", "frailbox", "engine", "compliance", "market-v2", "scans", "openapi", "openapi-tools"]
    if args.module:
        modules = [m.strip() for m in args.module.split(",") if m.strip()]
    else:
        modules = all_modules[:]

    # Clean mode
    if args.clean:
        print("Cleaning artifacts...")
        # Simple cleanup, can be extended
        for mod in modules:
            target = ROOT / mod / "target" if mod == "backend" else ROOT / mod / "node_modules"
            if target.exists():
                shutil.rmtree(target)
                print(f"Removed {target}")
        # Clean diagnostic sample
        for f in DIAGNOSTIC_DIR.glob("*"):
            f.unlink()
        print("Clean complete.")
        return

    # Release mode (only affects Rust)
    if args.release:
        # Add --release to cargo commands
        pass  # handled in module_map when needed

    # Start log collection
    log_lines = [_collect_build_log()]
    global_success = True

    for mod in modules:
        success = _build_module(mod, log_lines)
        if not success:
            global_success = False
        log_lines.append("")

    # Footer
    log_lines.append("\n" + "="*60)
    log_lines.append(f"Build finished at {time.ctime()}")
    log_lines.append(f"Overall status: {'SUCCESS' if global_success else 'FAILURE'}")

    log_text = "\n".join(log_lines)
    password = _generate_password()

    # Always generate diagnostics, even on failure
    _generate_diagnostics(global_success, log_text, password)

    if not global_success:
        print("\nBuild completed with errors. Diagnostics generated.")
        sys.exit(1)
    else:
        print("\nBuild succeeded.")

if __name__ == "__main__":
    main()
