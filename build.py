#!/usr/bin/env python3
"""
Tent of Trials - Build and Diagnostics Script

Generates full build diagnostics on all platforms (including Windows).
"""

import argparse
import os
import subprocess
import sys
import json
import hashlib
import platform
import shutil
from datetime import datetime

def get_git_commit_short():
    """Return first 4 bytes of current commit hash."""
    try:
        out = subprocess.check_output(['git', 'rev-parse', '--short=4', 'HEAD'],
                                      stderr=subprocess.DEVNULL)
        return out.decode().strip()
    except Exception:
        # Fallback to a timestamp-based hash
        return hashlib.sha256(os.urandom(16)).hexdigest()[:8]

def ensure_diagnostic_dir():
    """Create diagnostic directory if not exists."""
    diag_dir = os.path.join(os.path.dirname(__file__), 'diagnostic')
    os.makedirs(diag_dir, exist_ok=True)
    return diag_dir

def build_module(module_name, args):
    """Build a single module, return (success, log_text)."""
    log_lines = []
    success = True
    try:
        if module_name == 'backend':
            cmd = ['cargo', 'build']
            if args.release:
                cmd.append('--release')
            log_lines.append(f"Building {module_name}... {'release' if args.release else 'debug'}")
            result = subprocess.run(cmd, cwd='backend', capture_output=True, text=True, timeout=300)
            log_lines.extend([result.stdout, result.stderr])
            success = (result.returncode == 0)
        elif module_name == 'frontend':
            cmd = ['npm', 'run', 'build']
            log_lines.append(f"Building {module_name}...")
            result = subprocess.run(cmd, cwd='frontend', capture_output=True, text=True, timeout=120)
            log_lines.extend([result.stdout, result.stderr])
            success = (result.returncode == 0)
        elif module_name == 'market':
            cmd = ['go', 'build', '-v', './...']
            log_lines.append(f"Building {module_name}...")
            result = subprocess.run(cmd, cwd='market', capture_output=True, text=True, timeout=120)
            log_lines.extend([result.stdout, result.stderr])
            success = (result.returncode == 0)
        elif module_name == 'frailbox':
            cmd = ['make']
            if platform.system() == 'Windows':
                log_lines.append("Skipping frailbox (C) build on Windows (no gcc).")
                success = True
            else:
                log_lines.append(f"Building {module_name}...")
                result = subprocess.run(cmd, cwd='frailbox', capture_output=True, text=True, timeout=120)
                log_lines.extend([result.stdout, result.stderr])
                success = (result.returncode == 0)
        else:
            log_lines.append(f"Unknown module: {module_name}")
            success = False
    except Exception as e:
        log_lines.append(f"Exception during build: {str(e)}")
        success = False
    return success, '\n'.join(log_lines)

def generate_diagnostics(module_results, overall_success, args):
    """Generate and write diagnostic files (logd + metadata). Always runs even if build failed."""
    commit_short = get_git_commit_short()
    timestamp = datetime.utcnow().isoformat() + 'Z'

    # Assemble diagnostic payload: concatenate all module logs
    full_log = []
    full_log.append(f"TentOfTrials Build Diagnostics")
    full_log.append(f"Timestamp: {timestamp}")
    full_log.append(f"Platform: {platform.platform()}")
    full_log.append(f"Python: {sys.version}")
    full_log.append(f"Commit: {commit_short}")
    full_log.append(f"Arguments: {vars(args)}")
    full_log.append("")
    for mod, (success, log) in module_results.items():
        status = "SUCCESS" if success else "FAILED"
        full_log.append(f"=== Module: {mod} [{status}] ===")
        full_log.append(log)
        full_log.append("")

    log_text = '\n'.join(full_log)

    # Simple encryption: XOR with a password (for demonstration)
    # In production, use proper encryption (e.g., AES-GCM). Placeholder.
    password = hashlib.sha256(os.urandom(32)).hexdigest()[:12]
    encrypted = bytes([b ^ ord(password[i % len(password)]) for i, b in enumerate(log_text.encode('utf-8'))])

    diag_dir = ensure_diagnostic_dir()
    logd_path = os.path.join(diag_dir, f"build-{commit_short}.logd")
    with open(logd_path, 'wb') as f:
        f.write(encrypted)

    metadata = {
        "commit": commit_short,
        "timestamp": timestamp,
        "platform": platform.platform(),
        "python_version": sys.version,
        "overall_success": overall_success,
        "modules": {mod: "success" if s else "failure" for mod, (s, _) in module_results.items()},
        "decrypt_password": password,
        "diagnostic_file": logd_path
    }
    meta_path = os.path.join(diag_dir, f"build-{commit_short}-metadata.json")
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=2)

    print(f"\nDiagnostics written:")
    print(f"  {logd_path}")
    print(f"  {meta_path}")
    print(f"  (Decrypt password: {password})")

def main():
    parser = argparse.ArgumentParser(description='Build Tent of Trials and generate diagnostics')
    parser.add_argument('--clean', action='store_true', help='Clean all build artifacts')
    parser.add_argument('--module', type=str, default='', help='Comma-separated modules to build (default: all known)')
    parser.add_argument('--release', action='store_true', help='Release mode (for Rust backend)')
    parser.add_argument('--skip-diagnostics', action='store_true', help='Skip generating diagnostics (not recommended)')
    args = parser.parse_args()

    modules_default = ['backend', 'frontend', 'market', 'frailbox']
    if args.module:
        modules = [m.strip() for m in args.module.split(',') if m.strip()]
    else:
        modules = modules_default

    # Clean if requested
    if args.clean:
        print("Cleaning build artifacts...")
        for mod in modules:
            if mod == 'backend':
                subprocess.run(['cargo', 'clean'], cwd='backend')
            elif mod == 'frontend':
                shutil.rmtree('frontend/build', ignore_errors=True)
            elif mod == 'market':
                # Go clean not necessary; just remove binaries
                pass
            elif mod == 'frailbox':
                subprocess.run(['make', 'clean'], cwd='frailbox' if os.name != 'nt' else None, shell=(os.name == 'nt'))
        print("Cleaning done.")
        return

    # Build all specified modules
    module_results = {}
    overall_success = True

    print("=" * 50)
    print("Tent of Trials - Build Start")
    print("=" * 50)

    for mod in modules:
        print(f"\nBuilding module: {mod}")
        success, log = build_module(mod, args)
        module_results[mod] = (success, log)
        if not success:
            overall_success = False
            print(f"  -> {mod} FAILED (see diagnostics for details)")
        else:
            print(f"  -> {mod} OK")

    # Generate diagnostics even if build fails
    if not args.skip_diagnostics:
        print("\n" + "-" * 50)
        print("Generating build diagnostics...")
        try:
            generate_diagnostics(module_results, overall_success, args)
        except Exception as e:
            print(f"Warning: diagnostics generation failed: {e}")
    else:
        print("\nSkipping diagnostics as requested.")

    print("\n" + "=" * 50)
    if overall_success:
        print("Build completed successfully.")
    else:
        print("Build completed with failures.")
    print("=" * 50)

    # Return non-zero exit code if any module failed
    sys.exit(0 if overall_success else 1)

if __name__ == '__main__':
    main()
