# SPDX-License-Identifier: MIT
"""Relire les deux candidats séparément. Aucune VM ni modification des séries."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

ICI = Path(__file__).resolve().parent
HYBRIDE = runpy.run_path(str(ICI.parent / "v025-voisin-autonome/verifier.py"))
verifier = HYBRIDE["exige"]
sha = HYBRIDE["sha"]
lire = HYBRIDE["lire"]
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"
CANDIDATS = {
    1: ("3932877fbeac3c41aeaaaf424c04363a27096265", "5b30c587059b496db58bd8f453d69708d4e3f775",
        "a5aef7de207ccf3a7bcd1805c27b6e4aceb0e57e", "dc15ec2e758fe5f2901940bff7bcff00fb649c32e40ec321fb73f611110c10ad"),
    2: ("fe8ace81777fb1837a5676cac8b30ab852fcc964", "66c4b910e1679df8a330f41092d2c07b024ad9dd",
        "4feabb25744863fe227baf87d0b1dba310f74f05", "7a6c5f726c7044f8d95d44f28257fbe8c2efc8c8e415caa21a0264ab5c5bd5a8"),
}
PROFILS = "perte-active perte-due perte-breve suivi-incomplet trames mort-trames wait-avis perte-wait ferme-avis".split()


def mutation(relire, cas, serie, avant, apres):
    verifier(avant in serie and avant != apres, "mutation sans cible")
    try:
        relire(serie.replace(avant, apres, 1), cas, lien_requis=True)
    except ValueError:
        return
    raise ValueError(f"{cas} accepte {avant} remplacé par {apres}")


def gel(d):
    lignes = [x.split("  ", 1) for x in (d / "fige").read_text().splitlines()]
    attendus = [x[1] + ": OK" for x in lignes]
    verifier(lignes and all((d / n).read_text().splitlines() == attendus for n in ("avant", "apres")),
             "entrées figées")
    return {Path(nom).name: empreinte for empreinte, nom in lignes}


def recevoir(archive, numero):
    os, noyau, pilote, lecteur = CANDIDATS[numero]
    profils = PROFILS[:7] if numero == 1 else PROFILS
    cas_attendus = [f"{profil}-{famille}" for profil in profils for famille in ("tgp", "alx")]
    q = archive / f"q35-{numero}"
    fige = gel(q)
    script = q / "oem_avis_q35.py"
    verifier(sha(script) == fige[script.name] == lecteur, "identité du lecteur avant exécution")
    relire = runpy.run_path(str(script))["relire"]
    recu = lire(archive / f"provenance-{numero}.json")
    verifier(recu["novaOS"] == os and len(recu) == 10 and
             [recu[n]["commit"] for n in ("novaKernel", "novaDrivers", "novaNet")] == [noyau, pilote, NET],
             "provenance de l'assemblage")
    verrous = (archive / f"locks-{numero}").read_text().splitlines()
    controles = (archive / f"check-{numero}").read_text().splitlines()
    verifier(len(verrous) == 9 and all(x.split("  ")[1] + ": OK" in controles for x in verrous), "neuf verrous")
    elf = archive / f"elf-{numero}"
    produits = {nom: sha(elf / nom) for nom in ("acteur.elf", "novaos", "NOVAOS.ELF")}
    acteur = (elf / "acteur.elf").read_bytes()
    verifier(all((elf / nom).read_bytes().count(acteur) == 1 for nom in ("novaos", "NOVAOS.ELF")),
             "acteur incorporé aux deux produits")
    revision = (archive / f"mesure-{numero}").read_text().strip()
    assemblage = sha(archive / f"provenance-{numero}.json")
    limine = hashlib.blake2b((elf / "NOVAOS.ELF").read_bytes()).hexdigest()
    verifier(revision == os and fige[".novacoreutils.json"] == assemblage and
             all(fige[n] == produits[n] for n in ("acteur.elf", "novaos")), "gel des produits")
    mutations = 0
    m = lire(q / "retrait.json")
    verifier(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "fermeture du banc")
    verifier([v["essai"] for v in m["controles"]] == cas_attendus and {"PK", "KEK", "db", "dbx"} <= m["bases"].keys(),
             "sélection et bases du magasin")
    precedent = m["original"]
    essais = {}
    for c in m["controles"]:
        cas = c["essai"]
        profil, famille = cas.rsplit("-", 1)
        d = q / cas
        entrees = lire(d / "entrees.json")
        verifier(all(entrees[nom] == empreinte for nom, empreinte in produits.items())
                 and entrees["revision"] == revision and entrees[".novacoreutils.json"] == assemblage, "ELF et verrous")
        verifier(entrees["BOOTX64.EFI"] == sha(d / "BOOTX64.EFI"), "chargeur enrôlé pour ce scénario")
        selection = (d / "limine.conf").read_text()
        verifier(f"boot():/NOVAOS.ELF#{limine}" in selection
                 and selection.splitlines()[-1].strip() == f"cmdline: ethernet-oem-ram-{cas}", "chargement")
        j = lire(d / "controle.json")
        f = j["ovmf"]
        verifier(j["verrou_libere"] and precedent == c["avant"] == f["avant"]["fichier"]
                 and c["apres"] == f["apres"]["fichier"] and c["bases_verifiees"]
                 and f["avant"]["bases"] == f["apres"]["bases"] == m["bases"]
                 and c["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, "firmware")
        precedent = c["apres"]
        cmd = f["commande"]
        verifier(all(cmd[cmd.index(k) + 1] == v for k, v in (
                    ("-machine", "q35,accel=tcg,smm=on,sata=off"), ("-m", "384"), ("-smp", "1"), ("-nic", "none")))
                 and [cmd[i + 1].split(",")[0] for i, x in enumerate(cmd) if x == "-device"] == ["virtio-blk-pci"],
                 "machine et voisin de démarrage")
        serie = (d / "serie.log").read_text()
        bilan = relire(serie, cas, lien_requis=True)
        verifier(bilan == f["resultat"], "lecture en ligne et hors ligne")
        decisions = re.findall(r"^OEM bilan .* voisin=true rendu=(true|false)$", serie, re.M)
        attendus = {"perte-active": [True, True], "perte-breve": [True],
                    "perte-wait": [True, False], "trames": [True]}.get(profil, [False])
        verifier(decisions == [str(x).lower() for x in attendus] and
                 serie.count(" issue=Rendu ") == sum(attendus), "décisions terminales")
        fautes = [("voisin=true", "voisin=false")]
        if profil in ("perte-active", "perte-wait"):
            fautes += [("avis_perime=refuse", "avis_perime=accepte"),
                       ("deja_ferme=true", "deja_ferme=false"),
                       ("incarnation=2 epoque=2", "incarnation=1 epoque=2"),
                       ("OEM QI n=6 tete=208", "OEM QI n=6 tete=0")]
        if profil == "perte-wait":
            ligne, = re.findall(r"^OEM QI n=10 .* retour=5$", serie, re.M)
            fautes.append((ligne, ligne.replace("retour=5", "retour=10")))
        if profil == "perte-due":
            fautes += [("attentes=1", "attentes=0"), ("pret=true issue=Conserve", "pret=false issue=Conserve"),
                       ("resultat=Exit(0) comptes=[1, 1, 1, 1, 0, 0]", "resultat=Exit(0) comptes=[1, 1, 1, 1, 1, 1]")]
        if profil == "perte-breve":
            fautes.append(("bmsr=0/24/24 valide=true", "bmsr=24/24/24 valide=true"))
        if profil == "suivi-incomplet":
            fautes.append(("24/24/ffffffff", "24/24/24"))
        if numero == 2 and profil in ("perte-active", "perte-breve", "perte-wait"):
            fautes.append(("LIEN attente confirmee", "LIEN attente omise"))
        for avant, apres in fautes:
            mutation(relire, cas, serie, avant, apres)
        mutations += len(fautes)
        essais[cas] = dict(bilan=bilan, rendus=sum(attendus), conservations=len(attendus)-sum(attendus),
                           image=entrees["image"], chargeur=entrees["BOOTX64.EFI"], serie=sha(d / "serie.log"))
    return dict(revision=os, noyau=noyau, pilote=pilote, net=NET, assemblage=assemblage,
                produits=produits, essais=essais, mutations_refusees=mutations, controles_firmware=len(essais),
                rendus=sum(e["rendus"] for e in essais.values()),
                conservations=sum(e["conservations"] for e in essais.values()))


def hybride(a, mode):
    h = a / "hybride" / mode
    fige = gel(h)
    acteur = h.parent / "acteur.elf"
    elf = h / "kernel.elf"
    image = lire(h / "entrees.json")
    pe = image["images"]["3"]["pe"]
    verifier(image["revision"] == CANDIDATS[2][0] and image["receipt"] == sha(a / "provenance-2.json")
             and sha(acteur) == HYBRIDE["ACTEUR"] == fige["acteur.elf"]
             and elf.read_bytes().count(acteur.read_bytes()) == 1
             and sha(elf) == image["kernel"] == fige["kernel.elf"]
             and pe == sha(h / "temoin.efi") == fige[f"hybride_{mode}-3.efi"], "produits hybrides")
    c = lire(h / "controle.json")
    p, = c["passages"]
    verifier(c["verrou"]["liberation"] and c["retrait_sous_verrou"]
             and c["original"] == c["original_final"] == p["avant"]["fichier"]
             and c["final"]["fichier"] == p["apres"]["fichier"]
             and c["final"]["bases"] == p["avant"]["bases"] == p["apres"]["bases"]
             and {"PK", "KEK", "db", "dbx"} <= c["final"]["bases"].keys()
             and not p["avant"]["exceptions"] and p["apres"]["exceptions"] == HYBRIDE["INIT"]
             and p["suite"] == "n" and p["sortie"] == 33 and p["image"] == pe
             and p["trace"] == sha(h / "trace"), "fermeture du banc hybride")
    args = p["commande"]
    verifier(args[args.index("-m")+1] == "384" and args[args.index("-smp")+1] == "1"
             and args[args.index("-nic")+1] == "none" and "q35,accel=tcg,smm=on,sata=off" in args
             and any(v.startswith("nvme,id=controleur" if mode == "nvme" else "ich9-ahci,") for v in args)
             and not any("virtio-blk" in v for v in args), "transport hybride")
    verifier((h / "lba14-source.bin").read_bytes() == bytes((14*19+j*7) % 256 for j in range(512)),
             "source du secteur témoin")
    return dict(elf=sha(elf), acteur=sha(acteur), pe=pe, serie=sha(h / "serie.log"),
                essai=HYBRIDE["parcours"](h, mode, "n"))


def hotes(a):
    resultats = {}
    for arch in ("aarch64", "x86_64"):
        h = a / f"hote-{arch}"
        bilan = (h / "validation.txt").read_text()
        verifier("test result: ok. 59 passed; 0 failed; 2 ignored;" in bilan, arch)
        resultats[arch] = dict(executable=sha(h / "validation"), succes=59, ignores=2)
    abi = (a / "abi").read_text()
    verifier("Ran 5 tests" in abi and abi.strip().endswith("OK"), "registre ABI")
    selection = (a / "selection").read_text()
    verifier("Ran 2 tests" in selection and selection.strip().endswith("OK"), "sélection privée")
    return dict(architectures=resultats, controles_registre=5, controles_selection=2)


if __name__ == "__main__":
    a = Path(sys.argv[1]).resolve(strict=True)
    bilan = {f"candidat_{i}": recevoir(a, i) for i in CANDIDATS}
    bilan["hybrides"] = {m: hybride(a, m) for m in ("nvme", "ahci")}
    verifier(len({e["essai"]["instance"] for e in bilan["hybrides"].values()}) == 2, "instances distinctes")
    bilan["hotes"] = hotes(a)
    print(json.dumps(bilan, indent=2, sort_keys=True))
