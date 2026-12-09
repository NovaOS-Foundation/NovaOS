# SPDX-License-Identifier: MIT
import copy
from hashlib import sha256
import unittest

from relire_foundation import comparer_anneaux, pertes, unique, verifier_silence


class Rapprochement(unittest.TestCase):
    def test_dd_local_sans_retour(self):
        a = dict(tx="00300000000000003c00000b01000000", rx="0040" + "00"*14,
                 emis="01"*60, recu="00"*60)
        capture = [bytes([1])*60]
        comparer_anneaux("delai", a, capture)
        for k, v in (("emis", "02"*60), ("tx", a["tx"][:24]+"00"*4),
                     ("rx", "00"*16)):
            with self.assertRaises(ValueError):
                comparer_anneaux("delai", dict(a, **{k: v}), capture)
        a.update(rx="00"*8+"030000003c000000", recu="02"*60)
        capture.append(bytes([2])*60)
        comparer_anneaux("msix", a, capture)
        with self.assertRaises(ValueError):
            comparer_anneaux("msix", a, capture[::-1])
        with self.assertRaises(ValueError):
            comparer_anneaux("msix", dict(a, recu="00"*60), capture)

    def test_fenetre(self):
        e = dict(commande=0, disque={}, pages=["x"]*8, tables=dict(routes=0),
                 capture=sha256(b"").hexdigest(), evenements=3)
        s = dict(debut=e, fin=copy.deepcopy(e), duree_hote_ns=2_000_000_000,
                 vm_en_marche_aux_bornes=True)
        o = dict(silence=s, compteurs_fin={}, tables_apres=e["tables"])
        verifier_silence(o, b"")
        with self.assertRaises(ValueError):
            verifier_silence(o, b"trame")
        for cle, valeur in (("evenements", 4), ("pages", []), ("disque", {"wr": 1})):
            with self.assertRaises(ValueError):
                verifier_silence(dict(o, silence=dict(s, fin=dict(e, **{cle: valeur}))), b"")
        for cle, valeur in (("vm_en_marche_aux_bornes", False), ("duree_hote_ns", 1)):
            with self.assertRaises(ValueError):
                verifier_silence(dict(o, silence=dict(s, **{cle: valeur})), b"")
        s["fin"]["commande"] = e["commande"] = 4
        with self.assertRaises(ValueError):
            verifier_silence(o, b"")

    def test_pertes_et_credits_distincts(self):
        frames = [bytes(6)+bytes.fromhex("525400123456")+bytes([i])*48 for i in range(5)]
        o = dict(liaison=dict(pertes_tx_base_un=[1, 3, 5]),
                 noyau=["VTDM 82574 DD TX octets=60"]*5)
        self.assertEqual(len(pertes(o, frames, frames[1::2])), 3)
        with self.assertRaises(ValueError):
            pertes(o, frames, frames)
        with self.assertRaises(ValueError):
            pertes(dict(o, noyau=o["noyau"][:-1]), frames, frames[1::2])

    def test_meme_verrou_pour_le_pid(self):
        from pathlib import Path
        import shutil
        import subprocess
        import tempfile
        ici = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            for nom in ("banc.py", "observateur.py"):
                shutil.copyfile(ici / nom, Path(tmp) / nom)
            subprocess.run(["git", "apply", "--no-index", "--unidiff-zero",
                            ici / "foundation_q35.patch"], cwd=tmp, check=True)
            code = (Path(tmp) / "banc.py").read_text()
            self.assertIn('PARTAGE/".qualification-utilitaires-exclusive.lock/owner.json"', code)
            self.assertIn('titulaire["pid"]==os.getpid()', code)
            self.assertIn("qualification(PARTAGE, verrou", code)
            self.assertNotIn("OS-worktrees", code)

    def test_doublon(self):
        with self.assertRaises(ValueError):
            unique([("tx", 1), ("tx", 1)])


if __name__ == "__main__":
    unittest.main()
