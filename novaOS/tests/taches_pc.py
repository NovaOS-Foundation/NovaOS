#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Tâches planifiées d'un PC sous QEMU : crontab, cron, et les droits de chaque compte.

Usage : taches_pc.py IMAGE_DE_CLE DOSSIER_NEUF commande|format|session|veille|comptes

« commande » suit les options et les messages de crontab, d'une seule session.
« format » vérifie ce que cron fait de chaque sorte de ligne.
« comptes » déroule CRON-01 à CRON-10 de docs/reconciliation-v0300/acceptation-serveur.md :
deux comptes ordinaires, un redémarrage, et des tâches sans personne de connecté.
« session » et « veille » essaient ce qu'une session change pour une tâche : dossier chiffré,
donnée surprotégée, fermeture, invite sans compte, commande sans fin.
L'image vient de `boot/novalogs/cle.py`. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from comptes_pc import CHOISIR, OUVERTS, THEO, dire
from fichiers_pc import Fichiers
from session_pc import TOUCHES, Echec

TOUCHES |= {"\\": ("alt_r", "8"), "\x04": ("ctrl", "d"), **{c: ("shift", *TOUCHES[c.lower()]) for c in "EJKRVXZ"}}
MOTS = {"theo": THEO, "lea": "tulipe jaune 5", "marc": "cheval noir 9"}
SORTIE = r"(?:.*\n)*"
USAGE = r"Usage:\n crontab \[options\] file\n" + SORTIE + r"Default operation is replace, per 1003\.2\n"
COPIE = r"Backup of {0}'s previous crontab saved to /home/{0}/\.cache/crontab/crontab\.bak\n"
NEUVE = "crontab: installing new crontab\n"
VIDE = r"no crontab for {} - using an empty one\n"


class Taches(Fichiers):
    def compte(self, nom):
        """Compte ordinaire créé par theo, avec un mot de passe provisoire."""
        self.ordre(f"useradd {nom}", (f"Mot de passe provisoire de {nom} :", "provisoire 1"), ("Encore une fois :", "provisoire 1"),
                   motif=rf"Compte {nom} créé\.\nSon mot de passe est provisoire : .*\n")

    def choisir(self, nom, chiffrer):
        mot = MOTS[nom]
        self.ordre(f"login {nom}", (f"Mot de passe de {nom} :", "provisoire 1"), (CHOISIR, mot), ("Encore une fois :", mot),
                   lambda: self.coffre(chiffrer), motif=OUVERTS)

    def ouvrir(self, nom):
        self.entrer(nom, MOTS[nom])
        self.invite(nom, "#" if nom == "theo" else "%")

    def premier_compte(self, chiffrer):
        self.attendre(r"^anonyme@novaos .*\n-> % _", 90)
        self.ouvrir_cle()
        p = r"Premier compte, administrateur\. Mot de passe de theo :"
        self.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), lambda: self.coffre(chiffrer), motif=r"Compte theo créé\.\n" + OUVERTS)
        self.invite("theo", "#")

    def saisir(self, commande, texte, motif=""):
        """Table tapée après « crontab - », jusqu'à Ctrl+D, à taper deux fois au milieu d'une ligne."""
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(f"{commande}\n")
        self.attendre(rf"nsh> {re.escape(commande)}\n_?\s*\Z")
        self.taper(texte + ("\x04" if texte.endswith("\n") else "\x04\x04"))
        return self.attendre(rf"^nsh> {re.escape(commande)}\n{re.escape(texte)}{motif}nsh> _?\s*\Z", 60)

    def modifier(self, frappes, avant="", apres=NEUVE, suite="", commande="crontab -e"):
        """« crontab -e » avec vi, puis ce qui s'affiche une fois l'éditeur fermé."""
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(f"{commande}\n")
        self.attendre(r"~\n(.*\n)*.* 1:1", 60)
        self.taper(frappes)
        return self.attendre(rf"^nsh> {re.escape(commande)}\n{avant}{apres}{suite or '(?=^nsh> _?\\s*\\Z)'}", 60)

    def journal(self, nom, motif, delai=100):
        """Attend un texte dans le journal cron du compte, relu en entier."""
        fin = time.monotonic() + delai
        while True:
            texte = self.ordre(f"cat /var/log/cron/{nom}", motif=SORTIE)[0]
            if trouve := re.search(motif, texte, re.M):
                return trouve
            if time.monotonic() > fin:
                raise Echec(f"absent du journal de {nom} : {motif}\n{texte}")
            time.sleep(4)

    def minute(self):
        """Minute affichée par l'invite."""
        return int(self.attendre(r"@novaos \[\d\d:(\d\d):\d\d\] .*\n-> . _?\s*\Z")[1])


