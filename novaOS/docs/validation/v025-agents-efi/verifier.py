# SPDX-License-Identifier: MIT
"""Relire hors ligne les images EFI du 82574L Q35, sans lancer les exécutables archivés."""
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
from lire_ouvertures import CAS, MODES
from test_ouvertures import campagne as utilisateurs
ancien = runpy.run_path(str(ICI.parent / "v025-dxe-virtio/verifier.py"))
v5 = runpy.run_path(str(ICI.parent / "v025-ouverts-efi/verifier.py"))
from test_agents import campagne as utilisateurs_nic
from agents_q35 import TRACES, verifier_isolement
from test_dxe import campagne as dxe
from test_enfant_efi import campagne as amont

MESURE = "a16fae5324738bc42b8ac06dc8c6abd03dd0f11e"
PE = "75d299600d991153fff2e7a414984755b30fb25c7e9667be33689f489ee77a06"
REFERENCE = "v025-ouverts-1213"
REQUETE = enfant["REQUETE"]
COMPOSANTS = dict(enfant["COMPOSANTS"], novaKernel="c0b237afa22a8c311295fe951294ccedcb6e8677")
PROFIL = v5["PROFIL"] + (b"AGT bsp graphe ", b"AGT bsp remise ", b"NICAGT01", b"AGT001")
HISTORIQUES = [f"amont-{m}-{f}" for m in ("ok", "autre") for f in ("tgp", "alx")]


def ouvrir(pile, a):
    archives = v5["ouvrir"](pile, a)
    p = a.parent / REFERENCE / "produits.zip"
    archives[sha(p)] = pile.enter_context(zipfile.ZipFile(p))
    return archives


def composition(a):
    exiger((a / "mesure-2").read_text().strip() == MESURE, "candidat invité")
    recu = a / "provenance-2.json"
    r = lire(recu)
    exiger(r["novaOS"] == MESURE and all(r[k]["commit"] == s for k, s in COMPOSANTS.items()), recu)
    verrous = {n: h for h, n in paires(a / "locks-2")}
    avant = {n: h for h, n in paires(a.parent / REFERENCE / "locks-2")}
    cle = "components/novakernel.lock.json"
    exiger(len(verrous) == 9 and avant.keys() == verrous.keys()
           and [n for n in avant if avant[n] != verrous[n]] == [cle]
           and verrous[cle] == sha(a / "candidat-kernel.json")
           == "0c660df26c1ffc1a38a3f75deb04b90e93ad7bbfbcb45a72754f61a9515d4831",
           "seul le contrat privé de NovaKernel évolue")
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


def lancer_v6(e, conf, nom, vus, generations):
    exiger(type(e["format_nvs"]) is int and e["format_nvs"] == 6 and e["usage_dxe"] == "NICDX001"
           and e["usage_ouvertures"] == "NICOUV01" and e["usage_agents"] == "AGT001",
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
                                    MODES.index(mode), b"AGT001"), "lancement AGT001")
    exiger(hashlib.sha256(ligne).hexdigest() == e["fichier_efi"] and
           hashlib.sha256(conf).hexdigest() == e["config"], "repères EFI et chargeur")
    generations.add(g)
    vus[(nom, g)] = ligne[:16]


