# SPDX-License-Identifier: MIT
"""Relire les témoins locaux et produire uniquement des résultats partageables."""
import json
from pathlib import Path
import runpy
import sys

ICI = Path(__file__).resolve().parent
commun = runpy.run_path(str(ICI.parent / "v025-isolation/verifier.py"))
read, require, sha = (commun[k] for k in ("read", "require", "sha"))
TECH = "b6b03b4ab95e1e24880906137e027621703e6510"


def disjoint(a, b):
    # Intervalles semi-ouverts en octets.
    require(0 <= a[0] < a[1] <= 2**64 and 0 <= b[0] < b[1] <= 2**64, "Bornes")
    require(a[1] <= b[0] or b[1] <= a[0], "Conflit de réservation")


def reservations(oem, releves):
    """Recoupement spatial de deux acquisitions distinctes. Aucun titre de démarrage."""
    import struct
    from relire_dmar_prive import table
    import contextlib
    from io import StringIO

    disjoint((0, 1), (1, 2))
    for z in [(0, 0), (0, 2), (1, 3), (2, 2**64 + 1)]:
        try:
            disjoint((1, 2), z)
        except ValueError:
            continue
        raise AssertionError("Borne acceptée")
    resultats = {}
    for nom, machine in [("TGP", "dynabook-tecra-a50-j"), ("ALX", "msi-ge62-6qc")]:
        with contextlib.redirect_stdout(StringIO()):
            data = table(oem/(machine+".zip"))[4:]
        zones = []
        i = 48
        while i < len(data):
            kind, n = struct.unpack_from("<HH", data, i)
            require(n >= 4 and i+n <= len(data), "Structure DMAR")
            if kind == 1:
                require(n == 32, "Profil RMRR à une fonction directe")
                seg, a, fin = struct.unpack_from("<HQQ", data, i+6)
                scope = data[i+24:i+n]
                require(seg == 0 and scope[:6] == bytes([1, 8, 0, 0, 0, 0])
                        and scope[6] < 32 and scope[7] < 8 and a % 4096 == (fin+1) % 4096 == 0,
                        "Portée et alignement RMRR")
                zones.append((scope[6]*8+scope[7], (a, fin+1)))
            i += n
        tailles = sorted((sid, b-a) for sid, (a, b) in zones)
        attendu = [(16, 72 << 20)] + ([(160, 128 << 10)] if nom == "ALX" else [])
        require(tailles == attendu, "Réservations graphiques et USB")
        r = releves[nom]
        convertir = lambda z: tuple(int(x, 16) for x in z)
        ponts = [convertir(z) for p in r["ponts"].values() for z in p["fenetres"]]
        racines = list(map(convertir, r["racines"]))
        for j, (_, z) in enumerate(zones):
            for autre in [convertir(r["bar"]), *ponts, *racines, *(v for _, v in zones[:j])]:
                disjoint(z, autre)
        resultats[nom] = dict(octets_par_RID_decimal=tailles, fenetres_ponts=len(ponts),
                              fenetres_racine=len(racines), chevauchement=False)
    return resultats


def verifier(b, e, rapports, oem):
    tests = b / "system/novaOS/tests"
    sys.path[:0] = [str(tests/"ethernet_pci"), str(tests/"vtd_natif")]
    from tester_implantation_isolation import lire
    from tester_isolation import verifier as contre
    import contextlib
    from io import StringIO

    recu = b / "system/components/.novacoreutils.json"
    h = sha(recu.read_bytes())
    require(read(recu)["novaOS"] == TECH, "Révision mesurée")
    x = read(e/"guest-banc/entrees.json")
    a = read(e/"guest-arm/controle.json")
    q = read(e/"observations/provenance.json")
    require(all(v["revision"] == TECH for v in (x, a, q)), "Provenance invitée")
    require(h == x[".novacoreutils.json"] == a["recu"] == q["recu"], "Reçu commun")
    for cible, noyau, acteur in (("x86_64-unknown-none", x["novaos"], x["acteur.elf"]),
                                  ("aarch64-unknown-none-softfloat", a["kernel"], a["acteur"])):
        p = b/("iso-" + cible)
        require(sha((p/"novaos").read_bytes()) == noyau, "Noyau chargé")
        require(sha((p/"acteur.elf").read_bytes()) == acteur, "Acteur embarqué")
    for d, niveau in (("guest-banc", "Ring3"), ("guest-arm", "EL0")):
        with contextlib.redirect_stdout(StringIO()):
            contre((e/d/"serie.log").read_text(), niveau)
    pilote = lire(b, "isolation", "partage-vtd")
    require(lire(b/"before", "isolation", "partage-vtd") == pilote, "82574L")
    require(sha(pilote) == q["pilote"] and sha((b/"products/q35").read_bytes()) == q["elf"], "Q35")
    for nom, image in q["images"].items():
        require(read(e/"observations"/nom/"entrees.json")["image"] == image, "Support Q35")
    invites = commun["invites"](e)
    for niveau in ("Ring3", "EL0"):
        require(invites[niveau]["bilan"] == dict(cycles=9, processus=18, restitues=2, retenus=7), niveau)
    require(read(e/"decodeurs.json") == read(ICI.parent/"v025-isolation/decodeurs.json"), "Diagnostic antérieur")
    bilan = {}
    for nom, p in read(e/"trajets.json").items():
        lignes = p["trajets"]
        require(not p["admission"] and all(z["verdict"] == "refus_alias_non_etablis" for z in lignes), nom)
        sens = {}
        for cle, sortant in (("depuis_carte", True), ("vers_carte", False)):
            groupes = [z["plages_PI_et_nombre_ports_exclus"] for z in lignes if (z["de"] == p["carte"]) == sortant]
            exclus = [int(x.split("/")[1]) for g in groupes for x in g]
            sens[cle] = dict(trajets=len(groupes), sans_plage=sum(not g for g in groupes),
                             plages=len(exclus), comparaisons=len(exclus)*len(p["ponts"]),
                             fenetres_ordinaires_hors_plage=sum(exclus))
        bilan[nom] = sens
    rmrr = reservations(oem, read(e/"decodeurs.json")["releves"])
    return dict(revision=TECH, trajets=bilan, invites=invites, recoupement_rmrr=rmrr, pilote82574=sha(pilote),
                unites=commun["plateformes"](rapports), elf=commun["binaires"](b))


if __name__ == "__main__":
    print(json.dumps(verifier(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
