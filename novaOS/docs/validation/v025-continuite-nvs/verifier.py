# SPDX-License-Identifier: MIT
"""Relire le lot sans exécuter de programme provenant des archives."""
import re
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
from lire_continuite_nvs import CAS, MODES
from test_continuite_nvs import campagne as amont
from lire_remise_invitee import CAS as ANCIENS
from test_remise_invitee import campagne as fermes

MESURE = "ea7f9ecb4c726ce6de78be597558bdc6e590eefd"
COMPOSANTS = {
    "novaKernel": "75d5d12952c92c6310bb616e0deab56ecb2922e0",
    "novaDrivers": "7929b2b5ab7454f6ccdde8e34993b20811839247",
    "novaNet": "bf3f5920e43b8e17a1a4924e844ef6739a362742",
}
ancienne = runpy.run_path(str(ICI.parent / "v025-amont-efi/verifier.py"))
vm = ancienne["vm"]
REQUETE = struct.pack("<4Q", 0xc7b1dd30df4c8b88, 0x0a82e883a194f07b,
                       0x7df62a431d6872d5, 0xa4fcdfb3e57306c8)
PROFIL = (b"NVS bsp ", b"NVS limine ", b"NVS copie injection=")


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
    v1 = a.parent / "v025-amont-efi-1213/produits.zip"
    with (zipfile.ZipFile(a / "produits.zip") as z, zipfile.ZipFile(archive) as autre,
          zipfile.ZipFile(v1) as amont_v1):
        origines = {sha(archive): autre, sha(v1): amont_v1}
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
    exiger(type(e["format_nvs"]) is int and e["format_nvs"] == 2, "version du relais")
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


def exclusions(a, variante):
    lignes = (a / ("exclusions-amont-2" if variante else "exclusions-2-suite")).read_text().splitlines()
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
    exiger(not attendus and lire(a / "separation-2")["mutations"] == 9, "exclusions")
    return len(lignes)


def internes(b):
    # Limité aux en-têtes ELF64 complets et aux segments exécutables stockés dans le fichier.
    resultat = []
    for m in re.finditer(rb"\x7fELF\x02\x01\x01", b):
        pos = m.start()
        if pos + 64 > len(b):
            continue
        _, typ, isa, _, start, ph, _, _, _, pas, nombre, *_ = struct.unpack_from(
            "<16sHHIQQQIHHHHHH", b, pos)
        if typ not in (2, 3) or pas != 56 or not nombre or pos + ph + 56 * nombre > len(b):
            continue
        textes = []
        for i in range(nombre):
            k, flags, off, va, _, size, mem, _ = struct.unpack_from("<IIQQQQQQ", b, pos + ph + i*56)
            if k == 1 and flags & 1 and size and size <= mem and pos + off + size <= len(b):
                textes.append([isa, start, va, size,
                               hashlib.sha256(b[pos + off:pos + off + size]).hexdigest()])
        if textes:
            resultat.append(textes)
    return resultat


class Membre:
    """L'archive ouverte reste la propriété du lecteur sur les deux versions de Python."""
    def __init__(self, archive, nom):
        self.archive = archive
        self.nom = nom

    def read_bytes(self):
        return self.archive.read(self.nom)


def verifier_sondes(a, inventaire):
    journal = (a / "interception-2").read_text()
    with zipfile.ZipFile(a / "sondes.zip") as pieces:
        exiger(len(pieces.namelist()) == len(set(inventaire.values()))
               and set(pieces.namelist()) == set(inventaire.values()), "index de sondes")
        for h in pieces.namelist():
            exiger(hashlib.sha256(pieces.read(h)).hexdigest() == h, "sonde")
    for cpu in ("aarch64", "x86_64"):
        cible = f"{cpu}-apple-darwin"
        chemin = f"OS-build/cargo/{cible}/debug/deps/controle_import-"
        liste = [h for nom, h in inventaire.items() if nom.startswith(chemin)]
        exiger(len(liste) == 1 and f"{cible} {liste[0]}" in journal.splitlines(), cible)


def comparer_elf(a):
    """Mesurer uniquement les octets chargés. On ne suppose aucune équivalence."""
    reference = a.parent / "v025-amont-efi-1213"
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
    with zipfile.ZipFile(a / "produits.zip") as apres, zipfile.ZipFile(reference / "produits.zip") as avant:
        for cle in ("products/arm", "products/x86", "products/q35", "OS-build/passif/live-admission-a8",
                    "OS-build/passif/photo-decodeurs"):
            nom = cle + ".stripped"
            sorties[cle] = difference(Membre(avant, nom), Membre(apres, nom))
    return sorties


