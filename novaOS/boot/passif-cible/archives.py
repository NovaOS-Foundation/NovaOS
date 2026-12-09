# SPDX-License-Identifier: MIT
"""Rapprocher le journal du test Rust des anciennes captures, hors ligne."""
from hashlib import sha256
from pathlib import Path
import re
import sys

NOVA = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(NOVA / "tests/ethernet_pci"))
from decodeurs_observes import CAS, exiger, mots, relire


def verifier(dossier, journal):
    lectures = re.findall(r"P25M ([DM]) ([0-9a-f]{4}) ([0-9a-f]{2}) ([0-9a-f]{8})", journal)
    for (n, digest, famille, _, _), profil in zip(CAS, "DM", strict=True):
        a, b = [(dossier / f"{i}.bin").read_bytes() for i in (n, n+1)]
        exiger(a == b and sha256(a).hexdigest() == digest, "Paire historique")
        anciens = {}
        for x in relire.decoder(a)["enregistrements"]:
            if x["type"] == "fonction_native":
                exiger(x["bdf"] not in anciens, "Doublon historique")
                anciens[x["bdf"]] = mots(x)
        manquants = {(0xf8, 0x98): 2} if profil == "D" else {
            (0xe3, 0x3c): 3, (0x300, 0xdc): 2, (0x300, 0xe0): 2}
        commun = set()
        for cas, adresse, registre, brut in lectures:
            if cas != profil:
                continue
            sid, o, v = [int(x, 16) for x in (adresse, registre, brut)]
            bdf = f"0000:{sid>>8:02x}:{(sid>>3)&31:02x}.{sid&7}"
            historique = anciens[bdf]
            if (sid, o) in manquants:
                exiger(o not in historique, "Réexaminer le besoin de mesure")
                manquants[sid, o] -= 1
            else:
                exiger(historique[o] == v, "Le modèle diverge de l'en-tête archivé")
                commun.add((sid, o))
        exiger(not any(manquants.values()) and len(commun) == (8 if profil == "D" else 19),
               "Couverture des deux lectures et des contextes")
        print(famille, digest, len(commun), "mots historiques distincts, fictifs", list(manquants))


if __name__ == "__main__":
    verifier(Path(sys.argv[1]), Path(sys.argv[2]).read_text())
