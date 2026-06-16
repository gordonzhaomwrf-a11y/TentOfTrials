#!/usr/bin/env python3
"""
Tent of Trials - Unified Build Tool

Builds all modules, generates encrypted diagnostics (.logd) and metadata.
"""

import os
import sys
import subprocess
import json
import hashlib
import base64
import zlib
import uuid
import tempfile
import platform
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DIAGNOSTIC_DIR = Path("diagnostic")
ENCODING = "utf-8"

MODULES = {
    "backend": {
        "dir": "backend",
        "build_cmd": ["cargo", "build", "--manifest-path", "backend/Cargo.toml"],
        "clean_cmd": ["cargo", "clean", "--manifest-path", "backend/Cargo.toml"],
        "release_flag": "--release",
    },
    "market": {
        "dir": "market",
        "build_cmd": ["go", "build", "./..."],
        "clean_cmd": ["go", "clean", "-cache"],
        "release_flag": "",
    },
    "frailbox": {
        "dir": "frailbox",
        "build_cmd": ["make", "-C", "frailbox"],
        "clean_cmd": ["make", "-C", "frailbox", "clean"],
        "release_flag": "",
    },
    "engine": {
        "dir": "frailbox/engine",
        "build_cmd": ["cmake", "--build", "frailbox/engine/build"],
        "clean_cmd": ["cmake", "--build", "frailbox/engine/build", "--target", "clean"],
        "release_flag": "",
    },
    "frontend": {
        "dir": ".",
        "build_cmd": ["npm", "run", "build"],
        "clean_cmd": ["npm", "run", "clean"],
        "release_flag": "",
    },
    "compliance": {
        "dir": ".",
        "build_cmd": ["gradle", "build"],
        "clean_cmd": ["gradle", "clean"],
        "release_flag": "",
    },
    "market-v2": {
        "dir": ".",
        "build_cmd": ["ruby", "-c", "market_v2/main.rb"],
        "clean_cmd": ["rm", "-rf", "market_v2/tmp"],
        "release_flag": "",
    },
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

IS_WINDOWS = platform.system() == "Windows"


def get_commit_hash() -> str:
    """Return first 8 hex chars of current commit (or random if unavailable)."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            return result.stdout.strip()[:8]
    except Exception:
        pass
    return uuid.uuid4().hex[:8]


def run_build(module_name: str, cmd: list, cwd: str, capture_output: bool = True) -> int:
    """Run a command and return (returncode, stdout+stderr)."""
    # On Windows, avoid showing console window
    kwargs = {}
    if IS_WINDOWS:
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        # Use shell for commands that require shell features on Windows
        # But we try to avoid shell for security; assume commands work

    result = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=capture_output,
        text=True,
        timeout=600,  # 10 min timeout
        **kwargs
    )
    combined = result.stdout
    if result.stderr:
        combined += f"\n--- STDERR ---\n{result.stderr}"
    return result.returncode, combined


def encrypt_log(data: str) -> tuple[str, str]:
    """
    Encrypt log data using XOR with random key.
    Returns (base64-encoded ciphertext, hex-encoded password).
    """
    password = os.urandom(16)
    key = hashlib.sha256(password).digest()
    plain_bytes = data.encode("utf-8")
    encrypted = bytearray(len(plain_bytes))
    for i in range(len(plain_bytes)):
        encrypted[i] = plain_bytes[i] ^ key[i % len(key)]
    # Compress before base64 encoding (optional, but reduces size)
    compressed = zlib.compress(bytes(encrypted))
    b64 = base64.b64encode(compressed).decode("ascii")
    return b64, password.hex()


def gather_system_info() -> dict:
    """Collect environment info for diagnostics."""
    info = {
        "os": platform.system(),
        "os_version": platform.version(),
        "python_version": sys.version,
        "timestamp": datetime.utcnow().isoformat(),
        "cwd": os.getcwd(),
        "modules": list(MODULES.keys()),
    }
    # Add env vars (sanitize passwords? just include for now)
    for key in ["PATH", "HOME", "USER", "TEMP"]:
        if key in os.environ:
            info[key] = os.environ[key]
    return info


def write_diagnostics(all_logs: str, results: dict[str, int], commit: str):
    """Write encrypted log and metadata to diagnostic directory."""
    DIAGNOSTIC_DIR.mkdir(parents=True, exist_ok=True)

    # Build content: combine system info and all logs
    content = json.dumps(gather_system_info(), indent=2) + "\n\n" + all_logs

    cipher_b64, password = encrypt_log(content)

    log_filename = f"build-{commit}.logd"
    meta_filename = f"build-{commit}-metadata.json"

    # Write encrypted log
    (DIAGNOSTIC_DIR / log_filename).write_text(cipher_b64, encoding="ascii")

    # Write metadata
    metadata = {
        "commit": commit,
        "timestamp": datetime.utcnow().isoformat(),
        "decrypt_password": password,
        "modules": results,
        "algorithm": "xor+sha256",
        "note": "Decrypt: use password to XOR each byte with SHA-256(password) cyclically."
    }
    (DIAGNOSTIC_DIR / meta_filename).write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    print(f"\nDiagnostics written: {log_filename}, {meta_filename}")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Tent of Trials Build Tool")
    parser.add_argument("--clean", action="store_true", help="Clean all artifacts")
    parser.add_argument(
        "--module", type=str, default=None,
        help="Comma-separated list of modules to build"
    )
    parser.add_argument(
        "--release", action="store_true",
        help="Enable release mode (Rust only)"
    )
    args = parser.parse_args()

    # Determine which modules to process
    if args.module:
        selected = [m.strip() for m in args.module.split(",") if m.strip() in MODULES]
        if not selected:
            print("No valid modules selected.", file=sys.stderr)
            sys.exit(1)
    else:
        selected = list(MODULES.keys())

    print(f"Tent of Trials Build")
    print(f"Modules: {', '.join(selected)}")
    print(f"Clean mode: {args.clean}")
    print(f"Release mode: {args.release}")
    print()

    commit = get_commit_hash()
    print(f"Commit: {commit}")
    print()

    all_logs = []
    results = {}
    build_failed = False

    for name in selected:
        mod = MODULES[name]
        cwd = mod["dir"]

        if args.clean:
            cmd = mod["clean_cmd"]
            action = "clean"
        else:
            cmd = list(mod["build_cmd"])
            if args.release and mod["release_flag"]:
                cmd.append(mod["release_flag"])
            action = "build"

        print(f"[{name}] Starting {action}...")
        print(f"  Command: {' '.join(cmd)}")

        # Run command and capture output
        returncode, output = run_build(name, cmd, cwd)
        results[name] = returncode

        # Append to global log
        header = f"=== Module: {name} ({action}) exit code {returncode} ===\n"
        all_logs.append(header + output)

        if returncode != 0:
            print(f"  FAILED (exit code {returncode})")
            build_failed = True
        else:
            print(f"  OK")

        print()

    # Generate diagnostics even if some modules failed
    print("Generating build diagnostics...")
    full_log = "\n".join(all_logs)
    try:
        write_diagnostics(full_log, results, commit)
    except Exception as e:
        print(f"ERROR writing diagnostics: {e}", file=sys.stderr)
        # Don't treat diagnostic failure as build failure

    if build_failed:
        print("\nSome modules failed. See diagnostics for details.")
        sys.exit(1)
    else:
        print("\nAll modules built successfully.")


if __name__ == "__main__":
    main()
