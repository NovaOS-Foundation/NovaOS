#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Codes à 6 chiffres des comptes d'un PC sous QEMU.

Usage : totp_pc.py IMAGE_DE_CLE DOSSIER_NEUF connexion|force|retour

« connexion » : inscrire une application, se connecter, rouvrir l'écran, code déjà servi, heure
du PC changée, téléphone perdu, retrait, puis un redémarrage.
« force » : codes exigés par un administrateur, passage d'une méthode à l'autre.
« retour » : l'essai sur PC du 28 décembre 2026. Une clé reste branchée pendant qu'un second
compte abandonne dix inscriptions, puis réussit avec un téléphone en avance ; la première
personne revient. Une seconde clé, branchée en trop, remplace la première quand elle part.
L'application est calculée ici (RFC 6238). Le QR code affiché reste dans `qr.ppm`.
L'image vient de `boot/novalogs/cle.py`. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import base64
import hashlib
import hmac
import shutil
import sys
import time
from pathlib import Path

from cle_fido import Cle
from comptes_pc import CHOISIR, OUVERTS, THEO, dire
from fido_pc import LEA, VERROU, Jeu
from session_pc import Echec

CODE = r"Code à 6 chiffres de ton application"
SECOURS = CODE + r", ou Entrée si tu ne l'as plus \(code de secours\) :"
QR = r"Scanne ce QR code, ou tape ((?:[A-Z2-7]{4} ){8}) Code affiché :"
SUIVANT = r"L'heure du PC est à vérifier\. Quand le code change, donne le nouveau :"
REFUSE = r"Code refusé\. "
POSES = r"Un code de ton application est maintenant demandé à chaque connexion\.\n"


