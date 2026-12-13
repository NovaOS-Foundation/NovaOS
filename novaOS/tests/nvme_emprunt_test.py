# SPDX-License-Identifier: MIT
"""Éprouver le lecteur sur copies en mémoire. Aucune exécution QEMU."""
import base64
import copy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from nvme_emprunt import piece, relire


def remplacer(cellule, nom, contenu):
    cellule["preuves_gzip_base64"][nom] = base64.b64encode(gzip.compress(contenu)).decode()
    if nom in ("serie.log", "trace.log"):
        cellule["sha256_" + nom[:-4]] = sha256(contenu).hexdigest()


def exemple(cellule):
    # Le produit historique n'émettait pas les quatre lignes. Elles sont
    # fictives ici et servent exclusivement aux tests de cohérence du lecteur.
    c = copy.deepcopy(cellule)
    lignes = piece(c, "serie.log").decode(errors="replace").splitlines()
    suite = []
    acteurs = iter(c["observations_invite"].get("acteurs", []))
    for ligne in lignes:
        if ligne.startswith("NVME retrait "):
            suite.append(f"NVME emprunt avant_fin {bail}")
            etat = "retire"
        if ligne.startswith("NVME quarantaine "):
            suite.append(f"NVME emprunt avant_fin {bail}")
            etat = "quarantaine"
        suite.append(ligne)
        if ligne.startswith("NVME VT-d "):
            pid = next(acteurs)[0]
            epoque = re.search(r"epoque=(\d+)", ligne)[1]
            bail = f"pid={pid} epoque={epoque}"
            suite.append(f"NVME emprunt prepare {bail} segment=0 sid=48 id=00101b36 classe=010802 "
                         "bar=0xc000000000 etendue=16384 mapping=8192 unite=0xfed90000 "
                         "largeur=48 did=1 route=inconnue")
        if ligne.startswith("NVME isolation "):
            suite.append(f"NVME emprunt actif {bail}")
        if ligne.startswith(("NVME retrait ", "NVME quarantaine ")):
            suite.append(f"NVME emprunt fin {bail} etat={etat} disponible=false")
    remplacer(c, "serie.log", ("\r\n".join(suite) + "\r\n").encode())
    return c


class Emprunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1]/"docs/validation/nvme-phase1-qemu.json"
        cls.sources = json.loads(source.read_bytes())["cellules"]

    def cellule(self, profil):
        return exemple(next(c for c in self.sources if c["profil"] == profil))

    def test_historiques_sans_emprunt(self):
        for c in self.sources:
            if c["profil"] in ("lecture", "client", "retrait"):
                with self.assertRaisesRegex(ValueError, "chronologie"):
                    relire(c)

    def test_bornes_fictives_sur_les_deux_geometries(self):
        for c in self.sources:
            if c["profil"] == "lecture":
                resultat = relire(exemple(c))
                self.assertEqual([v["epoque"] for v in resultat["baux"]], [1, 2])
                self.assertEqual((resultat["read_qemu"], resultat["read_client"]), (6, 6))

    def test_sortie_client_et_retrait_du_droit_pilote(self):
        client, pilote = (relire(self.cellule(p)) for p in ("client", "retrait"))
        self.assertEqual(client["baux"][0]["fin"], "retire")
        self.assertEqual(pilote["baux"][0]["fin"], "quarantaine")
        self.assertEqual((pilote["read_qemu"], pilote["cqe_read_qemu"], pilote["read_client"]), (1, 1, 0))

    def test_refus_sans_domaine(self):
        c = self.cellule("absent")
        self.assertEqual(relire(c)["baux"], [])
        remplacer(c, "serie.log", piece(c, "serie.log") + b"NVME emprunt actif pid=3 epoque=1\n")
        with self.assertRaises(ValueError):
            relire(c)

    def changer(self, profil, nom, avant, apres):
        c = self.cellule(profil)
        texte = piece(c, nom)
        self.assertIn(avant, texte)
        remplacer(c, nom, texte.replace(avant, apres, 1))
        with self.assertRaises(ValueError):
            relire(c)

    def test_ecarts_serie_avec_empreinte_recalculee(self):
        for origine, ecart in (
            (b"prepare pid=3", b"prepare pid=4"),
            (b"actif pid=6 epoque=2", b"actif pid=3 epoque=1"),
            (b"avant_fin pid=3", b"actif pid=3"),
            (b"fin pid=3 epoque=1 etat=retire", b"fin pid=3 epoque=2 etat=retire"),
            (b"disponible=false", b"disponible=true"),
            (b"sid=48", b"sid=24"), (b"did=1", b"did=3"),
            (b"route=inconnue", b"route=0x53"),
            (b"bar=0xc000000000", b"bar=0"),
            (b"mapping=8192", b"mapping=16384"),
            (b"etendue=16384", b"etendue=8192"),
            (b"DEBUG pid=5 NVME READ", b"DEBUG pid=8 NVME READ"),
        ):
            with self.subTest(origine=origine):
                self.changer("lecture", "serie.log", origine, ecart)
        self.changer("retrait", "serie.log", b"etat=quarantaine", b"etat=retire")
        self.changer("client", "serie.log", b"retrait_confirme=true", b"retrait_confirme=false")

    def test_limites_omises_repetees_ou_deplacees(self):
        c = self.cellule("lecture")
        lignes = piece(c, "serie.log").splitlines(keepends=True)
        position = next(i for i, l in enumerate(lignes) if l.startswith(b"NVME emprunt actif "))
        actif = lignes[position]
        acteurs = lignes[position+1]
        for variante in ([acteurs], [actif, actif, acteurs], [acteurs, actif]):
            suite = lignes[:position] + variante + lignes[position+2:]
            remplacer(c, "serie.log", b"".join(suite))
            with self.assertRaisesRegex(ValueError, "chronologie"):
                relire(c)

    def test_ordre_commandes_et_lectures(self):
        for avant, apres in (
            (b"read cid 7", b"read cid 9"),
            (b"completion cid 8 cqid 1", b"completion cid 7 cqid 1"),
            (b"config=0x0", b"config=0x1"),
            (b"nsid 0x1 sqid 1 opc 0x2", b"nsid 0x1 sqid 1 opc 0x1"),
            (b"nsid 0x1 sqid 1 opc 0x2", b"nsid 0x1 sqid 1 opc 0x0"),
        ):
            with self.subTest(avant=avant, apres=apres):
                self.changer("lecture", "trace.log", avant, apres)

    def test_pci_independant(self):
        c = self.cellule("lecture")
        pci = json.loads(piece(c, "pci.json"))
        next(d for d in pci if d["qdev_id"] == "nv")["regions"][0]["size"] = 8192
        remplacer(c, "pci.json", json.dumps(pci).encode())
        with self.assertRaises(ValueError):
            relire(c)

    def test_contexte_apres_quarantaine(self):
        c = self.cellule("retrait")
        remplacer(c, "nvme-vtd-contexte.bin", bytes(4096))
        c["qmp"]["sha256_tables"]["contexte"] = sha256(bytes(4096)).hexdigest()
        with self.assertRaisesRegex(ValueError, "contexte privé"):
            relire(c)


if __name__ == "__main__":
    unittest.main()
