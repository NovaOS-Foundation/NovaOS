#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pannes d'un PC sous QEMU : volume plein, clé retirée en plein travail, tâche sans fin.

Usage : pannes_pc.py IMAGE_DE_CLE DOSSIER_NEUF plein|retrait|sansfin

L'image vient de `boot/novalogs/cle.py`. « plein » demande une image déjà presque pleine :
`cle.py ISO IMAGE 8 60`. « retrait » arrache la clé pendant une copie, une surprotection et
une tâche planifiée. « sansfin » dure douze minutes : seul, sans compilation à côté.
OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from comptes_pc import THEO, dire
from session_pc import Echec
from taches_pc import SORTIE, Taches, ligne, passage

PLEIN = r"(\w+ : |erreur : )?espace insuffisant\n(statut \d+\n)?"
TEXTE = "texte a garder"


class Pannes(Taches):
    retours = 0

    def libres(self):
        """Pages encore disponibles, d'après df."""
        return int(self.ordre("df", motif=r".*\nNovaFS \d+ \d+ (\d+)\n")[1])

    def arracher(self):
        self.qmp("device_del", id=f"demarrage{self.retours or ''}")

    def rebrancher(self):
        time.sleep(2)
        if not self.retours:
            self.qmp("blockdev-add", **{"driver": "raw", "node-name": "retour", "file": {"driver": "file", "filename": str(self.d.parent / "cle.img")}})
        self.retours += 1
        self.qmp("device_add", driver="usb-storage", id=f"demarrage{self.retours}", drive="retour", bus="xhci.0")


def plein(m):
    """Volume rempli jusqu'au refus : rien d'abîmé, on lit, on liste, on se reconnecte, on retire."""
    m.premier_compte(False)
    m.editer("garde", TEXTE)
    noms = ["garde"]
    for n in range(60):
        m.effacer_puis(f"touch x{n}")
        if m.attendre(rf"^nsh> touch x{n}\n({PLEIN})?(?=^nsh> _?\s*\Z)", 60)[1]:
            break
        noms.append(f"x{n}")
    else:
        raise Echec("volume jamais plein")
    dire(f"plein après {n} fichiers")
    liste = "".join(f"{n}\n" for n in sorted(noms))
    m.ordre("mkdir dossier", motif=PLEIN)
    m.ordre("cp garde copie", motif=PLEIN)
    # Un éditeur ne perd pas son texte : il refuse d'enregistrer et reste ouvert.
    m.taper("clear\nvi neuf\n")
    m.attendre(r"~\n(.*\n)*.* 1:1")
    m.taper("ibonjour\x1b:wq\n")
    m.attendre(r"\Abonjour\n(.*\n)*espace insuffisant")
    m.taper(":q!\n")
    m.attendre(r"nsh> vi neuf\nnsh> _?\s*\Z")
    for _ in range(2):
        m.ordre("ls", motif=liste)
        m.ordre("ls /commun")
        m.ordre("cat garde", motif=TEXTE + "\n?")
        m.sortir()
        m.ouvrir("theo")
    dire("lire, lister et se reconnecter")
    m.ordre("rm " + " ".join(noms[1:9]))
    m.ordre("cp garde copie")
    m.ordre("cat copie", motif=TEXTE + "\n?")
    dire("place reprise")


