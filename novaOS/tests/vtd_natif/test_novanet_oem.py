# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur sur les séries brutes, sans lancer QEMU."""
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest

from lire_novanet_oem import ESSAIS, PREFIXES, descripteur, fil, relire, trace_pair
from oem_avis_q35 import INITIAL, empreinte, verifier


class Dialogue(unittest.TestCase):
    def test_longueurs_et_empreintes(self):
        for d, total, h in ((0, 2698, 0x947150A358DAF691), (1, 2330, 0x29F3F28D011B47E2)):
            trames = [f for sens, _, _, f, _ in fil() if sens == d]
            self.assertEqual(sum(map(len, trames)), total)
            donnees = b"".join(len(f).to_bytes(2, "little") + f for f in trames)
            self.assertEqual(empreinte(INITIAL, donnees), h)
        # SYN retransmis à l'identique sur chaque famille IP.
        tx = {r: f for d, r, _, f, _ in fil() if d == 0}
        for rang in (8, 20):
            self.assertEqual(tx[rang], tx[rang+1])

    def test_descripteurs(self):
        self.assertEqual(descripteur("tgp", False, 1, 342).hex(), "00081000000000005601000b00000000")
        self.assertEqual(descripteur("alx", False, 1, 342).hex(), "56010000000000800008100000000000")
        self.assertEqual(descripteur("tgp", True, 1, 316).hex(), "0000000000000000030000003c010000")
        self.assertEqual(descripteur("alx", True, 1, 316).hex(), "00001100000000000000000040010080")
        for index, n in ((-1, 60), (256, 60), (0, 59), (1, 1515)):
            self.assertRaises(ValueError, descripteur, "alx", True, index, n)


def pair_hote(fichier):
    """Le test dialogue_sur_les_deux_familles_ip est exécuté seul ou en série."""
    lignes = re.findall(r"NOVA pair .*", fichier.read_text())
    attendues = [trace_pair(*p) for p in fil()]
    verifier(lignes[:len(attendues)] == attendues, ("Dialogue hôte", str(fichier)))
    return dict(trames=len(attendues), sha256=hashlib.sha256(fichier.read_bytes()).hexdigest())


def inverser(s, i):
    return s[:i] + f"{int(s[i],16)^1:x}" + s[i+1:]


def rejets(texte, cas):
    bilan = relire(texte, cas)
    lignes = [l for l in texte.splitlines() if l.startswith(PREFIXES)]
    nombres = {"ordre": 0, "champs": 0, "octets": 0}

    def refuser(i, modif, type_erreur, nombre=1):
        resultat = "\n".join(lignes[:i] + modif + lignes[i+nombre:])
        try:
            relire(resultat, cas)
        except ValueError:
            nombres[type_erreur] += 1
            return
        raise AssertionError((cas, i, type_erreur, "altération acceptée", modif))

    vus = set()
    for i, ligne in enumerate(lignes):
        # Chaque case et chaque exemplaire des données, y compris les sommes,
        # les octets de bourrage et les retours avec ou sans FCS.
        m = re.search(r" (?:octets|mot)=([0-9a-f]{32,})$", ligne)
        if m:
            refuser(i, [inverser(ligne, m.end(1)-1)], "octets")
            if " octets=" in ligne:
                refuser(i, [inverser(ligne, m.start(1))], "octets")
        # Identifiant étranger dans les retours DHCP et DNS. Remplacer aussi
        # l'empreinte du pair afin qu'elle ne soit pas le seul point de refus.
        m = re.fullmatch(r"NOVA pair rx=(\d+) source=(\d+) charge=\d+ fnv=[0-9a-f]+ octets=(.+)", ligne)
        if m and int(m[2]) in (1, 2, 3, 13, 14, 15):
            f = bytearray.fromhex(m[3])
            offset = 42 if f[12:14] == b"\x08\x00" else 62
            f[offset + {1: 7, 2: 7, 3: 1, 13: 3, 14: 3, 15: 1}[int(m[2])]] ^= 1
            refuser(i, [trace_pair(1, int(m[1]), int(m[2]), f, 0)], "octets")

        # Une omission et un doublon par type d'événement. Les deux sorties
        # Ring 3 après la mesure peuvent être ordonnées différemment.
        forme = re.sub(r"\d+", "#", ligne.partition("=")[0])
        if forme not in vus:
            vus.add(forme)
            refuser(i, [], "ordre")
            refuser(i, [ligne, ligne], "ordre")
        if ligne.startswith("OEM IPC recolte "):
            refuser(i, [lignes[i+1], ligne], "ordre", 2)
        for champ in re.finditer(
                r"\b(?:inc|epoque|ancien|pilote|client|bps|octets_tx|octets_rx|fnv_tx|fnv_rx|"
                r"etat|source|reponse|longueur|cause|w1c|attentes|retour|mbits|resolution|"
                r"masque|depot|relu|prises|pages|seq|origine|tx|rx)=([0-9a-f]+)\b", ligne):
            # Un exemplaire par famille d'événement et de champ suffit ici.
            cle = (forme, champ[0].partition("=")[0])
            if cle not in vus:
                vus.add(cle)
                refuser(i, [inverser(ligne, champ.end(1)-1)], "champs")
        if "comptes=[" in ligne and ("op=4 " in ligne or ligne.startswith("OEM collecte")):
            j = ligne.index("comptes=[") + len("comptes=[")
            valeurs = ligne[j:].partition("]")[0]
            k = 5 if "rx=true" in ligne else 2
            refuser(i, [inverser(ligne, j + list(re.finditer(r"\d+", valeurs))[k].end()-1)], "champs")
        if ligne.endswith("voisin=true rendu=true") or ligne.endswith("voisin=true rendu=false"):
            refuser(i, [ligne.replace("voisin=true", "voisin=false")], "champs")
    return dict(**nombres, baux=len(bilan["baux"]))


def campagne(racine, demandes):
    possibles = [f"{p}-{f}" for p in ESSAIS for f in ("tgp", "alx")]
    cas = demandes or possibles
    verifier(set(cas) <= set(possibles) and len(set(cas)) == len(cas), "Sélection NovaNet OEM")
    resultats = {}
    for nom in cas:
        brut = (racine / nom / "serie.log").read_bytes()
        resultats[nom] = dict(sha256=hashlib.sha256(brut).hexdigest(),
                              **rejets(brut.decode(errors="replace").replace("\r", ""), nom))
    return resultats


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    elif sys.argv[1] == "--pair":
        print(json.dumps({f: pair_hote(Path(f)) for f in sys.argv[2:]}, indent=2))
    else:
        print(json.dumps(campagne(Path(sys.argv[1]), sys.argv[2:]), indent=2, sort_keys=True))
