# SPDX-License-Identifier: MIT
"""Relire les seules observations des deux ISA sans exécutable ni extraction."""
import argparse
from itertools import product
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from echange_nv25 import (ORIGINE, PAIR, PROFILS, STATION, egal, exiger, lire_json,
                          octets, relire, trame)
from premier_echange import lire_paire

ISA = ("aarch64", "x86_64")
PERTE = "test_perte_du_retour_malgre_deux_trames_capturees"
ALTERATION = "test_aucun_bilan_sur_reponse_alteree"
BRUT = ("essai.json", "station.jsonl", "pair.jsonl", "pont.pcap", "pont.json")


def fichiers():
    for arch in ISA:
        for a, b in product(PROFILS, repeat=2):
            for nom in (*BRUT, "bilan-v1.json", "modele.json"):
                yield f"{arch}/{a}-{b}/{nom}"
        for cas in (PERTE, ALTERATION):
            for nom in BRUT:
                yield f"{arch}/{cas}/{nom}"


def refus(d, perte, defi):
    with (d / "pont.pcap").open("rb") as f:
        (aller, retour), _, _ = lire_paire(f)
    exiger(aller == trame(PAIR, STATION, defi, 1), "requête")
    attendu = bytearray(trame(STATION, PAIR, defi, 2))
    if not perte:
        attendu[-1] ^= 1
    exiger(retour == attendu, "réponse du contre-exemple")
    egal(lire_json((d / "pont.json").read_bytes()),
         dict(sorties=2, captures=2, livraisons=2-int(perte), pertes=int(perte)), "pont")
    for role, pages in (("station", 258), ("pair", 259)):
        lignes = list(map(lire_json, (d / (role + ".jsonl")).read_bytes().splitlines()))
        debut, fin = lignes[0], lignes[-1]
        exiger(debut["role"] == role and fin["refus"] == "fin avant contrôle de fermeture"
               and fin["bme"] is False, "abandon")
        egal(fin["quarantaine"], pages if perte else 0, "pages du modèle")
        egal(fin["compteurs"], dict(bail=debut["compteurs"]["bail"],
                                    tx=int(not perte or role == "station"),
                                    rx=int(not perte or role == "pair"),
                                    pertes=0, erreurs=1), "crédits à l'abandon")
        tx, rx = (aller, retour) if role == "station" else (retour, aller)
        egal([x["fil"] for x in lignes if "fil" in x], [tx.hex()], "sortie")
        egal([x["rx"] for x in lignes if "rx" in x],
             [] if perte and role == "station" else [rx.hex()], "réception")


def verifier(archive):
    with zipfile.ZipFile(archive) as z:
        exiger(sorted(z.namelist()) == sorted(fichiers()), "inventaire exact des observations")
        racine = zipfile.Path(z)
        defis = set()
        for arch in ISA:
            for a, b in product(PROFILS, repeat=2):
                d = racine / arch / f"{a}-{b}"
                essai = lire_json((d / "essai.json").read_bytes())
                exiger((essai["station"], essai["pair"]) == (a, b), "couple")
                relire(d)
                defis.add(essai["defi"])
            for cas in (PERTE, ALTERATION):
                d = racine / arch / cas
                essai = lire_json((d / "essai.json").read_bytes())
                defi = octets(essai["defi"], 16)
                egal(essai, dict(origine=ORIGINE, station="tgp", pair="alx", defi=defi.hex()),
                     "contre-exemple")
                exiger(any(defi), "défi nul")
                refus(d, cas == PERTE, defi)
                defis.add(essai["defi"])
        exiger(len(defis) == len(ISA) * (len(PROFILS)**2 + 2), "défis répétés")
    print("Modèles uniquement, 18 échanges et 4 refus relus, 22 défis distincts.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--depuis", type=Path, help="Créer une archive neuve depuis aarch64/ et x86_64/")
    args = cli.parse_args()
    if args.depuis:
        selection = {Path(nom) for nom in fichiers()}
        for cas in {nom.parent for nom in selection}:
            presents = {cas / p.name for p in (args.depuis / cas).iterdir()}
            exiger(presents == {n for n in selection if n.parent == cas}, "sorties du cas")
            exiger(all((args.depuis / n).is_file() and not (args.depuis / n).is_symlink()
                       for n in presents), "fichier de preuve")
        with zipfile.ZipFile(args.archive, "x", zipfile.ZIP_DEFLATED) as z:
            for nom in fichiers():
                z.writestr(nom, (args.depuis / nom).read_bytes())
    verifier(args.archive)
