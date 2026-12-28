#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Clés de sécurité des comptes d'un PC sous QEMU : inscription, verrou, perte et clés qui mentent.

Usage : fido_pc.py IMAGE_DE_CLE DOSSIER_NEUF session|perte|force|fausses

« session » : inscrire deux clés, retirer celle de la session, rouvrir l'écran, changer de clé.
« perte » : clé d'un autre, clé perdue, code de secours, retrait par son propriétaire ou par
un administrateur, puis un redémarrage.
« force » : clé exigée par un administrateur, à la création du compte ou après coup.
« fausses » : clés sans FIDO2, à code, muettes, qui signent faux ou parlent de travers.
Les clés sont simulées par `cle_fido.py`. Il faut le paquet Python « cryptography ».
L'image vient de `boot/novalogs/cle.py`. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from cle_fido import Cle, Fido
from comptes_pc import CHOISIR, OUVERTS, THEO, dire
from fichiers_pc import Fichiers
from session_pc import Echec

LEA = "tulipe jaune 5"
TEMOIN = r"\nSaisie protégée par NovaOS : .*\n(.*\n)*"
VERROU = r"Session verrouillée\.\n\n"
PERDUE = r", ou Entrée si tu l'as perdue \(code de secours\) :"
BRANCHER = "Branche ou rebranche ta clé de sécurité" + PERDUE
RETIRER = "Retire-la, puis branche la tienne" + PERDUE
TOUCHER = r"Touche ta clé de sécurité quand elle clignote\. Échap : abandonner\."
INSCRITE = r"Clé {} inscrite\. La retirer du PC verrouille l'écran\.\n"


class Jeu(Fichiers):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for n in (1, 2):
            self.qmp("chardev-add", id=f"prise{n}", backend={"type": "socket", "data": {
                "addr": {"type": "unix", "data": {"path": str(self.d / f"p{n}")}}, "server": True, "wait": False}})
            self.qmp("device_add", driver="usb-redir", id=f"redir{n}", chardev=f"prise{n}", bus="xhci.0")
        self.cles = {}

    def brancher(self, cle, prise=1):
        self.retirer(prise)
        cle.brancher(self.d / f"p{prise}")
        self.cles[prise] = cle

    def retirer(self, prise=1):
        if cle := self.cles.pop(prise, None):
            cle.retirer()
            time.sleep(0.5)

    def demande(self, motif, delai=30):
        """Question posée par le noyau, sans secret."""
        return self.attendre(rf"{TEMOIN}{motif}[ _]*\s*\Z", delai)

    def lancer(self, ligne):
        if self.nommer(ligne):
            return
        # Le mot d'abord : une touche tapée pendant que l'écran s'efface est perdue.
        self.taper("clear")
        self.attendre(r"^nsh> clear_?\s*\Z")
        self.taper("\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(ligne + "\n")

    def fini(self, ligne, motif):
        if any(code in self.ecran() for code in self.codes):
            raise Echec("code de secours encore à l'écran")
        if ligne.startswith("login "):
            return self.issue(motif)
        return self.attendre(rf"^nsh> {re.escape(ligne)}\n{motif}(?=^nsh> _?\s*\Z)", 60)

    def premier_compte(self):
        self.accueil()
        self.ouvrir_cle()
        p = r"Premier compte, administrateur\. Mot de passe de theo :"
        self.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), self.coffre, motif=r"Compte theo créé\.\n" + OUVERTS)
        self.invite("theo", "#")

    def ajouter(self, nom, cle, preuve=None, compte="theo", mot=THEO):
        """« fido --add ». Avec `preuve`, une clé déjà inscrite et branchée est touchée d'abord."""
        ligne = f"fido --add {nom}"
        self.lancer(ligne)
        self.secret(rf"Nouvelle clé de sécurité\. Mot de passe de {compte} :", mot)
        if preuve:
            self.demande(r"C'est bien toi\. Retire cette clé, puis branche celle à inscrire :")
            self.retirer()
            time.sleep(1)
        else:
            self.demande("Branche la clé à inscrire :")
        self.brancher(cle)
        if not preuve:
            self.noter()
        self.fini(ligne, INSCRITE.format(nom))

    def connecter(self, compte="theo", mot=THEO, motif=OUVERTS):
        """La clé est déjà branchée, et son doigt la touche."""
        self.entrer(compte, mot, motif)

    def deverrouiller(self, mot=THEO, compte="theo"):
        self.attendre(rf"{VERROU}(.*\. )?Mot de passe de {compte} :\s*\Z")
        self.taper(mot + "\n")

    def ouvert(self):
        self.attendre(r"^nsh> .*\n(.*\n)*nsh> _?\s*\Z|\A.*\n(.*\n)*nsh> _?\s*\Z", 30)
        if "verrouillée" in self.ecran():
            raise Echec("écran encore masqué")


