# SPDX-License-Identifier: MIT
"""Contre-épreuves sur fichiers ordinaires et inventaires fictifs uniquement."""
from pathlib import Path
import sys
import tempfile
import unittest

from cle import identite
from image import ESP, FIN, RES, S, creer, notices, verifier


class Essais(unittest.TestCase):
    def test_support(self):
        liste = dict(WholeDisks=["disk8"])
        p = dict(DeviceIdentifier="disk8", DeviceNode="/dev/disk8", Whole=True, Internal=False,
                 BusProtocol="USB", DeviceBlockSize=512, TotalSize=4_005_560_320, Writable=True,
                 MediaName="FICTIF", DeviceTreePath="chemin-fictif")
        ref = identite("disk8", liste, p)
        self.assertNotEqual(ref, identite("disk8", liste, dict(p, DeviceTreePath="autre")))
        for cle in p:
            with self.subTest(absent=cle), self.assertRaises(ValueError):
                identite("disk8", liste, {k: v for k, v in p.items() if k != cle})
        for cle, v in dict(Whole=False, Internal=True, BusProtocol="PCI", DeviceBlockSize=4096,
                           TotalSize=4_005_560_832, Size=42, Writable=False, MediaReadOnly=True,
                           DeviceNode="/dev/disk8s1").items():
            with self.subTest(champ=cle), self.assertRaises(ValueError):
                identite("disk8", liste, dict(p, **{cle: v}))
        for nom, lst in (("disk8s1", liste), ("disk0", liste), ("disk8", {})):
            with self.assertRaises(ValueError):
                identite(nom, lst, p)

    def test_disque_entier_macos(self):
        liste = dict(WholeDisks=["disk23"])
        p = dict(DeviceIdentifier="disk23", DeviceNode="/dev/disk23", WholeDisk=True,
                 ParentWholeDisk="disk23", VirtualOrPhysical="Physical", Internal=False,
                 BusProtocol="USB", DeviceBlockSize=512, Size=4_005_560_320,
                 Writable=True, WritableMedia=True, MediaName="FICTIF", DeviceTreePath="port")
        ref = identite("disk23", liste, p)
        self.assertEqual(ref, identite("disk23", liste, dict(p, Whole=True)))
        for delta in (dict(Whole=False), dict(WholeDisk=False, Whole=True), dict(WholeDisk=1),
                      dict(WholeDisk=False), dict(ParentWholeDisk="disk1"),
                      dict(VirtualOrPhysical="Virtual"), dict(WritableMedia=False)):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                identite("disk23", liste, dict(p, **delta))
        with self.assertRaises(ValueError):
            identite("disk23", dict(WholeDisks=["disk23", "disk23"]), p)

    def test_image(self):
        with tempfile.TemporaryDirectory() as dossier:
            p = Path(dossier)/"epreuve.img"
            pe, legal = executable.read_bytes(), notices(crate)
            sha = creer(p, pe, legal)["image"]
            with self.assertRaises(FileExistsError):
                creer(p, pe, legal)
            lien = p.with_suffix(".lien")
            lien.symlink_to(p)
            with self.assertRaises(ValueError):
                verifier(lien, sha)
            for secteur in (0, 1, 2, FIN-32, FIN, ESP, ESP+RES, FIN-100):
                with self.subTest(secteur=secteur), p.open("r+b", buffering=0) as f:
                    f.seek(secteur*S)
                    v = f.read(1)
                    f.seek(secteur*S)
                    f.write(bytes([v[0]^1]))
                    with self.assertRaises(ValueError):
                        verifier(p, sha)
                    f.seek(secteur*S)
                    f.write(v)
            verifier(p, sha)
            with p.open("r+b") as f:
                f.truncate(1024)
            with self.assertRaises(ValueError):
                verifier(p, sha)


if __name__ == "__main__":
    executable, crate = map(Path, sys.argv[1:])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