class Application:
    def __init__(self, secret):
        self.secret, self.servi, self.decalage = base64.b32decode(secret.replace(" ", "")), 0, 0

    def calculer(self, pas):
        h = hmac.new(self.secret, pas.to_bytes(8, "big"), hashlib.sha1).digest()
        o = h[19] & 15
        return f"{(int.from_bytes(h[o:o + 4], 'big') & 0x7FFFFFFF) % 10**6:06d}"

    def code(self):
        """Code affiché maintenant, une fois celui d'avant remplacé."""
        while (pas := int(time.time() + self.decalage) // 30) <= self.servi:
            time.sleep(0.2)
        self.servi = pas
        return self.calculer(pas)

    def faux(self):
        """Code d'aucune heure proche : il ne passe pas pour une horloge déréglée."""
        pas = int(time.time() + self.decalage) // 30
        justes = {self.calculer(p) for p in range(pas - 3600, pas + 3601)}
        return next(c for c in (f"{n:06d}" for n in range(10**6)) if c not in justes)


class Poste(Jeu):
    qr = False
    secrets = []

    def ecran(self):
        e = super().ecran()
        # Le QR code occupe la droite de l'écran, hors de la grille de la session.
        return "\n".join(ligne[:160].rstrip() for ligne in e.split("\n")) if self.qr else e

    def inscrire(self, question=QR):
        self.qr = True
        texte = self.attendre(rf"\nSaisie protégée par NovaOS : .*\n(?:.*\n)*{question} _?\s*\Z", 60)[1].strip()
        shutil.copyfile(self.d / "ecran.ppm", self.d / "qr.ppm")
        self.secrets += [texte, texte.replace(" ", "")]
        app = Application(texte)
        # Code d'une autre application : le même secret est redemandé.
        self.repondre(question, app.faux())
        if self.attendre(rf"{REFUSE}{QR} _?\s*\Z", 30)[1].strip() != texte:
            raise Echec("secret changé en cours de route")
        self.repondre(REFUSE + QR, app.code())
        return app

    def retire(self):
        """Ni QR code, ni secret, une fois la commande finie."""
        self.qr = False
        e = self.ecran()
        if "\ufffd" in e or any(s in e for s in self.secrets):
            raise Echec("secret encore à l'écran")

    def donner(self, compte, mot, *codes, question=SECOURS):
        """Connexion avec un code. Un couple donne d'abord l'avis attendu."""
        self.lancer(f"login {compte}")
        self.secret(f"Mot de passe de {compte} :", mot)
        for avis, code in codes:
            self.repondre(avis + question, code)
        self.fini(f"login {compte}", OUVERTS)


def connexion(m):
    m.premier_compte()
    m.editer("note", "note de theo")
    m.ordre("totp", motif=r"Pas de codes à 6 chiffres\. .*\n")
    m.ordre("totp --remove", motif="ce compte n'utilise pas de codes à 6 chiffres\n")
    # Abandon : rien ne change, et le secret montré ne sert plus.
    ligne, confirmer = "totp --add", r"Codes à 6 chiffres\. Mot de passe de theo :"
    m.lancer(ligne)
    m.secret(confirmer, THEO)
    m.qr = True
    m.attendre(rf"{QR} _?\s*\Z")
    m.touche("esc")
    m.fini(ligne, "abandonné\n")
    m.retire()
    m.ordre("totp", motif=r"Pas de codes à 6 chiffres\. .*\n")
    m.lancer(ligne)
    m.secret(confirmer, THEO)
    app = m.inscrire()
    m.fini(ligne, POSES)
    m.retire()
    m.ordre("totp", motif=r"Un code à 6 chiffres est demandé à chaque connexion\.\n")
    dire("application inscrite")
    # Verrou : mot de passe, puis code. Un code déjà donné ne ressert pas.
    m.touche("meta_l", "l")
    m.deverrouiller()
    m.attendre(rf"{VERROU}{CODE} :\s*\Z", 30)
    m.taper(app.calculer(app.servi) + "\n")
    m.attendre(rf"{VERROU}Code déjà servi, attends le suivant\. {CODE} :\s*\Z", 30)
    m.taper(app.code() + "\n")
    m.ouvert()
    m.ordre("cat note", motif="note de theo\n?")
    m.sortir()
    dire("écran rouvert avec un code neuf")
    m.donner("theo", THEO, ("", app.faux()), (r"Code refusé\. ", app.calculer(app.servi)), (r"Code déjà servi, attends le suivant\. ", app.code()))
    m.invite("theo", "#")
    m.ordre("cat note", motif="note de theo\n?")
    m.sortir()
    dire("connexion avec un code")
    # L'horloge du PC et celle du téléphone s'éloignent d'une heure.
    app.decalage = 3600
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.repondre(SECOURS, app.code())
    m.repondre(SUIVANT, app.code())
    m.fini("login theo", OUVERTS)
    m.sortir()
    m.donner("theo", THEO, ("", app.code()))
    m.sortir()
    dire("heure changée, puis un seul code")
    # Téléphone perdu : code de secours, remplacé aussitôt.
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.repondre(SECOURS, "")
    m.secret("Code de secours :", m.codes[-1].lower())
    m.noter()
    m.fini("login theo", OUVERTS)
    m.sortir()
    dire("téléphone perdu : ouvert avec le code de secours")
    Poste.suite = app


def reprise(m):
    app = Poste.suite
    m.attendre(r"^anonyme@novaos .*\n-> % _", 90)
    m.ouvrir_cle()
    m.donner("theo", THEO, ("", app.code()))
    m.invite("theo", "#")
    m.ordre("cat note", motif="note de theo\n?")
    m.lancer("totp --remove")
    m.secret(r"Ne plus demander de code à 6 chiffres\. Mot de passe de theo :", THEO)
    m.repondre(SECOURS, app.code())
    m.fini("totp --remove", r"Plus aucun code à 6 chiffres n'est demandé\.\n")
    m.ordre("audit", motif=r"(.*\n)*.*codes à 6 chiffres ajoutés  theo\n(.*\n)*.*codes à 6 chiffres retirés  theo\n(.*\n)*")
    m.sortir()
    m.entrer("theo", THEO)
    m.ordre("cat note", motif="note de theo\n?")
    dire("codes retrouvés après un redémarrage, puis retirés")


def force(m):
    exigee = r"Exigé par un administrateur\. " + QR
    m.premier_compte()
    ligne = "useradd lea --force totp"
    m.ordre(ligne, ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"), motif=r"Compte lea créé\.\n(.*\n)+")
    m.ordre("users", motif="theo .*\nlea  utilisateur  groupes : lea  exigé : totp\n")
    m.sortir()
    # Première connexion : mot de passe personnel, application, puis dossier chiffré.
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", "provisoire 1")
    m.secret(CHOISIR, LEA)
    m.secret("Encore une fois :", LEA)
    m.repondre(r"Chiffrer ton dossier personnel \? .* \[O/n\]", "")
    m.qr = True
    lea = m.inscrire(exigee)
    m.noter()
    m.fini("login lea", OUVERTS)
    m.retire()
    m.invite("lea", "%")
    m.editer("intime", "note de lea")
    m.ordre("totp --remove", motif="un administrateur exige cette méthode.*\n")
    m.sortir()
    m.donner("lea", LEA, ("", lea.code()))
    m.ordre("cat intime", motif="note de lea\n?")
    m.sortir()
    dire("codes exigés à la création")
    # De l'un à l'autre : une clé remplace les codes, et l'exigence suit.
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.ordre("usermod --force yubikey lea", motif="lea devra utiliser la méthode yubikey.*\n")
    m.sortir()
    sienne = Cle()
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    m.repondre(SECOURS, lea.code())
    m.demande(r"Un administrateur exige une clé de sécurité\. Branche la clé à inscrire :")
    m.brancher(sienne)
    m.noter()
    m.fini("login lea", OUVERTS)
    m.ordre("totp", motif=r"Pas de codes à 6 chiffres\. .*\n")
    m.ordre("cat intime", motif="note de lea\n?")
    m.sortir()
    m.connecter("lea", LEA)
    m.sortir()
    dire("clé exigée à la place des codes")
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.ordre("usermod --force totp lea", motif="lea devra utiliser la méthode totp.*\n")
    m.sortir()
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    m.qr = True
    lea = m.inscrire(exigee)
    m.noter()
    m.fini("login lea", OUVERTS)
    m.retire()
    m.ordre("cat intime", motif="note de lea\n?")
    m.ordre("fido", motif=r"Aucune clé de sécurité\. .*\n")
    m.retirer()
    m.sortir()
    m.donner("lea", LEA, ("", lea.code()))
    m.sortir()
    dire("codes exigés à la place de la clé")
    # Téléphone perdu, et le code de secours aussi : un administrateur libère le compte.
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.ordre("usermod --force none lea", (r"Ne plus rien exiger de lea\. Mot de passe de theo :", THEO), motif="lea peut de nouveau.*\n")
    m.lancer("totp --release lea")
    m.secret(r"Retirer les clés et les codes de lea\. Mot de passe de theo :", THEO)
    m.fini("totp --release lea", r"lea n'a plus ni clé de sécurité, ni codes à 6 chiffres\.\n.*\n")
    m.sortir()
    m.entrer("lea", LEA)
    m.invite("lea", "%")
    m.ordre("cat intime", motif="note de lea\n?")
    dire("compte libéré par un administrateur")


def retour(m):
    exigee = r"Exigé par un administrateur\. " + QR
    bureau, tiroir = Cle(), Cle()
    m.premier_compte()
    m.ajouter("bureau", bureau)
    m.ajouter("tiroir", tiroir, preuve=bureau)
    m.ordre("useradd lea --force totp", ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"), motif=r"Compte lea créé\.\n(.*\n)+")
    m.sortir()
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", "provisoire 1")
    m.secret(CHOISIR, LEA)
    m.secret("Encore une fois :", LEA)
    m.repondre(r"Chiffrer ton dossier personnel \? .* \[O/n\]", "")
    for tour in range(11):
        if tour:
            m.lancer("login lea")
            m.secret("Mot de passe de lea :", LEA)
        m.qr = True
        texte = m.attendre(rf"\nSaisie protégée par NovaOS : .*\n(?:.*\n)*{exigee} _?\s*\Z", 60)[1].strip()
        m.secrets += [texte, texte.replace(" ", "")]
        if tour < 10:
            m.touche("esc")
            m.fini("login lea", "abandonné\n")
            m.retire()
    dire("dix inscriptions abandonnées")
    lea = Application(texte)
    lea.decalage = 600
    m.repondre(exigee, lea.code())
    # Un code passe sans être tapé.
    lea.code()
    m.repondre(SUIVANT, lea.code())
    m.noter()
    m.fini("login lea", OUVERTS)
    m.retire()
    m.sortir()
    dire("téléphone en avance de dix minutes, un code sauté")
    for _ in range(3):
        m.connecter()
        m.invite("theo", "#")
        m.sortir()
    dire("retour de theo, clé jamais débranchée")
    m.brancher(bureau, 2)
    time.sleep(3)
    m.retirer()
    m.connecter()
    m.sortir()
    dire("la seconde clé remplace la première")


def main():
    essais = {"connexion": [connexion, reprise], "force": [force], "retour": [retour]}
    if len(sys.argv) != 4 or sys.argv[3] not in essais:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for essai in essais[sys.argv[3]]:
        m = Poste(cle, dossier / essai.__name__, False, garder=True)
        try:
            essai(m)
            serie, octets = (m.d / "com1").read_text(errors="replace"), cle.read_bytes()
            bruts = [base64.b32decode(s) for s in Poste.secrets if " " not in s]
            if any(s in octets for s in bruts):
                raise Echec("secret de l'application sur la clé")
            for mot in (THEO, LEA, "note de theo", "note de lea", *Poste.codes, *Poste.secrets):
                if mot in serie or mot.encode() in octets:
                    raise Echec("secret hors de la saisie, ou fichier en clair sur la clé")
            if "Panique" in serie or "service fini" in serie:
                raise Echec("service ou noyau tombé")
        except Echec as e:
            sys.exit(f"ECHEC {essai.__name__} : {e}")
        finally:
            m.debrancher()
    print("OK")


if __name__ == "__main__":
    main()