def session(m):
    bureau, tiroir = Cle(), Cle()
    m.premier_compte()
    m.editer("note", "note de theo")
    m.ordre("fido", motif=r"Aucune clé de sécurité\. .*\n")
    m.ordre("fido --remove x", motif="aucune clé de sécurité de ce nom.*\n")
    m.ajouter("bureau", bureau)
    m.ordre("fido", motif="bureau\nUne seule clé : .*\n")
    dire("première clé inscrite")
    # La clé retirée masque l'écran, sans autre geste.
    debut = time.monotonic()
    m.cles.pop(1).retirer()
    while "COMPTES cle de securite retiree" not in (m.d / "com1").read_text(errors="replace"):
        if time.monotonic() > debut + 5:
            raise Echec("clé retirée, session ouverte")
        time.sleep(0.02)
    dire(f"écran masqué {time.monotonic() - debut:.2f} s après le retrait")
    m.attendre(rf"\ANovaOS.*\n\n{VERROU}Mot de passe de theo :\s*\Z", 5)
    # Rebranchée : ni elle, ni une autre, n'ouvre rien sans le mot de passe.
    m.brancher(bureau)
    time.sleep(3)
    touchers = bureau.touchers
    m.deverrouiller("mauvais mot")
    m.attendre(rf"{VERROU}Mot de passe faux\. Mot de passe de theo :\s*\Z", 30)
    if bureau.touchers != touchers:
        raise Echec("clé sollicitée avant le bon mot de passe")
    m.retirer()
    # Mot de passe seul : refusé, faute de clé. Échap revient au mot de passe.
    m.deverrouiller()
    m.attendre(rf"{VERROU}Branche ou rebranche ta clé de sécurité :\s*\Z", 30)
    m.taper("\n")
    time.sleep(1)
    m.attendre(rf"{VERROU}Branche ou rebranche ta clé de sécurité :\s*\Z")
    m.touche("esc")
    m.attendre(rf"{VERROU}Seconde preuve non donnée\. Mot de passe de theo :\s*\Z")
    # Une autre clé est refusée, puis la bonne ouvre.
    m.deverrouiller()
    m.attendre(rf"{VERROU}Branche ou rebranche ta clé de sécurité :\s*\Z", 30)
    m.brancher(tiroir)
    m.attendre(rf"{VERROU}Clé non inscrite pour ce compte\. Retire-la, puis branche la tienne :\s*\Z", 30)
    bureau.doigt = 3
    m.brancher(bureau)
    m.attendre(rf"{VERROU}{TOUCHER}\s*\Z", 30)
    m.ouvert()
    bureau.doigt = 0.6
    m.ordre("cat note", motif="note de theo\n?")
    dire("mot de passe et clé pour rouvrir l'écran")
    # Windows+L, clé en place : les deux preuves aussi.
    touchers = bureau.touchers
    m.touche("meta_l", "l")
    m.deverrouiller()
    m.ouvert()
    if bureau.touchers != touchers + 1:
        raise Echec("écran rouvert sans toucher")
    # Seconde clé : la première prouve, puis elles s'échangent sans masquer l'écran.
    m.ajouter("tiroir", tiroir, preuve=bureau)
    m.ordre("fido", motif="bureau\ntiroir\n")
    dire("seconde clé inscrite")
    # Une clé déjà inscrite ne l'est pas deux fois. Abandon : la session reste tenue.
    m.lancer("fido --add encore")
    m.secret(r"Nouvelle clé de sécurité\. Mot de passe de theo :", THEO)
    m.demande(r"C'est bien toi\. Retire cette clé, puis branche celle à inscrire :")
    m.brancher(bureau)
    m.demande(r"Clé déjà inscrite\. Retire cette clé, puis branche celle à inscrire :")
    m.touche("esc")
    m.attendre(rf"{VERROU}Mot de passe de theo :\s*\Z")
    m.deverrouiller()
    m.ouvert()
    dire("échange abandonné : écran masqué")
    # Une seconde clé branchée à côté ne remplace pas celle de la session.
    m.brancher(tiroir, 2)
    m.retirer(1)
    m.attendre(rf"{VERROU}Mot de passe de theo :\s*\Z", 5)
    m.retirer(2)
    m.deverrouiller()
    m.attendre(rf"{VERROU}Branche ou rebranche ta clé de sécurité :\s*\Z", 30)
    m.brancher(tiroir)
    m.ouvert()
    m.sortir()
    # Sans session, la retirer ne masque rien.
    m.retirer()
    time.sleep(1)
    m.accueil()
    m.brancher(tiroir)
    m.connecter()
    m.invite("theo", "#")
    m.ordre("cat note", motif="note de theo\n?")
    m.ordre("audit", motif=r"(.*\n)*.*clé de sécurité ajoutée  theo.*\n(.*\n)*.*session verrouillée  theo\n(.*\n)*")
    dire("connexion avec la seconde clé")
    for cle in (bureau, tiroir):
        if cle.fautes:
            raise Echec(f"clavier ou carte à puce de la clé ouverts : {cle.fautes}")


