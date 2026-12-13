# SPDX-License-Identifier: MIT
"""Relire hors ligne le lot DXE, sans lancer les exécutables archivés."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys
import zipfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
enfant = runpy.run_path(str(ICI.parent / "v025-enfant-efi/verifier.py"))
source = enfant["source"]
exiger, sha, lire, paires = (source[x] for x in ("exiger", "sha", "lire", "paires"))
from lire_dxe import CAS, MODES
from test_dxe import campagne as dxe
from test_enfant_efi import campagne as amont

MESURE = "ad2e6777541869c47534cb17b6e22fc3cf66d459"
PE = "f0c9f6fffc1b78e70bdf5ea3d33d51cc9cedb5800be3e7e747b41d3cc242f5ba"
REFERENCE = "v025-enfant-1213"
REQUETE = enfant["REQUETE"]
COMPOSANTS = enfant["COMPOSANTS"]
PROFIL = enfant["PROFIL"] + (b"DXE bsp constat=", b"VBLKDX01")
HISTORIQUES = [f"amont-{m}-{f}" for m in ("ok", "autre", "attribut-temoin") for f in ("tgp", "alx")]


def ouvrir(pile, a):
    archives = enfant["ouvrir"](pile, a)
    p = a.parent / REFERENCE / "produits.zip"
    archives[sha(p)] = pile.enter_context(zipfile.ZipFile(p))
    return archives


def composition(a):
    exiger((a / "mesure-2").read_text().strip() == MESURE, "candidat invité")
    recu = a / "provenance-2.json"
    r = lire(recu)
    exiger(r["novaOS"] == MESURE and all(r[k]["commit"] == s for k, s in COMPOSANTS.items()), recu)
    verrous = {n: h for h, n in paires(a / "locks-2")}
    exiger(len(verrous) == 9 and sha(a / "locks-2") == sha(a.parent / REFERENCE / "locks-2"),
           "verrous historiques")
    exiger(verrous == {str(p.relative_to(RACINE)): sha(p)
                       for p in (RACINE / "components").glob("*.lock.json")}, "projection")
    produits = lire(a / "produits.json")
    with ExitStack() as pile, zipfile.ZipFile(a / "produits.zip") as z:
        origines = ouvrir(pile, a)
        propres = {n for n, x in produits.items() if "precedent" not in x}
        exiger(len(produits) == 21 and len(z.namelist()) == len(propres)
               and set(z.namelist()) == propres, "produits")
        for nom, info in produits.items():
            contenant = z if nom in propres else origines.get(info["precedent"])
            exiger(contenant is not None, "référence de produit")
            b = contenant.read(nom)
            exiger(len(b) == info["taille"] and hashlib.sha256(b).hexdigest() == info["sha256"], nom)
            if b.startswith(b"\x7fELF"):
                if nom.endswith(".stripped"):
                    attendu = Path(nom).stem in ("live-admission-a8", "photo-decodeurs", "arm")
                    exiger(b.count(REQUETE) == int(attendu), ("requête historique", nom))
                exiger(not any(x in b for x in (enfant["ancienne"]["FERME"] + PROFIL + (b"AMONT bsp", b"AMONT attache"))), nom)
    return dict(novaOS=MESURE, **COMPOSANTS, recu=sha(recu), produits=produits)


def lancer_v4(e, conf, nom, vus, generations):
    exiger(type(e["format_nvs"]) is int and e["format_nvs"] == 4 and e["usage_dxe"] == "DXE001",
           "édition du témoin")
    mode, famille = nom[6:].rsplit("-", 1)
    g = e["generation"]
    exiger(type(g) is int and 0 < g < 2**64 and g not in generations, "génération")
    libelle = f"    cmdline: ethernet-oem-ram-{nom}:"
    lignes = [l for l in conf.decode().splitlines() if "cmdline:" in l]
    exiger(len(lignes) == 1 and lignes[0].startswith(libelle), nom)
    champ = lignes[0][len(libelle):]
    ligne = bytes.fromhex(champ)
    exiger(len(ligne) == 32 and ligne.hex() == champ and ligne[:16] != bytes(16)
           and ligne[:16] not in vus.values(), nom)
    exiger(ligne[16:] == struct.pack("<QBB6s", g, 2 if famille == "alx" else 1,
                                    MODES.index(mode), b"DXE001"), "lancement DXE")
    exiger(hashlib.sha256(ligne).hexdigest() == e["fichier_efi"] and
           hashlib.sha256(conf).hexdigest() == e["config"], "repères EFI et chargeur")
    generations.add(g)
    vus[(nom, g)] = ligne[:16]


def campagne(a, dossier, noms, vus, generations):
    temoin = dossier.startswith("dxe")
    numero = 2
    taille = 4096 if dossier.endswith("-4096") else 384
    d = a / dossier
    exiger((a / ("cas-" + dossier)).read_text().splitlines() == noms and
           {p.parent.name for p in d.glob("*/serie.log")} == set(noms), "sélection")
    source["controle_q35"](d, noms)
    fige = source["gel"](d, [d])
    for nom in ("campagne.zsh", "dxe_q35.py" if temoin else "amont_q35.py"):
        exiger(any(Path(n).name == nom and h == sha(d / nom) for h, n in fige), nom)
    h = enfant["charge"](a, d, numero)
    for p in (a / "elf-2/novaos", d / "NOVAOS.ELF"):
        exiger(b"DXE bsp constat=" in p.read_bytes(), "consommateur DXE")
    modele = a.parent / "v025-observateur-suite-1212/limine-modele.efi"
    pe = sha(a / "relais-2.efi")
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele), pe], "PE figés")
    acteur = a / f"elf-{numero}/acteur.elf"
    essais = (dxe if temoin else amont)(d, noms, acteur, taille)
    for cpu in ("arm64", "x86_64"):
        exiger(essais == lire(a / f"mutations-{dossier}-{cpu}.json"), cpu)
    resultats = {}
    for nom in noms:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        commande = v["commande"]
        enfant["vm"](commande, taille, True)
        exiger(commande.count("-qmp") == int(temoin), nom)
        if temoin:
            exiger(commande[commande.index("-qmp")+1] == "stdio" and
                   essais[nom]["qmp_sha256"] == sha(p / "qmp.json"), "origine QMP")
        else:
            exiger(not (p / "qmp.json").exists() and b"DXE " not in (p / "serie.log").read_bytes(),
                   "séparation du témoin historique")
        e = lire(p / "entrees.json")
        exiger(e["revision"] == MESURE and e[".novacoreutils.json"] == sha(a / f"provenance-{numero}.json"), nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and (h[k], k) in [(s, Path(n).name) for s, n in fige], k)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["LIMINE.EFI"])
        exiger(hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        exiger(e["BOOTX64.EFI"] == pe == PE, "application EFI")
        (lancer_v4 if temoin else enfant["valider_lancement"])(e, conf, nom, vus, generations)
        bilan = essais[nom]["bilan"]
        exiger(e["memoire_mio"] == taille and e["generation"] == bilan["generation"], nom)
        exiger(bilan == v["resultat"], nom)
        if temoin:
            exiger(bilan["dxe"]["droit"] == "aucun" and
                   bilan["dxe"]["exclusivite"] == "inconnue", "absence d'autorité stockage")
        resultats[nom] = dict(trace=sha(p / "serie.log"), image=e["image"], **bilan)
    exiger({n for n, x in resultats.items() if x["eligible"]} ==
           {n for n in noms if "-ok-" in n}, "éligibilité finale")
    exiger(all(not x["rendu"] and not x["depots"] and x["voisin"]
               for x in resultats.values()), "domaine fermé")
    return dict(produits=h, cas=resultats,
                rejets=sum(sum(r["rejets"].values()) for r in essais.values()))



class Journaux:
    """Réutiliser les contrôles historiques avec les noms du présent lot."""
    def __init__(self, a):
        self.a = a

    def __truediv__(self, nom):
        return self.a / {"chaine-1.log": "chaine-2.log", "interception-2": "sonde-corrigee"}.get(nom, nom)


def comparer_magasins(a):
    origine = lire(a.parent / REFERENCE / "amont/retrait.json")
    tailles = {"dxe": 10, "dxe-4096": 2, "amont": 6}
    for nom, n in tailles.items():
        e = lire(a / nom / "retrait.json")
        exiger(all(e[k] == origine[k] for k in ("original", "firmware", "bases")), nom)
        exiger(e["copie_supprimee"] and e["verrou_libere"] and not e["avant_ouverture"]
               and len(e["controles"]) == n, "fermeture de la série")
    return dict(code=origine["firmware"], magasin=origine["original"], series=tailles)


def verifier(a):
    h = composition(a)
    journaux = Journaux(a)
    enfant["verifier_sondes"](journaux, lire(a / "sondes.json"))
    precedent = enfant["precedent"]
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(a.parent / "v025-remise-fermee-1212/pieces/plateformes.json"), "dossiers séparés")
    for nom, n in (("gestion-integree", 45), ("import-integre", 16), ("usage", 19),
                   ("sonde-corrigee", 19)):
        exiger((a / nom).read_text().count(f"test result: ok. {n} passed; 0 failed") == 2, nom)
    for cpu in ("arm64", "x86_64"):
        for fichier, n in [(f"verif-dxe-{cpu}", 10), (f"verif-dxe_q35-{cpu}", 3),
                           (f"lecteur-{cpu}-2-enfant", 8), (f"console-{cpu}", 4),
                           (f"lecteur-{cpu}-2-amont", 6), (f"lecteur-{cpu}-2-nvs", 7),
                           (f"lecteur-{cpu}-2-suite", 4)]:
            controle = (a / fichier).read_text()
            exiger(f"Ran {n} tests" in controle and controle.endswith("OK\n"), fichier)
    for arch in ("aarch64", "x86_64"):
        exiger("31 passed; 0 failed" in (a / f"efi-{arch}-2").read_text(), arch)
    imp = enfant["imports"]
    relecture = imp((a / "sonde-corrigee").read_text())
    exiger(relecture == imp((a.parent / REFERENCE / "interception-2").read_text()), "projection v3")
    for option in ("absent", "amont-efi-ram,bus", "amont-efi-ram,garde", "amont-efi-ram,vtd",
                   "amont-efi-ram,nvme", "amont-efi-ram,ahci"):
        motif = "requires the features" if option == "absent" else "amont EFI réservé"
        exiger(motif in (a / ("refus-2-" + option)).read_text(), option)
    vus, generations = {}, set()
    petit = campagne(a, "dxe", list(CAS), vus, generations)
    grand = campagne(a, "dxe-4096", list(CAS[:2]), vus, generations)
    ancien = campagne(a, "amont", HISTORIQUES, vus, generations)
    exiger(len(generations) == len(set(vus.values())) == 18, "18 démarrages distincts")
    exiger(petit["produits"] == grand["produits"] == ancien["produits"], "produit unique")
    exiger(all(int(x["premier"], 16) >= 1 << 32 for x in grand["cas"].values()),
           "couverture effective des adresses hautes de cet échantillon")
    return dict(assemblage=h, pe=PE, firmware=comparer_magasins(a), hotes=precedent["hotes"](journaux),
                exclusions=[enfant["exclusions"](a, v) for v in (False, True)],
                imports=relecture, dxe=petit, grand=grand, v3=ancien,
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                         for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
