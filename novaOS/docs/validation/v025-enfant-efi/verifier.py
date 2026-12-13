# SPDX-License-Identifier: MIT
"""Relire le lot sans exécuter de programme provenant des archives."""
from contextlib import ExitStack
import struct
import hashlib
import json
from pathlib import Path
import runpy
import sys
import zipfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
precedent = runpy.run_path(str(ICI.parent / "v025-remise-fermee/verifier.py"))
source = precedent["source"]
exiger, sha, lire, paires = (source[x] for x in ("exiger", "sha", "lire", "paires"))
elf = precedent["mixte"]["elf"]
from lire_enfant_efi import CAS, MODES
from test_enfant_efi import campagne as amont
from lire_remise_invitee import CAS as ANCIENS
from test_remise_invitee import campagne as fermes

MESURE = "0a43a4484d90e89b44beb8c29439725e77bd79ca"
COMPOSANTS = {
    "novaKernel": "5bfa0331eb14a83cca7db71db37523427254724f",
    "novaDrivers": "7929b2b5ab7454f6ccdde8e34993b20811839247",
    "novaNet": "bf3f5920e43b8e17a1a4924e844ef6739a362742",
}
ancienne = runpy.run_path(str(ICI.parent / "v025-amont-efi/verifier.py"))
vm = ancienne["vm"]
REQUETE = struct.pack("<4Q", 0xc7b1dd30df4c8b88, 0x0a82e883a194f07b,
                       0x7df62a431d6872d5, 0xa4fcdfb3e57306c8)
nvs = runpy.run_path(str(ICI.parent / "v025-continuite-nvs/verifier.py"))
exclusions, internes, imports, verifier_sondes, Membre = (nvs[n] for n in (
    "exclusions", "internes", "imports", "verifier_sondes", "Membre"))
PROFIL = nvs["PROFIL"] + (b"ENFANT avant ", b"ENFANT fin ", b"ENFANT gestion ")
REFERENCE = "v025-continuite-nvs-1213"


def ouvrir(pile, a):
    """Référencer les pièces identiques par leur archive exacte."""
    archives = [a.parent / nom / "produits.zip" for nom in
                (REFERENCE, "v025-amont-efi-1213", "v025-remise-fermee-1212")]
    return {sha(p): pile.enter_context(zipfile.ZipFile(p)) for p in archives}


def composition(a):
    for nom in ("mesure-{}", "locks-{}", "provenance-{}.json"):
        exiger(sha(a / nom.format(3)) == sha(a / nom.format(2)), nom)
    exiger((a / "mesure-2").read_text().strip() == MESURE, "candidat invité")
    recu = a / "provenance-2.json"
    r = lire(recu)
    exiger(r["novaOS"] == MESURE and all(r[k]["commit"] == s for k, s in COMPOSANTS.items()), recu)
    verrous = {n: h for h, n in paires(a / "locks-2")}
    avant = {n: h for h, n in paires(a / "verrous-entree")}
    exiger(len(verrous) == 9 and avant.keys() == verrous.keys(), "verrous")
    exiger([k for k in avant if avant[k] != verrous[k]] == ["components/novakernel.lock.json"], "delta")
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
                exiger(not any(x in b for x in (ancienne["FERME"] + PROFIL + (b"AMONT bsp", b"AMONT attache"))), nom)
    return dict(novaOS=MESURE, **COMPOSANTS, recu=sha(recu), produits=produits)


def charge(a, d, numero):
    h = ancienne["charge"](a, d, numero)
    for p in (a / f"elf-{numero}/novaos", d / "NOVAOS.ELF"):
        b = p.read_bytes()
        exiger(b.count(REQUETE) == (1 if numero == 2 else 0), "unicité EFI_MAP")
        for mot in PROFIL:
            exiger((mot in b) == (numero == 2), mot)
    return h


def valider_lancement(e, conf, nom, vus, generations):
    exiger(type(e["format_nvs"]) is int and e["format_nvs"] == 3, "version du relais")
    mode, famille = nom[6:].rsplit("-", 1)
    libelle = f"    cmdline: ethernet-oem-ram-{nom}:"
    lignes = [l for l in conf.decode().splitlines() if "cmdline:" in l]
    exiger(len(lignes) == 1 and lignes[0].startswith(libelle), nom)
    champ = lignes[0][len(libelle):]
    ligne = bytes.fromhex(champ)
    exiger(ligne.hex() == champ and nom in CAS, "encodage de l’entrée")
    exiger(len(ligne) == 32 and ligne[:16] != bytes(16) and ligne[:16] not in vus.values(),
           "repère ambigu ou réutilisé")
    g = e["generation"]
    exiger(type(g) is int and 0 < g < 2**64 and g not in generations, "génération")
    exiger(ligne[16:] == struct.pack("<QBB6x", g, 2 if famille == "alx" else 1,
                                    MODES.index(mode)), "lancement")
    entree = ligne
    if mode == "autre":
        ancien = "amont-ok-" + famille
        exiger(ancien in vus, "repère de référence absent")
        entree = vus[ancien] + ligne[16:]
    exiger(hashlib.sha256(entree).hexdigest() == e["fichier_efi"] and
           hashlib.sha256(conf).hexdigest() == e["config"], "repères EFI et chargeur")
    generations.add(g)
    vus[(nom, g)] = ligne[:16]
    vus.setdefault(nom, ligne[:16])