def perte(m):
    m.jeu = {n: Cle() for n in ("bureau", "tiroir", "lea")}
    bureau, tiroir, lea = m.jeu.values()
    m.premier_compte()
    m.editer("note", "note de theo")
    m.ajouter("bureau", bureau)
    m.ajouter("tiroir", tiroir, preuve=bureau)
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"),
            motif=r"Compte lea créé\.\n.*\n")
    m.sortir()
    m.ordre("login lea", ("Mot de passe de lea :", "provisoire 1"), (CHOISIR, LEA), ("Encore une fois :", LEA), m.coffre, motif=OUVERTS)
    m.invite("lea", "%")
    m.editer("intime", "note de lea")
    m.retirer()
    m.ajouter("lea", lea, compte="lea", mot=LEA)
    m.ordre("fido --release theo", motif="réservé à un administrateur\n")
    code_lea = m.codes[-1]
    m.sortir()
    # La clé de lea n'ouvre pas le compte de theo.
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(r"Clé non inscrite pour ce compte\. " + RETIRER)
    m.touche("esc")
    m.fini("login theo", "abandonné\n")
    m.retirer()
    dire("clé d'un autre refusée")
    # Clé perdue : mot de passe et code de secours, qui n'a servi à rien d'autre.
    code = m.codes[1]
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(BRANCHER)
    m.taper("\n")
    m.secret("Code de secours :", "aaaa-" * 6 + "aaaa")
    m.fini("login theo", "nom ou mot de passe faux\n")
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(BRANCHER)
    m.taper("\n")
    m.secret("Code de secours :", code.lower())
    # Il ne sert qu'une fois : un autre le remplace aussitôt.
    m.noter()
    m.fini("login theo", OUVERTS)
    m.invite("theo", "#")
    m.ordre("cat note", motif="note de theo\n?")
    dire("clé perdue : ouvert avec le code")
    # La clé perdue est retirée du compte, avec l'autre.
    m.brancher(tiroir)
    m.lancer("fido --remove bureau")
    m.secret(r"Retirer la clé bureau\. Mot de passe de theo :", THEO)
    m.fini("fido --remove bureau", r"Clé bureau retirée du compte\.\n")
    m.ordre("fido", motif="tiroir\nUne seule clé : .*\n")
    # Un administrateur retire la clé perdue de lea.
    m.lancer("fido --release lea")
    m.secret(r"Retirer les clés et les codes de lea\. Mot de passe de theo :", THEO)
    m.fini("fido --release lea", r"lea n'a plus ni clé de sécurité, ni codes à 6 chiffres\.\n.*\n")
    m.sortir()
    m.lancer("login theo")
    m.brancher(bureau)
    m.secret("Mot de passe de theo :", THEO)
    m.demande(r"Clé non inscrite pour ce compte\. " + RETIRER)
    m.touche("esc")
    m.fini("login theo", "abandonné\n")
    dire("clé retirée du compte : refusée")
    m.code_lea = code_lea
    Jeu.suite = m


