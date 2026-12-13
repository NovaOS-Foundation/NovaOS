# SPDX-License-Identifier: MIT
"""Relire le précontrôle à froid du titulaire OEM invité, sans réservation.

Le PE de laboratoire transmet l'enfant v3. La continuité de la garde à
partir du BSP est représentée. Même un contrôle positif n'accorde aucun droit.
"""
import json
from pathlib import Path
import re
import sys

import lire_enfant_efi as v3
from lire_dxe import lire_json
from lire_remise_invitee import booleen, exiger


MODES = ("ok", "sans", "rupture", "epoque", "sortie-avant", "retrait-retour", "rupture-retour")
CAS = tuple(f"froid-{mode}-{famille}" for mode in MODES for famille in ("tgp", "alx"))

# Comptages cumulés d'une même période, en ordre de la trace FROID suivi.
# L'échec du contrôle de l'époque précède la liaison au titre SEND.
BORNES = {
    "ok": (1, 1, 2, 1, 2, 1),
    "sans": (0, 0, 0, 0, 0, 0),
    "rupture": (1, 0, 0, 0, 0, 0),
    "epoque": (1, 0, 0, 0, 0, 0),
    "sortie-avant": (1, 1, 2, 1, 0, 0),
    "retrait-retour": (1, 1, 2, 1, 1, 0),
    "rupture-retour": (1, 1, 2, 1, 1, 0),
}
PRODUITS = ("novaos", "NOVAOS.ELF", "acteur.elf", "BOOTX64.EFI", ".novacoreutils.json")
VARIABLES = ("config", "fichier_efi", "image")


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection à froid")
    return cas


def evenements(texte):
    # L'édition v3 repère déjà les fautes, redémarrages et opérations OEM.
    # Refuser aussi toute phase d'observation d'un autre profil EFI.
    historiques = set(v3.evenements(texte))
    marques = ("FROID", "DXE ", "OUV ", "AGT ", "VTDM ", "N825 ",
               "BAIL ", "TIT ", "NET2 ", "NET3 ", "NET4 ", "VIT ")
    return [s for s in texte.splitlines() if s in historiques or s.lstrip().startswith(marques)]


class Serie(v3.Enfant):
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))


def gestionnaire(s, motif):
    # Le transfert PI simulé ne doit produire ni pose ni lecture MAC.
    pages, protections, transferts = (0, 0, 0) if motif == "designation PI discordante" else (32, 31, 1)
    s.attendre(f"ENFANT gestion pages={pages} protections={protections} transferts={transferts} "
               f"poses=0 lectures=0 retraits=0 motif={motif}")
    return dict(pages=pages, protections=protections, transferts=transferts, poses=0,
                lectures=0, retraits=0, motif=motif)


