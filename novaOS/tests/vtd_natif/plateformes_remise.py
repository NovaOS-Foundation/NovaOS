# SPDX-License-Identifier: MIT
"""Relire séparément les collectes publiées. Aucune entrée dans le registre du noyau.

Une empreinte identifie des octets. Même des rapports égaux à deux démarrages
ne relient ni leurs handles, ni leurs maîtres, ni une époque de garde.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from typing import NamedTuple

RACINE = Path(__file__).resolve().parents[2]
DOC = RACINE / "docs/validation"
DRHD = "00000000fed91000"
GPU = "0000:01:00.0"
PCH = "0000:00:1c.3"
PEG = "0000:00:01.0"


class Profil(NamedTuple):
    nom: str
    bdf: str
    bar: tuple
    stockage: str
    membres: int
    maitrises: int
    fonctions: int
    gsts: int
    parents: dict


PROFILS = {
    "TGP": Profil("Dynabook", "0000:00:1f.6", (0x84400000, 0x84420000), "0000:58:00.0",
                  18, 10, 21, 0x40000000,
                  {"0000:57:00.0": "0000:00:1c.0", "0000:58:00.0": "0000:00:1d.0"}),
    "ALX": Profil("MSI", "0000:03:00.0", (0xdf100000, 0xdf140000), "0000:00:17.0",
                  15, 9, 16, 0,
                  {"0000:03:00.0": PCH, GPU: PEG, "0000:02:00.0": "0000:00:1c.0"}),
}

# Pièces suivies à 805fbfee. Aucune recherche par BDF parmi plusieurs campagnes.
PIECES = {
    "courtier": ("courtier-passif/preuves-physiques.json", "225770f0d6f7ac3724c8b03415a13768bb60a906be0e57e94ef44d8ad0688809"),
    "decodeurs": ("isolation/decodeurs.json", "142141e359189cd6707d31a4d1d684780999e0e030341f8a50959918d6fbe378"),
    "trajets": ("trajets/trajets.json", "414d8b4334cc053f7590b1f5943b27896a2f3d941409dedbfd2ee02f10076091"),
    "P25-1-D": ("passif-cible/resultats/D.txt", "da541b987b96d1e51e006843387992896e114d62119d25cc0b3ad9a1b585a11b"),
    "P25-1-M": ("passif-cible/resultats/M.txt", "4f9ff89ef86363e9fd33a190661411f11bd576cc727d85d9e408e0ee8e7e9fab"),
    "P25-2-D": ("p25-2/resultats/D.txt", "21fd3edfd559468198cceef3bd10cb5bb4cf6482dd0458150f1b8632d9c26978"),
    "P25-2-M": ("p25-2/resultats/M.txt", "99b36728dcb085e2f6edccc5ae6e20d71c15a921ff2b07971fffa87ec415c65e"),
    "P25-2B-D": ("p25-2b/resultats/observations.json", "7dcc18f6875d63dace77fafc7ccbe57e6fc65407325d0fa53bea999205591f44"),
}


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def piece(nom):
    chemin, attendu = PIECES[nom]
    contenu = (DOC / ("v025-" + chemin)).read_bytes()
    exiger(sha256(contenu).hexdigest() == attendu, "Pièce différente " + nom)
    return json.loads(contenu) if chemin.endswith(".json") else contenu.decode("ascii")


def usages(famille, relire):
    # Chaque diagnostic reste limité à son propre espace de handles.
    d = famille == "TGP"
    code = "D" if d else "M"
    premiere = piece("P25-1-" + code).splitlines()
    ouvertures = 43 if d else 15
    exiger("A8 FERME / AUCUNE ADMISSION" in premiere
           and f"PCI_IO OUVERTURES {ouvertures}" in premiere
           and "DRIVER 1 ENFANT 1" in premiere and "ROOT->NIC LIGNES 1 OUVERTURES 1" in premiere,
           "P25-1 gestion et enfant")
    exiger(("LGMR INACTIF" in premiere) if d else (
        "MSIX D8=000F0011 DC=00002000 E0=00003000" in premiere
        and "HORS PAGE +1000" in premiere), "P25-1 décodeurs ou MSI-X")
    seconde = piece("P25-2-" + code)
    lignes = relire["controle"](seconde, relire[code])
    racine, agent, cible, boot, gestion, enfant = ((406, 172, 82, 72, 117, 61) if d
                                                    else (219, 72, 32, 23, 51, 6))
    exiger(f"NIC {cible}  BOOT {boot} " in seconde
           and f"ROOT {racine} A{agent} C{cible} 08 N1" in seconde.splitlines()
           and f"PCI {cible} A{gestion} C{cible} 10 N1" in seconde.splitlines()
           and f"PCI {cible} A{gestion} C{enfant} 08 N1" in seconde.splitlines(),
           "P25-2 gestion, branche Boot ou enfant")
    tronquee = "STOP TRONQUE / INEXPLOITABLE" in seconde.splitlines()
    exiger(tronquee == d, "P25-2 portée de la sélection")
    bilan = {
        "P25-1": dict(sha256_texte=PIECES["P25-1-" + code][1], ouvertures=ouvertures),
        "P25-2": dict(sha256_corps=relire[code], lignes=lignes, tronquee=tronquee,
                      racine=racine, cible=cible, enfant=enfant, boot=boot, gestion=gestion),
    }
    if d:
        # La projection 2B est distincte du relevé 2 interrompu.
        b = piece("P25-2B-D")
        exiger(b["pci"] == 43 and len(b["parents_multiples"]) == 14
               and b["images_partagees"]["162"] == [137, 162]
               and b["snp_exclusifs"] == [[19, 137], [36, 162]], "P25-2B partages")
        bilan["P25-2B"] = dict(sha256_corps=b["sha256"], parents_multiples=len(b["parents_multiples"]),
                               ouvertures=b["pci"], images_partagees=len(b["images_partagees"]))
    else:
        exiger("32 A234 C32 02 N1 PCI" in seconde and "32 A335 C- 01 N12 PCI" in seconde
               and "RACINE H219 STOCKAGE DESSOUS 13 BOOT DESSOUS 1" in seconde, "P25-2 usages MSI")
    return bilan


def directions(p, releve, table):
    """Contrôler la matrice dirigée, y compris les pairs extérieurs à l’unité."""
    exiger(table["alias"] == "inconnus" and table["dma_irq"] == "non_demontres"
           and table["admission"] is False and releve["admission"] is False, "Admission ou alias")
    d = p == PROFILS["TGP"]
    exiger(table["exclusions"] == (["PI", "SPI"] if d else ["GM107"]), "Exclusions")
    ponts = table["ponts"]
    exiger(ponts.keys() == releve["ponts"].keys(), "Inventaire des ponts")
    pairs = set(releve["hors_classes_partage"]) | set(ponts) | {p.stockage, "0000:00:14.0"}
    if d:
        pairs.add("0000:00:0d.0")
    else:
        exiger(GPU in pairs and ponts[PEG]["cap"] is None and ponts[PEG]["ctl"] is None
               and ponts[PEG]["hors_bar_nic"] is True and ponts[PCH]["hors_bar_nic"] is False
               and all((ponts[k]["cap"], ponts[k]["ctl"]) == (15, 0)
                       for k in ("0000:00:1c.0", PCH)), "Limites ACS PCH et PEG")
    exiger(p.bdf not in pairs and len(pairs) == p.fonctions - 1, "Population PCI")
    attendus = {(p.bdf, voisin) for voisin in pairs} | {(voisin, p.bdf) for voisin in pairs}
    for r in table["trajets"]:
        a, b = r["de"], r["vers"]
        exiger((a, b) in attendus, "Direction étrangère ou répétée")
        attendus.remove((a, b))
        exiger(r["entree"] == p.parents.get(a) and r["sortie"] == p.parents.get(b),
               "Parent du trajet")
        exiger(r["verdict"] == "refus_alias_non_etablis", "Verdict du trajet")
        if GPU in (a, b):
            exiger(r["SV"] == (["Inconnue", "Inactive"] if a == GPU else ["Inactive", "Inconnue"])
                   and r["UF"] == ["Inconnue", "Inconnue"], "Trajet GM107")
    exiger(not attendus, "Direction absente")
    return len(table["trajets"])


def rapprocher(p, machine, releve, table):
    exiger(machine["bdf"] == p.bdf == table["carte"] and machine["activation"] is False
           and machine["brut_egal_decompresse"] is True, "Cible ou activation")
    exiger(tuple(int(x, 16) for x in releve["bar"]) == p.bar
           and sum(int(a, 16) <= p.bar[0] < p.bar[1] <= int(b, 16)
                   for a, b in releve["racines"]) == 1, "BAR ou parent")
    exiger(machine["pci"] == releve["fonctions"] == p.fonctions
           and (releve["unite"], releve["bme"]) == (p.membres, p.maitrises)
           and int(machine["drhd"][DRHD]["GSTS"], 16) == int(releve["gsts"], 16) == p.gsts,
           "Unité, maîtres ou état")
    d = p == PROFILS["TGP"]
    commande, = (s.split() for s in machine["lignes"] if s.startswith("BAR0 PCI "))
    cmd = int(commande[4], 16)
    exiger(commande == ["BAR0", "PCI", f"{p.bar[0]:x}", "CMD", "0006" if d else "0007",
                       "BME", "1", "INTxDisable", "0"], "État initial observé")
    motifs = [s for s in machine["lignes"] if s.startswith("BAR0 refuse")]
    exiger(motifs == (["BAR0 refuse | delegation exclusive absente"] if d else
                      ["BAR0 refuse | VSEC NVIDIA | effets et ressources GM107 non prouves"]),
           "Titre enfant ou veto GM107")
    if d:
        exiger(any(s.startswith("PI 6a000000+1a420000 type 3 titulaire 4097 ") for s in machine["lignes"]),
               "La fenêtre PI parente est la seule réservation observée")
    return directions(p, releve, table), dict(
        bdf=machine["bdf"], bme=bool(cmd & 4), intx_masque=bool(cmd & (1 << 10)),
        tes=bool(int(releve["gsts"], 16) & (1 << 31)), refus_bar=motifs[0],
    )


def groupe(p, groupes):
    """Le DRHD est local à ce seul rapport, même si sa base est commune aux deux PC."""
    drhd = [g for g in groupes if g["cible"] == "DRHD"]
    membres = [b for g in drhd for b in g["fonctions_declarees"]]
    exiger(len(membres) == len(set(membres)) == p.fonctions, "Répartition ambiguë")
    partage, = [g["fonctions_declarees"] for g in drhd if g["base"] == DRHD]
    exiger(len(partage) == p.membres and p.bdf in partage and p.stockage in partage
           and (GPU in partage) == (p == PROFILS["ALX"]), "Unité ou voisin étranger")
    return set(membres)


def provenance(rapports, courtier):
    # Même rapport MSI à l'édition précédente. La pièce de provenance est donc
    # la ligne propre à cette collecte, avec son original et son transport QR.
    chemin = rapports.resolve(strict=True)
    exiger(chemin.parts[-3:] == ("v025-courtier-passif", "physique", "rapports"), "Campagne")
    lignes = [s.split(maxsplit=1) for s in (chemin.parent / "SHA256SUMS").read_text().splitlines()
              if s.strip()]
    for numero, qr in courtier["qr"].items():
        image = f"IMG_{numero}.HEIC"
        for nom, attendu in ((image, courtier["heic"][image]), (f"rapports/{numero}.bin", qr["sha256"])):
            exiger([s for s, fichier in lignes if fichier == nom] == [attendu], "Manifeste PCI")


def relire_brut(rapports, numero, qr, machine, p, decodeurs):
    fichier = rapports / f"{numero}.bin"
    exiger(not fichier.is_symlink() and fichier.is_file() and fichier.stat().st_size == qr["octets"],
           "Rapport absent ou taille")
    brut = fichier.read_bytes()
    exiger(sha256(brut).hexdigest() == qr["sha256"], "Rapport étranger")
    doc = decodeurs.relire.decoder(brut)
    lignes = doc["enregistrements"]
    bilan, = (r for r in lignes if r["type"] == "bilan_natif")
    exiger(not doc["budget_epuise"] and doc["sha256_efi"] == qr["sha256_efi"]
           == sha256(decodeurs.relire.prefixe_efi(brut, bilan)).hexdigest(), "Préfixe EFI")
    remise, = (r for r in lignes if r["type"] == "remise_ethernet")
    exiger(remise["bdf"] == p.bdf and remise["activation_autorisee"] is False
           and all(s in remise["diagnostic"] for s in machine["lignes"]), "Décision archivée")
    unite, = (r for r in lignes if r["type"] == "unite_native" and r["champ_natif"] == DRHD)
    exiger(unite["segment"] == 0 and unite["lecture_passive"]["GSTS"] == p.gsts, "Segment ou GSTS")
    cartes, = (r for r in lignes if r["type"] == "cartes_natives")
    population = groupe(p, cartes["groupes"])
    efi, = (r["registres"] for r in doc["topologie"] if r["bdf"] == p.bdf)
    conf = {r["bdf"]: decodeurs.mots(r) for r in lignes if r["type"] == "fonction_native"}
    exiger(conf.keys() == population, "Fonctions déclarées et relevées")
    exiger(all(efi[f"{i:02x}"] == conf[p.bdf][i] for i in (0, 4, 8))
           and efi["04"] & 4 and conf[p.bdf][16] & ~15 == p.bar[0], "PCI EFI et noyau")
    exiger(conf[p.stockage][8] >> 8 == (0x010802 if p == PROFILS["TGP"] else 0x010601),
           "Classe du stockage")
    if p == PROFILS["ALX"]:
        exiger(conf[GPU][0] == 0x139b10de, "Identité GM107")


def passages(courtier, famille, releve, table):
    """Deux relevés QR, comptés séparément même en cas d'identité octet à octet."""
    num = 5736 if famille == "TGP" else 5739
    for i, codec in ((num, 1), (num + 1, 0)):
        qr = courtier["qr"][str(i)]
        exiger(qr["sha256"] == releve["rapport"] == table["source"]
               and qr["codec"] == codec, "Origine ou transport du relevé PCI")
        yield i, qr