def reprise(m):
    """Redémarrage : les clés sont retrouvées, lea rouvre ses fichiers sans la sienne."""
    avant = Jeu.suite
    m.accueil()
    m.ouvrir_cle()
    m.brancher(avant.jeu["tiroir"])
    m.connecter()
    m.invite("theo", "#")
    m.ordre("cat note", motif="note de theo\n?")
    m.ordre("audit", motif=r"(.*\n)*.*connexion avec le mot de passe et le code de secours  theo\n(.*\n)*.*clé de sécurité retirée  theo.*\n"
            r"(.*\n)*.*clés et codes retirés par un administrateur  lea  par theo\n(.*\n)*")
    # Dernière clé retirée : le mot de passe suffit de nouveau, un code neuf est donné.
    m.lancer("fido --remove tiroir")
    m.secret(r"Retirer la clé tiroir\. Mot de passe de theo :", THEO)
    m.noter()
    m.fini("fido --remove tiroir", r"Clé tiroir retirée du compte\.\n")
    m.retirer()
    time.sleep(1)
    m.ordre("fido", motif=r"Aucune clé de sécurité\. .*\n")
    m.sortir()
    m.entrer("theo", THEO)
    m.ordre("cat note", motif="note de theo\n?")
    m.sortir()
    dire("dernière clé retirée")
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    # Le mot de passe vient d'être donné : le code suffit avec lui, et un neuf le remplace.
    m.secret(r"Ancien mot de passe, ou code de secours \(.*\) :", avant.code_lea.lower())
    m.noter()
    m.fini("login lea", OUVERTS)
    m.invite("lea", "%")
    m.ordre("cat intime", motif="note de lea\n?")
    m.sortir()
    m.entrer("lea", LEA)
    dire("fichiers rouverts après le retrait par un administrateur")


def force(m):
    """Méthode exigée par un administrateur, à la création puis après coup."""
    sienne, lea = Cle(), Cle()
    exigee = r"Un administrateur exige une clé de sécurité\. Branche la clé à inscrire :"
    m.accueil()
    m.ouvrir_cle()
    p = r"Premier compte, administrateur\. Mot de passe de theo :"
    m.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), m.coffre, motif=OUVERTS)
    m.ordre("usermod --force yubikey theo", motif="theo devra utiliser la méthode yubikey.*\n")
    m.sortir()
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(exigee)
    m.brancher(sienne)
    m.noter()
    m.fini("login theo", OUVERTS)
    m.invite("theo", "#")
    m.ordre("fido", motif="yubikey\nUne seule clé : .*\n")
    m.retirer()
    m.brancher(sienne)
    m.deverrouiller()
    m.ouvert()
    dire("clé exigée de l'administrateur, inscrite à sa connexion")
    # lea entre d'abord avec un simple mot de passe.
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"),
            motif=r"Compte lea créé\.\n.*\n")
    m.sortir()
    m.ordre("login lea", ("Mot de passe de lea :", "provisoire 1"), (CHOISIR, LEA), ("Encore une fois :", LEA), m.coffre, motif=OUVERTS)
    m.invite("lea", "%")
    m.editer("intime", "note de lea")
    m.ordre("usermod --force none lea", motif="réservé à un administrateur\n")
    m.sortir()
    m.connecter()
    m.invite("theo", "#")
    m.ordre("usermod --force carte lea", motif="(.*\n)*.*usermod.*\n")
    m.ordre("usermod --force yubikey lea", motif="lea devra utiliser la méthode yubikey.*\n")
    m.ordre("users", motif="theo  administrateur  groupes : theo  exigé : yubikey\nlea  utilisateur  groupes : lea  exigé : yubikey\n")
    m.sortir()
    m.retirer()
    # À sa connexion suivante, son mot de passe ne suffit plus. Abandonner ne l'ouvre pas.
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    m.demande(exigee)
    m.touche("esc")
    m.fini("login lea", "abandonné\n")
    m.accueil()
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    m.demande(exigee)
    m.brancher(lea)
    m.noter()
    m.fini("login lea", OUVERTS)
    m.invite("lea", "%")
    m.ordre("cat intime", motif="note de lea\n?")
    m.ordre("fido --remove yubikey", motif="un administrateur exige cette méthode.*\n")
    m.sortir()
    m.connecter("lea", LEA)
    m.sortir()
    dire("méthode exigée après coup, inscrite à la connexion suivante")
    m.brancher(sienne)
    m.connecter()
    m.invite("theo", "#")
    m.ordre("usermod --force none lea", (r"Ne plus rien exiger de lea\. Mot de passe de theo :", THEO), motif="lea peut de nouveau.*\n")
    m.ordre("users", motif="theo .*\nlea  utilisateur  groupes : lea\n")
    m.ordre("audit", motif=r"(.*\n)*.*méthode de connexion exigée  lea  par theo\n(.*\n)*.*méthode de connexion plus exigée  lea  par theo\n")
    m.sortir()
    m.brancher(lea)
    m.connecter("lea", LEA)
    m.invite("lea", "%")
    m.lancer("fido --remove yubikey")
    m.secret(r"Retirer la clé yubikey\. Mot de passe de lea :", LEA)
    m.noter()
    m.fini("fido --remove yubikey", r"Clé yubikey retirée du compte\.\n")
    dire("obligation levée")


