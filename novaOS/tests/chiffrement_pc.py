#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fichiers chiffrés et surprotégés d'un PC sous QEMU, et ce qu'en montre la clé USB.

Usage : chiffrement_pc.py IMAGE_DE_CLE DOSSIER_NEUF

Le dossier de theo est chiffré, celui de lea ne l'est pas : elle surprotège à la main.
Chaque démarrage finit comme une prise arrachée, puis toute la clé est fouillée.
"""
import shutil
import sys
import time
from pathlib import Path

from comptes_pc import CHOISIR, LEA, LEA_NEUF, OUVERTS, PROVISOIRE, THEO, dire
from fichiers_pc import Fichiers, REFUS
from session_pc import Echec

NOTE, JOURNAL, DEDANS, AJOUT = "note chiffree de theo", "journal intime de lea", "dans le coffre", "ajoute ensuite"
PARTAGE, A_PARTAGER = "phrase partagee", "carnet a partager"
DERNIER = "tulipe noire 6"
FERME = r".*surprotégé : accès non autorisé\n"
UNE, DUREE = "&", "é"  # Les chiffres 1 et 2 sans Maj, sur un clavier AZERTY.


def lu(texte):
    return texte + "\n?"


class Chiffre(Fichiers):
    def proteger(self, ordre, nom, quoi, mot, motif, qui="lea"):
        self.ordre(f"{ordre} {nom}", (rf"{quoi} /home/{qui}/{nom} \? Mot de passe :", mot), motif=motif)

    def autoriser(self, ordre, nom, motif, mot=LEA_NEUF, choix=UNE, minutes=15, qui="lea"):
        """La question vient du noyau, pour un programme et un objet."""
        programme = ordre.split()[0]
        duree = rf"\[2\] {minutes} minutes?  " if minutes else ""
        question = rf"Autoriser {programme} à ouvrir /home/{qui}/{nom} \? \[1\] une fois  {duree}\[n\] non :"
        suite = [(f"Mot de passe de {qui} :", mot)] if choix in (UNE, DUREE) else []
        self.ordre(ordre, lambda: self.repondre(question, choix), *suite, motif=motif)

    def vi_accorde(self, fichier, nom, texte, ordre="wq"):
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(f"vi {fichier}\n")
        self.repondre(rf"Autoriser vi à ouvrir /home/lea/{nom} \? .* non :", UNE)
        self.secret("Mot de passe de lea :", LEA_NEUF)
        self.attendre(r"~\n(.*\n)*.* 1:1")
        self.taper(f"i{texte}\x1b:{ordre}\n")


def premier(m):
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ordre("protect bienvenue.txt", motif="rien à surprotéger en mémoire.*\n")
    m.ouvrir_cle()
    p = r"Premier compte, administrateur\. Mot de passe de theo :"
    m.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), m.coffre, motif=r"Compte theo créé\.\n" + OUVERTS)
    m.invite("theo", "#")
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", LEA), ("Encore une fois :", LEA), motif=r"Compte lea créé\.\n" + PROVISOIRE)
    m.editer("note-de-theo", NOTE)
    m.ordre("cat note-de-theo", motif=lu(NOTE))
    m.ordre("ls -l", motif=m.ligne("rw-------c", "theo", "theo", "note-de-theo"))
    m.ordre("chmod 666 note-de-theo", motif="Chiffré : reste privé, .*\n")
    # Déplacé : toujours chiffré. Copié : partagé, c'est le seul moyen de le faire.
    m.ordre("mkdir d")
    m.ordre("cp note-de-theo d/a")
    m.ordre("mv d /commun/d")
    m.ordre("ls -l /commun/d", motif=m.ligne("rw-------c", "theo", "theo", "a"))
    m.ordre("mv /commun/d d")
    m.ordre("cat d/a", motif=lu(NOTE))
    # Dans un dossier chiffré aussi : contre un programme de sa propre session.
    m.proteger("protect", "d", "Surprotéger", THEO, r"d est surprotégé .*\n", qui="theo")
    m.ordre("ls -l", motif=m.ligne("rwx------S", "theo", "theo", "d") + m.ligne("rw-rw-rw-c", "theo", "theo", "note-de-theo"))
    m.autoriser("cat d/a", "d", "abandonné\n", choix="n", qui="theo")
    m.autoriser("cat d/a", "d", lu(NOTE), mot=THEO, qui="theo")
    m.editer("phrase", PARTAGE)
    m.ordre("cp phrase /commun/phrase")
    m.ordre("ls -l /commun", motif=m.ligne("rw-r--r--", "theo", "theo", "phrase"))
    m.ordre("mv /commun/phrase phrase2", motif="erreur : protections différentes.*\n|.*protections différentes.*\n(statut \\d+\n)?")
    m.sortir()
    dire("dossier personnel chiffré")
    m.premiere("lea", LEA, LEA_NEUF, False)
    m.invite("lea", "%")
    m.ordre("cat /commun/phrase", motif=lu(PARTAGE))
    m.editer("journal", JOURNAL)
    m.ordre("unprotect journal", motif="erreur : n.est pas surprotégé\n")
    m.proteger("protect", "journal", "Surprotéger", "faux mot", "nom ou mot de passe faux\n")
    m.ordre("ls -l", motif=m.ligne("rw-------", "lea", "lea", "journal"))
    m.proteger("protect", "journal", "Surprotéger", LEA_NEUF, r"journal est surprotégé .*\n")
    m.ordre("ls -l", motif=m.ligne("rw-------S", "lea", "lea", "journal"))
    # Une fois : le programme suivant redemande, et un refus ne montre rien.
    m.autoriser("cat journal", "journal", "abandonné\n", choix="n")
    m.autoriser("cat journal", "journal", "nom ou mot de passe faux\n", mot="faux mot")
    m.autoriser("cat journal", "journal", lu(JOURNAL))
    m.autoriser("cat journal", "journal", "abandonné\n", choix="n")
    m.ordre("mkdir prive")
    m.editer("prive/nom-du-dedans", DEDANS)
    m.proteger("protect", "prive", "Surprotéger", LEA_NEUF, r"prive est surprotégé .*\n")
    m.ordre("cd prive", motif=FERME)
    m.autoriser("cat prive/nom-du-dedans", "prive", lu(DEDANS))
    # Écrire dedans : vi, à qui l'accord est donné pour l'ouverture et l'enregistrement.
    m.autoriser("touch prive/nom-ajoute", "prive", "")
    m.vi_accorde("prive/nom-ajoute", "prive", AJOUT)
    m.autoriser("cat prive/nom-ajoute", "prive", lu(AJOUT))
    m.autoriser("ls prive", "prive", "nom-ajoute\nnom-du-dedans\n")
    m.ordre("unprotect journal", motif=".*original surprotégé : seule une copie.*\n")
    # Copié dans /commun : toujours surprotégé, et 666 n'y change rien. Seul unprotect partage.
    m.autoriser("cp journal /commun/ferme", "journal", "")
    m.ordre("chmod 666 /commun/ferme", motif="Chiffré : reste privé, .*\n")
    m.editer("carnet", A_PARTAGER)
    m.proteger("protect", "carnet", "Surprotéger", LEA_NEUF, r"carnet est surprotégé .*\n")
    m.autoriser("cp carnet /commun/ouvert", "carnet", "")
    question = r"Retirer la surprotection de /commun/ouvert \? Mot de passe :"
    m.ordre("unprotect /commun/ouvert", (question, LEA_NEUF), motif=r"/commun/ouvert n'est plus surprotégé\..*\n")
    m.ordre("chmod 666 /commun/ouvert")
    m.ordre("ls -l /commun/ferme", motif=m.ligne("rw-rw-rw-S", "lea", "lea", "/commun/ferme"))
    m.ordre("ls -l /commun/ouvert", motif=m.ligne("rw-rw-rw-", "lea", "lea", "/commun/ouvert"))
    m.ordre("ls -l carnet", motif=m.ligne("rw-------S", "lea", "lea", "carnet"))
    m.ordre("rm carnet")
    m.sortir()
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.ordre("cat /commun/ferme", motif=REFUS)
    m.ordre("cp /commun/ferme volee", motif=REFUS)
    m.ordre("cat /commun/ouvert", motif=lu(A_PARTAGER))
    dire("fichier et dossier surprotégés")


def deuxieme(m):
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.autoriser("cat note-de-theo d/a", "d", f"{NOTE}\n?{NOTE}\n?", mot=THEO, qui="theo")
    for ordre in ("cat /home/lea/journal", "ls /home/lea/prive", "rm /home/lea/journal"):
        m.ordre(ordre, motif=REFUS)
    m.ordre("chmod 666 /home/lea/journal", motif="refusé.*\n|" + REFUS)
    m.ordre("chown theo /home/lea/journal", motif="refusé.*\n|" + REFUS)
    m.ordre("protect /home/lea/journal", motif="refusé : seul le propriétaire.*\n")
    m.sortir()
    dire("administrateur refusé")
    m.entrer("lea", LEA_NEUF)
    m.ordre("ls -l", motif=m.ligne("rw-------S", "lea", "lea", "journal") + m.ligne("rwx------S", "lea", "lea", "prive"))
    # Avec une durée : ce programme et cet objet seulement.
    m.autoriser("cat journal", "journal", lu(JOURNAL), choix=DUREE)
    m.ordre("cat journal", motif=lu(JOURNAL))
    m.ordre("cat journal", motif=lu(JOURNAL))
    m.autoriser("head journal", "journal", "abandonné\n", choix="n")
    m.autoriser("cat prive/nom-ajoute", "prive", "abandonné\n", choix="n")
    m.ordre("cat journal | wc -l", motif=FERME + r"0\n")
    m.autoriser("wc journal", "journal", r"\d+ 4 \d+ journal\n")
    dire("accord pour un seul programme, un seul objet")
    # Une copie reste surprotégée, jusqu'à ce que son propriétaire en décide.
    m.autoriser("cp journal copie", "journal", "")
    m.ordre("chmod 666 journal", motif="Chiffré : reste privé, .*\n")
    m.ordre("ls -l copie", motif=m.ligne("rw-------S", "lea", "lea", "copie"))
    m.proteger("unprotect", "copie", "Retirer la surprotection de", LEA_NEUF, r"copie n'est plus surprotégé\..*\n")
    m.ordre("ls -l copie", motif=m.ligne("rw-------", "lea", "lea", "copie"))
    m.ordre("cat copie", motif=lu(JOURNAL))
    m.ordre("rm copie")
    # Enregistré sous un autre nom, le texte reste surprotégé.
    m.vi_accorde("journal", "journal", "", "w! ailleurs")
    m.attendre(r"Saisir OUI")
    m.taper("OUI\n")
    m.attendre("fichier enregistré")
    m.taper(":q\n")
    m.attendre(r"nsh> _?\s*\Z")
    m.ordre("ls -l ailleurs", motif=m.ligne("rw-------S", "lea", "lea", "ailleurs"))
    m.ordre("rm ailleurs")
    dire("copie rendue partageable, texte jamais recopié en clair")
    # Verrouiller retire les accords.
    m.ordre("cat journal", motif=lu(JOURNAL))
    m.taper("clear\n")
    m.taper("lock\n")
    m.attendre(r"Session verrouillée\.\n\nMot de passe de lea :\s*\Z")
    m.taper(LEA_NEUF + "\n")
    m.invite("lea", "%")
    m.autoriser("cat journal", "journal", lu(JOURNAL))
    m.ordre("protect --duration", motif=".* 15 minutes.*\n")
    m.ordre("protect --duration 61", motif="durée refusée.*\n")
    m.ordre("protect --duration 0", ("Demander ton accord à chaque lancement \\? Mot de passe :", LEA_NEUF), motif="Un programme demande.*\n")
    m.autoriser("cat journal", "journal", lu(JOURNAL), minutes=0)
    m.ordre("protect --duration 1", ("Accords de 1 minute aux programmes \\? Mot de passe :", LEA_NEUF), motif=".* 1 minute,.*\n")
    m.autoriser("cat journal", "journal", lu(JOURNAL), choix=DUREE, minutes=1)
    m.ordre("cat journal", motif=lu(JOURNAL))
    time.sleep(75)
    m.autoriser("cat journal", "journal", "abandonné\n", choix="n", minutes=1)
    m.ordre("protect --duration default", ("Accords de 15 minutes aux programmes \\? Mot de passe :", LEA_NEUF), motif=".* 15 minutes.*\n")
    dire("accords retirés par le verrou, durée réglable")
    for langue, page, texte in (
        ("fr", "protect", "surprotéger un fichier ou un dossier"),
        ("fr", "unprotect", "rendre ordinaire la copie"),
        ("fr", "passwd", "changer un mot de passe"),
        ("en", "passwd", "change a password"),
        ("en", "protect", "overprotect a file or a directory"),
        ("en", "unprotect", "make the copy of an overprotected file"),
    ):
        m.ordre(f"export LANG={langue}")
        m.taper("clear\n")
        m.attendre(r"nsh> _?\s*\Z")
        m.taper(f"man {page}\n")
        m.attendre(texte)
        m.attendre(rf"man {page} 1/\d+")
        m.taper("q")
        m.attendre(r"nsh> _?\s*\Z")
    m.ordre("export LANG=fr")
    dire("manuels, français et anglais")
    m.sortir()
    m.entrer("theo", THEO)
    m.ordre("passwd lea", ("Mot de passe actuel de theo :", THEO), ("Mot de passe provisoire de lea :", LEA), ("Encore une fois :", LEA),
            motif="Mot de passe provisoire donné à lea.*\n.*\n")
    m.sortir()
    ancien = r"Ancien mot de passe, ou code de secours \(« perdu » si tu n'as ni l'un ni l'autre\) :"
    code = m.codes[-1]
    m.ordre("login lea", ("Mot de passe de lea :", LEA), (CHOISIR, DERNIER), ("Encore une fois :", DERNIER), (ancien, "pas le bon"),
            (r"Ce n'est pas le bon\. " + ancien, code.lower()), m.noter, motif=OUVERTS)
    m.autoriser("cat journal", "journal", lu(JOURNAL), mot=DERNIER)
    dire("mot de passe oublié : retrouvé avec le code de secours")
    q = r"Nouveau code de secours\. Mot de passe de lea :"
    m.ordre("passwd --recovery", (q, "faux mot"), motif="nom ou mot de passe faux\n")
    vieux = m.codes[-1]
    m.ordre("passwd --recovery", (q, DERNIER), m.noter, motif="Code de secours remplacé.*\n")
    m.sortir()
    m.ordre("login lea", ("Mot de passe de lea :", vieux.lower()), motif="nom ou mot de passe faux\n")
    dire("code de secours remplacé, l'ancien refusé")


def troisieme(m):
    """Ni mot de passe, ni code : tout est perdu, et rien ne passe à l'administrateur."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    m.entrer("theo", THEO)
    m.ordre("passwd lea", ("Mot de passe actuel de theo :", THEO), ("Mot de passe provisoire de lea :", LEA), ("Encore une fois :", LEA),
            motif="Mot de passe provisoire donné à lea.*\n.*\n")
    m.sortir()
    ancien = r"Ancien mot de passe, ou code de secours \(« perdu » si tu n'as ni l'un ni l'autre\) :"
    m.ordre("login lea", ("Mot de passe de lea :", LEA), (CHOISIR, LEA_NEUF), ("Encore une fois :", LEA_NEUF),
            lambda: m.repondre(ancien, "perdu"), lambda: m.repondre(r"Tes fichiers chiffrés seront perdus pour toujours\. Tape OUI pour repartir à neuf :", "OUI"), m.coffre, motif=OUVERTS)
    m.editer("neuf", DEDANS)
    m.ordre("cat neuf", motif=lu(DEDANS))
    # Aucune question : il n'y a plus de clé à donner.
    m.ordre("cat /home/lea/journal", motif=".*(accès refusé|fermé pour toujours).*\n(statut \\d+\n)?")
    m.ordre("unprotect /home/lea/journal", motif="erreur : original surprotégé : .*\n")
    dire("coffre abandonné : l'ancien contenu reste fermé")


