#!/usr/bin/env python3

# Unit tests for build.py module selection validation

import unittest
import sys
import os

# Add parent directory to path so we can import build
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Import the function to test
from build import validate_modules, ALLOWED_MODULES


class TestValidateModules(unittest.TestCase):

    def test_all_valid_modules(self):
        """All given modules are valid."""
        modules = ["backend", "frontend", "market"]
        errors = validate_modules(modules)
        self.assertEqual(errors, [])

    def test_single_valid_module(self):
        """Single valid module."""
        errors = validate_modules(["frailbox"])
        self.assertEqual(errors, [])

    def test_single_invalid_module(self):
        """Single invalid module returns one error."""
        errors = validate_modules(["invalid_module"])
        self.assertEqual(len(errors), 1)
        self.assertIn("invalid_module", errors[0])

    def test_mixed_valid_and_invalid(self):
        """Mix of valid and invalid modules returns errors only for invalid."""
        modules = ["backend", "nonexistent", "market", "also_bad"]
        errors = validate_modules(modules)
        self.assertEqual(len(errors), 2)
        self.assertTrue(any("nonexistent" in e for e in errors))
        self.assertTrue(any("also_bad" in e for e in errors))

    def test_empty_list(self):
        """Empty list returns no errors."""
        errors = validate_modules([])
        self.assertEqual(errors, [])

    def test_all_allowed_modules(self):
        """Every module in ALLOWED_MODULES should be valid."""
        errors = validate_modules(list(ALLOWED_MODULES))
        self.assertEqual(errors, [])

    def test_error_message_includes_allowed_list(self):
        """Error message should list allowed modules."""
        errors = validate_modules(["bad"])
        self.assertIn("Allowed modules", errors[0])
        for mod in sorted(ALLOWED_MODULES):
            self.assertIn(mod, errors[0])


if __name__ == "__main__":
    unittest.main()