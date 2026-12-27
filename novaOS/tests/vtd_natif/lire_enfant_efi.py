# SPDX-License-Identifier: MIT
"""Relire la désignation PI/GCD du banc Q35 et la décision sur le domaine fermé.

Le lecteur compare les champs publics du jeu synthétique avec les observations
imprimées. Le gestionnaire, le contrôleur et les protections sont représentés.
"""
import json
from pathlib import Path
import re
import sys

import lire_continuite_nvs as v2
from lire_amont_efi import verifier_cadres
from lire_remise_invitee import booleen, exiger


MODES = (*v2.MODES, "absent-enfant", "producteur", "parent", "fonction", "concurrent",
         "detenteur", "attribut", "trou", "recouvrement", "demarrage", "generation-enfant",
         "epoque", "sortie", "boot", "agents", "memoire", "route", "rupture", "identite",
         "classe", "bar", "segment", "usage-enfant")
CAS = tuple(f"amont-{mode}-{famille}" for mode in MODES for famille in ("tgp", "alx"))
VETO_BSP = v2.VETO_BSP | {
    "absent-enfant", "trou", "recouvrement", "demarrage", "generation-enfant", "usage-enfant",
}
PCI = {"tgp": (0x15FC8086, 0x02000020), "alx": (0xE0A11969, 0x02000010)}
PAGE = 4096


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection enfant EFI")
    return cas


def evenements(texte):
    autres = set(v2.evenements(texte))
    return [s for s in texte.splitlines() if s in autres or s.lstrip().startswith("ENFANT ")]


def attendu(mode, famille, generation):
    # Valeurs du profil privé. Les contre-épreuves d'aval laissent la
    # désignation EFI inchangée. Le lancement et l'époque PI sont distincts.
    ident, classe = PCI[famille]
    base = 0x80000000 + (PAGE if mode == "bar" else 0)
    pages = {"trou": 30, "recouvrement": 32}.get(mode, 31)
    g = (2 if generation == 1 else 1) if mode == "generation-enfant" else generation
    return dict(producteur=("04" if mode == "producteur" else "03") * 32,
                usage="ENFANT02" if mode == "usage-enfant" else "ENFANT01",
                defi=0 if mode == "demarrage" else 1, generation=g, epoque=1,
                parent=[0x6A000000, 0x1A420000 - (PAGE if mode == "parent" else 0)],
                fonction=[1 if mode == "segment" else 0, 0, 9 if mode == "fonction" else 8],
                ident=ident ^ (0x10000 if mode == "identite" else 0),
                classe=classe ^ (1 if mode == "classe" else 0), bar=[base, 32 * PAGE],
                p0=[base, pages * PAGE, 1, 4097],
                p1=[base + 31 * PAGE, PAGE, 8 if mode == "attribut" else 1,
                    4098 if mode == "detenteur" else 4097])


def designation(ligne, mode, famille, generation):
    if mode == "absent-enfant":
        exiger(ligne == "absent", "Désignation présente malgré l'injection")
        return None
    champs = ligne.split(" ")
    cible = attendu(mode, famille, generation)
    exiger(len(champs) == len(cible), "Format de désignation")
    releve = {}
    for nom, champ in zip(cible, champs):
        cle, sep, brut = champ.partition("=")
        exiger(cle == nom and sep, "Ordre des données EFI")
        if nom in ("producteur", "usage"):
            valeur = brut
        else:
            entiers = brut.split(",")
            exiger(all(re.fullmatch(v2.ENTIER, x) for x in entiers), ("Entier EFI", nom))
            valeur = [int(x) for x in entiers] if len(entiers) > 1 else int(brut)
        exiger(valeur == cible[nom], ("Désignation EFI", nom))
        releve[nom] = valeur
    return releve