def ligne(nom, quoi):
    return rf"^\w{{3}} [ \d]\d \d\d:\d\d:\d\d novaos CROND\[\d+\]: \({nom}\) {quoi}\n"


def passage(nom, commande, *sorties, code=None):
    """Lignes du journal pour un lancement complet, avec le même numéro du début à la fin."""
    return ligne(nom, rf"CMD \({re.escape(commande)}\)").replace(r"\d+", r"(?P<pid>\d+)", 1) + "".join(
        ligne(nom, q).replace(r"\d+", "(?P=pid)", 1) for q in
        [*(rf"CMDOUT \({s}\)" for s in sorties), *([rf"STATUS \({code}\)"] if code else []), rf"CMDEND \({re.escape(commande)}\)"])


def commande(m):
    """Options, contrôles et messages, comparés à ceux de crontab.c de cronie 1.7.1."""
    m.premier_compte(False)
    faute = "crontab: usage error: "
    for ordre, motif in (
        ("crontab -V", r"cronie 1\.7\.1\n"),
        ("crontab", faute + r"file name or - \(for stdin\) must be specified\n" + USAGE),
        ("crontab -T", faute + r"file name or - \(for stdin\) must be specified\n" + USAGE),
        ("crontab -l", "no crontab for theo\n"),
        ("crontab -r", "no crontab for theo\n"),
        ("crontab -lr", faute + "only one operation permitted\n" + USAGE),
        ("crontab -l -e", faute + "only one operation permitted\n" + USAGE),
        ("crontab -l x", faute + "no arguments permitted after this option\n" + USAGE),
        ("crontab a b", faute + "no arguments permitted after this option\n" + USAGE),
        ("crontab -z", r"crontab: invalid option -- 'z'\n" + faute + "unrecognized option\n" + USAGE),
        ("crontab --help", r"crontab: invalid option -- '-'\n" + faute + "unrecognized option\n" + USAGE),
        ("crontab -u", r"crontab: option requires an argument -- 'u'\n" + faute + "unrecognized option\n" + USAGE),
        ("crontab -u zoe -l", "crontab:  user `zoe' unknown\n"),
        ("crontab -T -u theo x", "cannot use -u with -n, -c or -T\n"),
        ("crontab -n", "crontab: NovaOS runs on one machine.*\n"),
        ("crontab -c", "crontab: NovaOS runs on one machine.*\n"),
        ("crontab -s -l", "Cannot obtain SELinux process context.*\n"),
        ("crontab absent", "absent: No such file or directory\n"),
        ("crontab /home", "invalid crontab file: '/home' is a directory\n"),
        ("crond", "crond: can't lock /run/crond.pid: .*\n"),
        ("crond -V", r"cronie 1\.7\.1\n"),
        ("crond -h", r"Usage:\n crond \[options\]\n" + SORTIE),
    ):
        m.ordre(ordre, motif=motif)
    dire("options et messages")
    # Une table fautive n'est jamais installée. La numérotation est celle de cronie.
    bonne = "# essai\nMAILTO=\n30 4 1,15 jan-mar mon echo bonjour\n"
    m.saisir("crontab -", "61 * * * * echo a\n", '"-":1: bad minute\nInvalid crontab file, can\'t install\\.\n')
    m.saisir("crontab -", "* * * * * echo a", '"-":1: premature EOF\nInvalid crontab file, can\'t install\\.\n')
    m.saisir("crontab -T -", "# x\n* * * * mardi echo a\n", '"-":2: bad day-of-week\nInvalid crontab file\\. Syntax issues were found\\.\n')
    m.saisir("crontab -T -", "*/90 * * * * echo a\n", "Warning: Step size 90 higher than possible maximum of 59\nNo syntax issues were found in the crontab file\\.\n")
    m.ordre("crontab -l", motif="no crontab for theo\n")
    m.saisir("crontab -", bonne)
    m.ordre("crontab -l", motif=re.escape(bonne))
    if m.formes("# essai") != [("#essai", (105, 155, 255), True)]:
        raise Echec(f"commentaire : {m.formes('# essai')}")
    m.ordre("export NO_COLOR=1")
    m.ordre("crontab -l", motif=re.escape(bonne))
    if m.formes("# essai") != [("#essai", (255, 255, 255), False)]:
        raise Echec(f"commentaire sans couleur : {m.formes('# essai')}")
    m.ordre("unset NO_COLOR")
    dire("tables tapées, vérifiées puis installées")
    # Éditeur : rien de changé, faute corrigée au second passage, abandon, éditeur refusé.
    m.modifier(":q\n", apres="crontab: no changes made to crontab\n")
    m.modifier("ix\x1b:wq\n", suite=r'"/home/theo/crontab\.\w{6}":\d: .*\nInvalid crontab file, can\'t install\.\nDo you want to retry the same edit\? \(Y/N\) _')
    m.taper("o\n")
    m.attendre(r"\(Y/N\) o\nEnter Y or N\nDo you want to retry the same edit\? \(Y/N\) _")
    m.taper("y\n")
    m.attendre(r"~\n(.*\n)*.* 1:1", 60)
    m.taper("x:wq\n")
    m.attendre(NEUVE + COPIE.format("theo") + r"nsh> _?\s*\Z", 60)
    m.ordre("crontab -l", motif=re.escape(bonne))
    m.modifier("iz\x1b:wq\n", suite=r"(.*\n)*Do you want to retry the same edit\? \(Y/N\) _")
    m.taper("n\n")
    reste = m.attendre(r"\(Y/N\) n\ncrontab: edits left in (/home/theo/crontab\.\w{6})\nnsh> _?\s*\Z")[1]
    m.ordre(f"cat {reste}", motif="z" + re.escape(bonne) + "\n?")
    m.ordre(f"rm {reste}")
    m.ordre("export EDITOR=absent")
    m.ordre("crontab -e", motif='commande inconnue\ncrontab: "absent" exited with status 127\n')
    m.ordre("unset EDITOR")
    m.ordre("ls")
    dire("crontab -e")
    # Fichier, copie de l'ancienne table, suppression confirmée.
    m.editer("t", "5 5 * * * echo de fichier")
    m.ordre("crontab t", motif=COPIE.format("theo"))
    m.ordre("cat .cache/crontab/crontab.bak", motif=re.escape(bonne) + "\n?")
    m.ordre("crontab -l", motif=r"5 5 \* \* \* echo de fichier\n")
    for reponse, motif in (("n", ""), ("y", COPIE.format("theo"))):
        m.taper("clear\n")
        m.attendre(r"^nsh> _?\s*\Z")
        m.taper("crontab -ri\n")
        m.attendre("crontab: really delete theo's crontab\\? _")
        m.taper(reponse + "\n")
        m.attendre(rf"crontab\? {reponse}\n{motif}nsh> _?\s*\Z")
    m.ordre("crontab -l", motif="no crontab for theo\n")
    dire("copie et suppression")


