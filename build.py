#!/usr/bin/env python3
"""Tent of Trials - Build Script.

Builds all modules and generates diagnostics (logd + metadata).
Supports Linux and Windows.
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from hashlib import sha256

# ---------------------------------------------------------------------------
# Diagnostic helpers
# ---------------------------------------------------------------------------

def get_commit_prefix():
    """Return first 4 hex characters of current HEAD, or '0000' if not a git repo."""
    try:
        output = subprocess.check_output(
            ['git', 'rev-parse', '--short=4', 'HEAD'],
            stderr=subprocess.DEVNULL,
            timeout=5
        )
        return output.decode('utf-8').strip()
    except Exception:
        return '0000'


def encrypt_log(text: str, password: str) -> str:
    """Simple XOR-based encryption (not cryptographically secure, for demo only).
    In production, use a proper symmetric cipher."""
    import base64
    pwd_bytes = password.encode('utf-8')
    data = text.encode('utf-8')
    result = bytearray()
    for i, b in enumerate(data):
        result.append(b ^ pwd_bytes[i % len(pwd_bytes)])
    return base64.b64encode(result).decode('utf-8')


def generate_password() -> str:
    """Generate a random password for log encryption."""
    import secrets
    return secrets.token_hex(16)


def write_diagnostics(log_content: str, metadata: dict) -> str:
    """Write the diagnostic .logd and metadata files into the diagnostic/ directory.
    Returns the path prefix (without extension)."""
    prefix = get_commit_prefix()
    diag_dir = os.path.join(os.path.dirname(__file__), 'diagnostic')
    os.makedirs(diag_dir, exist_ok=True)

    password = generate_password()
    encrypted = encrypt_log(log_content, password)

    logd_path = os.path.join(diag_dir, f'build-{prefix}.logd')
    meta_path = os.path.join(diag_dir, f'build-{prefix}-metadata.json')

    # Write encrypted log
    with open(logd_path, 'w', encoding='utf-8') as f:
        f.write(encrypted)

    # Write metadata (includes decrypt password and module results)
    metadata['decrypt_password'] = password
    metadata['commit_prefix'] = prefix
    metadata['generated_at'] = datetime.now(timezone.utc).isoformat()
    metadata['platform'] = platform.system()

    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)

    return os.path.join(diag_dir, prefix)


# ---------------------------------------------------------------------------
# Module builders
# ---------------------------------------------------------------------------

def _run(cmd: list, cwd: str = None, timeout: int = 300) -> tuple[int, str, str]:
    """Run a command, capture stdout/stderr, return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=platform.system() == 'Windows'  # Use shell on Windows for PATH
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired as e:
        return -1, '', f'Timeout after {timeout}s'
    except FileNotFoundError as e:
        return -1, '', f'Command not found: {e}'
    except Exception as e:
        return -1, '', str(e)


def build_backend(release: bool) -> dict:
    """Build Rust backend."""
    cwd = os.path.join(os.path.dirname(__file__), 'backend')
    profile = 'release' if release else 'debug'
    rc, out, err = _run(['cargo', 'build'] + (['--release'] if release else []), cwd)
    return {
        'module': 'backend',
        'success': rc == 0,
        'returncode': rc,
        'stdout': out,
        'stderr': err,
        'profile': profile
    }


def build_market() -> dict:
    """Build Go market module."""
    cwd = os.path.join(os.path.dirname(__file__), 'market')
    rc, out, err = _run(['go', 'build', './...'], cwd)
    return {
        'module': 'market',
        'success': rc == 0,
        'returncode': rc,
        'stdout': out,
        'stderr': err
    }


def build_frailbox() -> dict:
    """Build C frailbox module."""
    cwd = os.path.join(os.path.dirname(__file__), 'frailbox')
    rc, out, err = _run(['make'], cwd)
    return {
        'module': 'frailbox',
        'success': rc == 0,
        'returncode': rc,
        'stdout': out,
        'stderr': err
    }


def build_engine() -> dict:
    """Build C++ engine module."""
    cwd = os.path.join(os.path.dirname(__file__), 'frailbox', 'engine')
    build_dir = os.path.join(cwd, 'build')
    os.makedirs(build_dir, exist_ok=True)
    rc1, out1, err1 = _run(['cmake', '..'], build_dir)
    if rc1 != 0:
        return {
            'module': 'engine',
            'success': False,
            'returncode': rc1,
            'stdout': out1,
            'stderr': err1
        }
    rc2, out2, err2 = _run(['cmake', '--build', '.'], build_dir)
    combined_stdout = out1 + '\n' + out2
    combined_stderr = err1 + '\n' + err2
    return {
        'module': 'engine',
        'success': rc2 == 0,
        'returncode': rc2,
        'stdout': combined_stdout,
        'stderr': combined_stderr
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description='Build all Tent of Trials modules')
    parser.add_argument('--clean', action='store_true', help='Clean build artifacts')
    parser.add_argument('--module', type=str, default=None,
                        help='Comma-separated list of modules to build (backend,market,frailbox,engine)')
    parser.add_argument('--release', action='store_true', help='Build in release mode (Rust only)')
    args = parser.parse_args()

    modules = ['backend', 'market', 'frailbox', 'engine']
    if args.module:
        modules = [m.strip() for m in args.module.split(',') if m.strip() in modules]

    results = []
    log_parts = []

    if args.clean:
        print("Cleaning build artifacts...")
        shutil.rmtree(os.path.join(os.path.dirname(__file__), 'backend', 'target'), ignore_errors=True)
        shutil.rmtree(os.path.join(os.path.dirname(__file__), 'frailbox', 'build'), ignore_errors=True)
        shutil.rmtree(os.path.join(os.path.dirname(__file__), 'frailbox', 'engine', 'build'), ignore_errors=True)
        print("Clean finished.")
        return

    start_time = time.time()

    builder_map = {
        'backend': lambda: build_backend(args.release),
        'market': build_market,
        'frailbox': build_frailbox,
        'engine': build_engine
    }

    for mod in modules:
        print(f"Building {mod}...")
        builder = builder_map.get(mod)
        if builder is None:
            log_parts.append(f"[SKIP] Unknown module: {mod}")
            continue
        try:
            result = builder()
        except Exception as e:
            result = {
                'module': mod,
                'success': False,
                'returncode': -1,
                'stdout': '',
                'stderr': str(e)
            }
        results.append(result)
        log_parts.append(f"--- {mod} ---")
        log_parts.append(f"returncode: {result['returncode']}")
        log_parts.append(f"stdout:\n{result['stdout']}")
        log_parts.append(f"stderr:\n{result['stderr']}")
        status = "OK" if result['success'] else "FAIL"
        print(f"  {mod} -> {status}")

    elapsed = time.time() - start_time
    log_parts.append(f"\nTotal build time: {elapsed:.2f}s")
    log_text = '\n'.join(log_parts)

    # Generate diagnostics even if some modules failed
    metadata = {
        'modules': results,
        'total_time_seconds': elapsed,
        'build_mode': 'release' if args.release else 'debug',
        'python_version': sys.version
    }
    diagnostic_path = write_diagnostics(log_text, metadata)
    print(f"Diagnostics written to {diagnostic_path}.logd and {diagnostic_path}-metadata.json")

    # Determine overall success
    overall_success = all(r['success'] for r in results)
    sys.exit(0 if overall_success else 1)


if __name__ == '__main__':
    main()