def verifier(rapports=None):
    courtier = piece("courtier")
    releves = piece("decodeurs")["releves"]
    tables = piece("trajets")
    chemins = sys.path[:]
    try:
        # Réutiliser les lecteurs des campagnes. Ni photographie ni rapport privé écrit.
        relire = runpy.run_path(str(DOC / "v025-p25-2/resultats/relire.py"))
        if rapports is not None:
            provenance(rapports, courtier)
            sys.path.insert(0, str(RACINE / "tests/ethernet_pci"))
            import decodeurs_observes
            import trajets
    finally:
        sys.path[:] = chemins

    resultats = {}
    for famille, p in PROFILS.items():
        machine = courtier["machines"][p.nom]
        releve, table = releves[famille], tables[famille]
        refus, constat = rapprocher(p, machine, releve, table)
        campagnes = usages(famille, relire)
        for numero, qr in passages(courtier, famille, releve, table):
            if rapports is not None:
                relire_brut(rapports, numero, qr, machine, p, decodeurs_observes)
            campagnes[f"PCI-{numero}"] = dict(sha256=qr["sha256"], sha256_efi=qr["sha256_efi"],
                                             **constat)
        # Aucun de ces formats ne porte une histoire de garde ni un lien authentifié
        # 16/32. Le diagnostic BAR lu dans chaque QR reste un refus local distinct.
        resultats[famille] = dict(
            admission=False, premier_manque="garde_initiale_authentifiee",
            liaison_demarrage_16_32=False, titre_enfant_etabli=False, domaine_verifiable=False,
            refus_alias=refus, veto_gm107="GM107" in constat["refus_bar"], voisin=p.stockage,
            continuite_voisin_etablie=False, campagnes=campagnes,
        )
    if rapports is not None:
        # Les trajets ne sont recomptés qu'une fois par famille.
        observes, _ = decodeurs_observes.projeter(rapports)
        exiger(observes == releves, "Projection des décodeurs")
        _, matrice = trajets.reconstruire(rapports, observes)
        exiger(matrice == tables, "Matrice des trajets")
    return dict(schema=1, portee="archives_hors_ligne", rapports_binaires_relus=rapports is not None,
                plateformes=resultats)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rapports", type=Path, help="rapports binaires privés de v025-courtier-passif")
    print(json.dumps(verifier(cli.parse_args().rapports), indent=2, sort_keys=True))
