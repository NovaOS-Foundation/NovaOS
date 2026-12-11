# SPDX-License-Identifier: MIT
"""Projection publiable après relecture du témoin Darwin et des trois groupes Q35."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from hotes import REV, KERNEL, DRIVERS, NET, identites, RECU, verifier


def somme(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(path.name)
    return sha256(path.read_bytes()).hexdigest()


def projection(d, h):
    observations = json.loads((d / "avis.json").read_bytes())
    details = json.loads((d / "resultats.json").read_bytes())
    resultat = dict(NovaOS=REV, NovaKernel=KERNEL, NovaDrivers=DRIVERS, NovaNet=NET,
                    hotes=verifier(h), refus_hors_vm=observations["refus_hors_vm"])
    for k in ("negatifs5", "negatifs6", "resultats.json", "avis.json"):
        resultat[k] = somme(d / k)
    trajets = json.loads((h / "trajets.json").read_bytes())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        profil = trajets[nom]
        if (profil["admission"] is not False or len(profil["trajets"]) != n
                or any(not t["verdict"].startswith("refus") for t in profil["trajets"])
                or (nom == "ALX" and "GM107" not in profil["exclusions"])):
            raise ValueError(nom)
    if ("48 sélecteurs" not in (h / "abi").read_text()
            or (h / "abi").read_text().splitlines().count("OK") != 2
            or (h / "chaine").read_text().splitlines()[-1] != "OK"
            or (h / "host.log").read_text().count("54 passed; 0 failed; 2 ignored;") != 2
            or (h / "dmar").read_text().count("1 passed; 0 failed;") != 2):
        raise ValueError("Témoins Darwin")
    resultat["controles"] = {k: somme(h / k) for k in (
        "abi", "chaine", "host.log", "dmar", "trajets.json", "tech.json")}
    binaires = set()
    for groupe, effectif in (("complet", 12), ("tardif", 3), ("matrice", 10)):
        a = d / groupe / "preuves"
        identites(a / "tech.json")
        detail = details[groupe]
        p = detail["provenance"]
        noms = p["profils"]
        if (len(set(noms)) != effectif or set(noms) != set(observations[groupe])
                or p["revision"] != REV or p["recu"] != RECU or somme(a / "tech.json") != RECU):
            raise ValueError(groupe)
        binaires.add((p["elf"], p["pilote"], detail["noyau"]))
        r = resultat[groupe] = {"provenance": p, "charge": detail["noyau"],
                                "retrait": somme(a / "retrait.json"), "cas": {}}
        for nom, c in zip(noms, detail["cas"], strict=True):
            for fichier, empreinte in c["sources"].items():
                if Path(fichier).name != fichier or somme(a / nom / fichier) != empreinte:
                    raise ValueError((nom, fichier))
            recap = {k: c[k] for k in (
                "mio", "profil", "sources", "communs", "nouveaux", "pages_donnees_communes",
                "lectures", "conserves", "rendus", "disque", "compteurs", "trames",
                "livrees", "tx_dd", "rx_dd", "wait", "wait_iec", "remappages"
            ) if k in c}
            if "retenus" in c:
                recap["retenus"] = len(c["retenus"])
            if "pertes" in c:
                recap["rangs_perdus"] = [v["rang_tx"] for v in c["pertes"]]
            recap["avis"] = observations[groupe][nom]
            if "cycles" in c:
                recap["cycles"] = [{k: v for k, v in cycle.items() if k != "annonces"}
                                   for cycle in c["cycles"]]
                for cycle, avis in zip(recap["cycles"], recap["avis"], strict=True):
                    if (cycle["incarnation"], cycle["pid"], cycle["index_irq"]) != (
                            avis["generation"], avis["pid"], avis["index"]):
                        raise ValueError(nom)
            r["cas"][nom] = recap
    if len(binaires) != 1:
        raise ValueError("Identité des exécutables")
    return resultat


if __name__ == "__main__":
    print(json.dumps(projection(*map(Path, sys.argv[1:])), indent=2,
                     sort_keys=True, ensure_ascii=False))
