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
ORIGINE = "1af4f5f27eacfbbaf127d71eaafbd8220a501272"
PRODUIT = "5e67a3d33bd4b2cd3db11f33758270064cb2a609"
TEMOIN = "8b77236c591540328c1ec2d65a1a56ae9c40af5b"
AVANT = "ae396dff56ba9bb69fea199a77187011b7dcf70e"
APRES = "077c711a174af8ef24edaa1efee7f6e1a7e712fa"
PORT = "novaOS/kernel/src/hardware/physical_dma/port_oem.rs"
SONDES = ("fwsm_change_sous_garde", "manc_change_sous_garde", "irq_pci_sous_masque_avant_liaison",
          "relecture_swflag_au_repos", "selection_et_etat_courant_tgp")


def versions(a):
    entrees = []
    for nom, os, noyau in (("recu", ORIGINE, AVANT), ("recu-final", PRODUIT, APRES),
                           ("recu-temoin", TEMOIN, APRES)):
        r = json.loads((a / (nom + ".json")).read_text())
        exiger(r.pop("novaOS") == os and r.pop("novaKernel")["commit"] == noyau, nom)
        entrees.append({n: x["commit"] for n, x in r.items()})
    exiger(len(entrees[0]) == 8 and entrees[0] == entrees[1] == entrees[2], "Autres composants")
    exiger(entrees[0]["novaDrivers"] == "af5747080584ada2f88130b2bdcec0f74b793dea", "Pilote")
    def verrous(nom):
        return {n: h for h, n in (l.split() for l in (a / nom).read_text().splitlines())}
    v, w = verrous("verrous"), verrous("verrous-final")
    exiger(len(v) == 9 and v.keys() == w.keys() and
           [n for n in v if v[n] != w[n]] == ["components/novakernel.lock.json"], "Verrous")


def essais(a):
    avant = (a / "original.log").read_text()
    exiger(avant.count("bornes=7 rendu=Some(())") == 6 and
           avant.count("SWFLAG perdu pendant la lecture de repos") == 2, "Premiers écarts")
    exiger(avant.count("test result: FAILED. 1 passed; 4 failed;") == 2, "État initial")
    for nom, n, ignores, debut in (("reservation", 67, 0, "aarch64 sans_retrait"),
                                  ("cooperation-fin", 75, 2, "aarch64-apple-darwin"),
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
            if nom == "cooperation-fin":
                for cas in ("identites_et_variantes", "fin_bail::tgp_fin_de_bail",
                            "fin_bail::alx_fin_de_bail", "intel_82574_520_tx_rx",
                            "intel_tgp_520_tx_rx", "alx_b0_520_tx_rx",
                            "port_oem::tests::cycle_ferme_ordre_et_refus_a_chaque_borne",
                            "port_oem::tests::cycle_ferme_sans_compensation_si_perte_locale"):
                    exiger("test " + cas + " ... ok" in lot, cas)
    lots = avant.split("\nrunning 5 tests\n")[1:]
    exiger(len(lots) == 2, "Sondes sur les deux ISA")
    for lot in lots:
        for cas in SONDES:
            etat = "ok" if cas == SONDES[-1] else "FAILED"
            exiger("::d5_" + cas + " ... " + etat in lot, cas)
    for cpu in ("arm64", "x86_64"):
        v = (a / ("points-" + cpu)).read_text()
        exiger("test result: ok. 2 passed; 0 failed" in v and
               "transfert_uefi_cible_et_duree ... ok" in v and
               "decodeurs_jusqu_aux_registres_sans_gcd ... ok" in v, cpu)
    print("Par ISA, D5 initial 1 succès et 4 échecs, corrigé 5 succès compris dans 67 et 75.")
    print("Réservation 67, Ethernet 75, prise froide 20 et deux témoins amont. Suites recoupées.")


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


def extraire(a, base):
    exiger((a / "recu-final.json").read_bytes() == (base / "components/.novacoreutils.json").read_bytes(),
           "Assemblage différent")
    port = (base / PORT).read_bytes()
    exiger(sha256(port).hexdigest() == (a / "noyau.sha256").read_text().split()[0], "Port")
    i = port.index(b"    #[test]\n    fn d5_irq_pci_sous_masque_avant_liaison()")
    j = port.index(b"    #[test]\n    fn veto_gestion_titre_et_alimentation()", i)
    exiger("Sondes " + sha256(port[i:j]).hexdigest() in (a / "original.log").read_text(), "Tests")
    p = base.parent / "OS-build/passif"
    return dict(mir=LIVE["digest"](p / "live.mir"), lignes=LIVE["relever_mir"](p / "live.mir"),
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
