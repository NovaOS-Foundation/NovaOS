# SPDX-License-Identifier: MIT
"""Relire la remise du chargeur EFI au titulaire du domaine fermé Q35.

Les données publiques de cette série permettent de recouper les bornes du
transfert. Elles n'authentifient ni le firmware ni le démarrage.
"""
import json
from pathlib import Path
import sys

from lire_remise_invitee import Serie, booleen, evenements as evenements_fermes, exiger


MODES = ("ok", "sans", "incomplete", "autre", "generation", "carte", "usage",
         "domaine", "titulaire", "retrait-avant", "retrait-retour", "signal")
CAS = tuple(f"amont-{mode}-{famille}" for mode in MODES for famille in ("tgp", "alx"))
VETO_BSP = {"sans", "incomplete", "autre", "generation", "carte", "usage", "signal"}


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection de la remise EFI en amont")
    return cas


def evenements(texte):
    # Le lecteur historique vérifie l'absence de panique et de redémarrage
    # et conserve aussi les marques d'un éventuel chemin actif. Reprendre
    # les lignes dans l'ordre initial, y compris toutes les répétitions.
    domaine = set(evenements_fermes(texte))
    amont = ("AMONT ", "NovaOS v", "GARDE ", "RETRAIT ", "VOISIN ")
    return [s for s in texte.splitlines() if s in domaine or s.lstrip().startswith(amont)]


class Remise(Serie):
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))

    def amont(self, mode, famille):
        variante = MODES.index(mode)
        origine = f"famille={famille} variante={variante}"
        generation, = self.lire(rf"AMONT efi {origine} generation=([1-9][0-9]{{0,19}}) etape=avant-relais")
        exiger(int(generation) < 1 << 64, "Génération EFI hors u64")
        self.lire(r"NovaOS v0\.(?:20\.0|25\.3|26\.(?:[0-9]|1[0-2]))")  # preuves archivées, puis version courante
        decision = "non" if mode in VETO_BSP else "oui"
        motif = mode if mode in VETO_BSP else "ok"
        self.attendre(f"AMONT bsp {origine} generation={generation} decision={decision} motif={motif}")
        return int(generation), motif


def verifier_cadres(cadres, memoire_mio):
    exiger(type(memoire_mio) is int and memoire_mio in (384, 4096), "Mémoire Q35 hors campagne")
    # Les deux pages NVS sont réservées au transfert et à son témoin.
    # Pour 4 Gio, le banc ne fixe pas le partage sous/au-dessus du trou PCI.
    # Ne pas confondre quantité de mémoire et borne d'adresse supérieure.
    exiger(len(set(cadres)) == 2 and
           all(0 < x < 1 << 64 and x % 4096 == 0 and x not in (0x06100000, 0x06101000)
               for x in cadres), "Cadres distincts et alignés, hors des deux pages NVS")
    if memoire_mio == 384:
        exiger(max(cadres) < 384 << 20, "Cadres hors des 384 Mio")


def relire(texte, cas, memoire_mio=384, generation=None):
    exiger(cas in CAS, "Scénario de remise amont inconnu")
    mode, famille = cas.removeprefix("amont-").rsplit("-", 1)
    pages = 259 if famille == "alx" else 258
    s = Remise(texte)
    observee, motif = s.amont(mode, famille)
    if generation is not None:
        exiger(type(generation) is int and observee == generation, "Génération différente du lancement")
    s.attendre(f"FERME debut cas={cas} famille={famille.upper()} origine=efi-labo")
    pid, canal = s.acteur()
    premier, dernier = s.lire(
        rf"OEM reserve pid={pid} canal={canal} unite=fed91000 incarnation=1 epoque=1 "
        rf"did=1 index=6 pages={pages} tables=5 premier=([1-9a-f][0-9a-f]{{0,15}}) dernier=([1-9a-f][0-9a-f]{{0,15}})")
    cadres = [int(x, 16) for x in (premier, dernier)]
    verifier_cadres(cadres, memoire_mio)
    s.attendre(f"FERME depot pid={pid} canal={canal} titre=SEND incarnation=1 epoque=1")

    attache = mode in ("ok", "retrait-avant", "retrait-retour")
    accord = "oui" if attache else "non"
    liaison = "ok" if attache else "amont" if mode in VETO_BSP else mode
    s.attendre(f"AMONT attache pid={pid} canal={canal} incarnation=1 epoque=1 "
               f"decision={accord} motif={liaison}")
    s.attendre(f"AMONT reprise pid={pid} refuse=true")
    if attache:
        s.attendre(f"REMISE piece pid={pid} canal={canal} seconde=refusee")
        issue = "Ok(())"
    elif mode in VETO_BSP:
        issue = 'Err("amont indisponible")'
    else:
        issue = 'Err("rattachement discordant")'

    def retrait(phase):
        # La fermeture de la racine SEND retire le titre au Child vivant.
        # Sa sortie utilisateur est exigée séparément après le contrôle.
        s.attendre(f"FERME fermeture phase={phase} motif=retrait pid={pid} titre=false")

    if mode == "retrait-avant":
        retrait("avant")
    s.attendre(f"FERME preuve pid={pid} source=0 issue={issue}")
    s.attendre(f"FERME genese pid={pid} reprise=false")
    decision = attache and mode != "retrait-avant"
    efi, reprise, bornes = (8, 11, 46) if attache else (0, 0, 0)
    s.attendre(f"FERME controle pid={pid} canal={canal} paire=true piece={booleen(attache)} "
               f"efi={efi} reprise={reprise} bornes={bornes} decision={booleen(decision)}")
    if mode == "retrait-retour":
        retrait("retour")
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
                motif_attache=liaison,
                source=0, issue=issue, paire=True, piece=attache, efi=efi, reprise=reprise, bornes=bornes,
                fermeture=mode if not titre else None,
                titre=titre, decision=decision, eligible=eligible, tiers=nouveau, autre_canal=cle,
                pc=pc, depots=0, rendu=False, voisin=True)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "relire":
        raise SystemExit("relire <cas>/serie.log")
    p = Path(sys.argv[2])
    entrees = json.loads(p.with_name("entrees.json").read_bytes())
    g = entrees["generation"]
    exiger(type(g) is int, "Génération absente")
    bilan = relire(p.read_text(errors="replace"), p.parent.name, entrees["memoire_mio"], g)
    print(json.dumps(bilan, sort_keys=True))