def fausses(m):
    bonne = Cle()
    m.premier_compte()
    # Aucune de celles-ci ne s'inscrit, et le compte garde son mot de passe seul.
    ligne, question = "fido --add x", r"Nouvelle clé de sécurité\. Mot de passe de theo :"
    for cle, motif in (
        (Cle(Fido("sans FIDO2")), "cette clé ne convient pas .*\n"),
        (Cle(Fido("code")), "cette clé demande son code PIN.*\n"),
        (Cle(Fido("signature")), "réponse de la clé refusée.*\n"),
        # Redemandées quelques fois tant qu'elles restent branchées, puis l'inscription s'arrête.
        *((Cle(trame=t), "clé de sécurité retirée, ou pas touchée à temps\n") for t in ("longue", "desordre", "muette")),
    ):
        m.lancer(ligne)
        m.secret(question, THEO)
        m.demande("Branche la clé à inscrire :")
        m.brancher(cle)
        m.fini(ligne, motif)
        m.retirer()
        dire(f"refusée : {cle.trame or cle.fido.ruse}")
    m.ordre("fido", motif=r"Aucune clé de sécurité\. .*\n")
    m.ajouter("bureau", bonne)
    m.sortir()
    # Au moment de se connecter : clé retirée avant le toucher, puis clés inscrites qui trichent.
    bonne.doigt = None
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(TOUCHER)
    m.retirer()
    m.demande(r"Clé retirée ou pas touchée\. " + BRANCHER)
    m.brancher(bonne)
    m.demande(TOUCHER)
    m.touche("esc")
    m.fini("login theo", "abandonné\n")
    dire("abandon et retrait avant le toucher")
    bonne.doigt = 0.6
    bonne.fido.ruse = "signature"
    m.retirer()
    m.brancher(bonne)
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(r"Réponse de la clé refusée\. " + RETIRER)
    m.touche("esc")
    m.fini("login theo", "abandonné\n")
    # Bien signée, mais son secret n'ouvre pas les fichiers.
    bonne.fido.ruse = "secret"
    m.retirer()
    m.brancher(bonne)
    m.ordre("login theo", ("Mot de passe de theo :", THEO), motif="nom ou mot de passe faux\n")
    # Compteur en arrière, comme une copie de la clé.
    bonne.fido.ruse, bonne.fido.compteur = None, 0
    m.retirer()
    m.brancher(bonne)
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.demande(r"Réponse de la clé refusée\. " + RETIRER)
    m.touche("esc")
    m.fini("login theo", "abandonné\n")
    bonne.fido.compteur = 50
    m.retirer()
    m.brancher(bonne)
    m.connecter()
    m.invite("theo", "#")
    dire("signature, secret et compteur faux refusés")


def main():
    essais = {"session": [session], "perte": [perte, reprise], "force": [force], "fausses": [fausses]}
    if len(sys.argv) != 4 or sys.argv[3] not in essais:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for essai in essais[sys.argv[3]]:
        m = Jeu(cle, dossier / essai.__name__, False, garder=True)
        try:
            essai(m)
            serie, octets = (m.d / "com1").read_text(errors="replace"), cle.read_bytes()
            for mot in (THEO, LEA, "note de theo", "note de lea", *Jeu.codes):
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