def format_(m):
    """Lignes d'une table, telles que cron les exécute."""
    m.premier_compte(False)
    m.editer("t", "x")
    # Format : entrée après %, variables, code de retour, dossier absent, ligne muette.
    m.ordre("touch a-retirer")
    m.ordre("mkdir d")
    minute = m.minute()
    apres = ",".join(str((minute + i) % 60) for i in range(2, 6))
    m.saisir("crontab -", "NOM=lune\nCRON_TZ=UTC\n"
             f"{apres} * * * * rm -i a-retirer%y%\n{apres} * * * * echo \"$NOM $USER $HOME\" 100\\%; pwd\n-{apres} * * * * absente\n"
             f"HOME=/home/theo/d\n{apres} * * * * pwd\nHOME=/nulle\n{apres} * * * * echo jamais\n")
    texte = m.journal("theo", r"(.*\n)*" + ligne("theo", r"CMD \(rm -i a-retirer\)") + r"(.*\n)*" + ligne("theo", r"CMDEND \(rm -i a-retirer\)"), 200)[0]
    for motif in (passage("theo", 'echo "$NOM $USER $HOME" 100%; pwd', "lune theo /home/theo 100%", "/home/theo"),
                  passage("theo", "pwd", "/home/theo/d"), ligne("theo", r"CMD \(echo jamais\)") + ligne("theo", "ERROR chdir failed"),
                  ligne("theo", r"CMDOUT \(commande inconnue\)") + ligne("theo", r"STATUS \(127\)") + "(?!.*CMDEND .absente)"):
        if not re.search(motif, texte, re.M):
            raise Echec(f"absent du journal : {motif}\n{texte}")
    m.ordre("ls", motif="d/?\nt\n")
    dire("entrée, variables, codes et dossiers")
    m.ordre("audit", motif=SORTIE + r".*table crontab installée  theo\n" + SORTIE)


