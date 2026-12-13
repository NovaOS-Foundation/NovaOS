# SPDX-License-Identifier: MIT
"""Relire la préqualification Dynabook et vérifier la séparation des profils."""
import argparse
from hashlib import sha1
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess

ICI = Path(__file__).resolve().parent
GARDE = runpy.run_path(str(ICI.parent / "v025-garde-premier-acces/relire.py"))
LIVE, exiger = GARDE["LIVE"], GARDE["exiger"]
OS = "44ce140599501459b89404df0462291a009381e2"
KERNEL = "1125e002c50faa0c605ce2cf6ac429963b076989"


def sommes(a, nom):
    return {f: h for h, f in (l.split() for l in (a / nom).read_text().splitlines())}


def relire_hote(texte):
    lignes = texte.splitlines()
    exiger(len(lignes) == 49 and lignes[-1] ==
           "scenarios=48 EBS=0 reprise=0 lancement=0 minuterie=0 ecritures=0", "Bilan EFI")
    attendus = {"ID_ECHEC": 1, "AUTRE_ID": 1, "CLASSE_ECHEC": 2, "AUTRE_REVISION": 2}
    for cas in ("NORMAL", "ORDRE", "MASQUE", "ENTETE_ECHEC", "ENTETE_DOUBLE",
                "LIBERE_LISTE", "LIBERE_CLES"):
        attendus[cas] = 3
    vus = set()
    for ligne in lignes[:-1]:
        m = re.fullmatch(r"([A-Z_]+) sm=(\d+) cartes=(\d+) liste=(\d+) localisations=(\d+) "
                         r"lectures=(\d+) allocations=(\d+) rendus=(\d+) EBS=0 lancement=0 "
                         r"minuterie=0 ecritures=0 retour=ABORTED", ligne)
        exiger(m, "Compteurs")
        nom = m[1]
        sm, cartes, liste, local, lus, pris, rendus = map(int, m.groups()[1:])
        exiger(nom not in vus and pris == rendus and lus == attendus.get(nom, 0), nom)
        if lus:
            exiger((sm, cartes, liste, local, pris) == (4, 3, 1, 3, 4), "Ordre PCI")
        if nom in ("BDF_DOUBLE", "LOCALISATION_TARDIVE", "BUS_INVALIDE", "AUTRE_DOUBLE"):
            exiger(local == 3 and not lus, nom)
        if nom in ("FOURNISSEURS", "SUFFIXE", "SELECTION", "MAUVAIS_CRC"):
            exiger(not sm and not liste, nom)
        if nom in ("PRODUIT_MSI", "BIOS_DIFFERENT", "DEUX_BIOS", "HORS_PAGE", "DEUX_PRODUITS"):
            exiger(not liste, nom)
        vus.add(nom)
    exiger(set(attendus).union({"FOURNISSEURS", "BDF_DOUBLE", "HORS_PAGE", "DEUX_PRODUITS",
                               "LOCALISATION_TARDIVE", "PRODUIT_MSI", "BIOS_DIFFERENT"}) <= vus,
           "Témoins manquants")


def hotes(a):
    for cpu in ("arm64", "x86_64"):
        texte = (a / ("c-" + cpu)).read_text()
        relire_hote(texte)
        exiger((a / ("rust-" + cpu)).read_text().splitlines() ==
               ["Selection refusee"] * 3 + ["Keep IOMMU absent", "Transition non justifiee"], cpu)
    for ancien, nouveau in (("lectures=3", "lectures=2"), ("rendus=4", "rendus=3"),
                            ("EBS=0", "EBS=1"), ("lancement=0", "lancement=1"),
                            ("BDF_DOUBLE", "NORMAL")):
        try:
            relire_hote(texte.replace(ancien, nouveau, 1))
        except ValueError:
            continue
        raise ValueError("Altération acceptée " + ancien)
    refus = (a / "exclusions").read_text().splitlines()
    exiger(len(set(refus)) == len(refus) == 93, "Exclusions de construction")
    for autre in ("aarch64-unknown-none", "live-admission-a8", "collecte-pci",
                  "ethernet-oem-froid-ram", "vtd-natif-q35", "nvme-registre-lab"):
        exiger("refus " + autre in refus, autre)
    print("Par ISA, 48 entrées C fictives, 5 refus BSP isolés, aucun EBS, pilote ou écriture PCI.")
    print("Cinq mutations hors ligne rejetées. Verrou de construction, 92 options et une architecture.")