def relations(bilan, p):
    """Constat sur cette série après validation indépendante. Les labels sont locaux."""
    d, o, a = (bilan[n] for n in ("dxe", "ouvertures", "agents"))
    for source in (d, o, a):
        exiger(source["efi"] == source["bsp"] and
               source["efi"]["generation"] == bilan["generation"], "transmission")
    exiger(bilan["motif_bsp"] == "controle-efi" and not any(bilan[n] for n in
           ("eligible", "decision", "piece", "reprise", "rendu", "depots")), "refus fermé")
    exiger(bilan["titre"] and bilan["voisin"] and bilan["tiers"] != bilan["pid"]
           and bilan["enfant"]["gestionnaire"] is None
           and bilan["enfant"]["poses"] == bilan["enfant"]["mots"] == 0, "avant effet")
    q = d["qmp"]
    exiger(d["rapprochement"] == {"identite": "accord", "bar0": "accord"}
           and q["slot"] == 7 and q["disque"]["slot"] == 5
           and d["efi"]["ident"] == 0x10d38086 != bilan["enfant"]["efi"]["ident"]
           and d["efi"]["index"] == 0 and d["efi"]["traduction"] == 0, "cible")
    g, = d["efi"]["gcd"]
    couverture = (g["base"], g["base"] + g["octets"])
    reseau, disque = q["bar0"], q["disque"]["bar1"]
    exiger(couverture == (0x80000000, 0x80100000) and g["appareil"] == 0 and g["image"] == 3
           and all(couverture[0] <= debut < debut + n <= couverture[1]
                   for debut, n in (reseau, disque))
           and reseau[0] + reseau[1] <= disque[0], "fenêtre couvrant deux périphériques")
    x = o["efi"]
    exiger(x["nombres"] == [8, 1, 8, 1] and o["observateur"] == [0] * 4
           and o["comptes"] == [12, 6, 13, 7] and o["delta"] == [1, 1], "comptes")
    ra, (ca,), rb, (cb,) = x["listes"]
    bus = a["graphe"]["bus"]
    appel = ca["agent"]
    gcd = x["images"][0]
    exiger(len({bus, appel, gcd}) == 3 and min(bus, appel, gcd) > 3, "rôles distincts")
    for racine, pci, nombre in ((ra, ca, 6), (rb, cb, 7)):
        exiger(pci == dict(agent=appel, controleur=0, attributs=1, compte=nombre), "PCI I/O")
        enfants = {l["controleur"] for l in racine if l["attributs"] == 8}
        exiger(len(enfants) == 5 and 2 in enfants, "cinq enfants dont la carte")
        roles = [(l["agent"], l["controleur"], l["attributs"], l["compte"]) for l in racine]
        attendus = [(appel, 0, 1, nombre - 5), (bus, 3, 2, 5), (bus, 3, 16, 1)]
        exiger(sorted(roles) == sorted(attendus + [(bus, i, 8, 1) for i in enfants]), "pont")
    par_id = {l["agent"]: l for l in a["efi"]["agents"]}
    exiger(set(par_id) == {appel, bus, gcd}, "images")
    for ident, parent, taille in ((appel, 0, 188416), (bus, appel, 60544), (gcd, appel, 39360)):
        l = par_id[ident]
        exiger(l["etape"] == 100 and l["image"] == ident and l["parent"] == parent
               and l["octets"] == taille and l["statut_image"] == 0, "Loaded Image")
        exiger((l["binding"], l["version"], l["direct"], l["code"], l["statut"]) ==
               ((bus, 10, 0, 7, 0) if ident == bus else (0, 0, 1, 0, (1 << 63) + 3)),
               "Driver Binding")
    exiger(a["graphe"] == dict(dxe="inconnu", ouvertures="incomplet", inventaire="ok",
            bus=bus, pilote=0, enfant=0, lignes=1, autres=1, inconnus=0, liaisons=1, commun=0)
           and a["remise"] == dict(motif="pilote", image=gcd, appareil=0, affectation=0,
            image_bus=0, image_pilote=0, mesures=0, exhaustif=0, gel=0, fin=0, transfert=0,
            droit="aucun"), "décision sans titre")
    log = (p / "qemu.log").read_bytes()
    exiger(b"nic ethernet has no peer" in log and not any(x.encode() in log for x in TRACES),
           "activité du modèle ou isolement")
    return dict(image_bus=bus, autre_image=gcd, parent_commun=appel,
                couverture=couverture, journal_qemu=sha(p / "qemu.log"))


