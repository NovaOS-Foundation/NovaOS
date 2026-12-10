# SPDX-License-Identifier: MIT
import unittest

from verifier import verify_bases


class Bases(unittest.TestCase):
    def test_exact_et_stable(self):
        for q35 in (False, True):
            keys = dict.fromkeys(("PK", "KEK", "db", "dbx"), "absente")
            if q35:
                keys.update(SecureBootEnable="a", CustomMode="b")
            def check(before, after):
                verify_bases({"avant": {"bases": before}, "apres": {"bases": after}}, q35=q35)
            check(keys, keys.copy())
            extra = dict(keys, inattendu="x")
            self.assertRaises(ValueError, check, extra, extra)
            for name in keys:
                changed = keys.copy()
                changed[name] = "autre"
                self.assertRaises(ValueError, check, keys, changed)
                del changed[name]
                self.assertRaises(ValueError, check, changed, changed)


if __name__ == "__main__":
    unittest.main()
