#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fichiers de chaque compte d'un PC sous QEMU : droits, redémarrages, clé retirée ou abîmée.

Usage : fichiers_pc.py IMAGE_DE_CLE DOSSIER_NEUF

L'image vient de `boot/novalogs/cle.py`. La copie garde comptes et fichiers d'un
démarrage à l'autre, et chaque démarrage finit comme une prise arrachée : QEMU est tué
sans que NovaOS le sache. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import shutil
import sys
import time
from pathlib import Path

from comptes_pc import CHOISIR, LEA, LEA_NEUF, OUVERTS, PROVISOIRE, Poste, THEO, dire
from session_pc import Echec

SECRET, PLAN = "le secret de theo", "plan commun"
REFUS = r"(ls : |cat : |erreur : )?accès refusé\n(statut \d+\n)?"
ILLISIBLES = r"Fichiers de la clé illisibles : aucun n'est ouvert\. Ceux de cette session sont en mémoire\.\n"


class Fichiers(Poste):
    def entrer(self, compte, mot, suite=OUVERTS):
        self.ordre(f"login {compte}", (f"Mot de passe de {compte} :", mot), motif=suite)

    def premiere(self, compte, provisoire, mot, chiffrer):
        """Première connexion : mot de passe personnel, puis choix du chiffrement."""
        self.ordre(f"login {compte}", (f"Mot de passe de {compte} :", provisoire), (CHOISIR, mot), ("Encore une fois :", mot),
                   lambda: self.coffre(chiffrer), motif=OUVERTS)

    def sortir(self):
        """L'écran du compte s'efface avec sa session."""
        self.taper("logout\n")
        self.invite("anonyme", "%")
        self.attendre(r"\ANovaOS.*\n.*\n(\n)?Session terminée\..*\nanonyme@novaos .*\n-> % _?\s*\Z")

    def editer(self, nom, texte):
        """Fichier neuf, ou texte ajouté en tête d'un fichier existant."""
        self.taper(f"vi {nom}\n")
        self.attendre(r"~\n(.*\n)*.* 1:1")
        self.taper(f"i{texte}\x1b:wq\n")
        self.attendre(rf"nsh> vi {nom}\nnsh> _?\s*\Z")

    def ligne(self, mode, qui, groupe, nom):
        return rf"\S+ +{mode} +{qui} +{groupe} +\d+  \S+ \S+  {nom}\n"

    def debrancher(self):
        self.p.kill()
        self.p.wait(10)


def premier(m):
    """Deux comptes, un dossier privé en clair, un dossier de groupe."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    p = r"Premier compte, administrateur\. Mot de passe de theo :"
    m.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), lambda: m.coffre(False), motif=r"Compte theo créé\.\n" + OUVERTS)
    m.invite("theo", "#")
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", LEA), ("Encore une fois :", LEA), motif=r"Compte lea créé\.\n" + PROVISOIRE)
    m.ordre("groupadd projet", motif=r"Groupe projet créé\.\n")
    for nom in ("theo", "lea"):
        m.ordre(f"usermod -aG projet {nom}", motif=rf"{nom} est dans le groupe projet\.\n")
    m.editer("note", SECRET)
    m.ordre("cat note", motif=SECRET + "\n?")
    m.ordre("ls -l", motif=m.ligne("rw-------", "theo", "theo", "note"))
    m.ordre("chmod 755 note", motif="un fichier n'a pas de droit x.*\n")
    m.ordre("chmod u=rw,g=r,o=r note")
    m.ordre("ls -l", motif=m.ligne("rw-r--r--", "theo", "theo", "note"))
    # Le dossier reste fermé : la note aussi. La racine n'est à personne.
    m.ordre("cd /home")
    m.ordre("ls -l", motif=m.ligne("rwx------", "theo", "theo", "theo"))
    m.ordre("cd")
    m.ordre("pwd", motif="/home/theo\n")
    # Le groupe vient d'être donné : il compte à la session suivante.
    m.ordre("mkdir /commun/projet")
    m.ordre("chgrp projet /commun/projet", motif="refusé : il faut.*\n")
    m.sortir()
    m.ordre("ls /home", motif=r"(.*\n)?.*introuvable.*\n(statut \d+\n)?")
    m.ordre("chmod 600 bienvenue.txt", motif="pas de droits sur les fichiers en mémoire.*\n")
    m.entrer("theo", THEO)
    m.ordre("chgrp projet /commun/projet")
    m.ordre("chmod 770 /commun/projet")
    m.editer("/commun/projet/plan", PLAN)
    m.ordre("ls -l /commun", motif=m.ligne("rwxrwx---", "theo", "projet", "projet"))
    # Arbre copié, déplacé puis retiré.
    m.ordre("mkdir d")
    m.ordre("cp note d/copie")
    m.ordre("cp -r d /commun/d")
    m.ordre("ls -l /commun/d", motif=m.ligne("rw-r--r--", "theo", "theo", "copie"))
    m.ordre("mv d /commun/e")
    m.ordre("ls -l /commun/e", motif=m.ligne("rw-------", "theo", "theo", "copie"))
    m.ordre("rm -r /commun/d /commun/e")
    m.ordre("ls -l /commun", motif=m.ligne("rwxrwx---", "theo", "projet", "projet"))
    dire("dossier privé, dossier de groupe et arbres")


def deuxieme(m):
    """Après une coupure : l'autre compte."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    m.premiere("lea", LEA, LEA_NEUF, True)
    m.invite("lea", "%")
    for ordre in ("cat /home/theo/note", "ls /home/theo", "cd /home/theo", "touch /home/theo/x", "rm /home/theo/note", "touch /x",
                  "cp /home/theo/note ici", "mv /home/theo/note ici", "rmdir /home/theo", "mkdir /home/theo/d"):
        m.ordre(ordre, motif=REFUS)
    m.ordre("chmod 777 /home/theo", motif="refusé : seul le propriétaire.*\n")
    m.ordre("chown lea /home/theo", motif="(refusé : )?réservé à un administrateur\n|refusé.*\n")
    m.ordre("mv /commun/projet /commun/vol", motif=REFUS)
    m.ordre("ls")
    dire("rien de theo n'est ouvert à lea")
    m.ordre("cat /commun/projet/plan", motif=PLAN + "\n?")
    m.editer("/commun/projet/plan", "lea et ")
    m.ordre("cat /commun/projet/plan", motif="lea et " + PLAN + "\n?")
    m.editer("/commun/projet/suite", "suite")
    m.ordre("ls -l /commun/projet", motif=m.ligne("rw-rw----", "theo", "projet", "plan") + m.ligne("rw-r-----", "lea", "projet", "suite"))
    m.editer("a-moi", "de lea")
    m.ordre("mv a-moi /commun/a-moi")
    m.ordre("ls -l /commun", motif=m.ligne("rw-------c", "lea", "lea", "a-moi") + m.ligne("rwxrwx---", "theo", "projet", "projet"))
    dire("groupe partagé, fichier privé déplacé")
    m.sortir()
    m.entrer("theo", THEO)
    m.ordre("cat /commun/a-moi", motif=REFUS)
    # Le dossier commun est aux administrateurs : ils y font de la place, sans rien lire.
    m.ordre("rm /commun/a-moi")
    m.ordre("cat /home/lea/x", motif=REFUS)
    m.ordre("cat note", motif=SECRET + "\n?")
    dire("fichiers retrouvés après une coupure, administrateur compris dans les refus")