def fouiller(cle, m):
    """Ce que voit celui qui prend la clé."""
    b = cle.read_bytes()
    if PARTAGE.encode() not in b:
        raise Echec("fichier partagé introuvable : la fouille ne prouve rien")
    # Avant d'être surprotégé, le fichier de lea était en clair : ses anciens blocs restent.
    for texte in (NOTE, AJOUT, "note-de-theo", "nom-ajoute", THEO, LEA, LEA_NEUF, DERNIER, *m.codes):
        if texte.encode() in b:
            raise Echec(f"en clair sur la clé : {texte}")
    for texte in (JOURNAL, DEDANS):
        print(f"  anciens blocs en clair de « {texte} » :", b.count(texte.encode()))
    journal = (m.d / "com1").read_text(errors="replace")
    if "Panique" in journal or "service fini" in journal:
        raise Echec("noyau ou service tombé")
    for texte in (NOTE, JOURNAL, DEDANS, AJOUT, *m.codes):
        if texte in journal:
            raise Echec("secret dans le journal")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for n, essai in enumerate((premier, deuxieme, troisieme), 1):
        m = Chiffre(cle, dossier / f"demarrage{n}", False, garder=True)
        try:
            essai(m)
            m.debrancher()
            fouiller(cle, m)
        except Echec as e:
            sys.exit(f"ECHEC démarrage {n} : {e}")
        finally:
            m.debrancher()
    print("OK")


if __name__ == "__main__":
    main()
