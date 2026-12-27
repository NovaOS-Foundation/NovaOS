# SPDX-License-Identifier: MIT
"""Relire la couverture des deux pages NVS jusqu'au domaine fermé Q35.

Les plages sont les descripteurs entiers imprimés pour chaque page. Seules
les vues EFI portent les attributs. La carte fournie par Limine ne donne pas
la clé acceptée à la sortie des services EFI.
"""
import json
from pathlib import Path
import sys

import lire_amont_efi as historique
from lire_remise_invitee import Serie, exiger


INJECTIONS = {"sans-carte": "absente", "attribut-temoin": "attribut",
              "type-temoin": "type", "trou-temoin": "trou"}
MODES = (*historique.MODES, *INJECTIONS)
VETO_BSP = historique.VETO_BSP | set(INJECTIONS)
CAS = tuple(f"amont-{mode}-{famille}" for mode in MODES for famille in ("tgp", "alx"))

PAGE = 4096
PAGES = {"piece": 0x06100000, "temoin": 0x06101000}
# r-efi, system.rs, ACPI_MEMORY_NVS et MEMORY_RP, MEMORY_RO, MEMORY_RUNTIME.
NVS = 10
PROTECTIONS = 0x2000 | 0x20000 | (1 << 63)
ENTIER = r"(0|[1-9][0-9]{0,19})"


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection NVS")
    return cas


def evenements(texte):
    autres = set(historique.evenements(texte))
    return [s for s in texte.splitlines() if s in autres or s.lstrip().startswith("NVS ")]


class Continuite(Serie):
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))

    def carte(self, origine):
        generique = origine == "bsp"
        motif = "NVS " + origine
        if not generique:
            motif += f" taille={ENTIER} pas={ENTIER} version={ENTIER}"
        forme = f"nvs,{ENTIER},{ENTIER}" if generique else ",".join([ENTIER] * 4)
        motif += f" piece={forme} temoin={forme}"
        if generique or origine == "limine":
            motif += " copie=ro-nx"
        valeurs = iter(map(int, self.lire(motif)))
        vue = {}
        if not generique:
            taille, pas, version = next(valeurs), next(valeurs), next(valeurs)
            exiger(40 <= pas <= 256 and pas % 8 == 0 and version == 1
                   and 0 < taille <= 512 * 1024 and taille % pas == 0, "Format de carte EFI")
            vue.update(taille=taille, pas=pas, version=version)
        if generique or origine == "limine":
            vue["copie"] = "ro-nx"
        for nom, adresse in PAGES.items():
            genre = "nvs" if generique else next(valeurs)
            debut, octets = next(valeurs), next(valeurs)
            fin = debut + octets
            # memory/frames.rs borne la projection et le rapprochement à 48 bits.
            exiger(debut % PAGE == 0 and octets % PAGE == 0 and fin <= 1 << 48
                   and debut <= adresse and adresse + PAGE <= fin, (origine, nom, "Étendue"))
            plage = dict(genre=genre, debut=debut, octets=octets)
            if not generique:
                attributs = next(valeurs)
                exiger(genre == NVS and attributs < 1 << 64 and not attributs & PROTECTIONS,
                       (origine, nom, "Type ou attribut EFI"))
                plage["attributs"] = attributs
            vue[nom] = plage
        # Un même descripteur peut couvrir les deux pages. Deux descripteurs
        # différents en recouvrement rendraient la couverture ambiguë.
        p, t = vue["piece"], vue["temoin"]
        if p != t:
            exiger(p["debut"] + p["octets"] <= t["debut"], (origine, "Recouvrement"))
            if not generique:
                exiger(taille >= 2 * pas, "Deux descripteurs dans une carte trop courte")
        return vue

    def relever(self, mode, famille, generation):
        lectures = [self.carte(f"amont lecture={n}") for n in (1, 2)]
        # Les deux lectures du PE sont soumises au contrôle de stabilité
        # historique. La carte du chargeur peut ensuite être redécoupée.
        exiger(lectures[0] == lectures[1], "Lectures amont discordantes")
        origine = f"famille={famille} variante={MODES.index(mode)}"
        g, = self.lire(rf"AMONT efi {origine} generation={ENTIER} etape=avant-relais")
        exiger(0 < int(g) < 1 << 64, "Génération EFI hors u64")
        if generation is not None:
            exiger(type(generation) is int and int(g) == generation, "Génération du lancement")
        self.lire(r"NovaOS v0\.(?:20\.0|25\.3|26\.[0-3])")  # preuves archivées, puis version courante
        injection = INJECTIONS.get(mode)
        bsp = limine = None
        if mode not in historique.VETO_BSP:
            bsp = self.carte("bsp")
            if injection == "absente":
                self.attendre("NVS limine absente injection=oui")
            else:
                limine = self.carte("limine")
                for nom in PAGES:
                    exiger(limine[nom]["attributs"] == lectures[0][nom]["attributs"],
                           (nom, "Attributs modifiés entre le PE et Limine"))
                if injection:
                    self.attendre(f"NVS copie injection={injection} page=temoin")
        motif = mode if mode in historique.VETO_BSP else injection or "ok"
        decision = "non" if mode in VETO_BSP else "oui"
        self.attendre(f"AMONT bsp {origine} generation={g} decision={decision} motif={motif}")
        return int(g), dict(amont=lectures, bsp=bsp, limine=limine, injection=injection)