def campagne(a, dossier, noms, vus, generations):
    amont_efi = dossier.startswith("amont")
    numero = 2 if amont_efi else 3
    taille = 4096 if dossier.endswith("-4096") else 384
    d = a / dossier
    exiger((a / ("cas-" + dossier)).read_text().splitlines() == noms and
           {p.parent.name for p in d.glob("*/serie.log")} == set(noms), "sélection")
    source["controle_q35"](d, noms)
    fige = source["gel"](d, [d])
    h = charge(a, d, numero)
    modele = a.parent / "v025-observateur-suite-1212/limine-modele.efi"
    pe = sha(a / "relais-2.efi")
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele), pe], "PE figés")
    acteur = a / f"elf-{numero}/acteur.elf"
    essais = amont(d, noms, acteur, taille) if amont_efi else fermes(d, noms, acteur)
    for cpu in ("arm64", "x86_64"):
        exiger(essais == lire(a / f"mutations-{dossier}-{cpu}.json"), cpu)
    resultats = {}
    for nom in noms:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        vm(v["commande"], taille, amont_efi)
        e = lire(p / "entrees.json")
        exiger(e["revision"] == MESURE and e[".novacoreutils.json"] == sha(a / f"provenance-{numero}.json"), nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and (h[k], k) in [(s, Path(n).name) for s, n in fige], k)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["LIMINE.EFI" if amont_efi else "BOOTX64.EFI"])
        exiger(hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        if amont_efi:
            exiger(e["BOOTX64.EFI"] == pe, "application EFI")
            valider_lancement(e, conf, nom, vus, generations)
            exiger(e["memoire_mio"] == taille and e["generation"] == essais[nom]["bilan"]["generation"],
                   "chronologie de démarrage")
        else:
            exiger("cmdline: ethernet-oem-ram-" + nom + "\n" in conf.decode(), nom)
        bilan = essais[nom]["bilan"]
        exiger(bilan == v["resultat"], nom)
        resultats[nom] = dict(trace=sha(p / "serie.log"), image=e["image"], **bilan)
    exiger({n for n, x in resultats.items() if x["eligible"]} ==
           {n for n in noms if "-ok-" in n}, "éligibilité finale")
    exiger(all(not x["rendu"] and not x["depots"] and x["voisin"]
               for x in resultats.values()), "domaine fermé")
    return dict(produits=h, cas=resultats,
                rejets=sum(sum(r["rejets"].values()) for r in essais.values()))


def comparer_elf(a):
    """Mesurer uniquement les octets chargés. On ne suppose aucune équivalence."""
    reference = a.parent / REFERENCE
    sorties = {}
    def difference(x, y):
        g, u, _ = elf(x)
        d, v, _ = elf(y)
        exiger(g["isa"] == d["isa"] and len(g["load"]) == len(d["load"]), "projection ELF")
        variations = []
        for p, q in zip(g["load"], d["load"]):
            s = u[p["offset"]:p["offset"] + p["filesz"]]
            t = v[q["offset"]:q["offset"] + q["filesz"]]
            diff = abs(len(s) - len(t))
            if s != t:
                diff += sum(o != n for o, n in zip(s, t))
            variations.append(dict(differences=diff, delta=len(t) - len(s),
                                    flags=[p["flags"], q["flags"]], adresse=p["va"] == q["va"]))
        avant, apres = internes(u)[1:], internes(v)[1:]
        return dict(elf_internes=[len(avant), len(apres)],
                    differences_internes=[i for i, (l, r) in enumerate(zip(avant, apres), 1) if l != r],
                    avant=g["sha256"], apres=d["sha256"], entree=g["entry"] == d["entry"],
                    segments=variations)
    for cle in ("amont/NOVAOS.ELF", "ferme/NOVAOS.ELF", "retrait-efi/kernel"):
        sorties[cle] = difference(reference / cle, a / cle)
    with ExitStack() as pile:
        archives = ouvrir(pile, a)
        courant = pile.enter_context(zipfile.ZipFile(a / "produits.zip"))
        def objet(chemin, nom):
            fiche = lire(chemin / "produits.json")[nom]
            precedent = fiche.get("precedent")
            z = archives[precedent] if precedent else (courant if chemin == a else
                                                       archives[sha(reference / "produits.zip")])
            membre = Membre(z, nom)
            exiger(hashlib.sha256(membre.read_bytes()).hexdigest() == fiche["sha256"], nom)
            return membre

        for cle in ("products/arm", "products/x86", "products/q35", "OS-build/passif/live-admission-a8",
                    "OS-build/passif/photo-decodeurs"):
            nom = cle + ".stripped"
            sorties[cle] = difference(objet(reference, nom), objet(a, nom))
    return sorties


def relais_historique(a):
    verifier = runpy.run_path(str(ICI.parent / "v025-retrait-efi/verifier.py"))
    ancien = a / "double"
    ctrl = lire(ancien / "controle.json")
    builds = lire(a / "double.json")
    base = a / "retrait-efi"
    exiger(builds["receipt"] == sha(a / "provenance-2.json") and builds["revision"] == MESURE, "relais")
    for fichier, nom in (("double.efi", "double"), ("LIMINE.EFI", "limine"),
                         ("kernel", "kernel"), ("limine.conf", "conf")):
        exiger(sha(base / fichier) == builds[nom], nom)
    exiger(elf(base / "kernel")[0]["load"] == elf(base / "novaos")[0]["load"], "image témoin")
    binaire = (base / "kernel").read_bytes()
    exiger(b"AMONT bsp" not in binaire and all(x not in binaire for x in PROFIL), "isolation du témoin")
    exiger(ctrl["verrou"]["liberation"] and ctrl["retrait_sous_verrou"]
           and ctrl["original"] == ctrl["original_final"], "magasin EFI")
    bases = ctrl["final"]["bases"]
    exiger({"PK", "KEK", "db", "dbx"} <= bases.keys(), "variables protégées")
    precedent = ctrl["original"]
    exiger(len(ctrl["passages"]) == len(builds["images"]) == 3, "témoins")
    resultats = []
    for i, cas in enumerate((0, 7, 13)):
        p = ctrl["passages"][i]
        src = ancien / str(i)
        raw = src / "trace"
        uart = src / "serie.log"
        b = builds["images"][str(cas)]
        exiger(p["profil"] == str(i) and p["sortie"] == 33 and p["trace"] == sha(raw)
               and p["image"] == b["image"] and sha(base / f"{cas}.efi") == b["pe"], "entrée historique")
        cmd = p["commande"]
        exiger(cmd[cmd.index("-nic")+1] == "none" and cmd[cmd.index("-m")+1] == "384"
               and any("id=esp,format=raw,readonly=on" in x for x in cmd), "profil VM historique")
        init = {"certdb": "04000000", "VendorKeysNv": "01"}
        exiger(p["avant"]["fichier"] == precedent and p["avant"]["bases"] == bases == p["apres"]["bases"]
               and p["avant"]["exceptions"] == (init if i else {}) and p["apres"]["exceptions"] == init,
               "chaîne des variables")
        precedent = p["apres"]["fichier"]
        lignes = raw.read_bytes().decode("ascii").splitlines()
        serie = [s for s in uart.read_bytes().decode("ascii").splitlines() if s.startswith("RETRAIT ")]
        resultats.append(verifier["rapprocher"](cas, builds["double"], lignes, serie))
    return resultats



def rapprochement_firmware(a):
    entrees = [lire(a / dossier / "retrait.json") for dossier in ("amont", "amont-4096", "ferme")]
    edu = lire(a / "double/controle.json")
    for e, n in zip(entrees, (78, 12, 26)):
        exiger(e["original"] == edu["original"] == edu["original_final"], "magasin unique")
        exiger(e["bases"] == edu["final"]["bases"] and len(e["controles"]) == n,
               "bases et nombre de contrôles")
        exiger(e["firmware"] == entrees[0]["firmware"] and e["copie_supprimee"]
               and e["verrou_libere"] and not e["avant_ouverture"], "fermeture du banc")
    return dict(code=entrees[0]["firmware"], magasin=edu["original"], series=[78, 12, 26, 3])


def verifier(a):
    ref = a.parent / "v025-remise-fermee-1212"
    h = composition(a)
    firmware = rapprochement_firmware(a)
    verifier_sondes(a, lire(a / "sondes.json"))
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(ref / "pieces/plateformes.json"), "dossiers séparés")
    # Un seul contrôle de filiation du candidat. L'ancien lecteur ouvre chaine-1.log.
    exiger("Ran 3 tests" in (a / "chaine-1.log").read_text(), "filiation")
    journal = (a / "gestion-integree").read_text()
    exiger(journal.count("test result: ok. 43 passed; 0 failed") == 2, "gestionnaire")
    exiger("E0433" in (a / "agents/gestion/build-aarch64-v1.log").read_text(), "harnais initial")
    index = lire(a / "sondes.json")
    identites = list(paires(a / "gestion-empreintes"))
    exiger(len(identites) == 2 and {Path(n).name for _, n in identites} == {"aarch64", "x86_64"},
           "identités du gestionnaire")
    for h, nom in identites:
        exiger(index.get("gestion-integree/" + Path(nom).name) == h, "racine intégrée")
    for cpu in ("arm64", "x86_64"):
        for fichier, n in [(f"lecteur-{cpu}-2-enfant", 8), (f"console-{cpu}", 4)]:
            controle = (a / fichier).read_text()
            exiger(f"Ran {n} tests" in controle and controle.endswith("OK\n"), fichier)
    for arch in ("aarch64", "x86_64"):
        exiger("22 passed; 0 failed" in (a / f"efi-{arch}-2").read_text(), arch)
        exiger(not (a / f"emploi-{arch}-unique").read_bytes(), "premier usage")
        for objet in ("gel", "titre"):
            erreur = (a / f"emploi-{arch}-{objet}").read_text()
            exiger(erreur.count("error[") == 1 and
                   f"error[E0382]: use of moved value: `{objet}`" in erreur, "seconde présentation")
    imp = (a / "interception-2").read_text()
    exiger(imp.count("17 passed; 0 failed") == 2 and
           imp.count("une_injection_xp_ne_repare_pas_un_attribut_deja_discordant ... ok") == 2, "XP")
    exiger(imports(imp) == imports((a.parent / REFERENCE / "interception-2").read_text()), "projection")
    exiger("acceptation indue, attendu attribut" in
           (a.parent / REFERENCE / "agents/import/candidat3.log").read_text(), "première anomalie")
    pe = (a / "relais-2.efi").read_bytes()
    exiger(b"NVS amont lecture=" in pe and b"ENFANT efi " in pe, "version PE")
    exiger(hashlib.sha256(pe).hexdigest() == "fcf0016416d1a6c90a5a799c8a6b952fc4d5bc55252608b29d8375938d214653",
           "émetteur mesuré")
    usage = (a / "usage").read_text()
    for nom in ("usage_education_et_reseau_distincts", "consommation_unique_et_identites_completes",
                "tentative_definitive_meme_si_la_liaison_echoue"):
        exiger(usage.count(f"test {nom} ... ok") == 2, nom)
    exiger(usage.count("10 passed; 0 failed") == 2, "projection hôte")
    for option in ("absent", "amont-efi-ram,bus", "amont-efi-ram,garde", "amont-efi-ram,vtd",
                   "amont-efi-ram,nvme", "amont-efi-ram,ahci"):
        motif = "requires the features" if option == "absent" else "amont EFI réservé"
        exiger(motif in (a / ("refus-2-" + option)).read_text(), option)
    vus, generations = {}, set()
    petit = campagne(a, "amont", list(CAS), vus, generations)
    grand = campagne(a, "amont-4096", [k for k in CAS if k[6:].rsplit("-", 1)[0] in
                                       ("ok", "attribut-temoin", "concurrent", "detenteur", "route", "rupture")], vus, generations)
    exiger(all(int(x["premier"], 16) >= 1 << 32 for x in grand["cas"].values()),
           "couverture effective des adresses hautes de cet échantillon")
    exiger(len({x for x in vus.values()}) == 90, "repères distincts")
    exiger(petit["produits"] == grand["produits"] and len(generations) == 90, "produit unique")
    for rep in (petit, grand):
        for f, poses, mots in (("tgp", 4, 16), ("alx", 2, 10)):
            for nom, x in rep["cas"].items():
                if x["famille"] != f:
                    continue
                lu = nom[6:].rsplit("-", 1)[0] in ("ok", "retrait-avant", "retrait-retour", "rupture")
                y = x["enfant"]
                exiger((y["poses"], y["mots"]) == ((poses, mots) if lu else (0, 0)), nom)
                exiger((y["gestionnaire"] is not None) == x["attache"], nom)
    historique = campagne(a, "ferme", list(ANCIENS), vus, generations)
    exiger(petit["produits"]["acteur.elf"] == historique["produits"]["acteur.elf"] ==
           sha(a.parent / "v025-remise-invite-1212/elf-1/acteur.elf"), "témoin partagé")
    return dict(assemblage=h, firmware=firmware, elf=comparer_elf(a), hotes=precedent["hotes"](a), exclusions=[exclusions(a, v) for v in (False, True)],
                imports=imports(imp), amont=petit, grand=grand, ferme=historique, efi=relais_historique(a),
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                         for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