def campagne(a, dossier, noms, vus, generations, revision=MESURE):
    edition = 6 if dossier.startswith("agents") else 5 if dossier.startswith("ouverts") else 4 if dossier == "dxe" else 3
    temoin = edition > 3
    lanceur, verifier_serie, lancement = {
        6: ("agents_q35.py", utilisateurs_nic, lancer_v6),
        5: ("ouvertures_q35.py", utilisateurs, v5["lancer_v5"]),
        4: ("dxe_q35.py", dxe, ancien["lancer_v4"]),
        3: ("amont_q35.py", amont, enfant["valider_lancement"]),
    }[edition]
    numero = 2
    taille = 4096 if dossier.endswith("-4096") else 384
    d = a / dossier
    exiger((a / ("cas-" + dossier)).read_text().splitlines() == noms and
           {p.parent.name for p in d.glob("*/serie.log")} == set(noms), "sélection")
    source["controle_q35"](d, noms)
    fige = source["gel"](d, [d])
    for nom in ("campagne.zsh", lanceur):
        exiger(any(Path(n).name == nom and h == sha(d / nom) for h, n in fige), nom)
    h = enfant["charge"](a, d, numero)
    for p in (a / "elf-2/novaos", d / "NOVAOS.ELF"):
        exiger(b"OUV bsp motif=" in p.read_bytes() and b"DXE bsp constat=" in p.read_bytes(), "consommateurs")
    modele = (a.parent.parent if a.name == "initial" else a.parent) / "v025-observateur-suite-1212/limine-modele.efi"
    pe = sha(a / "relais-2.efi")
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele), pe], "PE figés")
    acteur = a / f"elf-{numero}/acteur.elf"
    essais = verifier_serie(d, noms, acteur, taille)
    for cpu in ("arm64", "x86_64"):
        exiger(essais == lire(a / f"mutations-{dossier}-{cpu}.json"), cpu)
    resultats = {}
    for nom in noms:
        p = d / nom
        v = lire(p / "controle.json")["ovmf"]
        commande = v["commande"]
        if edition == 6:
            verifier_isolement(commande)
            exiger(commande[commande.index("-m")+1] == str(taille)
                   and commande[commande.index("-smp")+1] == "1"
                   and commande[commande.index("-serial")+1] == "chardev:remise"
                   and commande[commande.index("-chardev")+1].endswith("/serie.log,mux=on"), nom)
        else:
            enfant["vm"](commande, taille, True)
            exiger(b"AGT " not in (p / "serie.log").read_bytes(), nom)
        exiger(commande.count("-qmp") == int(temoin), nom)
        if temoin:
            exiger(commande[commande.index("-qmp")+1] == "stdio" and
                   essais[nom]["qmp_sha256"] == sha(p / "qmp.json"), "origine QMP")
        else:
            exiger(not (p / "qmp.json").exists() and b"DXE " not in (p / "serie.log").read_bytes(),
                   "séparation du témoin historique")
        e = lire(p / "entrees.json")
        exiger(e["revision"] == revision and e[".novacoreutils.json"] == sha(a / f"provenance-{numero}.json"), nom)
        exiger(e["NOVAOS.ELF"] == h["charge"], nom)
        for k in ("acteur.elf", "novaos"):
            exiger(e[k] == h[k] and (h[k], k) in [(s, Path(n).name) for s, n in fige], k)
        conf = (p / "limine.conf").read_bytes()
        source["chargeur"](modele.read_bytes(), conf, e["LIMINE.EFI"])
        exiger(hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf.decode(), nom)
        exiger(e["BOOTX64.EFI"] == pe == PE, "application EFI")
        lancement(e, conf, nom, vus, generations)
        exiger(e["format_nvs"] == edition, "édition discordante")
        if edition < 5:
            exiger("usage_ouvertures" not in e and b"OUV " not in (p / "serie.log").read_bytes(),
                   "aucun relevé v5 dans les témoins historiques")
        bilan = essais[nom]["bilan"]
        exiger(e["memoire_mio"] == taille and e["generation"] == bilan["generation"], nom)
        exiger(bilan == v["resultat"], nom)
        if edition in (4, 5):
            exiger(bilan["dxe"]["droit"] == "aucun" and
                   bilan["dxe"]["exclusivite"] == "inconnue", "absence d'autorité stockage")
        if edition == 5:
            o = bilan["ouvertures"]
            exiger(o["droit"] == "aucun" and o["exclusivite"] == "inconnue"
                   and o["efi"] == o["bsp"] and o["efi"]["generation"] == e["generation"],
                   "portée et intégrité des listes")
        resultats[nom] = dict(trace=sha(p / "serie.log"), image=e["image"], **bilan)
        if edition == 5:
            resultats[nom]["rapprochement"] = v5["relations"](bilan)
        if edition == 6:
            resultats[nom]["rapprochement"] = relations(bilan, p)
    exiger({n for n, x in resultats.items() if x["eligible"]} ==
           {n for n in noms if "-ok-" in n and edition != 6}, "éligibilité finale")
    exiger(all(not x["rendu"] and not x["depots"] and x["voisin"]
               for x in resultats.values()), "domaine fermé")
    return dict(produits=h, cas=resultats,
                rejets=sum(sum(r["rejets"].values()) for r in essais.values()))