def comptes(m):
    """Premier démarrage : CRON-01 à CRON-04."""
    m.premier_compte(False)
    m.compte("lea")
    m.compte("marc")
    m.ordre("groupadd projet", motif=r"Groupe projet créé\.\n")
    m.ordre("usermod -aG projet lea", motif=r"lea est dans le groupe projet\.\n")
    m.ordre("mkdir /commun/projet")
    m.ordre("usermod -aG projet theo", motif=r"theo est dans le groupe projet\.\n")
    m.sortir()
    m.ouvrir("theo")
    m.ordre("chgrp projet /commun/projet")
    m.ordre("chmod 770 /commun/projet")
    m.saisir("crontab -", "@reboot touch /commun/projet/demarre\n")
    m.sortir()
    for nom, voisin in (("lea", "marc"), ("marc", "lea")):
        m.choisir(nom, False)
        m.invite(nom, "%")
        m.editer("prive", f"prive de {nom}")
        # Deux tâches, dont la première échéance vient après leur modification.
        plus_tard = f"{(m.minute() + 4) % 60}-59,0-{m.minute()}" if m.minute() < 55 else "4-50"
        m.saisir("crontab -", f"{plus_tard} * * * * touch initiale\n{plus_tard} * * * * touch supprimee\n")
        garde = f"id; cat prive; cat /home/{voisin}/prive; touch /commun/projet/{nom}; touch modifiee"
        m.modifier(f"ddi* * * * * {garde}\n\x1b:wq\n", suite=COPIE.format(nom))
        m.modifier("jdd:wq\n", suite=COPIE.format(nom))
        m.ordre("crontab -l", motif=re.escape(f"* * * * * {garde}\n"))
        for option in ("-l", "-r", "-e", "prive"):
            m.ordre(f"crontab -u {voisin} {option}", motif="must be privileged to use -u\n")
        m.ordre(f"cat /var/log/cron/{voisin}", motif="(cat : |erreur : )?(accès refusé|introuvable)\n(statut \\d+\n)?")
        m.sortir()
        dire(f"tables de {nom}")