def sections(p):
    data = p.read_bytes()
    exiger(data[:6] == b"\x7fELF\x02\x01" and data[18:20] == b"\x3e\x00", str(p))
    base, = struct.unpack_from("<Q", data, 40)
    pas, n, index = struct.unpack_from("<HHH", data, 58)
    exiger(pas == 64 and index < n and base + pas*n <= len(data), "Sections ELF")
    def section(i):
        return struct.unpack_from("<IIQQQQIIQQ", data, base + i*pas)
    noms = section(index)[4]
    resultat = {}
    for i in range(1, n):
        pos, typ, _, _, offset, taille = section(i)[:6]
        nom = data[noms+pos:data.index(0, noms+pos)].decode()
        if typ == 8:
            continue
        exiger(offset + taille <= len(data) and nom not in resultat, nom)
        resultat[nom] = data[offset:offset+taille]
    return resultat


def ecarts(x, y):
    a, b = sections(x), sections(y)
    exiger(a.keys() == b.keys(), "Structure ELF")
    return {k: sum(i != j for i, j in zip(a[k], b[k])) + abs(len(a[k])-len(b[k]))
            for k in a if a[k] != b[k]}


def extraire(o):
    n = o / "natif"
    b = n / "cargo/x86_64-unknown-none/release/novaos"
    p = n / "diagnostic.efi"
    pe = p.read_bytes()
    exiger(pe[:2] == b"MZ", "En-tête DOS")
    debut, = struct.unpack_from("<I", pe, 60)
    exiger(pe[debut:debut+6] == b"PE\0\0\x64\x86", "PE x86_64")
    h = debut + 24
    exiger(struct.unpack_from("<H", pe, h)[0] == 523 and
           struct.unpack_from("<H", pe, h+68)[0] == 10, "Application EFI PE32+")
    exiger(struct.unpack_from("<II", pe, h+120) == (0, 0), "Imports PE")
    entree, = struct.unpack_from("<I", pe, h+16)
    texte = h + struct.unpack_from("<H", pe, debut+20)[0]
    exiger(pe[texte:texte+6] == b".text\0" and
           entree == struct.unpack_from("<I", pe, texte+12)[0], "Entrée du PE")
    # Ce compilateur déroule la comparaison UTF-16 en comparaisons de mots.
    code_pe = subprocess.check_output(["llvm-objdump", "-d", "--no-show-raw-insn", p], text=True)
    ops = [(int(off or "0", 16), int(val, 16))
           for val, off in re.findall(r"cmpw\s+\$(0x[0-9a-f]+), (0x[0-9a-f]+)?\(%rax\)", code_pe)]
    cle = "dynabook-remise-v1\0"
    attendu = [(2*i, ord(c)) for i, c in enumerate(cle)]
    exiger(any(ops[i:i+len(cle)] == attendu for i in range(len(ops))) or
           cle.encode("utf-16le") in pe, "Sélection PE")
    for msg in ("REFUS : couverture de transition DMA/IRQ inconnue.",
                "Aucun ExitBootServices", "Selection absente ou invalide"):
        exiger(msg.encode("utf-16le") in pe, msg)
    obj = subprocess.check_output(["llvm-nm", n / "diag.obj"], text=True)
    exiger("00000000 T nova_prequalification" in obj and " U " not in obj, "Objet COFF")
    symboles = subprocess.check_output(["llvm-nm", "-C", b], text=True)
    addr = struct.unpack_from("<Q", b.read_bytes(), 24)[0]
    exiger(f"{addr:x} T nova_start" in symboles and " T nova_dynabook_refus" in symboles
           and " D NOVA6C_KEEP_IOMMU" in symboles, "Entrée du BSP")
    for interdit in ("::main_thread", "Port::lier", "smp::discover", "::capturer_avec_gel", "::UNITES"):
        exiger(interdit not in symboles, interdit)
    code = subprocess.check_output(["llvm-objdump", "-d", "--no-show-raw-insn",
                                    "--disassemble-symbols=nova_start", b], text=True)
    appel = next(l.strip() for l in code.splitlines() if "callq" in l)
    mir = (n / "bsp.mir").read_text().split("\nfn nova_start() -> ! {", 1)[1].split("\n}", 1)[0]
    trace = [l.strip() for l in mir.splitlines() if " -> " in l]
    marqueur_mp = struct.pack("<QQ", 0x95a67b819a1b857e, 0xa0b61b723b6a73e0)
    exiger(marqueur_mp not in sections(b)[".limine_requests"], "Requête MP privée")
    ordinaires = {}
    for dossier, nom in (("standard", "defaut"), ("standard", "video"),
                         ("passif", "live-admission-a8"), ("passif", "photo-decodeurs")):
        elf = o / dossier / nom
        contenu = elf.read_bytes()
        for marque in (b"nova_dynabook_refus", b"DYNABOOK - BSP INATTENDU", b"dynabook-remise-v1"):
            exiger(marque not in contenu and marque in b.read_bytes(), nom)
        exiger(marqueur_mp in sections(elf)[".limine_requests"], "MP " + nom)
        ordinaires[nom] = LIVE["digest"](elf)
    differences = {}
    detail = {}
    for profil in ("live-admission-a8", "photo-decodeurs"):
        for lot in ("constant", "reference"):
            detail[lot + "/" + profil] = zones(o, profil, lot)
            differences[lot + "/" + profil] = ecarts(o / lot / profil, o / "passif" / profil)
    return dict(pe=LIVE["digest"](p), bsp=LIVE["digest"](b), objet=LIVE["digest"](n/"diag.obj"),
                entree=entree, appel=appel, trace=trace, ordinaires=ordinaires, ecarts=differences, zones=detail)

