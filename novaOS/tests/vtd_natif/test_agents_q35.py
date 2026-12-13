# SPDX-License-Identifier: MIT
"""Contre-épreuves sans exécuter QEMU."""
import unittest

import agents_q35 as profil
import amont_q35


class Agents(unittest.TestCase):
    def test_reperes_exclusifs(self):
        _, ligne, entree = amont_q35.repere("amont-ok-alx", {})
        a, b = amont_q35.demande_dxe(ligne, entree, ouvertures=True, agents=True)
        self.assertEqual((a, b), (ligne[:26] + b"AGT001",) * 2)
        for repere in (a, ligne[:-1], amont_q35.demande_dxe(ligne, entree)[0],
                       amont_q35.demande_dxe(ligne, entree, ouvertures=True)[0],
                       ligne[:25] + b"\x01" + bytes(6)):
            with self.assertRaises(ValueError):
                amont_q35.demande_dxe(repere, repere, ouvertures=True, agents=True)
        with self.assertRaises(ValueError):
            amont_q35.demande_dxe(ligne, entree, agents=True)

    def test_produits(self):
        k = (b"AMONT bsp NVS bsp NVS limine ENFANT avant ENFANT fin "
             b"DXE bsp constat= exclusivite=inconnue droit=aucun OUV bsp motif= observateur=")
        p = b"ENFANT efi NVS amont lecture=1 devfn= appareil= racine= images= controleur= nombres="
        k6 = k + b" AGT bsp graphe AGT bsp remise controle-efi"
        p6 = p + b" statut_image= direct="
        profil.produits(k6, p6)
        for noyau, pe in ((k, p6), (k6, p), (k6 + b"OEM armement", p6)):
            with self.assertRaises(ValueError):
                profil.produits(noyau, pe)

    def test_profil(self):
        entree = dict(format_nvs=6, usage_agents="AGT001", usage_ouvertures="NICOUV01",
                      usage_dxe="NICDX001", image="image")
        profil.contexte(entree, "image")
        for k, v in (("image", "autre"), ("format_nvs", 5), ("usage_dxe", "DXE001"),
                     ("usage_ouvertures", "OUV001"), ("usage_agents", "")):
            with self.assertRaises(ValueError):
                profil.contexte(dict(entree, **{k: v}), "image")
        for taille in (384, 4096):
            profil.selection(["amont-ok-tgp", "amont-ok-alx"], taille)
            for noms in ([], ["amont-ok-alx"] * 2, ["amont-concurrent-alx"]):
                with self.assertRaises(ValueError):
                    profil.selection(noms, taille)

    def test_isolement(self):
        args = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,smm=on,sata=off",
                "-global", "test", "-cpu", "max,-x2apic", "-smp", "1", "-m", "384",
                "-nodefaults", "-nic", "none", "-display", "none", "-monitor", "none",
                "-chardev", "file,id=remise,path=serie.log,mux=on", "-serial", "chardev:remise",
                "-device", "isa-debugcon,iobase=0xe9,chardev=remise", "-no-reboot",
                "-drive", "test", "-add-fd", "test", "-add-fd", "test",
                "-drive", "test", "-drive", "test", "-device", profil.DISQUE, "-qmp", "stdio"]
        reels = profil.isoler(args)
        self.assertNotIn(profil.NIC, args)
        for x in (reels + ["-netdev", "user"], reels + ["-device", profil.NIC],
                  reels + ["-net", "nic"], reels[:-2], args):
            with self.assertRaises(ValueError):
                profil.verifier_isolement(x)
        for nom, remplacement in ((profil.NIC, profil.NIC + ",netdev=pair"),
                                  (profil.NIC, profil.NIC.replace("romfile=", "romfile=test")),
                                  ("-nodefaults", "-autre"), ("none", "user")):
            x = reels.copy()
            x[x.index(nom)] = remplacement
            with self.assertRaises(ValueError):
                profil.verifier_isolement(x)


if __name__ == "__main__":
    unittest.main()