class Journaux:
    """Réutiliser les contrôles historiques avec les noms du présent lot."""
    def __init__(self, a):
        self.a = a

    def __truediv__(self, nom):
        return self.a / {"chaine-1.log": "chaine-2.log", "interception-2": "sonde"}.get(nom, nom)


def comparer_magasins(a):
    origine = lire(a.parent / REFERENCE / "amont/retrait.json")
    tailles = {"agents": 2, "agents-4096": 2, "ouverts": 6, "dxe": 2, "amont": 4}
    for nom, n in tailles.items():
        e = lire(a / nom / "retrait.json")
        exiger(all(e[k] == origine[k] for k in ("original", "firmware", "bases")), nom)
        exiger(e["copie_supprimee"] and e["verrou_libere"] and not e["avant_ouverture"]
               and len(e["controles"]) == n, "fermeture de la série")
    return dict(code=origine["firmware"], magasin=origine["original"], series=tailles)


def verifier_sources(a, index):
    # Le journal des exécutables ne prouve pas la présence des sources projetées.
    pe = RACINE / "novaOS/tests/efi_cooperation"
    attendus = {nom: sha(pe / nom) for nom in ("dxe.rs", "liaison.rs", "ouvertures.rs", "agents.rs")}
    attendus.update({
        "Cargo.lock": sha(a / "import/Cargo.lock"),
        "Cargo.toml": "ab97b369e4b2b97d2af2a8cac9e4831fa96251b69ebc134d111a5c4b48bed15f",
        "firmware_pages.rs": "e5a1b03210d64ed78b0d432a2a29be1648e5443fd79fe3bb1b8180b1784f3320",
    })
    lignes = (a / "sonde").read_text().splitlines()
    projections = [s.split()[-1] for s in lignes if s.startswith("projection sha256 ")]
    exiger(len(projections) == 1, "projection de la sonde")
    attendus["import.rs"] = projections[0]
    presents = {k: v for k, v in index.items() if k.startswith("sonde/")}
    exiger(presents == {"sonde/" + k: v for k, v in attendus.items()}, "sources de la sonde")
    with zipfile.ZipFile(a / "sondes.zip") as z, zipfile.ZipFile(a / "sondes-suite.zip") as suite:
        noms = z.namelist() + suite.namelist()
        exiger(len(noms) == len(set(noms)) and set(noms) == set(index.values()), "sondes")
        for h in noms:
            origine = z if h in z.namelist() else suite
            exiger(hashlib.sha256(origine.read(h)).hexdigest() == h, "fichier de la sonde")
        for cle, h in lire(a / "sondes.json").items():
            ancien = "initial/" + cle if cle.startswith(("OS-build/", "sonde/", "gestion-integree/", "import-integre/")) else cle
            exiger(index.get(ancien) == h and h in z.namelist(), "pièce du premier candidat")
        for arch in ("aarch64", "x86_64"):
            cible = arch + "-apple-darwin"
            for etape in ("initial/", ""):
                debut = f"{etape}OS-build/cargo/{cible}/debug/deps/controle_import-"
                (h,) = [h for nom, h in index.items() if nom.startswith(debut)]
                exiger(f"{cible} {h}" in (a / etape / "sonde").read_text().splitlines(), cible)


