# SPDX-License-Identifier: MIT
"""Relire le lot sans exécuter de programme provenant des archives."""
import struct
import hashlib
import json
from pathlib import Path
import runpy
import sys
import zipfile

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
OUTILS = RACINE / "novaOS/tests/vtd_natif"
precedent = runpy.run_path(str(ICI.parent / "v025-remise-fermee/verifier.py"))
source = precedent["source"]
exiger, sha, lire, paires = (source[x] for x in ("exiger", "sha", "lire", "paires"))
elf = precedent["mixte"]["elf"]
from lire_amont_efi import CAS, MODES
from test_amont_efi import campagne as amont
from lire_remise_invitee import CAS as ANCIENS
from test_remise_invitee import campagne as fermes

MESURE = "9dcbb9efed762aa19e86d3febef0936987731a8c"
COMPOSANTS = {
    "novaKernel": "9bbee6fc05cde665cb81b31f49d293b807cad5b6",
    "novaDrivers": "7929b2b5ab7454f6ccdde8e34993b20811839247",
    "novaNet": "bf3f5920e43b8e17a1a4924e844ef6739a362742",
}
FERME = (b"FERME debut", b"FERME bilan", b"REMISE piece")
ACTIF = (b"OEM debut", b"OEM portal", b"MIX profil cas=", b"OBS retrait", b"NOVA fragments")


def composition(a, ref):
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
    archive = ref / "produits.zip"
    origine = sha(archive)
    with zipfile.ZipFile(a / "produits.zip") as z, zipfile.ZipFile(archive) as autre:
        propres = {n for n, x in produits.items() if "precedent" not in x}
        exiger(len(produits) == 21 and len(z.namelist()) == len(propres)
               and set(z.namelist()) == propres, "produits")
        for nom, info in produits.items():
            if nom not in propres:
                exiger(info["precedent"] == origine, "référence externe")
            b = (z if nom in propres else autre).read(nom)
            exiger(len(b) == info["taille"] and hashlib.sha256(b).hexdigest() == info["sha256"], nom)
            if b.startswith(b"\x7fELF"):
                exiger(not any(x in b for x in (FERME + (b"AMONT bsp", b"AMONT attache"))), nom)
    return dict(novaOS=MESURE, **COMPOSANTS, recu=sha(recu), produits=produits)


def charge(a, d, numero):
    racine = a / f"elf-{numero}"
    h = {x: sha(racine / x) for x in ("novaos", "acteur.elf")}
    exiger(h == {n: s for s, n in paires(racine / "empreintes")}, racine)
    brut, noyau, _ = elf(racine / "novaos")
    chargeable, memoire, _ = elf(d / "NOVAOS.ELF")
    acteur, contenu, _ = elf(racine / "acteur.elf")
    exiger(brut["isa"] == chargeable["isa"] == acteur["isa"] == 62, d)
    for k in ("type", "entry", "load"):
        exiger(brut[k] == chargeable[k], (d, k))
    for image in (noyau, memoire):
        exiger(image.count(contenu) == 1, "incorporation")
        debut = image.index(contenu)
        exiger(any(s["flags"] == 4 and s["offset"] <= debut
                   and debut + len(contenu) <= s["offset"] + s["filesz"]
                   for s in chargeable["load"]), "acteur hors segment R")
        exiger(all(mot in image for mot in FERME) and all(mot not in image for mot in ACTIF), d)
        for mot in (b"AMONT bsp ", b"AMONT attache", b"AMONT reprise"):
            exiger((mot in image) == (numero == 2), mot)
    return dict(**h, charge=chargeable["sha256"])


def valider_lancement(e, conf, nom, vus, generations):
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


