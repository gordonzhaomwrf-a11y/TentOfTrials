#!/usr/bin/env python3
"""
Tent of Trials — Unified Build Script
Usage:
  python3 build.py                # Build all modules
  python3 build.py --clean        # Clean all artifacts
  python3 build.py --module backend,frontend  # Build specific modules
  python3 build.py --release      # Release mode (Rust only)
"""

import argparse
import os
import subprocess
import sys

# ---- Known modules --------------------------------------------------------
# Each entry corresponds to a sub-project whose build steps are implemented
# in this script or delegated to external tools.
VALID_MODULES = {
    'backend',
    'frontend',
    'market',
    'frailbox',
    'engine',
    'compliance',
    'scans',
    'openapi',
}

# ---- Argument parsing ------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description='Tent of Trials build script')
    parser.add_argument('--clean', action='store_true',
                        help='Clean all build artifacts')
    parser.add_argument('--release', action='store_true',
                        help='Build in release mode (Rust only)')
    parser.add_argument('--module', type=str, default=None,
                        help='Comma-separated list of modules to build')
    return parser.parse_args()

# ---- Module validation -----------------------------------------------------

def validate_modules(module_names):
    """Raise SystemExit if any name is not in VALID_MODULES."""
    unknown = [name for name in module_names if name not in VALID_MODULES]
    if unknown:
        print(f"Error: unknown module(s): {', '.join(unknown)}", file=sys.stderr)
        print(f"Valid modules are: {', '.join(sorted(VALID_MODULES))}", file=sys.stderr)
        sys.exit(1)

# ---- Build helpers ---------------------------------------------------------

def build_backend(release=False):
    print("Building backend (Rust)...")
    cmd = ['cargo', 'build']
    if release:
        cmd.append('--release')
    subprocess.run(cmd, cwd='backend', check=True)

def build_frontend():
    print("Building frontend (TypeScript)...")
    subprocess.run(['npm', 'run', 'build'], cwd='frontend', check=True)

def build_market():
    print("Building market (Go)...")
    subprocess.run(['go', 'build', '-o', 'market-server', './main.go'], cwd='market', check=True)

def build_frailbox():
    print("Building frailbox (C)...")
    subprocess.run(['make', '-C', 'frailbox'], check=True)

def build_engine():
    print("Building engine (C++)...")
    subprocess.run(['cmake', '--build', 'frailbox/engine/build'], check=True)

def build_compliance():
    print("Building compliance (Java)...")
    # stub – replace with actual build command
    pass

def build_scans():
    print("Building scans (Lua)...")
    # stub
    pass

def build_openapi():
    print("Building openapi (Haskell)...")
    # stub
    pass

def clean_all():
    print("Cleaning all artifacts...")
    subprocess.run(['cargo', 'clean'], cwd='backend', check=False)
    subprocess.run(['rm', '-rf', 'frontend/dist'], check=False)
    subprocess.run(['make', '-C', 'frailbox', 'clean'], check=False)
    subprocess.run(['rm', '-rf', 'frailbox/engine/build'], check=False)
    print("Clean done.")

BUILD_MAP = {
    'backend':    build_backend,
    'frontend':   build_frontend,
    'market':     build_market,
    'frailbox':   build_frailbox,
    'engine':     build_engine,
    'compliance': build_compliance,
    'scans':      build_scans,
    'openapi':    build_openapi,
}

# ---- Main ------------------------------------------------------------------

def main():
    args = parse_args()

    # --clean overrides any module selection
    if args.clean:
        clean_all()
        return

    # Determine which modules to build
    if args.module:
        module_names = [m.strip() for m in args.module.split(',') if m.strip()]
        # ---- Issue #225: validate before building ----
        validate_modules(module_names)
    else:
        # Build all modules by default (except those not yet implemented)
        module_names = list(VALID_MODULES)

    # Build each module in order
    for name in module_names:
        builder = BUILD_MAP.get(name)
        if builder is None:
            # Should never happen after validation, but keep safety
            print(f"Warning: no builder defined for module '{name}', skipping.", file=sys.stderr)
            continue
        builder(release=args.release)

    print("Build complete.")

if __name__ == '__main__':
    main()