class Enfant(v2.Continuite):
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))

    def amont(self, mode, famille, generation):
        lectures = [self.carte(f"amont lecture={n}") for n in (1, 2)]
        exiger(lectures[0] == lectures[1], "Lectures amont discordantes")
        enfant, = self.lire(r"ENFANT efi (.+)")
        origine = f"famille={famille} variante={MODES.index(mode)}"
        g, = self.lire(rf"AMONT efi {origine} generation={v2.ENTIER} etape=avant-relais")
        exiger(0 < int(g) < 1 << 64, "Génération EFI hors u64")
        if generation is not None:
            exiger(type(generation) is int and int(g) == generation, "Génération du lancement")
        efi = designation(enfant, mode, famille, int(g))
        self.lire(r"NovaOS v0\.(?:20\.0|25\.3|26\.[0-4])")  # preuves archivées, puis version courante
        injection = v2.INJECTIONS.get(mode)
        bsp = limine = None
        if mode not in VETO_BSP or injection:
            bsp = self.carte("bsp")
            if injection == "absente":
                self.attendre("NVS limine absente injection=oui")
            else:
                limine = self.carte("limine")
                for nom in v2.PAGES:
                    exiger(limine[nom]["attributs"] == lectures[0][nom]["attributs"],
                           (nom, "Attributs modifiés entre le PE et Limine"))
                if injection:
                    self.attendre(f"NVS copie injection={injection} page=temoin")
        motif = (injection or mode) if mode in VETO_BSP else "ok"
        decision = "non" if mode in VETO_BSP else "oui"
        self.attendre(f"AMONT bsp {origine} generation={g} decision={decision} motif={motif}")
        nvs = dict(amont=lectures, bsp=bsp, limine=limine, injection=injection)
        return int(g), motif, nvs, efi


# Deux passages dans mac_passif.rs. Compter séparément les pages de
# Mac::pages et les lectures de mots autorisées par Mac::mots.
ACCES = {"tgp": (4, 16), "alx": (2, 10)}
COMPLETS = {"ok", "retrait-avant", "retrait-retour", "rupture"}
PROTECTIONS = ("sortie", "boot", "agents", "memoire", "route")


def gestionnaire(s, mode, famille):
    pages = protections = transferts = poses = mots = 0
    motif = mode
    if mode in COMPLETS:
        pages, protections, transferts = 32, 31, 1
        poses, mots = ACCES[famille]
        motif = "continuite" if mode == "rupture" else "ok"
    elif mode in PROTECTIONS:
        pages = 32
        protections = (1 << PROTECTIONS.index(mode)) - 1
    elif mode in ("detenteur", "attribut"):
        pages = 31
    elif mode in ("concurrent", "epoque"):
        pages = 32
    else:
        exiger(mode in ("producteur", "parent", "fonction", "identite", "classe", "bar", "segment"),
               "Attendu du gestionnaire absent")
    s.attendre(f"ENFANT gestion pages={pages} protections={protections} transferts={transferts} "
               f"poses={poses} lectures={mots} retraits={poses} motif={motif}")
    return dict(pages=pages, protections=protections, transferts=transferts, poses=poses,
                lectures=mots, retraits=poses, motif=motif)


