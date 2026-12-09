# SPDX-License-Identifier: MIT
import contextlib
import io
import json
import sys
import unittest
from unittest.mock import patch

import diagnostic as d


class Diagnostic(unittest.TestCase):
    def cli(self, *args):
        buf = io.StringIO()
        with patch.object(sys, "argv", ["diagnostic.py", *args]), contextlib.redirect_stdout(buf):
            d.main()
        result = json.loads(buf.getvalue())
        self.assertIs(result["admission"], False)
        self.assertIs(result["historical_geometry_only"], True)
        return result

    def test_lgmr(self):
        for v, hit in [(0x843f0001, False), (0x84400001, True), (0x84410001, True),
                       (0x84420001, False), (0x84410000, False)]:
            x = self.cli("lgmr", hex(v))
            self.assertEqual(x["intersects_bar"], hit)
            self.assertEqual(x["window"] is None, not v & 1)

    def test_invalid(self):
        for v in (None, True, -1, 0x84400002, 0xffffffff, 1 << 32):
            with self.assertRaises(ValueError):
                d.lgmr(v)

    def test_layout(self):
        x = self.cli("msix", "0x2000", "0x2100")
        self.assertEqual(x["table"], ["0xdf102000", "0xdf102100"])
        self.assertEqual(x["pba"], ["0xdf102100", "0xdf102108"])
        self.assertEqual(d.msix((0, 2048), 64, 0, 1040)[1], (1040, 1056))

    def test_pages(self):
        for t, p, a, b in [(0xf00, 0x2000, False, False),
                           (0xf08, 0x2000, True, False),
                           (0x2000, 0x1ff8, False, True),
                           (0x1100, 0x1000, True, True)]:
            x = self.cli("msix", hex(t), hex(p))
            self.assertEqual((x["table_shares_passive_page"], x["pba_shares_passive_page"]), (a, b))

    def test_bad_layout(self):
        for t, p in ((1, 512), (0, 515), (0, 248), (512, 512), (0x3ff08, 0),
                     (0, 0x40000), (None, 0), (0, 0xffffffff)):
            with self.assertRaises(ValueError):
                d.msix((0, 0x40000), 15, t, p)

    def test_chain(self):
        w = {4: 1 << 20, 52: 0xc0, 0xc0: 0xd805, 0xd8: 0xf0011}
        self.assertEqual(d.caps(w)[17], (0xd8, 15))
        for bad in (0xc011, 5, 0x4111, 0xffffffff):
            with self.assertRaises(ValueError):
                d.caps({**w, 0xd8: bad})


if __name__ == "__main__":
    unittest.main()