def refus(s, cas, famille, memoire_mio, generation, motif):
    """Les quatre nouvelles variantes s'arrêtent toutes à l'import BSP."""
    pages = 259 if famille == "alx" else 258
    s.attendre(f"FERME debut cas={cas} famille={famille.upper()} origine=efi-labo")
    pid, canal = s.acteur()
    premier, dernier = s.lire(
        rf"OEM reserve pid={pid} canal={canal} unite=fed91000 incarnation=1 epoque=1 "
        rf"did=1 index=6 pages={pages} tables=5 premier=([1-9a-f][0-9a-f]{{0,15}}) dernier=([1-9a-f][0-9a-f]{{0,15}})")
    historique.verifier_cadres([int(premier, 16), int(dernier, 16)], memoire_mio)
    s.attendre(f"FERME depot pid={pid} canal={canal} titre=SEND incarnation=1 epoque=1")
    s.attendre(f"AMONT attache pid={pid} canal={canal} incarnation=1 epoque=1 decision=non motif=amont")
    s.attendre(f"AMONT reprise pid={pid} refuse=true")
    issue = 'Err("amont indisponible")'
    s.attendre(f"FERME preuve pid={pid} source=0 issue={issue}")
    s.attendre(f"FERME genese pid={pid} reprise=false")
    s.attendre(f"FERME controle pid={pid} canal={canal} paire=true piece=false "
               "efi=0 reprise=0 bornes=0 decision=false")
    s.attendre(f"FERME retour pid={pid} titre=true eligible=false conserve=true")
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
                generation=generation, memoire_mio=memoire_mio, motif_bsp=motif, attache=False,
                motif_attache="amont", source=0, issue=issue, paire=True, piece=False, efi=0,
                reprise=0, bornes=0, fermeture=None, titre=True, decision=False, eligible=False,
                tiers=nouveau, autre_canal=cle, pc=pc, depots=0, rendu=False, voisin=True)


def relire(texte, cas, memoire_mio=384, generation=None):
    exiger(cas in CAS, "Scénario de continuité NVS inconnu")
    mode, famille = cas.removeprefix("amont-").rsplit("-", 1)
    s = Continuite(texte)
    g, nvs = s.relever(mode, famille, generation)
    if mode in INJECTIONS:
        bilan = refus(s, cas, famille, memoire_mio, g, nvs["injection"])
    else:
        exiger(not any(ligne.lstrip().startswith("NVS ") for ligne in s.lignes), "Trace NVS tardive")
        # Sur les douze variantes d'origine, passer intégralement la trace
        # au lecteur de l'édition précédente sans réécrire les événements.
        bilan = historique.relire(texte, cas, memoire_mio, g)
    # Ces seuls cadres sont nommés dans le journal. Le registre invité
    # garde le contrôle de tous les autres cadres de la réservation.
    for borne in ("premier", "dernier"):
        cadre = int(bilan[borne], 16)
        exiger(cadre < 1 << 48, "Cadre du domaine hors masque physique")
        if nvs["bsp"] is not None:
            for nom in PAGES:
                d = nvs["bsp"][nom]
                exiger(not d["debut"] <= cadre < d["debut"] + d["octets"],
                       (borne, nom, "Cadre du domaine dans la plage NVS"))
    return dict(bilan, nvs=nvs)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "relire":
        raise SystemExit("relire <cas>/serie.log")
    p = Path(sys.argv[2])
    entrees = json.loads(p.with_name("entrees.json").read_bytes())
    g = entrees["generation"]
    exiger(type(g) is int, "Génération absente")
    bilan = relire(p.read_text(errors="replace"), p.parent.name, entrees["memoire_mio"], g)
    print(json.dumps(bilan, sort_keys=True))