INITIAL = "a408c0698c615b50945208afb0aeac08d49fc5c3"


def premier(a, vus, generations):
    avant = a / "initial"
    exiger((avant / "mesure-2").read_text().strip() == INITIAL
           and lire(avant / "provenance-2.json")["novaOS"] == INITIAL
           and sha(avant / "locks-2") == sha(a / "locks-2"), "premier assemblage")
    rejets = 0
    for serie in ("agents", "agents-4096"):
        r = campagne(avant, serie, list(CAS[:2]), vus, generations, INITIAL)
        rejets += r["rejets"]
    d = avant / "ouverts"
    p = d / "amont-ok-tgp"
    source["controle_q35"](d, [p.name])
    source["gel"](d, [d])
    exiger(not (p / "qmp.json").exists(), "QMP après exception")
    e = lire(p / "entrees.json")
    exiger(e["revision"] == INITIAL and e["NOVAOS.ELF"] == r["produits"]["charge"]
           and e["BOOTX64.EFI"] == PE, "premier contre-exemple")
    v5["lancer_v5"](e, (p / "limine.conf").read_bytes(), p.name, vus, generations)
    trace = (p / "serie.log").read_text(errors="replace")
    exiger("#PF adresse=0xfffff02000012ea0 pc=0xffffffff80114031 code=0x2" in trace
           and "SMP arret motif=exception " in trace and "FERME fin " not in trace
           and "0x10(%rsp)" in (a / "faute-initiale").read_text(), "pile initiale")
    for cpu in ("aarch64", "x86_64"):
        x = (a / f"pile-initial-{cpu}").read_text()
        y = (a / f"pile-corrige-{cpu}").read_text()
        exiger("passage=3704 lien=3728" in x and "1 failed" in x and
               "passage=400 lien=424" in y and "44 passed; 0 failed" in y, "borne de pile")
    for serie in ("ouverts", "agents", "agents-4096"):
        origine = lire(avant / serie / "retrait.json")
        exiger(all(origine[k] == lire(a / serie / "retrait.json")[k] for k in
                   ("original", "firmware", "bases")), "magasins des deux candidats")
    return dict(revision=INITIAL, produits=r["produits"], rejets_v6=rejets,
                faute_v5=sha(p / "serie.log"), pile_avant=[3704, 3728], pile_apres=[400, 424])


