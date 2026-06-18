#!/usr/bin/env python3

# build.py - Tent of Trials build script

import argparse
import sys
import os

# ---------------------------------------------------------------------------
# Allowed modules (extend as needed)
# ---------------------------------------------------------------------------
ALLOWED_MODULES = {
    "backend",       # Rust backend
    "frontend",      # TypeScript / React frontend
    "market",        # Go market engine
    "frailbox",      # C sandbox
    "engine",        # C++ engine
    "compliance",    # Java compliance
    "market-v2",     # Ruby market v2
    "scans",         # Lua scans
    "openapi",       # Haskell openapi
    "openapi-tools", # Lua openapi-tools
    "docs",          # Documentation (placeholder)
}


def validate_modules(modules):
    """
    Validate that all given module names are in ALLOWED_MODULES.

    Returns a list of error messages (empty if all valid).
    This function is pure and unit-testable.
    """
    errors = []
    for m in modules:
        if m not in ALLOWED_MODULES:
            errors.append(f"Unknown module '{m}'. Allowed modules: {', '.join(sorted(ALLOWED_MODULES))}")
    return errors


def build_all():
    """Build all modules."""
    print("Building all modules...")
    for mod in sorted(ALLOWED_MODULES):
        build_module(mod)


def build_module(name):
    """Build a single module by name."""
    print(f"  Building {name}...")
    # Placeholder for actual build logic
    # e.g., run make, cargo, etc.


def clean():
    """Clean all artifacts."""
    print("Cleaning all artifacts...")


def main():
    parser = argparse.ArgumentParser(description="Tent of Trials build system")
    parser.add_argument("--clean", action="store_true", help="Clean all artifacts")
    parser.add_argument("--module", type=str, default="",
                        help="Comma-separated list of modules to build")
    parser.add_argument("--release", action="store_true",
                        help="Release mode (Rust only)")
    args = parser.parse_args()

    if args.clean:
        clean()
    elif args.module:
        modules = [m.strip() for m in args.module.split(",") if m.strip()]
        errors = validate_modules(modules)
        if errors:
            for err in errors:
                print(err, file=sys.stderr)
            sys.exit(1)
        for mod in modules:
            build_module(mod)
    else:
        build_all()


if __name__ == "__main__":
    main()