def troisieme(m):
    """Clé très lente, puis retirée pendant une session et rebranchée."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    lent = dict(bps=0, bps_rd=0, bps_wr=0, iops=25, iops_rd=0, iops_wr=0)
    m.qmp("block_set_io_throttle", device="cle", **lent)
    m.entrer("theo", THEO)
    m.ordre("touch lent")
    m.ordre("cat note", motif=SECRET + "\n?")
    m.ordre("rm lent")
    m.qmp("block_set_io_throttle", device="cle", **{**lent, "iops": 0})
    dire("clé à 25 accès par seconde")
    m.taper("clear\n")
    m.attendre(r"^nsh> _?\s*\Z")
    m.qmp("device_del", id="demarrage")
    time.sleep(2)
    m.taper("touch perdu\n")
    m.attendre(r"^erreur : .*\nLa clé ne rend plus tes fichiers\. Tape « logout ».*\n.*\n-> # _?\s*\Z", 60)
    dire("clé retirée")
    m.qmp("blockdev-add", **{"driver": "raw", "node-name": "retour", "file": {"driver": "file", "filename": str(m.d.parent / "cle.img")}})
    m.qmp("device_add", driver="usb-storage", id="demarrage2", drive="retour", bus="xhci.0")
    m.sortir()
    m.rouvrir_cle()
    m.entrer("theo", THEO)
    m.ordre("cat note", motif=SECRET + "\n?")
    dire("fichiers retrouvés après un retrait")


def quatrieme(m):
    """Volume abîmé : aucun fichier, et rien n'est réparé en silence."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    m.taper("clear\n")
    m.attendre(r"^nsh> _?\s*\Z")
    m.taper("login theo\n")
    m.attendre("Mot de passe de theo :")
    m.taper(THEO + "\n")
    # La session de la clé a pris fin : son écran est effacé, puis le refus s'affiche.
    m.attendre(rf"\ANovaOS.*\n.*\n(\n)?{ILLISIBLES}theo@novaos .*\n-> # _?\s*\Z", 60)
    m.ordre("whoami", motif="theo\n")
    m.ordre("ls", motif="(?!.*note)(.*\n)*")
    dire("volume abîmé refusé")


def partition(b):
    """Début et fin des fichiers sur la clé, d'après sa table GPT."""
    entree = b.index("NOVAFICHIERS".encode("utf-16-le")) - 56
    premier, dernier = (int.from_bytes(b[entree + k:entree + k + 8], "little") for k in (32, 40))
    return premier * 512, (dernier + 1) * 512


def abimer(cle):
    """Un octet changé dans chaque copie du catalogue des droits."""
    b = bytearray(cle.read_bytes())
    at, fin = partition(b)
    n = 0
    while (at := b.find(b"NVDROIT1", at, fin)) >= 0:
        b[at + 130] ^= 1
        at, n = at + 8, n + 1
    if not n:
        raise Echec("catalogue des droits absent de la clé")
    cle.write_bytes(b)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle, saine = dossier / "cle.img", dossier / "saine.img"
    shutil.copyfile(sys.argv[1], cle)
    for n, essai in enumerate((premier, deuxieme, troisieme, quatrieme), 1):
        if essai is quatrieme:
            shutil.copyfile(cle, saine)
            abimer(cle)
            avant = cle.read_bytes()
        m = Fichiers(cle, dossier / f"demarrage{n}", False, garder=True)
        try:
            essai(m)
            journal = (m.d / "com1").read_text(errors="replace")
            if "Panique" in journal or SECRET in journal:
                raise Echec("noyau tombé, ou fichier dans le journal")
        except Echec as e:
            sys.exit(f"ECHEC démarrage {n} : {e}")
        finally:
            m.debrancher()
        if essai is quatrieme:
            a, z = partition(avant)
            if avant[a:z] != cle.read_bytes()[a:z]:
                raise SystemExit("ECHEC : volume abîmé réécrit")
    print("OK")


if __name__ == "__main__":
    main()