def zones(o, profil, lot):
    a, b = [sections(o / l / profil)[".rodata"] for l in (lot, "passif")]
    exiger(len(a) == len(b), "Étendue .rodata")
    ext = bytearray(a)
    changements = 0
    acteurs = 0
    fin = 0
    for m in re.finditer(rb"\x7fELF\x02\x01", a):
        i = m.start()
        if i < fin or i+64 > len(a):
            continue
        def taille(x):
            return struct.unpack_from("<Q", x, i+40)[0] + 64*struct.unpack_from("<H", x, i+60)[0]
        n = taille(a)
        if n < 64 or i+n > len(a):
            continue
        exiger(b[i:i+6] == a[i:i+6] and taille(b) == n, "ELF embarqué")
        fin = i+n
        if a[i:fin] != b[i:fin]:
            acteurs += 1
            changements += sum(u != v for u,v in zip(a[i:fin], b[i:fin]))
            ext[i:fin] = b[i:fin]
    def position(lot, data, i):
        elf = (o / lot / profil).read_bytes()
        j = elf.index(data)
        sections_base = struct.unpack_from("<Q", elf, 40)[0]
        nombre = struct.unpack_from("<H", elf, 60)[0]
        adresses = [struct.unpack_from("<Q", elf, sections_base+k*64+16)[0] for k in range(nombre)
                    if struct.unpack_from("<Q", elf, sections_base+k*64+24)[0] == j]
        exiger(len(adresses) == 1, ".rodata")
        p, longueur, ligne, col = struct.unpack_from("<QQII", data, i-16)
        p -= adresses[0]
        exiger(0 <= p < len(data) and longueur <= len(data)-p, "Position")
        return [data[p:p+longueur].decode(), ligne, col]
    lignes = []
    for i, (u, v) in enumerate(zip(ext, b)):
        if u != v:
            x, y = position(lot, a, i), position("passif", b, i)
            exiger(x[0] == y[0] and x[2] == y[2] and x[1] != y[1], "Ligne")
            lignes.append([x[0], x[1], y[1], x[2]])
    return dict(acteurs=acteurs, octets=changements, lignes=lignes)


def verifier_natif(a, d):
    natif = sommes(a, "natif.sha256")
    exiger(d["pe"] == natif["diagnostic.efi"] and d["entree"] != 0 and
           d["bsp"] == natif["cargo/x86_64-unknown-none/release/novaos"] and
           d["objet"] == natif["diag.obj"], "Binaires privés")
    exiger(d["appel"].endswith("<nova_dynabook_refus>"), "Premier appel du BSP")
    attendu = ["nova_dynabook_refus()", "debut()", "refus_dynabook(", 'asm!("cli"', 'asm!("hlt"']
    exiger(len(d["trace"]) == len(attendu) and
           all(m in l for m,l in zip(attendu, d["trace"])), "BSP non terminal")
    premieres = sommes(a, "base.sha256")
    finales = sommes(a, "passif.sha256")
    for p in ("paquets/alx.elf", "paquets/e1000e.elf"):
        exiger(premieres[p] == finales[p], p)
    exiger(d["ordinaires"] == {**sommes(a, "standard.sha256"),
                                **{p: finales[p] for p in ["photo-decodeurs", "live-admission-a8"]}},
           "Exclusion du profil")
    for nom, ecarts in d["ecarts"].items():
        exiger(set(ecarts) <= {".rodata", ".strtab", ".symtab"}, nom)
        zones_lues = d["zones"][nom]
        exiger(ecarts.get(".rodata", 0) == zones_lues["octets"] + len(zones_lues["lignes"]), nom)
        for chemin, avant, apres, colonne in zones_lues["lignes"]:
            exiger(chemin in ("kernel/src/boot.rs", "kernel/src/main.rs") and
                   apres-avant in (1, 4, 13) and colonne > 0, "Position")
    print("PE x86_64 à retour EFI et BSP distinct, sans saut du PE au BSP.")
    print("Ordinaire, vidéo, A8 et photo sans le diagnostic. Sections .text des deux passifs stables.")


