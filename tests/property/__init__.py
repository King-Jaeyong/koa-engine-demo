"""Hypothesis property tests, written as pytest functions and run with pytest."""
import unittest


def load_tests(loader, tests, pattern):
    """Keep unittest discovery out of this package so it stays stdlib only.

    unittest cannot collect these functions even when Hypothesis is installed.
    """
    return unittest.TestSuite()
