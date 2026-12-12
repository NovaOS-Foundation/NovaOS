# SPDX-License-Identifier: MIT
"""Relire les séries et les identités de ce lot sans exécuter de code archivé."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
OUTILS = RACINE / "novaOS/tests/vtd_natif"
sys.path.insert(0, str(OUTILS))
import isolation_q35
import oem_avis_q35
from test_autonome_oem import campagne as mutations_rx

# Les mêmes formats de preuve sont employés par NovaNet OEM historique.
spec = importlib.util.spec_from_file_location("preuves_oem", ICI.parent / "v025-novanet-oem/verifier.py")
preuves = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preuves)
CLES, FAMILLES = preuves.CLES, preuves.FAMILLES
exiger, lire, paires, sha = preuves.exiger, preuves.lire, preuves.paires, preuves.sha
chargeur, controle_q35, gel = preuves.chargeur, preuves.controle_q35, preuves.gel
verifier_vm = preuves.verifier_vm
MESURE = "36352a87a443c42ccd7ffb5b1fbd01f65f30ad07"
FOURNISSEURS = {
    "novaKernel": "70274da658523e82e1bc1bd2e4d3d20782985655",
    "novaDrivers": "da31bbafbe14391ada6b1535e6b58ec424b2bd8f",
    "novaNet": "ebe41e8d218c8ae55eb164e582340d5e70cf8ad3",
}
RX = ["rx-" + nom + "-" + f for nom in ("long", "coupe-tx", "coupe-rx", "due") for f in FAMILLES]
ANCIENS = ["nova-" + p + "-" + f for p in ("mille", "cent", "dix", "reprise", "due") for f in FAMILLES]


def produits(a, numero, arm=False):
    elf = preuves.produits(a, numero, arm)
    rep = a / (f"elf-{numero}" + ("-arm" if arm else ""))
    exiger((b"NOVA fragments" in (rep / "novaos").read_bytes()) == (numero == 1), rep)
    return elf


def q35(a, d, p, i, elf, fige):
    e = lire(p / "entrees.json")
    v = lire(p / "controle.json")["ovmf"]
    verifier_vm(v["commande"], False)
    exiger(e["revision"] == MESURE, p)
    exiger(e[".novacoreutils.json"] == sha(a / f"provenance-{i}.json"), p)
    exiger(e["NOVAOS.ELF"] == sha(d / "NOVAOS.ELF"), p)
    for k, valeur in elf.items():
        exiger(valeur == e[k] and any(Path(n).name == k and s == valeur for s, n in fige), p)
    modele = a / "limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], p)
    chargeur(modele.read_bytes(), (p / "limine.conf").read_bytes(), e["BOOTX64.EFI"])
    if i >= 3:
        exiger(sha(p / "BOOTX64.EFI") == e["BOOTX64.EFI"], p)
    return dict(image=e["image"], efi=e["BOOTX64.EFI"], charge=e["NOVAOS.ELF"])


def oem(a, i, nom, cas):
    d = a / f"{nom}-{i}"
    controle_q35(d, cas)
    fige = gel(d, [d])
    elf = produits(a, i)
    exiger({x.parent.name for x in d.glob("*/serie.log")} == set(cas), d)
    cas_lus = {}
    for x in cas:
        p = d / x
        res = q35(a, d, p, i, elf, fige)
        conf = (p / "limine.conf").read_text()
        exiger("cmdline: ethernet-oem-ram-" + x + "\n" in conf and
               hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf, x)
        serie = p / "serie.log"
        t = serie.read_text(errors="replace")
        res["serie"] = sha(serie)
        bilan = oem_avis_q35.relire(t, x, lien_requis=True)
        exiger(json.loads(json.dumps(bilan)) == lire(p / "controle.json")["ovmf"]["resultat"], x)
        exiger(res["charge"] == sha(a / f"noyau-{i}.elf"), x)
        res["bilan"] = bilan
        cas_lus[x] = res
    return dict(elf=elf, cas=cas_lus)


def net4(a, i, nom):
    d = a / f"{nom}-{i}"
    controle_q35(d / "q35", ["isolation"])
    fige = gel(d, [d / "q35", d / "arm"])
    resultats = {}
    for arch in ("q35", "arm"):
        p = d / arch
        arm = arch == "arm"
        elf = produits(a, i, arm)
        v = lire(p / "controle.json")
        if arm:
            exiger(v["revision"] == MESURE and v["recu"] == sha(a / f"provenance-{i}.json"), p)
            exiger(v["avant"] == v["apres"] and v["retrait"] and "liberation" in v["verrou"], p)
            for x in ("avant", "apres"):
                exiger(v["controle"][x]["bases"] == dict.fromkeys(CLES, "absente"), p)
            verifier_vm(v["commande"], True)
            exiger((v["kernel"], v["acteur"]) == (elf["novaos"], elf["acteur.elf"]), p)
            exiger(all(any(Path(n).name == k and s == h for s, n in fige) for k, h in elf.items()), p)
            res = dict(image=v["cd"])
        else:
            res = q35(a, d, p, i, elf, fige)
            v = v["ovmf"]
        s = p / "serie.log"
        b = isolation_q35.relire(s.read_text(errors="replace"), "EL0" if arm else "Ring3")
        exiger(json.loads(json.dumps(b)) == v["resultat"] and b["net4"], p)
        exiger(("renegociation" in b) == (i == 4), p)
        res.update(serie=sha(s), elf=elf, cycles=b["cycles"], processus=b["processus"],
                   net4=len(b["net4"]), prives=b["prives"], vitesses=len(b.get("vitesses", [])),
                   renegociation=len(b.get("renegociation", [])))
        resultats[arch] = res
    return resultats


def hotes(a):
    d = a / "hotes-1"
    abi = (d / "abi").read_text()
    exiger("Ran 9 tests" in abi and "Ran 5 tests" in abi and "48 sélecteurs" in abi
           and abi.count("\nOK\n") == 2, "registre ABI")
    exiger("auto familles=2 modes=3 transitions=6" in (d / "dialogue.log").read_text(), "lien")
    exiger((d / "service.log").read_text().count("ok. 3 passed; 0 failed") == 2, "statut")
    chaine = (a / "chaine-1.log").read_text()
    exiger("Ran 3 tests" in chaine and chaine.rstrip().endswith("OK"), "filiation")
    exclusions = {"arm": "réservé à Q35", "live-admission-a8": "incompatible avec LIVE_ADMISSION_A8",
                  "photo-decodeurs": "incompatible avec COLLECTE_PCI",
                  "vtd-natif-q35": "incompatible avec MATERIEL_LAB",
                  "voisin-oem-q35": "incompatible avec le voisin hybride",
                  "ethernet-net4-ram": "incompatible avec ETHERNET_NET2_RAM"}
    for nom, motif in exclusions.items():
        exiger(motif in (a / "isolement-1" / nom).read_text(), nom)
    tests = {"fixe": 4, "automatique": 6, "renegociation": 10, "oem": 3,
             "auto-oem": 7, "nova-oem": 12, "service": 3, "novanet": 5,
             "autonome": 8, "rx-oem": 16, "bords": 3}
    produits_hotes = {}
    for cpu in ("aarch64", "x86_64"):
        p = d / cpu
        for nom, nombre in tests.items():
            exiger(f"ok. {nombre} passed; 0 failed" in (p / (nom + ".log")).read_text(), nom)
        h = {n: sha(p / n) for n in [*tests, "vitesse_service"]}
        exiger(h == {n: s for s, n in paires(p / "empreintes")}, p)
        produits_hotes[cpu] = h
    return dict(binaires=produits_hotes, tests_par_isa=dict(**tests, vitesse_service=3),
                exclusions=exclusions, registre=sha(d / "abi"), filiation=sha(a / "chaine-1.log"))


def rapprochement(cas):
    exiger(set(cas) == set(RX), "huit scénarios attendus")
    totaux = {}
    for famille in FAMILLES:
        def baux(nom):
            return cas["rx-" + nom + "-" + famille]["bilan"]["baux"]
        long, = baux("long")
        exiger(long["comptes"] == [513]*3 + [514]*3 and long["reveils"] == 1
               and long["service"]["fragments"] == [1, 707, 729, 0, 0, 0, 514, 514, 8, 1]
               and long["spontanees"] == [[1, 0, 1514], [22, 26, 97], [23, 26, 96],
                                         [24, 26, 95], [26, 27, 191], [27, 27, 192], [28, 27, 193]],
               "progression indépendante")
        for sens in (0, 1):
            exiger([(n, i) for d, n, i, _ in long["indices"] if d == sens] ==
                   [(n, (n-1) % 256) for n in (255, 256, 257, 511, 512, 513)], "retours d'indice")
        dette, = baux("due")
        exiger(not dette["rendu"] and dette["retenues"] == 258 + int(famille == "alx")
               and dette["comptes"] == [0, 0, 0, 1, 0, 0] and dette["recus"] == 0, "dette RX")
        for sens in ("tx", "rx"):
            ancien, nouveau = baux("coupe-" + sens)
            for k in ("incarnation", "epoque", "pid", "client", "canal"):
                exiger(ancien[k] != nouveau[k], ("ancienne identité", k))
            n = 21 + int(sens == "rx")
            exiger(ancien["comptes"] == [26]*3 + [n]*3 and ancien["service"]["rx"] == 21
                   and ancien["service"]["fragments"][5:8] == [1, n, 21]
                   and nouveau["service"]["fragments"] == [5, 37, 48, 0, 0, 0, 21, 21, 8, 1]
                   and ancien["unite"] == nouveau["unite"]
                   and ancien["rendu"] and nouveau["rendu"], ("sessions distinctes", sens))
        tous = [b for nom in ("long", "coupe-tx", "coupe-rx", "due") for b in baux(nom)]
        total = [sum(col) for col in zip(*(b["comptes"] for b in tous), strict=True)]
        clients = sum(b["service"]["rx"] for b in tous)
        exiger(total == [617, 617, 617, 600, 599, 599] and clients == 598
               and sum(b["rendu"] for b in tous) == 5, famille)
        totaux[famille] = dict(journal=total, rx_client=clients, rendus=5, conservations=1)
    return totaux


def verifier(a):
    exiger(sys.flags.optimize == 0, "assertions nécessaires aux lecteurs")
    cible = lire(a / "provenance-1.json")
    fournisseurs = {k: v["commit"] for k, v in cible.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9 and all(fournisseurs[k] == v for k, v in FOURNISSEURS.items()), cible)
    for i in range(1, 5):
        exiger(lire(a / f"provenance-{i}.json") == cible and
               (a / f"mesure-{i}").read_text().strip() == MESURE == cible["novaOS"], i)
        lignes = paires(a / f"locks-{i}")
        exiger(len(lignes) == 9 and {k: h for h, k in lignes} == {
            str(p.relative_to(RACINE)): sha(p) for p in (RACINE / "components").glob("*.lock.json")
        }, i)
    autonome = oem(a, 1, "autonome", RX)
    totaux = rapprochement(autonome["cas"])
    mutations = mutations_rx(a / "autonome-1", RX)
    exiger(mutations == lire(a / "contre-1.json"), "mutations")
    rejets = {k: sum(x[k] for x in mutations.values())
              for k in ("champs", "octets", "ordre", "fragments", "soldes")}
    historique = oem(a, 2, "novanet", ANCIENS)
    communs = {nom: net4(a, i, nom) for i, nom in ((3, "net4"), (4, "renegociation"))}
    comparaisons = {}
    for nom, m in lire(a / "comparaisons.json").items():
        x, y = m["avant"], m["apres"]
        exiger(sha(a / nom) == y["sha256"] and x["isa"] == y["isa"], nom)
        comparaisons[nom] = dict(reference=m["reference"], revision=m["revision"],
                                  avant=x["sha256"], apres=y["sha256"],
                                  entree_identique=x["entry"] == y["entry"],
                                  charges_identiques=x["load"] == y["load"])
    exiger(len(comparaisons) == 10, "comparaisons ELF")
    return dict(mesure=MESURE, fournisseurs=fournisseurs, autonome=autonome, totaux=totaux,
                mutations=rejets, novanet=historique, communs=communs, hotes=hotes(a),
                comparaisons=comparaisons)


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