def reprise(m):
    """Second démarrage, sans connexion : CRON-05 à CRON-10."""
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    # L'invite reste vide et disponible pendant que les tâches passent.
    debut = time.monotonic()
    while time.monotonic() - debut < 130:
        time.sleep(5)
    m.invite("anonyme", "%")
    texte = m.ecran()
    if texte.count("anonyme@novaos") != 1:
        raise Echec(f"invite répétée :\n{texte}")
    m.ouvrir("theo")
    m.ordre("ls /commun/projet", motif="demarre\nlea\n")
    m.ordre("cat /var/log/cron/lea", motif="(cat : |erreur : )?accès refusé\n(statut \\d+\n)?")
    m.ordre("crontab -u lea -l", motif=r"\* \* \* \* \* id; cat prive; .*\n")
    m.ordre("usermod -L marc", motif=r"Compte marc suspendu\.\n")
    m.ordre("usermod -rG projet lea", motif=r"lea n'est plus dans le groupe projet\.\n")
    m.ordre("rm /commun/projet/lea")
    time.sleep(65)
    m.ordre("ls /commun/projet", motif="demarre\n")
    m.ordre("usermod -U marc", motif=r"Compte marc rétabli\.\n")
    m.ordre("audit", motif=SORTIE + ".*table crontab refusée  .*  par marc.*\n" + SORTIE + ".*table crontab lue  lea  par theo\n" + SORTIE)
    m.sortir()
    refus = "(cat : |erreur : )?accès refusé"
    for nom, voisin in (("lea", "marc"), ("marc", "lea")):
        m.ouvrir(nom)
        garde = f"id; cat prive; cat /home/{voisin}/prive; touch /commun/projet/{nom}; touch modifiee"
        groupes = "lea projet" if nom == "lea" else "marc"
        m.ordre("ls", motif="modifiee\nprive\n")
        m.ordre("crontab -l", motif=re.escape(f"* * * * * {garde}\n"))
        sorties = [f"compte={nom} administrateur=non groupes={groupes}", f"prive de {nom}", refus, r"statut \d+"]
        texte = m.journal(nom, SORTIE + r"\Z", 1)[0]
        if nom == "marc":
            sorties += [refus, r"statut \d+"]
            attendus = [passage(nom, garde, *sorties), ligne(nom, r"FAILED to authorize user \(account is suspended\)") + ligne(nom, rf"NOT RUN \({re.escape(garde)}\)")]
        else:
            retire = [f"compte={nom} administrateur=non groupes={nom}", *sorties[1:], refus, r"statut \d+"]
            attendus = [passage(nom, garde, *sorties), passage(nom, garde, *retire)]
        for motif in attendus:
            if not re.search(motif, texte, re.M):
                raise Echec(f"absent du journal : {motif}\n{texte}")
        if "touch initiale" in texte or "supprimee" in texte:
            raise Echec("tâche initiale ou supprimée lancée")
        m.sortir()
        dire(f"tâche de {nom} : identité, droits, refus et journal")


