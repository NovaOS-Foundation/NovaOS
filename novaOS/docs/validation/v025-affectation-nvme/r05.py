# SPDX-License-Identifier: MIT
"""Relire le voisin NVMe du seul R05 Dynabook, sans emprunt ni accès au PC."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

_, systeme, dossier, sortie = map(Path, sys.argv)
sys.path.insert(0, str(systeme / "novaOS/tests/ethernet_pci"))
from decodeurs_observes import exiger, intervalle, mots, pont, relire, sid
from rejouer_remise import analyser, PRE

ref, = [r for r in json.loads((PRE / "unites.json").read_bytes()) if r["source"] == 5725]
bilan = analyser(dossier, ref)
brut = (dossier / "5725.bin").read_bytes()
exiger(sha256(brut).hexdigest() == ref["sha256"], "Source R05")
doc = relire.decoder(brut)
exiger(not doc["budget_epuise"], "Collecte incomplète")
lignes = doc["enregistrements"]
fs = [x for x in lignes if x["type"] == "fonction_native"]
config = {x["bdf"]: mots(x) for x in fs}
exiger(len(fs) == len(config), "Fonction ambiguë")
bdf, = [b for b in bilan["stockage"] if config[b][8] >> 8 == 0x010802]
bus = sid(bdf) >> 8
amont, = [b for b, w in config.items() if w[8] >> 8 == 0x060400
          and (w[24] >> 8 & 255) <= bus <= (w[24] >> 16 & 255)]
exiger(sid(amont) >> 8 == 0, "Hiérarchie différente")
racine, = [x for x in lignes if x["type"] == "racine"]
exiger(int(racine["statut_efi"], 16) == 0 and racine["valeur"] == 0, "Segment")
for b, offsets in ((bdf, (0, 8, 12, *range(16, 40, 4))), (amont, (0, 8, 12, 24, 32, 36, 40, 44))):
    f, = [x for x in doc["topologie"] if x["bdf"] == b]
    exiger(f["racine"] == racine["index"] and
           all(f["registres"][f"{i:02x}"] == config[b][i] for i in offsets),
           "Désaccord EFI et relevé natif")
    for x in lignes:
        if x["type"] == "fonction_native" and x["bdf"] == b:
            exiger(x["resultat"] == "observation_locale", "Observation partielle")


def ressources(contexte):
    serie = [x for x in lignes if x.get("contexte") == contexte]
    exiger([x["type"] for x in serie] == ["appel"] + ["descripteur"] * (len(serie) - 2)
           + ["fin_liste"] and all(int(x["statut_efi"], 16) == 0 for x in serie), "Liste EFI")
    return serie[0], [x for x in serie[1:-1] if x["champs"]["espace"] == 0]


appel, ds = ressources(dict(protocole="fonction", ordinal=next(
    f["ordinal"] for f in doc["topologie"] if f["bdf"] == bdf),
    bdf=bdf, appel="GetBarAttributes", index_bar=0))
bar, = ds
exiger(appel["valeur"] == 16 and bar["champs"]["granularite"] == 64, "Emplacement physique")
lo, hi = intervalle(bar)
_, ds = ressources(dict(protocole="racine", ordinal=racine["index"], appel="Configuration"))
zones = sorted(intervalle(d) for d in ds)
fenetres = sorted(pont(config[amont]))
exiger(all(sum(x <= a < z <= y for x, y in zones) == 1 for a, z in fenetres), "Pont hors racine")
# intervalle vérifie la translation nulle. Les registres du pont sont
# en adresses PCI, incluses dans ces fenêtres directes de la racine.
flux = [racine["valeur"], sid(bdf), *(config[bdf][i] for i in range(16, 40, 4)), lo, hi-lo]
for plages in (zones, fenetres):
    flux.append(len(plages))
    for debut, fin in plages:
        flux.extend((debut, fin-debut, debut))
for cpu, mode in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
    resultat = subprocess.check_output(
        ["/usr/bin/arch", mode, sortie / ("r05-" + cpu)], input=" ".join(map(str, flux)), text=True)
    print(cpu, bilan["source"], flush=True)
    print(resultat, end="")
