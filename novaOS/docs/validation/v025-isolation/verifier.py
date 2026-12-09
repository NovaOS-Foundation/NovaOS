# SPDX-License-Identifier: MIT
"""Project only measured values. Never creates an admission or reads a live device."""
import hashlib
import json
from pathlib import Path
import runpy
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text())


def plateformes(dossier):
    from decodeurs_observes import CAS, relire
    resultat = {}
    for n, digest, nom, _, _ in CAS:
        raw = (dossier / f"{n}.bin").read_bytes()
        require(sha(raw) == digest and raw == (dossier / f"{n+1}.bin").read_bytes(), "capture")
        lignes = relire.decoder(raw)["enregistrements"]
        unites = {}
        for ligne in lignes:
            if ligne["type"] != "unite_native":
                continue
            base = ligne["champ_natif"]
            v = ligne["lecture_passive"]
            require(base not in unites and set(v) == {"VER", "CAP", "ECAP", "GSTS", "FSTS"}, "portée")
            unites[base] = dict(version=hex(v["VER"]), gsts=hex(v["GSTS"]),
                                plmr=bool(v["CAP"] & 32), phmr=bool(v["CAP"] & 64),
                                tes=bool(v["GSTS"] & 1 << 31), pmen=None)
        require(len(unites) == (4 if nom == "TGP" else 2), "unités")
        resultat[nom] = unites
    return resultat


def ovmf(dossier, n):
    d = read(dossier / "retrait.json")
    require(d["verrou_libere"] and d["copie_supprimee"] and len(d["controles"]) == n, "retrait")
    dernier = d["original"]
    for v in d["controles"]:
        require(v["bases_verifiees"] and v["avant"] == dernier, "chaîne des copies")
        dernier = v["apres"]


def invites(e):
    from isolation_q35 import relire
    sorties = {}
    for nom, niveau in (("guest-banc", "Ring3"), ("guest-arm", "EL0")):
        d = e / nom
        c = read(d / "controle.json")
        if niveau == "Ring3":
            ovmf(d, 1)
            require(c["verrou_libere"], "verrou")
            u = c["ovmf"]
            v = read(d / "entrees.json")
            ident = [v["novaos"], v["acteur.elf"], v["image"]]
        else:
            require(c["avant"] == c["apres"] and c["retrait"] and c["verrou"]["liberation"], "retrait Arm")
            u = c["controle"]
            v = c
            ident = [v["kernel"], v["acteur"], v["cd"]]
        cles = {"PK", "KEK", "db", "dbx"}
        if niveau == "Ring3":
            cles.update(("SecureBootEnable", "CustomMode"))
        require(u["avant"]["bases"] == u["apres"]["bases"]
                and set(u["avant"]["bases"]) == cles, "bases")
        resultat = relire((d / "serie.log").read_text(), niveau)
        require(resultat == (c["ovmf"] if niveau == "Ring3" else c)["resultat"], "lecture")
        sorties[niveau] = dict(revision=v["revision"], noyau=ident[0], acteur=ident[1],
                              support=ident[2], bilan=resultat)
    ovmf(e / "observations", 5)
    for c in read(e / "observations/resultats.json")["cas"]:
        lignes = [{k: x[k] for k in ("incarnation", "irq_invite", "remappages", "cadres_rendus")}
                  for x in c.get("cycles", [])]
        sorties[c["profil"]] = dict(trames=c["trames"], terminal=c["terminal"],
                                    retenus=c.get("retenus"), cycles=lignes)
    return sorties


def binaires(b):
    charger = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                 "v025-fin-bail/comparer.py"))["loads"]
    resultats = {}
    for nom in ("products/arm", "products/x86", "products/q35", "products/modele.elf",
                "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"):
        a, c = [(p / nom).read_bytes() for p in (b / "before", b)]
        resultats[nom] = dict(avant=sha(a), apres=sha(c), identite_charge=charger(a) == charger(c))
    return resultats


if __name__ == "__main__":
    b, preuves, rapports = map(Path, sys.argv[1:])
    tests = b / "system/novaOS/tests"
    sys.path[:0] = [str(tests/"ethernet_pci"), str(tests/"vtd_natif")]
    print(json.dumps(dict(unites=plateformes(rapports), invites=invites(preuves),
                          elf=binaires(b)), indent=2, sort_keys=True))
