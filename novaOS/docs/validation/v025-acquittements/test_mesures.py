# SPDX-License-Identifier: MIT
import unittest

from mesures import identique


class Relecture(unittest.TestCase):
    def test_couples_msix(self):
        attendu = b'[\n  [\n    "2",\n    "4"\n  ]\n]\n'
        self.assertTrue(identique([("2", "4")], attendu))
        self.assertFalse(identique([("4", "2")], attendu))
        self.assertFalse(identique([(2, 4)], attendu))
        self.assertFalse(identique([("2", "4")], attendu.rstrip()))


if __name__ == "__main__":
    unittest.main()
