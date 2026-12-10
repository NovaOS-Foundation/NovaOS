# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies en mémoire des captures qualifiées."""
from pathlib import Path
import sys
import unittest
import relire as v

a = Path(sys.argv.pop(1))


class Relecture(unittest.TestCase):
    def test_creation_sq(self):
        # Create I/O SQ vaut 1. Une arithmétique 5-i donnait 4 pour i=1.
        q = v.photo(a/"suite_nvme-campagne/0","premiere")[1]
        v.files(True,"n",False,q)
        b = bytearray(q)
        self.assertEqual(b[12288+64],1)
        b[12288+64] = 4
        with self.assertRaises(ValueError):
            v.files(True,"n",False,b)

    def test_delai_et_progression(self):
        for mode in ("nvme","ahci"):
            d = a/f"suite_{mode}-campagne/3"
            q = v.photo(d,"terminal")[1]
            v.donnees(q,True,"d")
            for faux in (q[:29696]+bytes([165])*512+q[30208:],q[:-1]):
                with self.assertRaises(ValueError):
                    v.donnees(faux,True,"d")
            b = v.lire(a/f"suite_{mode}.json")
            serie,flux = v.origine(d,mode,3,b["double"])
            nv = mode=="nvme"
            r = v.moteur(nv,"d",flux)
            v.journal(nv,"d",serie,r)
            for x,y in (("Delai","Lu"),("validees=","inconnues="),
                        ("pci=402","pci=406"),("QUARANTAINE","PARQUE")):
                with self.assertRaises(ValueError):
                    v.journal(nv,"d",[s.replace(x,y) for s in serie],r)

    def test_hors_plage(self):
        for mode in ("nvme","ahci"):
            t = v.photo(a/f"suite_{mode}-campagne/1","terminal")[2]["stats"]
            v.compteur(t,6,1)
            for nom in ("invalid_rd_operations","flush_operations","wr_operations"):
                with self.assertRaises(ValueError):
                    v.compteur(dict(t,**{nom:t[nom]+1}),6,1)

    def test_route_et_ordre(self):
        for mode in ("nvme","ahci"):
            d = a/f"suite_{mode}-campagne/0"
            b = v.lire(a/f"suite_{mode}.json")
            _,flux = v.origine(d,mode,3,b["double"])
            nv = mode=="nvme"
            v.moteur(nv,"n",flux)
            for x,y in (("vector 227","vector 226"),("domain 0x3","domain 0x2"),
                        ("sid 0x30","sid 0x28")):
                with self.assertRaises(ValueError):
                    v.moteur(nv,"n",[[s.replace(x,y) for s in bloc] for bloc in flux])
            with self.assertRaises(ValueError):
                v.moteur(nv,"n",[flux[0],flux[2],flux[1]])


if __name__=="__main__":
    unittest.main()