def imports(texte):
    """Deux projections successives, avec une tentative irréversible par processus."""
    resultats = {}
    lignes = re.findall(r"famille=(\d+) cas=(\d+) resultat=([^\n]*?) visites=(\d+) "
                        r"retraits=(\d+) traces=(\d+) reprise=refusee", texte)
    exiger(len(lignes) == 220, "imports sur les deux ISA")
    for idx, arch in enumerate(("aarch64", "x86_64")):
        exiger(arch + "-apple-darwin 110 cas vérifiés" in texte, arch)
        for f in (1, 2):
            depart = 110 * idx + (f - 1) * 55
            bloc = lignes[depart:depart + 55]
            for i, (famille, numero, motif, visites, retraits, traces) in enumerate(bloc):
                exiger((famille, numero) == (str(f), str(i)) and visites == retraits,
                       "visites de la fenêtre")
                exiger((motif == "importe") == (i in (0, 7, 8, 9, 10, 16)), (arch, f, i))
                if i == 17:
                    exiger(motif == "attribut" and traces == "2", "XP avant injection")
            resultats[f"{arch}-{'tgp' if f == 1 else 'alx'}"] = [c[2] for c in bloc]
    return resultats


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



def verifier(a):
    ref = a.parent / "v025-remise-fermee-1212"
    h = composition(a, ref)
    verifier_sondes(a, lire(a / "sondes.json"))
    pc = precedent["plateformes"](a.parent / "v025-courtier-passif/physique/rapports")
    exiger(pc == lire(ref / "pieces/plateformes.json"), "dossiers séparés")
    exiger(sha(a / "chaine-1.log") == sha(a / "chaine-2.log"), "filiation")
    for arch in ("aarch64", "x86_64"):
        exiger("16 passed; 0 failed" in (a / f"efi-{arch}-2").read_text(), arch)
    imp = (a / "interception-2").read_text()
    exiger(imp.count("14 passed; 0 failed") == 2 and
           imp.count("une_injection_xp_ne_repare_pas_un_attribut_deja_discordant ... ok") == 2, "XP")
    exiger(imports(imp) == imports((a / "agents/import/candidat4.log").read_text()), "projection")
    exiger("acceptation indue, attendu attribut" in
           (a / "agents/import/candidat3.log").read_text(), "première anomalie")
    exiger(b"NVS amont lecture=" in (a / "relais-2.efi").read_bytes(), "version PE")
    usage = (a / "usage").read_text()
    for nom in ("usage_education_et_reseau_distincts", "consommation_unique_et_identites_completes",
                "tentative_definitive_meme_si_la_liaison_echoue"):
        exiger(usage.count(f"test {nom} ... ok") == 2, nom)
    exiger(usage.count("7 passed; 0 failed") == 2, "projection hôte")
    for option in ("absent", "amont-efi-ram,bus", "amont-efi-ram,garde", "amont-efi-ram,vtd",
                   "amont-efi-ram,nvme", "amont-efi-ram,ahci"):
        motif = "requires the features" if option == "absent" else "amont EFI réservé"
        exiger(motif in (a / ("refus-2-" + option)).read_text(), option)
    vus, generations = {}, set()
    petit = campagne(a, "amont", list(CAS), vus, generations)
    grand = campagne(a, "amont-4096", [k for k in CAS if k[6:].rsplit("-", 1)[0] in
                                       ("ok", "sans-carte", "attribut-temoin", "type-temoin", "trou-temoin")], vus, generations)
    exiger(len({x for x in vus.values()}) == 42, "repères distincts")
    exiger(petit["produits"] == grand["produits"] and len(generations) == 42, "produit unique")
    historique = campagne(a, "ferme", list(ANCIENS), vus, generations)
    exiger(petit["produits"]["acteur.elf"] == historique["produits"]["acteur.elf"] ==
           sha(a.parent / "v025-remise-invite-1212/elf-1/acteur.elf"), "témoin partagé")
    return dict(assemblage=h, elf=comparer_elf(a), hotes=precedent["hotes"](a), exclusions=[exclusions(a, v) for v in (False, True)],
                imports=imports(imp), amont=petit, grand=grand, ferme=historique, efi=relais_historique(a),
                dossiers={k: {n: v for n, v in p.items() if n != "campagnes"}
                         for k, p in pc["plateformes"].items()})


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True))
