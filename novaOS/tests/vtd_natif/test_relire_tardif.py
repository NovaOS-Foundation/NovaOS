# SPDX-License-Identifier: MIT
"""Contre-épreuves sur copies privées des relevés. Aucun stimulus en VM."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import relire_tardif as t
from test_relire_bail import modifier

CAS = {
    t.ATTENTE: [
        ("baux/2/indices/0", 1), ("baux/2/moteurs/0", 0x400fa),
        ("baux/2/etape", "coupe"), ("baux/2/irq", (1 << 63) + 1),
        ("baux/2/anneaux/tx", "00" * 128), ("pair", ["00"]),
        ("pages_initiales/0", 0), ("baux/4/tables/routes", {}),
        ("baux/4/tables/domaines/56/did", 99), ("baux/4/commande", 1031),
        ("baux/4/compteurs/donnees/wr_operations", 1),
    ],
    t.SCELLE: [
        ("baux/3/irq", 1 << 61), ("baux/4/irq", 0),
        ("baux/3/tables/wait", 9), ("baux/4/tables/page_wait", 0),
        ("baux/3/tables/domaines", {}), ("baux/3/tables/routes", {}),
        ("baux/4/pages/0", "00"), ("baux/4/traces/ethernet.pcap/0", 24),
        ("stimulus_pair", "00"), ("noyau/0", "faux"),
        ("baux/5/compteurs/donnees/flush_operations", 999),
    ],
    t.PENDANT: [
        ("baux/2/msix/attente", 1), ("baux/3/msix/attente", 0),
        ("baux/3/msix/masque", 0), ("baux/3/msix/pba", 3),
        ("baux/4/msix/attente", 0), ("baux/5/msix/ctl", 0),
        ("baux/3/irq", (3 << 61) + 5), ("baux/4/indices/1", 0),
        ("baux/0/tables/routes/56/destination", 77),
        ("baux/5/compteurs/interne/wr_bytes", 512),
    ],
    "multi-neuf": [
        ("ordre/5/rax", 10), ("ordre/7/rax", 0), ("ordre/15/rax", 0),
        ("ordre/6/etape", "refus"), ("baux/3/pages/0", "00"),
    ],
}


def serie(source, cible, verifier):
    original = (source / "serie.log").read_bytes()
    essais = {
        t.ATTENTE: [("faute=#UD", "faute=#GP", "Mort effective")],
        t.SCELLE: [("droit=0", "droit=1", "Quarantaine ou identité"),
                   ("collecte=Denied", "collecte=Accord", "Quarantaine ou identité")],
        t.PENDANT: [("PBA mot=0 valeur=1", "PBA mot=0 valeur=0", "Refus PBA")],
        "multi-neuf": [("admission=occupee installateur=0", "admission=occupee installateur=1",
                        "Ordre refus")],
    }
    for avant, apres, motif in essais[cible.name]:
        assert len(avant) == len(apres) and avant in original.decode(errors="replace")
        brut = original.replace(avant.encode(), apres.encode(), 1)
        d = t.lire(source / "controle.json")
        o = d["ovmf"]
        o["noyau"] = [s for s in t.serie({"serie.log": brut}).splitlines()
                       if s.startswith(("VTDM", "PROC pid="))]
        points = o["ordre"] + o["baux"] + ([o["borne_cpu"]] if "borne_cpu" in o else [])
        for x in points:
            ref = x["traces"]["serie.log"]
            ref[1] = t.b.empreinte(brut[:ref[0]])
        (cible / "serie.log").write_bytes(brut)
        (cible / "controle.json").write_text(json.dumps(d))
        try:
            verifier(cible)
        except ValueError as exc:
            if motif not in str(exc):
                raise
            print(cible.name, avant, str(exc))
        else:
            raise AssertionError(avant)


def main(tardifs, complet):
    for nom, essais in CAS.items():
        vivant = nom == "multi-neuf"
        source = (complet if vivant else tardifs) / nom
        verifier = t.vivant if vivant else t.verifier
        verifier(source)
        with tempfile.TemporaryDirectory() as dossier:
            cible = Path(dossier) / nom
            cible.mkdir()
            for fichier in (*t.b.TRACES, "entrees.json", "controle.json"):
                shutil.copyfile(source / fichier, cible / fichier)
            verifier(cible)
            for chemin, valeur in essais:
                d = t.lire(source / "controle.json")
                modifier(d["ovmf"], chemin, valeur)
                (cible / "controle.json").write_text(json.dumps(d))
                try:
                    verifier(cible)
                except ValueError as exc:
                    print(nom, chemin, str(exc))
                else:
                    raise AssertionError((nom, chemin))
            serie(source, cible, verifier)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