def vm(c, taille, amont):
    unique = ("-nic", "-m", "-smp", "-machine", "-serial")
    exiger(all(c.count(x) == 1 for x in unique) and "-net" not in c, "options VM")
    exiger(c[0] == "qemu-system-x86_64" and c[c.index("-nic")+1] == "none"
           and c[c.index("-m")+1] == str(taille) and c[c.index("-smp")+1] == "1"
           and c[c.index("-machine")+1] == "q35,accel=tcg,smm=on,sata=off"
           and "-nodefaults" in c and "-no-reboot" in c and "-netdev" not in c, "Q35")
    cartes = [c[i+1] for i, v in enumerate(c) if v == "-device"]
    attendu = ["virtio-blk-pci,addr=05.0,drive=bootdisk,disable-modern=on,romfile=,bootindex=1"]
    if amont:
        attendu.insert(0, "isa-debugcon,iobase=0xe9,chardev=remise")
        flux = c[c.index("-chardev")+1]
        exiger(c.count("-chardev") == 1 and flux.startswith("file,id=remise,path=")
               and flux.endswith("/serie.log,mux=on") and c[c.index("-serial")+1] == "chardev:remise",
               "ordre du journal")
    else:
        exiger(c[c.index("-serial")+1].startswith("file:"), "série")
    exiger(cartes == attendu, "périphériques du banc")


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


def exclusions(a, variante):
    lignes = (a / ("exclusions-amont-1" if variante else "exclusions-1-suite")).read_text().splitlines()
    attendus = {"live-admission-a8", "photo-decodeurs", "collecte-pci", "vtd-natif-q35",
                "voisin-oem-q35,voisin-nvme", "voisin-oem-q35,voisin-ahci", "suite-pcie",
                "ethernet-oem-auto-ram", "ethernet-oem-mixte-ram", "ethernet-net4-ram", "mmio-temoin-q35"}
    exiger(len(lignes) == 13 and "OEM RAM réservé à Q35" in lignes[0]
           and "un seul voisin Q35" in lignes[1], "garde de cible")
    prefixe = "x86_64-unknown-none ethernet-oem-" + ("amont" if variante else "ferme") + "-ram,"
    for ligne in lignes[2:]:
        nom, sep, raison = ligne.removeprefix(prefixe).partition(" Remise fermée incompatible avec ")
        exiger(ligne.startswith(prefixe) and sep and raison and nom in attendus, ligne)
        attendus.remove(nom)
    exiger(not attendus and lire(a / "separation-1")["mutations"] == 9, "exclusions")
    return len(lignes)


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
    exiger(b"AMONT bsp" not in (base / "kernel").read_bytes(), "isolation du témoin")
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


def verifier(a):
    ref = a.parent / "v025-remise-fermee-1212"
    h = composition(a, ref)
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(ref / "pieces/plateformes.json"), "dossiers séparés")
    for arch in ("aarch64", "x86_64"):
        exiger("10 passed; 0 failed" in (a / f"efi-{arch}-1").read_text(), arch)
        exiger(arch + "-apple-darwin 58 cas vérifiés" in (a / "interception-1").read_text(), arch)
    usage = (a / "usage").read_text()
    for nom in ("usage_education_et_reseau_distincts", "consommation_unique_et_identites_completes",
                "tentative_definitive_meme_si_la_liaison_echoue"):
        exiger(usage.count(f"test {nom} ... ok") == 2, nom)
    exiger(usage.count("5 passed; 0 failed") == 2, "projection hôte")
    for option in ("absent", "amont-efi-ram,bus", "amont-efi-ram,garde", "amont-efi-ram,vtd",
                   "amont-efi-ram,nvme", "amont-efi-ram,ahci"):
        motif = "requires the features" if option == "absent" else "amont EFI réservé"
        exiger(motif in (a / ("refus-1-" + option)).read_text(), option)
    vus, generations = {}, set()
    petit = campagne(a, "amont", list(CAS), vus, generations)
    grand = campagne(a, "amont-4096", [k for k in CAS if "-ok-" in k or "-signal-" in k], vus, generations)
    exiger(len({x for x in vus.values()}) == 28, "repères distincts")
    exiger(petit["produits"] == grand["produits"] and len(generations) == 28, "produit unique")
    historique = campagne(a, "ferme", list(ANCIENS), vus, generations)
    exiger(petit["produits"]["acteur.elf"] == historique["produits"]["acteur.elf"] ==
           sha(a.parent / "v025-remise-invite-1212/elf-1/acteur.elf"), "témoin partagé")
    return dict(assemblage=h, hotes=precedent["hotes"](a), exclusions=[exclusions(a, v) for v in (False, True)],
                amont=petit, grand=grand, ferme=historique, efi=relais_historique(a),
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                         for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
