# SPDX-License-Identifier: MIT
"""Relire une remise de laboratoire et la conservation du domaine fermé.

Le lecteur vérifie des observations du superviseur et du registre. Il ne
confère aucun droit au témoin utilisateur ni authenticité au démarrage.
"""
import json
from pathlib import Path
import re
import sys
from typing import NamedTuple


class Source(NamedTuple):
    numero: int
    erreur: str
    efi: int
    reprise: int
    bornes: int


# Attendus hors invité. L'absence de genèse arrête la chaîne avant le
# producteur EFI. L'absence de pièce distincte l'arrête après ce producteur.
SOURCES = {
    "ok": Source(0, "", 8, 11, 46),
    "prefixe": Source(1, "origine, periode ou sortie EFI", 8, 0, 5),
    "sans": Source(2, "provenance absente ou consommee", 8, 0, 5),
    "enfant": Source(3, "enfant, titulaire ou ressources", 8, 0, 5),
    "epoque": Source(4, "origine, periode ou sortie EFI", 8, 0, 5),
    "titre": Source(5, "titre perime", 8, 11, 44),
    "garde": Source(6, "transfert et domaine discordants", 8, 11, 44),
    "emission": Source(7, "emission absente", 0, 0, 0),
    "incomplete": Source(8, "emission incomplete", 0, 0, 0),
}
FERMETURES = ("sortie-avant", "retrait-avant", "sortie-retour", "retrait-retour")
CAS = tuple(f"ferme-{mode}-{famille}" for mode in (*SOURCES, *FERMETURES)
            for famille in ("tgp", "alx"))
ARRET = "SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0"


def exiger(condition, detail):
    if not condition:
        raise ValueError(detail)


def selection(demandes):
    cas = list(demandes or CAS)
    exiger(len(set(cas)) == len(cas) and set(cas) <= set(CAS), "Sélection EFI fermée")
    return cas


def booleen(valeur):
    return "true" if valeur else "false"


def evenements(texte):
    """Le texte antérieur peut contenir les échappements d'OVMF et de Limine."""
    exiger(not re.search(r"Panique|Erreur fatale|ABORT adresse=|Exception noyau|ASSERT \[", texte),
           "Faute invitée")
    # Autoriser les diagnostics IPC et de l'ordonnanceur. Garder *toutes*
    # les marques d'un autre trajet OEM, même avant le début ou après la fin.
    lignes = texte.splitlines()
    for marque in ("NovaOS v", "SMP FPU x86 "):
        exiger(sum(ligne.startswith(marque) for ligne in lignes) <= 1, "Démarrage multiple")
    traces = ("FERME ", "REMISE ", "PROC ", "OEM ", "MIX ", "LIEN ",
              "AUTO ", "OBS ", "NOVA ", "SMP arret ")
    utiles = [ligne for ligne in lignes if ligne.lstrip().startswith(traces)]
    exiger(utiles and utiles[0].startswith("FERME debut "), "Origine de la remise")
    return utiles


class Serie:
    def __init__(self, texte):
        self.lignes = iter(evenements(texte))

    def attendre(self, attendu):
        lu = next(self.lignes, None)
        exiger(lu == attendu, (attendu, lu))

    def lire(self, motif):
        lu = next(self.lignes, "")
        m = re.fullmatch(motif, lu)
        exiger(m, (motif, lu))
        return m.groups()

    def acteur(self):
        pid, canal = self.lire(r"FERME acteur pid=([1-9][0-9]{0,18}) canal=([1-9][0-9]{0,18}) "
                               r"cpl=3 receive=refuse")
        exiger(int(pid) < 1 << 63 and 1 << 62 < int(canal) < 1 << 63, "PID ou clé IPC")
        return int(pid), int(canal)

    def sortie(self, pid):
        pc, = self.lire(rf"PROC pid={pid} niveau=Ring3 pc=0x([1-9a-f][0-9a-f]{{0,15}}) sortie=0")
        # acteur.ld place ce petit témoin dans sa première page de texte.
        # La campagne vérifie aussi le site exact de retour dans l'ELF mesuré.
        exiger(0x1000000 <= int(pc, 16) < 0x1001000, "PC de sortie hors acteur")
        return pc

    def fin(self):
        self.attendre(ARRET)
        exiger(next(self.lignes, None) is None, "Arrêt unique et complet")