def relire(texte, cas, memoire_mio=384, generation=None):
    exiger(cas in CAS, "Scénario enfant EFI inconnu")
    mode, famille = cas.removeprefix("amont-").rsplit("-", 1)
    pages = 259 if famille == "alx" else 258
    s = Enfant(texte)
    observee, motif, nvs, enfant = s.amont(mode, famille, generation)
    s.attendre(f"FERME debut cas={cas} famille={famille.upper()} origine=efi-labo")
    pid, canal = s.acteur()
    premier, dernier = s.lire(
        rf"OEM reserve pid={pid} canal={canal} unite=fed91000 incarnation=1 epoque=1 "
        rf"did=1 index=6 pages={pages} tables=5 premier=([1-9a-f][0-9a-f]{{0,15}}) dernier=([1-9a-f][0-9a-f]{{0,15}})")
    cadres = [int(x, 16) for x in (premier, dernier)]
    verifier_cadres(cadres, memoire_mio)
    for cadre in cadres:
        exiger(cadre < 1 << 48, "Cadre du domaine hors masque physique")
        if nvs["bsp"] is not None:
            for nom in v2.PAGES:
                d = nvs["bsp"][nom]
                exiger(not d["debut"] <= cadre < d["debut"] + d["octets"], "Cadre du domaine dans la NVS")
    s.attendre(f"FERME depot pid={pid} canal={canal} titre=SEND incarnation=1 epoque=1")
    attache = motif == "ok" and mode not in ("domaine", "titulaire")
    accord = "oui" if attache else "non"
    liaison = "ok" if attache else "amont" if motif != "ok" else mode
    s.attendre(f"AMONT attache pid={pid} canal={canal} incarnation=1 epoque=1 "
               f"decision={accord} motif={liaison}")
    s.attendre(f"AMONT reprise pid={pid} refuse=true")
    gestion = None
    if attache:
        s.attendre(f"REMISE piece pid={pid} canal={canal} seconde=refusee")
        gestion = gestionnaire(s, mode, famille)
        veto = gestion["motif"]
        issue = "Ok(())" if veto == "ok" else f'Err("{veto}")'
    elif mode in VETO_BSP:
        issue = 'Err("amont indisponible")'
    else:
        issue = 'Err("rattachement discordant")'

    def retrait(phase):
        s.attendre(f"FERME fermeture phase={phase} motif=retrait pid={pid} titre=false")

    if mode == "retrait-avant":
        retrait("avant")
    poses, mots = ACCES[famille] if mode in COMPLETS else (0, 0)
    s.attendre(f"ENFANT avant poses={poses} mots={mots}")
    s.attendre(f"FERME preuve pid={pid} source=0 issue={issue}")
    s.attendre(f"FERME genese pid={pid} reprise=false")
    decision = mode in ("ok", "retrait-retour")
    # Les veto du gestionnaire surviennent après Suivi::confronter.
    # Les retraits du titre SEND, eux, suivent le contrôle intégral.
    efi, reprise, bornes = (0, 0, 0)
    if attache:
        efi, reprise = 8, 11
        bornes = 46 if mode in ("ok", "retrait-avant", "retrait-retour") else 44
    s.attendre(f"FERME controle pid={pid} canal={canal} paire=true piece={booleen(attache)} "
               f"efi={efi} reprise={reprise} bornes={bornes} decision={booleen(decision)}")
    if mode == "retrait-retour":
        retrait("retour")
    s.attendre(f"ENFANT fin poses={poses} mots={mots}")
    titre = not mode.startswith("retrait-")
    eligible = decision and titre
    s.attendre(f"FERME retour pid={pid} titre={booleen(titre)} eligible={booleen(eligible)} conserve=true")
    s.attendre(f"FERME rejeu pid={pid} refuse=true")
    pc = s.sortie(pid)
    nouveau, cle = s.acteur()
    exiger(nouveau > pid and cle > canal, "Nouveau titulaire et nouvelle capacité")
    s.attendre(f"FERME tiers pid={nouveau} canal={cle} ancien={pid} ancien_titre=false reprise=false")
    exiger(s.sortie(nouveau) == pc, "Sorties des deux processus au même site")
    s.attendre(f"FERME bilan pid={pid} unite=fed91000 pages={pages} tables=5 index=Some((6, 86)) "
               "contexte=false route=false seq=0 voisin=true depots=0 rendu=false "
               f"premier={premier} dernier={dernier}")
    s.attendre(f"FERME fin cas={cas}")
    s.fin()
    return dict(cas=cas, famille=famille, pid=pid, canal=canal, incarnation=1, epoque=1,
                premier=premier, dernier=dernier, unite="fed91000", pages=pages, tables=5,
                generation=observee, memoire_mio=memoire_mio, motif_bsp=motif, attache=attache,
                motif_attache=liaison, source=0, issue=issue, paire=True, piece=attache,
                efi=efi, reprise=reprise, bornes=bornes, fermeture=mode if not titre else None,
                titre=titre, decision=decision, eligible=eligible, tiers=nouveau, autre_canal=cle,
                pc=pc, depots=0, rendu=False, voisin=True, nvs=nvs,
                enfant=dict(efi=enfant, gestionnaire=gestion, poses=poses, mots=mots))


def lancement(entrees):
    version = entrees["format_nvs"]
    exiger(type(version) is int and version == 3, "Format NVS de l'enfant")
    g = entrees["generation"]
    exiger(type(g) is int and 0 < g < 1 << 64, "Génération du lancement")
    return entrees["memoire_mio"], g


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "relire":
        raise SystemExit("relire <cas>/serie.log")
    p = Path(sys.argv[2])
    memoire, g = lancement(json.loads(p.with_name("entrees.json").read_bytes()))
    bilan = relire(p.read_text(errors="replace"), p.parent.name, memoire, g)
    print(json.dumps(bilan, sort_keys=True))