def retrait(m):
    """Clé arrachée pendant une copie, une surprotection et une tâche planifiée."""
    m.premier_compte(True)
    m.editer("garde", TEXTE)
    m.ordre("mkdir d")
    dix = "0 1 2 3 4 5 6 7 8 9"
    m.ordre(f"for n in {dix}; do cp garde d/$n; done")
    entier = "".join(f"{n}\n" for n in range(10))

    def revenir():
        # Une commande ordinaire rend la main ; `protect`, coupé, peut fermer la session.
        vu = m.attendre(r"^(La clé ne rend plus tes fichiers\. Tape « logout »|Session terminée\.)", 90)[1]
        m.rebrancher()
        if vu.startswith("La clé"):
            m.taper("clear\nlogout\n")
        m.attendre(r"^Clé de démarrage (absente|à confirmer)\n(.*\n)*Session terminée\.\n", 60)
        m.rouvrir_cle()
        m.accueil()
        m.ouvrir("theo")
        m.ordre("cat garde", motif=TEXTE + "\n?")
        m.ordre("ls d", motif=entier)

    for n, attente in enumerate((1, 4, 8)):
        m.ordre(f"mkdir c{n}")
        m.effacer_puis(f"for n in {dix}; do cp garde c{n}/$n; done")
        time.sleep(attente)
        m.arracher()
        revenir()
        # Chaque copie est entière, ou vide et la dernière.
        faits = len(re.findall(r"^\d$", m.ordre(f"ls c{n}", motif=r"(?:\d\n)*")[0], re.M))
        for k in range(faits):
            m.ordre(f"cat c{n}/{k}", motif=TEXTE + "\n?" if k < faits - 1 else f"({TEXTE}\n?)?")
        m.ordre(f"rm -r c{n}")
        dire(f"copie coupée après {faits} fichiers")
    for attente in (0.3, 1.5):
        m.effacer_puis("protect d")
        m.secret(r"Surprotéger /home/theo/d \? Mot de passe :", THEO)
        time.sleep(attente)
        m.arracher()
        revenir()
        etat = m.ordre("ls -l", motif=SORTIE)[0]
        dire("surprotection coupée : " + next(ligne for ligne in etat.splitlines() if ligne.endswith("  d")))
    # Une tâche écrit quand la clé part, et reprend à la minute qui suit son retour.
    boucle = f"for n in {dix}; do touch t$n; rm t$n; done; echo passe"
    m.saisir("crontab -", f"* * * * * {boucle}\n")
    m.journal("theo", SORTIE + ligne("theo", rf"CMD \({re.escape(boucle)}\)"))
    while time.time() % 60 > 5:
        time.sleep(0.2)
    m.arracher()
    m.taper("ls\n")
    revenir()
    passages = m.ordre("cat /var/log/cron/theo", motif=SORTIE)[0].count("CMDOUT (passe)")
    fin = time.monotonic() + 150
    while m.ordre("cat /var/log/cron/theo", motif=SORTIE)[0].count("CMDOUT (passe)") <= passages:
        if time.monotonic() > fin:
            raise Echec("la tâche ne repart pas")
        time.sleep(5)
    dire("tâche coupée, puis repartie")


def sansfin(m):
    """La tâche sans fin de lea laisse sa place à celle de marc après dix minutes, sans personne."""
    m.premier_compte(False)
    m.ordre("mkdir /commun/libre")
    m.ordre("chmod 777 /commun/libre")
    m.compte("lea")
    m.compte("marc")
    m.sortir()
    # Un compte n'a de dossier, donc de tâches, qu'après sa première connexion.
    for nom in ("marc", "lea"):
        m.choisir(nom, False)
        m.invite(nom, "%")
        m.sortir()
    m.ouvrir("theo")
    # nsh arrête un script après 1 024 pas : il faut des commandes longues pour tenir dix minutes.
    dix = "0 1 2 3 4 5 6 7 8 9"
    boucle = f"while true; do touch {dix}; done"
    m.saisir("crontab -u lea -", f"HOME=/commun/libre\n* * * * * {boucle}\n")
    # Due deux minutes plus tard : celle de lea tourne déjà.
    due = ",".join(str((m.minute() + n) % 60) for n in range(2, 5))
    m.saisir("crontab -u marc -", f"HOME=/commun/libre\n{due} * * * * touch marc\n")
    m.sortir()
    debut = time.monotonic()
    dire("tâche sans fin lancée, écran de connexion libre")
    while time.monotonic() - debut < 780:
        time.sleep(20)
    m.accueil(5)
    m.ouvrir("theo")
    m.ordre("ls /commun/libre", motif="".join(f"{n}\n" for n in dix.split()) + "marc\n")
    m.ordre("crontab -u lea -r", motif="(.*\n)*")
    m.sortir()
    for nom, attendu in (("marc", passage("marc", "touch marc")), ("lea", ligne("lea", r"STOPPED \(other jobs are waiting\)"))):
        m.ouvrir(nom)
        m.journal(nom, attendu, 5)
        m.sortir()
    dire("tâche sans fin arrêtée au profit d'un autre compte")


def main():
    essais = {"plein": [plein], "retrait": [retrait], "sansfin": [sansfin]}
    if len(sys.argv) != 4 or sys.argv[3] not in essais:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for essai in essais[sys.argv[3]]:
        m = Pannes(cle, dossier / essai.__name__, False, garder=True)
        try:
            essai(m)
            serie = (m.d / "com1").read_text(errors="replace")
            if "Panique" in serie or TEXTE in serie:
                raise Echec("noyau tombé, ou contenu privé dans le journal du démarrage")
        except Echec as e:
            sys.exit(f"ECHEC {essai.__name__} : {e}")
        finally:
            m.debrancher()
    print("OK")


if __name__ == "__main__":
    main()