def relire(texte, cas):
    exiger(cas in CAS, "Scénario de remise inconnu")
    mode, famille = cas.removeprefix("ferme-").rsplit("-", 1)
    source = SOURCES["ok"] if mode in FERMETURES else SOURCES[mode]
    avant = mode.endswith("-avant")
    retour = mode.endswith("-retour")
    motif = mode.partition("-")[0] if mode in FERMETURES else None
    pages = 259 if famille == "alx" else 258
    s = Serie(texte)
    s.attendre(f"FERME debut cas={cas} famille={famille.upper()} origine=noyau-ram")
    pid, canal = s.acteur()
    premier, dernier = s.lire(
        rf"OEM reserve pid={pid} canal={canal} unite=fed91000 incarnation=1 epoque=1 "
        rf"did=1 index=6 pages={pages} tables=5 premier=([1-9a-f][0-9a-f]{{0,15}}) dernier=([1-9a-f][0-9a-f]{{0,15}})")
    cadres = [int(x, 16) for x in (premier, dernier)]
    exiger(cadres[0] != cadres[1] and all(0 < x < (384 << 20) and x % 4096 == 0 for x in cadres),
           "Cadres bornés, alignés et distincts sur Q35 à 384 Mio")
    s.attendre(f"FERME depot pid={pid} canal={canal} titre=SEND incarnation=1 epoque=1")
    if source.numero == 0:
        s.attendre(f"REMISE piece pid={pid} canal={canal} seconde=refusee")

    def fermeture(phase):
        # Le retrait de SEND clôt la racine. Le processus reste vivant jusqu'à
        # sa propre sortie après le retour du reçu. En cas de sortie, la trace
        # du noyau doit en revanche précéder le constat de perte du titre.
        pc = s.sortie(pid) if motif == "sortie" else None
        s.attendre(f"FERME fermeture phase={phase} motif={motif} pid={pid} titre=false")
        return pc

    pc = fermeture("avant") if avant else None
    issue = f'Err("{source.erreur}")' if source.erreur else "Ok(())"
    s.attendre(f"FERME preuve pid={pid} source={source.numero} issue={issue}")
    s.attendre(f"FERME genese pid={pid} reprise=false")
    paire = mode not in ("emission", "incomplete")
    piece = paire and mode != "sans"
    decision = not source.erreur and not avant
    s.attendre(f"FERME controle pid={pid} canal={canal} paire={booleen(paire)} piece={booleen(piece)} "
               f"efi={source.efi} reprise={source.reprise} bornes={source.bornes} "
               f"decision={booleen(decision)}")
    if retour:
        pc = fermeture("retour")
    eligible = decision and not retour
    s.attendre(f"FERME retour pid={pid} titre={booleen(motif is None)} "
               f"eligible={booleen(eligible)} conserve=true")
    s.attendre(f"FERME rejeu pid={pid} refuse=true")
    if pc is None:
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
                source=source.numero, issue=issue, paire=paire, piece=piece, efi=source.efi,
                reprise=source.reprise, bornes=source.bornes, decision=decision, eligible=eligible,
                fermeture=mode if motif else None, tiers=nouveau, autre_canal=cle, pc=pc,
                depots=0, rendu=False, voisin=True)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "relire":
        raise SystemExit("relire <cas>/serie.log")
    p = Path(sys.argv[2])
    print(json.dumps(relire(p.read_text(errors="replace"), p.parent.name), sort_keys=True))
