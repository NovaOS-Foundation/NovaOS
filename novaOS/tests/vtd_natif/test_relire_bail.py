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


# Même longueur et préfixes recalculés. Ces refus doivent porter sur
# le sens de la trace, même quand les contrôles de transport passent.
SERIE = {
    "multi-reprise": [
        ("BAIL5 collecte refusee pid=1 incarnation=1 epoque=2",
         "BAIL5 collecte refusee pid=1 incarnation=2 epoque=4", "Ancien titre non refusé"),
        ("BAIL5 reserve pid=2 demande=5 refus=Exhausted",
         "BAIL5 reserve pid=2 demande=4 refus=Exhausted", "Pression non attribuée"),
    ],
    "retard": [
        ("admission=Quarantined", "admission=Unavailable", "Quarantaine ou refus manquant"),
        ("collecte=Denied", "collecte=Accord", "Quarantaine ou refus manquant"),
    ],
}


def falsifier_serie(dossier, original):
    journal = dossier / "serie.log"
    source = journal.read_bytes()
    for avant, apres, motif in SERIE.get(dossier.name, []):
        assert len(avant) == len(apres) and source.count(avant.encode()) == 1
        data = source.replace(avant.encode(), apres.encode())
        document = copy.deepcopy(original)
        o = document["ovmf"]
        points = o["ordre"] + o["baux"]
        if "borne_cpu" in o:
            points.append(o["borne_cpu"])
        for point in points:
            longueur = point["traces"]["serie.log"][0]
            point["traces"]["serie.log"][1] = lecteur.empreinte(data[:longueur])
        journal.write_bytes(data)
        (dossier / "controle.json").write_text(json.dumps(document))
        try:
            lecteur.multi(dossier)
        except ValueError as exc:
            if str(exc) != motif:
                raise
            print(dossier.name, avant, "refus", motif)
        else:
            raise AssertionError(f"Trace acceptée après substitution de {avant}")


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
    falsifier_serie(dossier, original)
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
    print(sum(map(len, CAS.values())) + sum(map(len, SERIE.values())), "altérations refusées")
