# SPDX-License-Identifier: MIT
"""Relire hors ligne sans exécuter de programme issu des archives."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import sys
import zipfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
TESTS = RACINE / "novaOS/tests"
sys.path.insert(0, str(TESTS / "vtd_natif"))
from plateformes_remise import piece, verifier as plateformes
from test_mixte_oem import campagne, charger
from oem_avis_q35 import relire

mixte = runpy.run_path(str(ICI.parent / "v025-capture-mixte/verifier.py"))
source = mixte["source"]
exiger, sha, lire, paires = (source[x] for x in ("exiger", "sha", "lire", "paires"))
MESURE = "1e9ebc0f335bff4ccb0d67939d0e04ac7f4c432d"
KERNEL = "81ab163514c0cc9d7f76d396b14c67d90a837c41"
ISA = ("aarch64", "x86_64")
FAMILLES = ("TGP", "ALX")
ETAPES = {
    "Ok(())": "Conforme Rejeu",
    "provenance absente ou consommee": "SansPiece",
    "origine, periode ou sortie EFI": "Prefixe Cle Pas Generation Unite Voisin VoisinModifie",
    "enfant, titulaire ou ressources": "Court Fonction Etendue Titulaire Incarnation Route Service Cadre",
    "designation du gestionnaire": "Carte Producteur Parent",
    "veto du domaine ferme": "Decision Capacite Alias DernierePage Fermeture",
    "etat DRHD discordant": "EtatUnite",
    "cooperation sans continuite": "Agent Trou Intervalle",
    "journal EFI": "Journal",
    "cooperation producteur": "AvantSortie ActiviteBoot Historique",
    "transfert et domaine discordants": "Perte Canal",
    "historique au retour": "Retour",
    "lot perime": "Registre",
}


def projection(texte, famille):
    attendu = {n: (v if v == "Ok(())" else f'Err("{v}")')
               for v, noms in ETAPES.items() for n in noms.split()}
    pages = 258 if famille == "TGP" else 259
    lignes = re.findall(rf"Continuité {famille} (.+)", texte)
    exiger(len(lignes) == len(attendu) == 38, "nombre de cas")
    for ligne in lignes:
        cas, champs = ligne.split(" ", 1)
        exiger(cas in attendu, cas)
        suffixe = attendu.pop(cas)
        m = re.fullmatch(r"efi=(\d+) reprise=(true|false) phase=(\d+) bornes=(\d+) "
                         r"titulaire=8 incarnation=1 epoque=1 unite=fed91000 sid=8 did=1 index=6 "
                         rf"vecteur=56 pages={pages} verifications=([01]) depots=0 rendus=0 "
                         r"voisin=intact " + re.escape(suffixe), champs)
        exiger(m, ligne)
        if cas in ("Conforme", "Rejeu"):
            exiger(m.groups() == ("8", "true", "11", "46", "1"), cas)
        if cas in ("Decision", "Retour", "Fermeture", "DernierePage"):
            exiger(m.groups()[:3] == ("8", "true", "11") and m[5] == "1", cas)
        if cas in ("Historique", "SansPiece", "Prefixe", "Court", "Cle"):
            exiger(m[2] == "false" and m[3] == m[5] == "0", cas)
            exiger(m[1] == ("0" if cas == "Historique" else "8"), cas)
    exiger(texte.count(f"Seconde remise {famille} refus producteur et piece deja consommee") == 1, famille)
    return dict(pages=pages, cas=38, refus_initiaux=36, rejouee=False, depots=0, rendus=0)


def duree(texte, famille):
    lignes = re.findall(rf"Remise-PI {famille} (\w+) transferts=([01]) pages=\[([^\]]*)\] "
                        r"appels=([01]) (.+)", texte)
    exiger(len(lignes) == len({x[0] for x in lignes}) == 26, famille)
    base = "80000000, 80005000" if famille == "TGP" else "80001000"
    avant = sans_lecture = tardifs = 0
    for cas, recu, visites, appels, verdict in lignes:
        exiger(verdict == "Ok(())" if cas == "Nominal" else verdict.startswith('Err("'), cas)
        if appels == "1":
            exiger(recu == "1" and visites == f"{base}, {base}", cas)
            tardifs += int(cas != "Nominal")
        else:
            exiger(not visites and cas != "Nominal", cas)
            avant += int(recu == "0")
            sans_lecture += int(recu == "1")
    exiger((avant, sans_lecture, tardifs) == (9, 11, 5), famille)
    return [avant, sans_lecture, tardifs]


def hotes(a):
    texte = (a / "continuite").read_text()
    exiger(texte.count("test result: ok. 1 passed; 0 failed") == 2, "exécution sur deux ISA")
    chaine = (a / "chaine-1.log").read_text()
    exiger("Ran 3 tests" in chaine and chaine.endswith("OK\n"), "filiations")
    abi = (a / "abi").read_text()
    exiger("48 sélecteurs" in abi and abi.count("\nOK\n") == 2 and
           all(f"Ran {n} tests" in abi for n in (9, 5)), "ABI")
    resultats = {}
    for cpu in ISA:
        motif = rf"{cpu} doubler E0382\n{cpu} fabriquer E0451\n{cpu} ([0-9a-f]{{64}})\n"
        entree = re.split(motif, texte)
        exiger(len(entree) == 3, cpu)
        segment = entree[2].split("test result:", 1)[0]
        exiger(entree[1] == lire(a / "produits.json")[f"OS-build/continuite/{cpu}"]["sha256"], cpu)
        amont = (a / f"parcours-{cpu}").read_text()
        exiger("33 passed; 0 failed" in amont and "51 passed; 0 failed" in
               (a / f"unite-{cpu}").read_text(), cpu)
        exiger("Ran 9 tests" in (a / f"plateformes-{cpu}.log").read_text()
               and (a / f"plateformes-{cpu}.log").read_text().endswith("OK\n"), cpu)
        resultats[cpu] = {f: dict(**projection(segment, f), refus_pi=duree(amont, f)) for f in FAMILLES}
    for nom, n in (("reservation", 62), ("froid", 69), ("dmar", 1)):
        exiger((a / nom).read_text().count(f"test result: ok. {n} passed; 0 failed") == 2, nom)
    exiger(lire(a / "trajets.json") == piece("trajets"), "trajets archivés")
    return resultats


def inventaire_efi(fige, avant, apres):
    selection = [n + ": OK" for _, n in fige if not n.endswith(".raw")]
    exiger(len(fige) == len({n for _, n in fige}) == 32 and
           len(selection) == 26 and avant == selection == apres, "pièces EFI")


def efi(a):
    lecteur = runpy.run_path(str(TESTS / "efi_cooperation/relire.py"))
    images = lecteur["lire"](a / "images.json")
    controle = lecteur["lire"](a / "efi/controle.json")
    for item in controle["passages"]:
        source["verifier_vm"](item["commande"], False)
    fige = paires(a / "efi-fige")
    inventaire_efi(fige, (a / "efi-avant-c").read_text().splitlines(),
                   (a / "efi-apres").read_text().splitlines())
    for i in ("BUS", "NIC"):
        exiger(sha(a / "pe" / (i + ".efi")) == images[i], i)
    for i in map(str, range(6)):
        p = a / "pe" / (i + ".efi")
        exiger(sha(p) == images[i]["fichiers"]["EFI/BOOT/BOOTX64.EFI"], i)
        for k in ("BUS", "NIC"):
            exiger(p.read_bytes().count((a / "pe" / (k + ".efi")).read_bytes()) == 1, k)
        exiger([s for s, n in fige if n.endswith("/efi-" + i + ".raw")] == [images[i]["image"]], i)
    with contextlib.redirect_stdout(io.StringIO()) as capture:
        lecteur["verifier"](a / "efi", images)
    bilan = json.loads(capture.getvalue())
    exiger(bilan == lire(a / "efi-verdicts.json") and
           [v["cas"] for v in bilan if v["ferme"]] == [0, 3], "EFI")
    return dict(passages=bilan, images=images)


def composition(a):
    exiger((a / "mesure-1").read_text().strip() == MESURE, "révision du candidat")
    verrou = paires(a / "locks-1")
    anciens = {n: s for s, n in paires(a / "verrous-entree")}
    exiger(len(verrou) == len(anciens) == 9, "neuf verrous")
    exiger([n for s, n in verrou if anciens[n] != s] == ["components/novakernel.lock.json"], "delta")
    for empreinte, nom in verrou:
        exiger(nom in {p.relative_to(RACINE).as_posix()
                       for p in (RACINE / "components").glob("*.lock.json")}
               and sha(RACINE / nom) == empreinte, nom)
    p = a / "provenance-1.json"
    recu = lire(p)
    exiger(recu["novaOS"] == MESURE and recu["novaKernel"]["commit"] == KERNEL, "reçu")
    produits = lire(a / "produits.json")
    with zipfile.ZipFile(a / "produits.zip") as z:
        exiger(len(z.namelist()) == len(produits) == 21 and set(z.namelist()) == produits.keys(), "produits")
        for nom, info in produits.items():
            b = z.read(nom)
            exiger(len(b) == info["taille"] and hashlib.sha256(b).hexdigest() == info["sha256"], nom)
    return dict(novaOS=MESURE, novaKernel=KERNEL, recu=sha(p), produits=produits)


def oem(a, empreinte):
    d = a / "oem"
    noms = ["mix-" + profil + "-" + f for profil in ("tt", "rr", "due", "sans") for f in ("tgp", "alx")]
    exiger((a / "cas-oem").read_text().splitlines() == noms and
           {p.parent.name for p in d.glob("*/serie.log")} == set(noms), "sélection")
    source["controle_q35"](d, noms)
    fige = source["gel"](d, [d])
    h = mixte["produit"](a, 1, d)
    modele = a.parent / "v025-observateur-suite-1212/limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], "Limine")
    precedent = a.parent / "v025-mixte-1212"
    exiger(sha(precedent / "elf-1/acteur.elf") == h["acteur.elf"], "acteur précédent")
    analyse = runpy.run_path(str(ICI.parent / "v025-reception-elf/analyser.py"))
    ecarts = analyse["comparer"](precedent / "elf-1/novaos", a / "elf-1/novaos")
    exiger(ecarts == lire(a / "ecarts-elf.json"), "écarts de segments")
    resultats = {}
    for nom in noms:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        source["verifier_vm"](v["commande"], False)
        e = lire(p / "entrees.json")
        exiger(e["revision"] == MESURE and e[".novacoreutils.json"] == empreinte, nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and (h[k], k) in [(s, Path(n).name) for s, n in fige], k)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["BOOTX64.EFI"])
        exiger("cmdline: ethernet-oem-ram-" + nom + "\n" in conf.decode()
               and hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        texte, trace = charger(d, nom)
        bilan = relire(texte, nom, lien_requis=True)
        exiger(json.loads(json.dumps(bilan)) == v["resultat"], nom)
        bail, = bilan["baux"]
        resultats[nom] = dict(trace=trace, image=e["image"], efi=e["BOOTX64.EFI"],
                              **{k: bail[k] for k in ("pid", "client", "incarnation", "epoque",
                                                      "mbits", "comptes", "rendu", "retenues", "invalidations")})
    refus = campagne(d, precedent / "observe-2", noms)
    exiger(refus == lire(a / "mutations.json"), "mutations")
    return dict(produits=h, cas=resultats,
                rejets=sum(sum(r["rejets"].values()) for r in refus.values()))


def verifier(a):
    h = composition(a)
    pc = plateformes(a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(a / "pieces/plateformes.json"), "quatre relevés distincts")
    return dict(assemblage=h, hotes=hotes(a), efi=efi(a), oem=oem(a, h["recu"]),
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                          for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
