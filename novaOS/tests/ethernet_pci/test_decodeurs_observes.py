# SPDX-License-Identifier: MIT
import unittest

from decodeurs_observes import optionnel, pont


class Decodeurs(unittest.TestCase):
    def test_absence_distincte_de_zero(self):
        self.assertIsNone(optionnel({0x224: 31}, 0x228))
        self.assertEqual(optionnel({0x228: 0}, 0x228), "0x0")

    def test_limite_incluse_et_partie_haute(self):
        self.assertEqual(list(pont({32: 0xdf10df10, 36: 0x3bf12001, 40: 96, 44: 96})),
                         [(0xdf100000, 0xdf200000), (0x6020000000, 0x603c000000)])
        self.assertEqual(list(pont({32: 0xfff0, 36: 0xfff0})), [])


if __name__ == "__main__":
    unittest.main()
