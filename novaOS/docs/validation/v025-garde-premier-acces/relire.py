# SPDX-License-Identifier: MIT
"""Relire les essais D5 et le chemin passif. Extraction facultative avant retrait."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy

LIVE = runpy.run_path(str(Path(__file__).resolve().parents[1] / "v025-detenteur-protege/controle.py"))
exiger = LIVE["exiger"]
ORIGINE = "d10f2a41134b078aa8c2df389f2a49ffc4d500a6"
PRODUIT = "4e826df3b022d14bf9703e21ee7079db1dc1f6cf"
AVANT = "077c711a174af8ef24edaa1efee7f6e1a7e712fa"
APRES = "f9591d7c5e3cbd6f89192380a088a116da606844"
SONDES = ("fwsm_change_sous_garde", "manc_change_sous_garde", "irq_pci_sous_masque_avant_liaison",
          "relecture_swflag_au_repos", "selection_et_etat_courant_tgp")


def versions(a):
    entrees = []
    for nom, os, noyau in (("recu", ORIGINE, AVANT), ("recu-final", PRODUIT, APRES)):
        r = json.loads((a / (nom + ".json")).read_text())
        exiger(r.pop("novaOS") == os and r.pop("novaKernel")["commit"] == noyau, nom)
        entrees.append({n: x["commit"] for n, x in r.items()})
    exiger(len(entrees[0]) == 8 and entrees[0] == entrees[1], "Autres composants")
    exiger(entrees[0]["novaDrivers"] == "af5747080584ada2f88130b2bdcec0f74b793dea", "Pilote")
    def verrous(nom):
        return {n: h for h, n in (l.split() for l in (a / nom).read_text().splitlines())}
    v, w = verrous("verrous"), verrous("verrous-final")
    exiger(len(v) == 9 and v.keys() == w.keys() and
           [n for n in v if v[n] != w[n]] == ["components/novakernel.lock.json"], "Verrous")


def chronologie(texte):
    attendus = [
        "ALX nominal=1 garde_etrangere=refusee",
        "divergences=4 ecritures=0",
        "courtier PCI=288 MAC=164 ecritures=5 feuilles=16 reutilisation=refusee",
    ]
    for n, pci, lectures, vues in ((8, 8, 0, 2), (99, 64, 35, 6), (100, 64, 35, 6),
                                   (398, 256, 138, 14), (399, 256, 138, 14), (457, 288, 164, 14)):
        ecritures = n - pci - lectures
        attendus.append(f"rupture={n} PCI={pci} MAC={lectures} ecritures={ecritures} "
                        f"feuilles={vues} quarantaine=1")
    attendus.extend([
        "pertes=458 compensation=0 voisin=intact",
        "decision feuilles=16 ecritures=5 quarantaine=1",
        "avant_liaison absente=1 perimee=1 alterations=25 acces_port=0 feuilles=0",
    ])
    mesures = [x.split("D5 ", 1)[1] for x in texte.splitlines() if "D5 " in x]
    exiger(mesures == attendus, "Chronologie du courtier")
    exiger(texte.count("::premier_acces::") == 6, "Six tests du courtier")


def essais(a):
    for cpu in ("aarch64", "x86_64"):
        for t in ("garde_lue E0616", "veille_fabriquee E0599", "E0502"):
            exiger((a / "reservation.log").read_text().count(f"{cpu} {t}\n") == 1, t)
    for nom, n, ignores, debut in (("reservation", 73, 0, "aarch64 garde_lue"),
                                  ("cooperation", 75, 2, "aarch64-apple-darwin"),
                                  ("prise", 20, 1, "aarch64 doubler")):
        texte = (a / (nom + ".log")).read_text()
        fin = debut.replace("aarch64", "x86_64")
        exiger(texte.count(debut) == texte.count(fin) == 1 and texte.index(debut) < texte.index(fin), nom)
        for lot in texte.split(debut, 1)[1].split(fin):
            exiger(lot.count("test result:") == 1 and
                   f"test result: ok. {n} passed; 0 failed; {ignores} ignored;" in lot, nom)
            if nom != "prise":
                for cas in SONDES:
                    exiger(lot.count("::d5_" + cas + " ... ok") == 1, cas)
            if nom == "reservation":
                chronologie(lot)
            if nom == "cooperation":
                for cas in ("identites_et_variantes", "fin_bail::tgp_fin_de_bail",
                            "fin_bail::alx_fin_de_bail", "intel_82574_520_tx_rx",
                            "intel_tgp_520_tx_rx", "alx_b0_520_tx_rx",
                            "port_oem::tests::cycle_ferme_ordre_et_refus_a_chaque_borne",
                            "port_oem::tests::cycle_ferme_sans_compensation_si_perte_locale"):
                    exiger("test " + cas + " ... ok" in lot, cas)
    # Altérer la relecture seule. Ne jamais modifier les observations archivées.
    original = (a / "reservation.log").read_text().split("x86_64 garde_lue", 1)[0]
    for ancien, nouveau in (("rupture=8 PCI=8 MAC=0", "rupture=8 PCI=7 MAC=1"),
                            ("rupture=99 PCI=64 MAC=35 ecritures=0", "rupture=99 PCI=64 MAC=34 ecritures=1"),
                            ("decision feuilles=16", "decision feuilles=14"),
                            ("pertes=458", "pertes=457"),
                            ("quarantaine=1", "quarantaine=0"),
                            ("alterations=25", "alterations=24")):
        try:
            chronologie(original.replace(ancien, nouveau, 1))
        except ValueError:
            continue
        raise ValueError("Mutation acceptée " + ancien)
    print("Six mutations de trace rejetées hors ligne.")
    for cpu in ("arm64", "x86_64"):
        v = (a / ("points-" + cpu)).read_text()
        exiger("test result: ok. 2 passed; 0 failed" in v and
               "transfert_uefi_cible_et_duree ... ok" in v and
               "decodeurs_jusqu_aux_registres_sans_gcd ... ok" in v, cpu)
    print("Par ISA, réservation 73, Ethernet 75, prise froide 20 et deux témoins amont. Suites recoupées.")
    print("Port TGP 288 lectures PCI, 164 lectures MAC, 5 écritures. 458 interruptions et perte finale.")


def maintien(a):
    for nom, n in (("TGP", 40), ("ALX", 30)):
        d = json.loads((a / "trajets.log").read_text())[nom]
        exiger(d["admission"] is False and d["alias"] == "inconnus" and
               len(d["trajets"]) == n and all(x["verdict"] == "refus_alias_non_etablis"
                                             for x in d["trajets"]), nom)
        if nom == "ALX":
            exiger("GM107" in d["exclusions"], "Veto")
    abi = (a / "abi").read_text()
    exiger("48 sélecteurs" in abi and abi.count("\nOK\n") == 2, "ABI")
    for profil in ("ethernet-oem-froid-ram", "ethernet-oem-ram", "vtd-nom"):
        t = (a / ("types-" + profil + ".log")).read_text()
        exiger("Finished " in t and not re.search(r"^error", t, re.M), profil)
    lignes = (a / "exclusions.log").read_text().splitlines()
    exiger(len({x.split()[1] for x in lignes}) == len(lignes) == 13 and
           all("incompatible" in x or "assertion" in x for x in lignes), "Exclusions")
    print("Dossiers TGP 40 et ALX 30 refus, veto GM107, 48 sélecteurs, 13 exclusions.")


def code_natif(mir):
    # Le MIR ne donne ici que les appels présents dans les corps compilés.
    # L'ordre dynamique est vérifié sur le banc Darwin, jamais déduit des numéros de blocs.
    etape = ""
    lignes = []
    with mir.open() as f:
        for ligne in f:
            if ligne.startswith("fn "):
                etape = ligne.split("(", 1)[0]
                if etape == "fn prendre_et_rendre_oem_ferme":
                    exiger("Option<&GardeTgp>" in ligne, "Emprunt natif absent")
            if re.search(r" = [\w:]*(?:GardeTgp|VeilleTgp) \{", ligne):
                raise ValueError("Construction dans le Live")
            if etape.startswith("fn prendre_et_rendre_oem_ferme") and " = " in ligne:
                if any(m in ligne for m in APPELS):
                    lignes.append(ligne.strip())
    return lignes


APPELS = ("VeilleTgp::commencer(", "GardeTgp::confronter(", "::lier_surveille(",
          "::cycle_ferme::<", "VeilleTgp::conclure(")


def extraire(a, base):
    exiger((a / "recu-final.json").read_bytes() == (base / "components/.novacoreutils.json").read_bytes(),
           "Assemblage différent")
    for l in (a / "noyau.sha256").read_text().splitlines():
        h, chemin = l.split()
        exiger(sha256((base / chemin).read_bytes()).hexdigest() == h, chemin)
    p = base.parent / "OS-build/passif"
    return dict(courtier=code_natif(p / "live.mir"), mir=LIVE["digest"](p / "live.mir"), lignes=LIVE["relever_mir"](p / "live.mir"),
                elf={n: LIVE["relever_elf"](p / n) for n in LIVE["PROFILS"]})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--extraire", type=Path)
    args = cli.parse_args()
    a = args.archive
    versions(a)
    essais(a)
    maintien(a)
    trace = a / "constat.json"
    d = extraire(a, args.extraire) if args.extraire else json.loads(trace.read_text())
    LIVE["dependances"]((a / "live.d").read_text())
    exiger(d["mir"] == (a / "mir.sha256").read_text().split()[0], "MIR")
    LIVE["verifier_mir"](d["lignes"])
    for appel in APPELS:
        exiger(sum(appel in l for l in d["courtier"]) == 1, appel)
    print("MIR x86_64, cinq appels dans les corps du courtier, sans appelant Live.")
    sommes = {n: h for h, n in (l.split() for l in (a / "passif.sha256").read_text().splitlines())}
    for nom in LIVE["PROFILS"]:
        elf = d["elf"][nom]
        exiger(elf["sha256"] == sommes[nom], nom)
        LIVE["verifier_elf"](elf)
        print(nom, elf["sha256"], "chemin passif")
    if args.extraire:
        with trace.open("x") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