def relire(texte, cas, memoire_mio, generation):
    exiger(cas in CAS, "Scénario à froid inconnu")
    exiger(type(memoire_mio) is int and memoire_mio in (384, 4096), "Mémoire Q35 hors campagne")
    exiger(type(generation) is int and 0 < generation < 1 << 64, "Génération du lancement")
    mode, famille = cas.removeprefix("froid-").rsplit("-", 1)
    s = Serie(texte)
    # La variante PE reste nominale, y compris si le fournisseur représenté
    # n'émet aucune pièce. La désignation v3 contrôle les deux familles.
    _, motif_bsp, nvs, enfant = s.amont("ok", famille, generation)
    s.attendre(f"FERME debut cas={cas} famille={famille.upper()} origine=modele-ram transport=efi-v3")
    piece = mode != "sans"
    s.attendre(f"FROID origine generation={generation} piece={booleen(piece)} "
               "transport=true reprise=false")
    pid, canal = s.acteur()
    s.attendre(f"FROID domaine pid={pid} canal={canal} unite=fed91000 sid=8 did=1 "
               "incarnation=1 epoque=1 titre=SEND")
    gestion = gestionnaire(s, "designation PI discordante") if mode == "epoque" else None
    s.attendre("ENFANT avant poses=0 mots=0")

    # Une sortie du Child précède la perte du titre. Le retrait de SEND
    # au retour laisse au contraire ce processus vivant jusqu'à sa sortie.
    pc = None
    if mode == "sortie-avant":
        pc = s.sortie(pid)
        s.attendre(f"FERME fermeture phase=avant motif=sortie pid={pid} titre=false")
    decision = mode in ("ok", "retrait-retour", "rupture-retour")
    if decision:
        s.attendre(f"FROID decision pid={pid}")
    if mode == "retrait-retour":
        s.attendre(f"FERME fermeture phase=retour motif=retrait pid={pid} titre=false")
    motif = {"sans": "absence", "rupture": "rupture", "epoque": "epoque"}.get(mode, "ok")
    liaison = motif == "ok"
    if liaison:
        gestion = gestionnaire(s, "continuite" if mode == "rupture-retour" else "ok")
    # Le bilan est imprimé après la fermeture éventuelle. Distinguer les
    # deux bornes par le suivi de la période et le contrôle final du titre.
    s.attendre(f"FROID controle pid={pid} motif={motif} liaison={booleen(liaison)} "
               f"decision={booleen(decision)}")

    champs = ("emission", "liaison", "rapprochements", "domaine", "bornes", "retour")
    suivi = dict(zip(champs, BORNES[mode]))
    s.attendre("FROID suivi " + " ".join(f"{k}={v}" for k, v in suivi.items()))
    titre = mode not in ("sortie-avant", "retrait-retour")
    garde = mode not in ("rupture", "rupture-retour")
    eligible = decision and titre and garde
    s.attendre(f"FROID retour pid={pid} titre={booleen(titre)} garde={booleen(garde)} "
               f"eligible={booleen(eligible)} reprise=false")

    if pc is None:
        pc = s.sortie(pid)
    nouveau, cle = s.acteur()
    exiger(nouveau > pid and cle > canal, "Nouveau titulaire et nouvelle capacité")
    s.attendre(f"FERME tiers pid={nouveau} canal={cle} ancien={pid} ancien_titre=false reprise=false")
    exiger(s.sortie(nouveau) == pc, "Sites de sortie différents")
    s.attendre("ENFANT fin poses=0 mots=0")
    s.attendre(f"FROID bilan pid={pid} pages=0 tables=0 index=None contexte=false route=false "
               "seq=0 voisin=true depots=0 poses=0 mots=0 retenu=true")
    s.attendre(f"FERME fin cas={cas}")
    s.fin()
    return dict(cas=cas, famille=famille, generation=generation, memoire_mio=memoire_mio,
                motif_bsp=motif_bsp, nvs=nvs, enfant=dict(efi=enfant, gestionnaire=gestion, poses=0, mots=0),
                piece=piece, transport=True, origine="modele-ram", pid=pid, canal=canal, unite="fed91000",
                sid=8, did=1, incarnation=1, epoque=1, motif=motif, liaison=liaison,
                decision=decision, suivi=suivi, titre=titre, garde=garde, eligible=eligible,
                fermeture=None if titre else mode, ancien_titre=False,
                reprise=False, tiers=nouveau, autre_canal=cle, pc=pc, pages=0, tables=0,
                index=None, contexte=False, route=False, seq=0, voisin=True, depots=0, retenu=True, rendu=False)


def lancement(entrees):
    exiger(entrees.get("profil") == "froid" and not any(
        k in entrees for k in ("usage_dxe", "usage_ouvertures", "usage_agents")), "Profil à froid")
    exiger(all(k in entrees for k in ("format_nvs", "generation", "memoire_mio")), "Manifeste incomplet")
    memoire, generation = v3.lancement(entrees)
    exiger(type(memoire) is int and memoire in (384, 4096), "Mémoire Q35 hors campagne")
    for cle in (*PRODUITS, *VARIABLES, "LIMINE.EFI", "revision"):
        valeur = entrees.get(cle)
        motif = r"[0-9a-f]{40}" if cle == "revision" else r"[0-9a-f]{64}"
        exiger(isinstance(valeur, str) and re.fullmatch(motif, valeur), ("Empreinte", cle))
    return memoire, generation


def relire_serie(p):
    p = Path(p)
    exiger(p.name == "serie.log", "Chemin de la série")
    memoire, g = lancement(lire_json(p.with_name("entrees.json").read_bytes()))
    return relire(p.read_bytes().decode(errors="replace"), p.parent.name, memoire, g)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "relire":
        raise SystemExit("relire <cas>/serie.log")
    print(json.dumps(relire_serie(sys.argv[2]), sort_keys=True))