def session(m):
    """theo a un dossier chiffré, une donnée surprotégée, et des tâches pendant sa session."""
    m.premier_compte(True)
    m.editer("note", "note de theo")
    m.editer("coffret", "secret surprotege")
    m.ordre("protect coffret", (r"Surprotéger /home/theo/coffret \? Mot de passe :", THEO), motif=r"coffret est surprotégé .*\n")
    m.saisir("crontab -", "* * * * * cat note\n* * * * * cat coffret\n* * * * * crontab -r; useradd intrus; chown lea note; whoami\n")
    # Un accord donné dans la session ne vaut pas pour une tâche.
    m.ordre("cat coffret", lambda: m.repondre(r"Autoriser cat à ouvrir /home/theo/coffret \? .* non :", "é"), ("Mot de passe de theo :", THEO),
            motif="secret surprotege\n?")
    texte = m.journal("theo", r"(.*\n)*" + ligne("theo", r"CMDEND \(cat note\)"))[0]
    ferme = r".*surprotégé : accès non autorisé"
    for motif in (passage("theo", "cat note", "note de theo"), ligne("theo", rf"CMDOUT \({ferme}\)")):
        if not re.search(motif, texte, re.M):
            raise Echec(f"absent du journal : {motif}\n{texte}")
    if "secret surprotege" in texte:
        raise Echec("donnée surprotégée ouverte à une tâche")
    m.ordre("crontab -l", motif=r"(\* \* \* \* \* .*\n){3}")
    m.ordre("users", motif="theo  administrateur .*\n")
    dire("dossier chiffré ouvert avec sa session, surprotégé et comptes fermés")
    # La session et une tâche écrivent en même temps : aucune ne gêne l'autre.
    suite = "0 1 2 3 4 5 6 7 8 9"
    m.ordre("mkdir d")
    boucle = f"for n in {suite}; do touch d/$n; touch d/b$n; done; echo fini"
    m.saisir("crontab -", f"* * * * * {boucle}\n", COPIE.format("theo"))
    while time.time() % 60 > 5:
        time.sleep(0.5)
    for serie in "abc":
        m.ordre(f"for n in {suite}; do cp note {serie}$n; done")
    if not re.search(passage("theo", boucle, "fini"), m.journal("theo", SORTIE + ligne("theo", r"CMDOUT \(fini\)") + ".*CMDEND.*\n")[0], re.M):
        raise Echec("tâche gênée par la session")
    dire("session et tâche en même temps")


def veille(m):
    """Un dossier chiffré, et des tâches quand son propriétaire n'est pas connecté."""
    m.premier_compte(True)
    m.editer("note", "note de theo")
    # Comme cronie, la dernière ligne due part la première. Ici, chacune attend la précédente.
    # Personne de connecté : le dossier chiffré est fermé, et l'invite reste utilisable.
    m.ordre("mkdir /commun/libre")
    m.ordre("chmod 777 /commun/libre")
    m.saisir("crontab -", "HOME=/commun/libre\n* * * * * while true; do cd /; done\n* * * * * cat /home/theo/note\n* * * * * touch passee\n")
    m.sortir()
    time.sleep(62)
    m.taper("echo libre\n")
    m.attendre(r"-> % echo libre\nlibre\nanonyme@novaos .*\n-> % _?\s*\Z", 60)
    m.ouvrir("theo")
    texte = m.journal("theo", r"(.*\n)*" + ligne("theo", r"CMDEND \(cat /home/theo/note\)"))[0]
    m.ordre("ls /commun/libre", motif="passee\n")
    if not re.search(ligne("theo", r"CMD \(cat /home/theo/note\)") + ligne("theo", r"CMDOUT \((?!note de theo).*\)"), texte, re.M):
        raise Echec(f"dossier chiffré sans clé :\n{texte}")
    dire("dossier chiffré fermé sans son propriétaire")
    # La table d'un compte supprimé disparaît avec lui.
    m.compte("lea")
    m.taper("clear\n")
    m.saisir("crontab -u lea -", "* * * * * touch /commun/libre/lea\n")
    m.ordre("userdel lea", motif=r"Compte lea supprimé\.\n")
    time.sleep(62)
    m.ordre("ls /commun/libre", motif="passee\n")
    m.sortir()


def main():
    essais = {"commande": [commande], "format": [format_], "session": [session], "veille": [veille], "comptes": [comptes, reprise]}
    if len(sys.argv) != 4 or sys.argv[3] not in essais:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for essai in essais[sys.argv[3]]:
        m = Taches(cle, dossier / essai.__name__, False, garder=True)
        try:
            essai(m)
            serie = (m.d / "com1").read_text(errors="replace")
            if "Panique" in serie or any(s in serie for s in ("secret surprotege", "note de theo", "prive de")):
                raise Echec("noyau tombé, ou contenu privé dans le journal du démarrage")
        except Echec as e:
            sys.exit(f"ECHEC {essai.__name__} : {e}")
        finally:
            m.debrancher()
    print("OK")


if __name__ == "__main__":
    main()
