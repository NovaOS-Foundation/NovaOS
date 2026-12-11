# SPDX-License-Identifier: MIT
"""Relire une campagne OEM figée et éprouver les refus du lecteur, sans VM."""
import hashlib
import json
from pathlib import Path
import sys

TESTS = Path(__file__).resolve().parents[3] / "tests/vtd_natif"
sys.path.insert(0, str(TESTS))
from oem_q35 import CAS, exiger, relire


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def qualifier(a):
    q = a / "qa1"
    elfs = a / "elf-2"
    source = TESTS / "oem_q35.py"
    fige = q / "oem_q35.py"
    version = source.read_bytes()
    # Le lanceur du premier essai comportait un LF terminal supplémentaire.
    # Accepter uniquement ces octets historiques ou la version exacte du dépôt.
    exiger(fige.read_bytes() == version or
           (h(fige) == "e20249629eb29db9a75b460a844d5866a9ab2a3336d64180c45e5a7a4c36cadf"
            and fige.read_bytes() == version + b"\n"), "Lecteur différent")
    avant = (q / "avant").read_text().splitlines()
    exiger(avant == (q / "apres").read_text().splitlines()
           and len(avant) == len((q/"fige").read_text().splitlines()) == 11
           and all(x.endswith(": OK") for x in avant), "Entrées non figées")
    m = lire(q / "retrait.json")
    exiger(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "Clôture")
    exiger(list(CAS) == [r["essai"] for r in m["controles"]], "Ordre des démarrages")
    exiger({"PK", "KEK", "db", "dbx"} <= m["bases"].keys(), "Bases absentes")
    precedent = m["original"]
    hashes = {x: h(elfs / x) for x in ("acteur.elf", "novaos", "NOVAOS.ELF")}
    acteur = (elfs / "acteur.elf").read_bytes()
    for x in ("novaos", "NOVAOS.ELF"):
        exiger((elfs / x).read_bytes().count(acteur) == 1, "Pilote incorporé")
    recette = h(a / "provenance-2.json")
    rev = (a / "mesure-2").read_text().strip()
    resultats, series = {}, {}
    for cas, c in zip(CAS, m["controles"], strict=True):
        d = q / cas
        ent = lire(d / "entrees.json")
        exiger(all(ent[x] == s for x, s in hashes.items()) and ent[".novacoreutils.json"] == recette
               and ent["revision"] == rev, "Identité des exécutables")
        exiger(("cmdline: ethernet-oem-ram-" + cas) in (d/"limine.conf").read_text().splitlines()[-1]
               and hashlib.blake2b((elfs/"NOVAOS.ELF").read_bytes()).hexdigest() in (d/"limine.conf").read_text(),
               "Configuration de démarrage")
        j = lire(d/"controle.json")
        f = j["ovmf"]
        exiger(j["verrou_libere"] and precedent == c["avant"] == f["avant"]["fichier"]
               and c["apres"] == f["apres"]["fichier"] and c["bases_verifiees"]
               and f["avant"]["bases"] == f["apres"]["bases"] == m["bases"]
               and c["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, "Firmware")
        precedent = c["apres"]
        cmd = f["commande"]
        exiger(all(cmd[cmd.index(k)+1] == v for k,v in (
            ("-smp", "1"), ("-m", "384"), ("-nic", "none"), ("-machine","q35,accel=tcg,smm=on,sata=off")))
               and [cmd[i+1].split(",")[0] for i,x in enumerate(cmd) if x=="-device"] == ["virtio-blk-pci"],
               "Périphériques du banc")
        series[cas] = (d/"serie.log").read_text(errors="replace")
        b = relire(series[cas], cas)
        exiger(b == f["resultat"], "Verdict archivé")
        resultats[cas] = dict(b, serie=h(d/"serie.log"), image=ent["image"], efi=ent["BOOTX64.EFI"])
    contre = [
        ("tgp", "OEM copie pid=1", "OEM copie pid=3"),
        ("alx", "op=4 rx=false issue=Refus", "op=4 rx=false issue=Maintenu"),
        ("perte-tgp", "comptes=[1, 1, 1, 1, 0, 0] prises=1", "comptes=[1, 1, 1, 1, 1, 1] prises=1"),
        ("perte-alx", "voisin=true", "voisin=false"),
        ("revocation", "issue=Refus prises=0", "issue=Maintenu prises=1"),
        ("wait", "fin=208 op=800010031 suivant=100e2 retour=0", "fin=208 op=800010031 suivant=100e2 retour=5"),
        ("tgp", "tables=0 index=None", "tables=5 index=None")
    ]
    for cas, avant, apres in contre:
        s = series[cas]
        exiger(s.count(avant) == 1, "Mutation non appliquée")
        try:
            relire(s.replace(avant, apres), cas)
        except ValueError:
            continue
        raise ValueError(f"Trace altérée acceptée pour {cas}")
    return dict(revision=rev, composition=recette, elf=hashes, essais=resultats, mutations_refusees=len(contre))


if __name__ == "__main__":
    print(json.dumps(qualifier(Path(sys.argv[1])), indent=2, sort_keys=True))
