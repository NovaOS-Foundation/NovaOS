# SPDX-License-Identifier: MIT
"""Relire la réception locale après contrôle du manifeste privé. Aucune VM."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import sys

ICI = Path(__file__).resolve().parent
commun = runpy.run_path(str(ICI.parent / "v025-perte-active/verifier.py"))
exige, lire, sha, gel = (commun[n] for n in ("verifier", "lire", "sha", "gel"))
OS = "da162a09dc188d649bde8a30d5bc366b88578793"
NOYAU = "75946b6702743d6f2804eb9428b7336be63591d0"
OBSERVATEUR = "fdbb502f359e5e53e7add5e965b858e5c97d2c9d"
RELECTURE = "c45dfd6ee976a8c7eade507332e44c632949823b"
PILOTE = "4feabb25744863fe227baf87d0b1dba310f74f05"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"
LECTEUR = "7a6c5f726c7044f8d95d44f28257fbe8c2efc8c8e415caa21a0264ab5c5bd5a8"
CAS = "trames perte-active perte-due perte-wait wait-avis ferme-avis".split()


def hotes(a):
    s = (a / "reservations").read_text()
    bilans = {}
    lignes = s.split("test result: ok.")
    exige(len(lignes) == 3, "deux exécutions du banc de réservation")
    for i, cpu in enumerate(("aarch64", "x86_64")):
        d = a / f"hote-{cpu}"
        infos = {}
        for nom in ("passif", "vtd", "validation", "reservation"):
            if nom == "reservation":
                t = lignes[i] + "test result: ok." + lignes[i+1].splitlines()[0]
                exige(f"{cpu} {sha(d / nom)}" in t and f"{cpu} sans_identification E0599" in t,
                      "empreinte du banc et refus de compilation")
            else:
                t = (d / f"{nom}.txt").read_text()
            (n, ignores), = re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored; 0 measured; 0 filtered out", t)
            exige(int(ignores) == (2 if nom == "validation" else 0), "cas privés séparés")
            infos[nom] = dict(sha256=sha(d/nom), reussis=int(n), ignores=int(ignores), journal=hashlib.sha256(t.encode()).hexdigest())
        t = (d / "passif.txt").read_text()
        refus = re.findall(r"Remise-native (\d+) pages=\[\] ", t)
        exige(refus == [f"{i:02}" for i in range(19)], "aucun accès BAR sur les 19 refus")
        bar = re.findall(r"BAR-test .+", t)
        ref = (a / "admission/temoin" / f"passif-{cpu}").read_text()
        exige(len(bar) == 28 and bar == re.findall(r"BAR-test .+", ref), "comparaison historique BAR")
        exige("20 pages=[84400000, 84405000, 84400000, 84405000]" in bar[20], "pages TGP")
        for alx, offset, ident, pages in (("false", "0x20", 0x1234a5bc, 258),
                                         ("true", "0x1414", 0x3456789b, 259)):
            t = lignes[i]
            motif = f"PHY alx={alx} cas=Nominal issue=Identifie({ident}) offset={offset} largeur=32 "
            exige(t.count(motif + f"depots=2 lectures=4 demandes=8 consommes=2 progres=4 pages={pages} tables=5 rendu=0 voisin=ok") == 1,
                  "lecture des deux mots sur le Port")
            for cas in ("DepotOmis", "RetourOmis", "MoteurEmprunte", "FermetureRetour", "RetourAncien"):
                cle = f"PHY alx={alx} cas={cas} issue=Conserve("
                ligne, = [l for l in t.splitlines() if cle in l]
                exige(ligne.endswith(f"pages={pages} tables=5 rendu=0 voisin=ok"), "refus PHY")
            for cas, etape in (("ScellementInterrompu", "RetourPort"),
                               ("ScelleAvantImmobilisation", "Masque"),
                               ("ScellePendantImmobilisation", "Masque")):
                exige(f"alx={alx} cas={cas} issue=Conserve(Retrait({etape}))" in t, "phase IRQ")
            for cas in ("PriseLocale", "ReposLocal"):
                essais = [l for l in t.splitlines() if f"SORTIE alx={alx} ecart={cas}(" in l]
                exige(len(essais) == 2 and all(f"rendu=0 reserve={pages+5} voisin=1" in l for l in essais),
                      "perte de maîtrise ou de repos")
        regel = (d/"regel").read_text()
        exige("test result: ok. 4 passed; 0 failed" in regel, "tests du second gel")
        for tgp in ("false", "true"):
            for ordre in ("Avant", "Apres"):
                swflag = 32 if tgp == "true" and ordre == "Avant" else 0
                exige(regel.count(f"IRQ tgp={tgp} Regel{ordre}Retour compte=1 titre_rendu=false swflag={swflag}") == 1,
                      "conservation du titre après nouveau gel")
        exige([infos[n]["reussis"] for n in ("passif", "vtd", "validation", "reservation")] ==
              [32, 51, 67, 55], "nombre de cas hôtes")
        bilans[cpu] = infos
    return bilans


def oem(a):
    q, d = a / "q35-1", a / "elf-1"
    f = gel(q)
    script = q / "oem_avis_q35.py"
    exige(sha(script) == f[script.name] == LECTEUR, "lecteur figé")
    relire = runpy.run_path(str(script))["relire"]
    produits = {n: sha(d/n) for n in ("acteur.elf", "novaos", "NOVAOS.ELF")}
    exige(f[".novacoreutils.json"] == sha(a/"recu.json") and
          all(f[n] == produits[n] for n in ("acteur.elf","novaos")), "provenance")
    enfant = (d/"acteur.elf").read_bytes()
    exige(all((d/n).read_bytes().count(enfant) == 1 for n in ("novaos","NOVAOS.ELF")), "acteur incorporé")
    limine = hashlib.blake2b((d/"NOVAOS.ELF").read_bytes()).hexdigest()
    m = lire(q/"retrait.json")
    exige(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "fermeture OEM")
    exige([p["essai"] for p in m["controles"]] == [f"{n}-{mac}" for n in CAS for mac in ("tgp", "alx")]
          and {"PK","KEK","db","dbx"} <= m["bases"].keys(), "sélection et firmware")
    precedent = m["original"]
    essais = {}
    for c in m["controles"]:
        cas = c["essai"]
        n = cas.rsplit("-", 1)[0]
        rep = q/cas
        j = lire(rep/"controle.json")
        e = lire(rep/"entrees.json")
        exige(e["revision"] == OS and all(e[k] == v for k,v in produits.items())
              and e["BOOTX64.EFI"] == sha(rep/"BOOTX64.EFI")
              and e[".novacoreutils.json"] == f[".novacoreutils.json"], "exécutables OEM")
        conf = (rep/"limine.conf").read_text()
        exige(f"boot():/NOVAOS.ELF#{limine}" in conf and
              conf.splitlines()[-1].strip() == f"cmdline: ethernet-oem-ram-{cas}", "chargement")
        v = j["ovmf"]
        exige(j["verrou_libere"] and precedent == c["avant"] == v["avant"]["fichier"] and
              c["apres"] == v["apres"]["fichier"] and c["bases_verifiees"] and
              c["initialisations"] == {"certdb":"04000000","VendorKeysNv":"01"} and
              v["avant"]["bases"] == v["apres"]["bases"] == m["bases"], "PK/KEK/db/dbx")
        precedent = c["apres"]
        cmd = v["commande"]
        exige(all(cmd[cmd.index(k)+1] == x for k,x in (("-m","384"),("-smp","1"),("-nic","none"),
              ("-machine","q35,accel=tcg,smm=on,sata=off"))) and
              [cmd[i+1].split(",")[0] for i,k in enumerate(cmd) if k == "-device"] == ["virtio-blk-pci"],
              "Q35 et VirtIO-blk")
        s = (rep/"serie.log").read_text()
        bilan = relire(s, cas, lien_requis=True)
        attendus = {"perte-active":["true","true"], "perte-wait":["true","false"],
                    "trames":["true"]}.get(n,["false"])
        exige(bilan == v["resultat"] and re.findall(r"^OEM bilan .* voisin=true rendu=(true|false)$", s, re.M)
              == attendus and s.count(" issue=Rendu ") == attendus.count("true"), "décisions et voisin")
        commun["mutation"](relire, cas, s, "voisin=true", "voisin=false")
        essais[cas] = dict(bilan=bilan, rendus=attendus.count("true"), conserves=attendus.count("false"),
                           serie=sha(rep/"serie.log"), chargeur=e["BOOTX64.EFI"], image=e["image"])
    return dict(produits=produits, essais=essais)


HYBRIDE = commun["HYBRIDE"]


def hybride(a, mode):
    h = a / "hybride" / mode
    fige = gel(h)
    acteur = h.parent / "acteur.elf"
    elf = h / "kernel.elf"
    image = lire(h / "entrees.json")
    pe = image["images"]["3"]["pe"]
    exige(image["revision"] == OS and image["receipt"] == sha(a / "provenance-1.json")
             and sha(acteur) == HYBRIDE["ACTEUR"] == fige["acteur.elf"]
             and elf.read_bytes().count(acteur.read_bytes()) == 1
             and sha(elf) == image["kernel"] == fige["kernel.elf"]
             and pe == sha(h / "temoin.efi") == fige[f"hybride_{mode}-3.efi"], "produits hybrides")
    c = lire(h / "controle.json")
    p, = c["passages"]
    exige(c["verrou"]["liberation"] and c["retrait_sous_verrou"]
             and c["original"] == c["original_final"] == p["avant"]["fichier"]
             and c["final"]["fichier"] == p["apres"]["fichier"]
             and c["final"]["bases"] == p["avant"]["bases"] == p["apres"]["bases"]
             and {"PK", "KEK", "db", "dbx"} <= c["final"]["bases"].keys()
             and not p["avant"]["exceptions"] and p["apres"]["exceptions"] == HYBRIDE["INIT"]
             and p["suite"] == "n" and p["sortie"] == 33 and p["image"] == pe
             and p["trace"] == sha(h / "trace"), "fermeture du banc hybride")
    args = p["commande"]
    exige(args[args.index("-m")+1] == "384" and args[args.index("-smp")+1] == "1"
             and args[args.index("-nic")+1] == "none" and "q35,accel=tcg,smm=on,sata=off" in args
             and any(v.startswith("nvme,id=controleur" if mode == "nvme" else "ich9-ahci,") for v in args)
             and not any("virtio-blk" in v for v in args), "transport hybride")
    exige((h / "lba14-source.bin").read_bytes() == bytes((14*19+j*7) % 256 for j in range(512)),
             "source du secteur témoin")
    return dict(elf=sha(elf), acteur=sha(acteur), pe=pe, serie=sha(h / "serie.log"),
                essai=HYBRIDE["parcours"](h, mode, "n"))


def historique(a):
    d = a / "temoin82574"
    r = lire(d/"resultats.json")
    p = r["provenance"]
    noms = {"multi-msi", "multi-msix", "multi-reprise", "multi-neuf", "retard"}
    exige(p["revision"] == OBSERVATEUR and p["recu"] == sha(a/"recu-lecteur.json") and
          p["elf"] == sha(a/"produits/q35") and p["pilote"] == sha(a/"82574-candidat.elf") and
          r["noyau"] == sha(a/"produits/q35.stripped") and
          set(r["avis"]) == set(p["images"]) == noms, "rejeu du 82574L")
    m = lire(d/"preuves/retrait.json")
    exige(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"] and
          {"PK", "KEK", "db", "dbx"} <= m["bases"].keys() and
          [c["essai"] for c in m["controles"]] ==
          ["multi-msi", "multi-msix", "multi-reprise", "multi-neuf", "retard"], "fermeture 82574L")
    precedent = m["original"]
    phases = {}
    for c in m["controles"]:
        n = c["essai"]
        j = lire(d/"preuves"/n/"controle.json")
        v = j["ovmf"]
        exige(j["verrou_libere"] and j["noyau"] == r["noyau"] and j["image"] == p["images"][n]
              and c["bases_verifiees"] and precedent == c["avant"] == v["avant"]["fichier"]
              and c["apres"] == v["apres"]["fichier"]
              and v["avant"]["bases"] == v["apres"]["bases"] == m["bases"], "chargement 82574L")
        precedent = c["apres"]
        t = r["avis"][n]
        if n == "retard":
            exige(t[0]["attente_purgee"] and t[0]["dette"] == 1, "perte du pilote")
        else:
            phases[n] = [e["suivi_irq"] >> 61 for e in v["ordre"] if "suivi_irq" in e]
            exige(phases[n] == [0, 0, 4, 2, 6, 6, 4, 2, 6, 6], "phase de scellement")
            exige(len(t) == 2 and t[0]["irq"] <= t[1]["base"] < t[1]["irq"] and
                  t[1]["generation"] > t[0]["generation"], "réouverture du suivi")
    return dict(resultats=sha(d/"resultats.json"), avis=r["avis"], phases=phases,
                elf=p["elf"], charge=r["noyau"], pilote=p["pilote"], images=p["images"],
                chargeurs={n: sha(d/f"{n}.efi") for n in noms},
                observateur=OBSERVATEUR, lecteur=RELECTURE, recu=p["recu"])


def recevoir(a):
    recu = lire(a/"recu.json")
    exige((a/"recu.json").read_bytes() == (a/"provenance-1.json").read_bytes() and
          len(recu) == 10 and recu["novaOS"] == (a/"mesure-1").read_text().strip() == OS and
          [recu[n]["commit"] for n in ("novaKernel","novaDrivers","novaNet")] == [NOYAU,PILOTE,NET],
          "candidat intégré et neuf fournisseurs")
    verrous = (a/"locks-1").read_text().splitlines()
    controles = (a/"check-1").read_text().splitlines()
    exige(len(verrous) == 9 and all(x.split("  ")[1] + ": OK" in controles for x in verrous), "verrous")
    auxiliaires = {"abi": 5, "selection": 2, "selection-oem": 2, "tests-lecture-IRQ": 10, "profils-irq": 2}
    for nom, n in auxiliaires.items():
        t = (a/nom).read_text()
        exige(f"Ran {n} tests in " in t and t.rstrip().endswith("OK"), nom)
    exige((a/"dmar").read_text().count("test result: ok. 1 passed; 0 failed") == 2 and
          (a/"trajets.json").read_bytes() == (ICI.parent/"v025-trajets/trajets.json").read_bytes(),
          "lectures séparées des pièces privées")
    outillage = lire(a/"recu-lecteur.json")
    exige(outillage["novaOS"] == OBSERVATEUR and set(outillage) == set(recu) and
          all(outillage[n]["commit"] == recu[n]["commit"] for n in recu if n != "novaOS"),
          "révisions des neuf composants de l’observateur")
    fichiers = {}
    for ligne in (a/"produits.sha256").read_text().splitlines():
        empreinte, nom = ligne.split("  ",1)
        exige(sha(a/nom) == empreinte, nom)
        fichiers[nom] = empreinte
    return dict(novaOS=OS, novaKernel=NOYAU, novaDrivers=PILOTE, novaNet=NET, agents=lire(a/"agents.json"),
                provenance=sha(a/"recu.json"), produits=fichiers, hotes=hotes(a), auxiliaires=auxiliaires,
                q35=oem(a), e1000e=historique(a), hybride={n:hybride(a,n) for n in ("nvme","ahci")})


if __name__ == "__main__":
    print(json.dumps(recevoir(Path(sys.argv[1]).resolve(strict=True)), indent=2, ensure_ascii=False, sort_keys=True))
