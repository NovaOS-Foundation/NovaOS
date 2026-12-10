# SPDX-License-Identifier: MIT
"""Contre-épreuves hors VM sur copies des seules observations du lot 5."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile

import relire_bail as lecteur


def modifier(objet, chemin, valeur):
    *parents, cle = chemin.split("/")
    for p in parents:
        objet = objet[int(p) if isinstance(objet, list) else p]
    if isinstance(objet, list):
        cle = int(cle)
    assert objet[cle] != valeur, chemin
    objet[cle] = valeur


CAS = {
    "retard": [
        ("baux/2/compteurs/donnees/rd_operations", 0, "baux/2/compteurs/donnees/rd_bytes", 0),
        ("baux/2/etape", "coupe"),
        ("baux/2/indices/2", 1),
        ("baux/3/indices/2", 0),
        ("baux/3/irq", 4 << 61),
        ("baux/2/pages/0", "0" * 64),
        ("baux/4/tables/domaines/56/cadres/0", 0),
        ("baux/2/tables/routes/56/destination", 1),
        ("baux/2/tables/routes/64/vecteur", 86),
        ("baux/2/compteurs/donnees/flush_operations", 999),
        ("baux/2/compteurs/interne/wr_operations", 1),
        ("baux/4/commande", 7),
        ("baux/3/traces/ethernet.pcap/1", "0" * 64),
        ("baux/4/tables/page_wait", 0),
        ("apres/bases/db", "0" * 64),
    ],
    "multi-piloteperdu": [
        ("baux/1/indices/2", 7),
        ("baux/2/commande", 0),
    ],
    "multi-reprise": [
        ("marques_cpu/0", "0" * 64),
        ("borne_cpu/retraits", 2),
        ("reemplois/0/wait", 0),
        ("baux/3/pages/1", "0" * 64),
        ("baux/4/irq", 0),
        ("baux/5/indices/0", 0),
    ],
    "multi-neuf": [("borne_cpu/retraits", 1), ("baux/3/commande", 7)],
    "multi-msix": [("ordre/2/suivi_irq", 0)],
}


def verifier(source, dossier):
    dossier.mkdir()
    for nom in lecteur.TRACES:
        shutil.copyfile(source / nom, dossier / nom)
    chemin = dossier / "controle.json"
    shutil.copyfile(source / chemin.name, chemin)
    original = lecteur.lire(chemin)
    lecteur.multi(dossier)
    echecs = []
    for cas in CAS[dossier.name]:
        altere = copy.deepcopy(original)
        for cle, valeur in zip(cas[::2], cas[1::2], strict=True):
            modifier(altere["ovmf"], cle, valeur)
        chemin.write_text(json.dumps(altere))
        try:
            lecteur.multi(dossier)
        except ValueError as exc:
            print(dossier.name, cas[0], "refus", exc)
        else:
            echecs.append((dossier.name, cas[0]))
    return echecs


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions nécessaires")
    racine = Path(sys.argv[1])
    echecs = []
    with tempfile.TemporaryDirectory() as tmp:
        for nom in CAS:
            echecs.extend(verifier(racine / nom, Path(tmp) / nom))
    if echecs:
        raise SystemExit(f"Altérations acceptées {echecs}")
    print(sum(map(len, CAS.values())), "altérations refusées")