def verifier(a):
    h = composition(a)
    exiger(len((a / "archives-anterieures").read_text().splitlines()) == 428, "référence")
    journaux = Journaux(a)
    index = lire(a / "sondes-final.json")
    verifier_sources(a, index)
    exiger(sha(ICI / "trace_import.rs") == sha(a / "import/trace_import.rs")
           and "method `tracer` is never used" in (a / "sonde-initiale").read_text()
           and (a / "sonde").read_text().count("test trace_agents_bornee ... ok") == 2,
           "contre-épreuve de la sonde isolée")
    for arch in ("aarch64", "x86_64"):
        for suffixe, nombre in (("origine", 51), ("observation", 52)):
            log = (a / f"kernel-{arch}-{suffixe}").read_text()
            exiger(f"{nombre} passed; 0 failed" in log, "contrôle partagé")
    for cpu in ("arm64", "x86_64"):
        for nom, n in (("historique", 10), ("lanceurs", 29)):
            journal = (a / f"{nom}-{cpu}{'.log' if nom == 'historique' else ''}").read_text()
            exiger(f"Ran {n} tests" in journal and journal.endswith("OK\n"), nom)
    precedent = enfant["precedent"]
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(a.parent / "v025-remise-fermee-1212/pieces/plateformes.json"), "dossiers séparés")
    for nom, n in (("gestion-integree", 48), ("import-integre", 40), ("usage", 44),
                   ("sonde", 23)):
        exiger((a / nom).read_text().count(f"test result: ok. {n} passed; 0 failed") == 2, nom)
    for cpu in ("arm64", "x86_64"):
        for fichier, n in [(f"verif-ouvertures-{cpu}", 12), (f"verif-ouvertures_q35-{cpu}", 3),
                           (f"verif-dxe-{cpu}", 10), (f"verif-dxe_q35-{cpu}", 3),
                           (f"lecteur-{cpu}-2-enfant", 8), (f"console-{cpu}", 4),
                           (f"lecteur-{cpu}-2-amont", 6), (f"lecteur-{cpu}-2-nvs", 7),
                           (f"lecteur-{cpu}-2-suite", 4)]:
            controle = (a / fichier).read_text()
            exiger(f"Ran {n} tests" in controle and controle.endswith("OK\n"), fichier)
    for arch in ("aarch64", "x86_64"):
        exiger("49 passed; 0 failed" in (a / f"efi-{arch}-2").read_text(), arch)
    imp = enfant["imports"]
    relecture = imp((a / "sonde").read_text())
    exiger(relecture == imp((a.parent / REFERENCE / "sonde").read_text()), "projection v3")
    for option in ("absent", "amont-efi-ram,bus", "amont-efi-ram,garde", "amont-efi-ram,vtd",
                   "amont-efi-ram,nvme", "amont-efi-ram,ahci"):
        motif = "requires the features" if option == "absent" else "amont EFI réservé"
        exiger(motif in (a / ("refus-2-" + option)).read_text(), option)
    vus, generations = {}, set()
    petit = campagne(a, "ouverts", list(CAS), vus, generations)
    reseau = campagne(a, "agents", list(CAS[:2]), vus, generations)
    grand = campagne(a, "agents-4096", list(CAS[:2]), vus, generations)
    temoin = campagne(a, "dxe", list(CAS[:2]), vus, generations)
    v3 = campagne(a, "amont", HISTORIQUES, vus, generations)
    exiger(len(generations) == len(set(vus.values())) == 16, "16 démarrages distincts")
    exiger(petit["produits"] == reseau["produits"] == grand["produits"] == temoin["produits"] == v3["produits"], "produit unique")
    exiger(all(int(x["premier"], 16) >= 1 << 32 for x in grand["cas"].values()),
           "couverture effective des adresses hautes de cet échantillon")
    initial = premier(a, vus, generations)
    exiger(len(generations) == len(set(vus.values())) == 21, "deux candidats distincts")
    exiger(initial["produits"]["charge"] != grand["produits"]["charge"]
           and initial["produits"]["acteur.elf"] == grand["produits"]["acteur.elf"],
           "correction limitée au noyau chargé")
    delta = (a / "delta").read_text().splitlines()
    exiger(delta == ["novaOS/docs/validation/v025-agents-efi/trace_import.rs",
                     "novaOS/docs/validation/v025-amont-efi/usage.rs",
                     "novaOS/tests/efi_cooperation/liaison.rs",
                     "novaOS/tests/vtd_natif/amont_bsp.rs"], "provenance des contrôles réutilisés")
    for cpu in ("aarch64", "x86_64"):
        for etape in ("initial", "corrige"):
            nom = f"controle-pile/{etape}-{cpu}"
            exiger(index[nom] in (a / "pile").read_text(), nom)
    exiger(all(x["agents"]["remise"]["motif"] == "pilote"
               for serie in (reseau, grand) for x in serie["cas"].values()), "refus initial")
    for serie in ("agents", "agents-4096", "ouverts", "dxe", "amont"):
        for chemin in (a / serie).glob("*/serie.log"):
            t = chemin.read_text(errors="replace")
            exiger(t.count("SMP arret motif=normal ") == 1 and "#PF" not in t
                   and "motif=exception" not in t, "régression de pile")
    return dict(initial=initial, assemblage=h, pe=PE, revision_hotes_communs=INITIAL, firmware=comparer_magasins(a), hotes=precedent["hotes"](journaux),
                exclusions=[enfant["exclusions"](a, v) for v in (False, True)],
                imports=relecture, ouverts=petit, agents=reseau, grand=grand, v4=temoin, v3=v3,
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                         for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