def filiation(a, ancien, nouveau):
    avant, apres = json.loads(ancien), json.loads(nouveau)
    exiger(avant.pop("novaOS") == "4fa341ff927236b763a688cb271c104f2dbdfecc" and
           avant.pop("novaKernel")["commit"] == "f9591d7c5e3cbd6f89192380a088a116da606844", "Révisions initiales")
    exiger(apres.pop("novaOS") == OS and apres.pop("novaKernel")["commit"] == KERNEL, "Candidat")
    # Les preuves d'assemblage portent aussi le commit de l'intégrateur.
    # Valider séparément cette attache avant de comparer les fournisseurs.
    for lot, rev in ((avant, "4fa341ff927236b763a688cb271c104f2dbdfecc"), (apres, OS)):
        for f in lot.values():
            if "history" in f:
                commit = bytes.fromhex(f.pop("history")["commit"])
                objet = b"commit " + str(len(commit)).encode() + b"\0" + commit
                exiger(sha1(objet).hexdigest() == rev, "Attache historique")
            if "novaOS" in f:
                exiger(f.pop("novaOS") == rev, "Attache intégrateur")
    exiger(len(avant) == 8 and avant == apres, "Fournisseurs")
    v, w = sommes(a, "verrous"), sommes(a, "verrous-final")
    exiger(len(v) == 9 and v.keys() == w.keys() and
           [n for n in v if v[n] != w[n]] == ["components/novakernel.lock.json"], "Verrous")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--extraire", type=Path)
    args = cli.parse_args()
    a = args.archive
    # Réutilisation des lecteurs historiques à entrées et exigences identiques.
    ancien = (a / "recu.json").read_text()
    nouveau = (a / "recu-final.json").read_text()
    filiation(a, ancien, nouveau)
    substitue = json.loads(nouveau)
    substitue["novaDrivers"]["history"] = json.loads(ancien)["novaDrivers"]["history"]
    try:
        filiation(a, ancien, json.dumps(substitue))
    except ValueError as refus:
        exiger("Attache historique" in str(refus), "Premier refus de filiation")
    else:
        raise ValueError("Ancien historique accepté")
    print("Neuf verrous, huit fournisseurs inchangés, substitution historique rejetée.")
    hotes(a)
    GARDE["essais"](a)
    for nom, n in (("TGP", 40), ("ALX", 30)):
        faits = json.loads((a / "trajets.log").read_text())[nom]
        exiger(faits["admission"] is False and faits["alias"] == "inconnus" and
               len(faits["trajets"]) == n and all(x["verdict"] == "refus_alias_non_etablis"
                                                for x in faits["trajets"]), nom)
        if nom == "ALX":
            exiger("GM107" in faits["exclusions"], "Veto")
    abi = (a / "abi").read_text()
    exiger("48 sélecteurs" in abi and abi.count("\nOK\n") == 2, "ABI")
    print("Dossiers TGP 40 et ALX 30 refus, veto GM107 et 48 sélecteurs.")
    trace = a / "constat.json"
    if args.extraire:
        d = GARDE["extraire"](a, args.extraire)
        d["prive"] = extraire(args.extraire.parent / "OS-build")
    else:
        d = json.loads(trace.read_text())
    verifier_natif(a, d["prive"])
    LIVE["dependances"]((a / "live.d").read_text())
    exiger(d["mir"] == (a / "mir.sha256").read_text().split()[0], "MIR")
    LIVE["verifier_mir"](d["lignes"])
    for appel in GARDE["APPELS"]:
        exiger(sum(appel in l for l in d["courtier"]) == 1, appel)
    for nom in LIVE["PROFILS"]:
        elf = d["elf"][nom]
        exiger(elf["sha256"] == sommes(a, "passif.sha256")[nom], nom)
        LIVE["verifier_elf"](elf)
    print("MIR et ELF passifs vérifiés. Aucune exécution EFI ou matérielle.")
    if args.extraire:
        with trace.open("x") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
            f.write("\n")


if __name__ == "__main__":
    main()
