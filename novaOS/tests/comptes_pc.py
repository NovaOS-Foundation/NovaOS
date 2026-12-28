#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Comptes d'un PC sous QEMU : écran de connexion, comptes créés sur la clé de démarrage, retrouvés au démarrage suivant.

Usage : comptes_pc.py IMAGE_DE_CLE DOSSIER_NEUF

L'image vient de `boot/novalogs/cle.py`. Elle est copiée : la copie garde les comptes
d'un démarrage à l'autre. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from session_pc import PC, Echec

THEO, LEA, FAUX = "cheval bleu 7", "tulipe rouge", "mauvais mot"
NEUF, LEA_NEUF = "cheval vert 88", "tulipe jaune 5"
# Se connecter ouvre une session sur les fichiers du compte.
CHOISIR = "Choisis ton mot de passe :"
PROVISOIRE = r"Son mot de passe est provisoire : lea .*\n"
ACCUEIL = r"\ANovaOS v.*\n.*\n\n(Connexion|Première utilisation)\n(.*\n)*"
OUVERTS = r"Tes fichiers sont sur la clé, dans ton dossier\. « logout » les ferme\.\n"


def dire(texte):
    print(f"{time.strftime('%H:%M:%S')} {texte}", flush=True)


class Poste(PC):
    codes = []

    def secret(self, question, mot):
        """Le noyau pose la question sous la commande, avec son témoin en haut de l'écran."""
        temoin = r"\A.*\nSaisie protégée par NovaOS : .*\n(.*\n)*(-> . .*|  Redémarrer\n)\n"
        self.attendre(rf"{temoin}{question} _?\s*\Z", 60)
        self.taper(mot)
        self.attendre(rf"{temoin}{question} \*{{{len(mot)}}}_?\s*\Z")
        if mot in self.ecran():
            raise Echec("mot de passe visible")
        self.touche("ret")

    def repondre(self, question, reponse):
        """Question dont la réponse se voit, posée de la même façon qu'un mot de passe."""
        self.attendre(rf"\nSaisie protégée par NovaOS : .*\n(.*\n)*{question} _?\s*\Z", 60)
        self.taper(reponse + "\n")

    def coffre(self, chiffrer=True):
        """Dossier personnel chiffré ou non, puis code de secours recopié."""
        self.repondre(r"Chiffrer ton dossier personnel \? .* \[O/n\]", "" if chiffrer else "n")
        self.noter()

    def noter(self):
        note = r"Note ce code de secours : ([0-9A-Z-]{34})  Il ne sera plus montré\. Ses 4 derniers caractères :"
        code = self.attendre(note, 60)[1]
        self.codes.append(code)
        self.repondre(note, "zzzz")
        self.attendre(rf"{note} _?\s*\Z")
        self.repondre(note, code[-4:].lower())

    def accueil(self, delai=90):
        """Écran de connexion au repos : personne n'est connecté, rien n'est demandé."""
        self.attendre(ACCUEIL + r"> (Se connecter|Créer l'administrateur)\n  Éteindre\n  Redémarrer\n(.*\n)*Flèches : .*\s*\Z", delai)

    def nommer(self, ligne):
        """« login » et le premier « useradd » se font sur l'écran de connexion, s'il est là."""
        mots = ligne.split()
        if mots[0] not in ("login", "useradd") or not re.match(ACCUEIL, self.ecran()):
            return False
        self.accueil()
        self.touche("esc")
        self.taper(mots[1] + "\n")
        return True

    def issue(self, motif):
        """Session ouverte, ou refus écrit sur l'écran de connexion."""
        if OUVERTS in motif:
            return self.attendre(rf"\ANovaOS.*\n.*\n\n?{OUVERTS}(?=^nsh> _?\s*\Z)", 60)
        motif = motif.removesuffix("\n").removesuffix(r"\n")
        return self.attendre(rf"{ACCUEIL}(?i:{motif})\.?\n\nFlèches", 60)

    def ordre(self, ligne, *secrets, motif=""):
        accueil = self.nommer(ligne)
        if not accueil:
            self.effacer_puis(ligne)
        for secret in secrets:
            if callable(secret):
                secret()
            else:
                self.secret(*secret)
        if any(code in self.ecran() for code in self.codes):
            raise Echec("code de secours encore à l'écran")
        if accueil:
            return self.issue(motif)
        return self.attendre(rf"^nsh> {re.escape(ligne)}\n{motif}(?=^nsh> _?\s*\Z)", 120)

    def effacer_puis(self, ligne):
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(ligne + "\n")

    def ouvrir_cle(self):
        """Clé de démarrage : NovaOS l'ouvre seul, sans aucune touche."""
        fin = time.monotonic() + 60
        while "USB comptes remis" not in (self.d / "com1").read_text(errors="replace"):
            if time.monotonic() > fin:
                raise Echec("clé de démarrage non ouverte")
            time.sleep(0.2)
        # Le service relit les comptes remis.
        time.sleep(1)

    def rouvrir_cle(self):
        """Clé rebranchée, ou qui n'est pas seule : un accord est demandé."""
        self.touche("shift")
        self.taper(" ")
        self.touche("backspace")
        self.attendre(r"Clé USB port \d, .*Ctrl\+O : l'utiliser", 60)
        time.sleep(1.5)
        # Une machine chargée perd des accords. Une clé ouverte n'en reçoit pas un second,
        # qui y déposerait le journal.
        for _ in range(3):
            self.touche("ctrl", "o")
            try:
                return self.attendre(r"^Clé des comptes ouverte", 12)
            except Echec as e:
                echec = e
        raise echec

    def invite(self, compte, signe):
        self.attendre(rf"^{compte}@novaos \[[\d:]+\] \[/home/{compte}\]\n-> {signe} _?\s*\Z", 60)


def premier_demarrage(m):
    m.attendre(ACCUEIL + r"> Créer l'administrateur\n", 90)
    m.ouvrir_cle()
    dire("clé neuve : seul l'administrateur peut être créé")
    m.taper("\n")
    m.attendre(r"^Tape d'abord un nom\.")
    m.ordre("useradd -theo", motif="nom refusé .*\n")
    # Majuscules et signes : seul ce qui peut former un nom s'écrit.
    m.touche("esc")
    m.taper("Th/e")
    m.attendre(r"^Nom : the_$")
    premier = r"Premier compte, administrateur\. Mot de passe de theo :"
    m.ordre("useradd theo", (premier, "court"), (r"8 caractères au moins\. " + premier, THEO), ("Encore une fois :", FAUX),
            motif="les deux mots de passe diffèrent\n")
    m.ordre("useradd theo", (premier, THEO), ("Encore une fois :", THEO), m.coffre, motif=r"Compte theo créé\.\n" + OUVERTS)
    m.invite("theo", "#")
    dire("premier compte créé et connecté")
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", LEA), ("Encore une fois :", LEA), motif=r"Compte lea créé\.\n" + PROVISOIRE)
    m.ordre("useradd lea", motif="existe déjà\n")
    m.ordre("groupadd projet", motif=r"Groupe projet créé\.\n")
    m.ordre("usermod -aG projet lea", motif=r"lea est dans le groupe projet\.\n")
    m.ordre("id lea", motif="compte=lea administrateur=non groupes=lea projet\n")
    m.ordre("groups", motif="theo\n")
    m.ordre("users", motif="theo  administrateur  groupes : theo\nlea  utilisateur  groupes : lea projet\n")
    m.ordre("userdel theo", motif="impossible : dernier administrateur.*\n")
    m.ordre("passwd", (r"Mot de passe actuel de theo :", THEO), ("Nouveau mot de passe de theo :", NEUF), ("Encore une fois :", NEUF),
            motif=r"Mot de passe changé\.\n")
    m.invite("theo", "#")
    dire("second compte, groupe et nouveau mot de passe")
    # Une saisie abandonnée ne laisse rien.
    m.taper("passwd\n")
    m.attendre(r"-> # passwd\nMot de passe actuel de theo : _?\s*\Z")
    m.taper(THEO)
    m.touche("esc")
    m.attendre(r"-> # passwd\nabandonné\nnsh> _")
    m.ordre("whoami", motif="theo\n")
    m.taper("exit\n")
    m.accueil()
    if "theo" in m.ecran() or "Première" in m.ecran():
        raise Echec("écran de connexion après une session")
    # Un compte qui n'existe pas se refuse comme un mot de passe faux, sans créer personne.
    m.ordre("login x", ("Mot de passe de x :", FAUX), motif="nom ou mot de passe faux\n")


def second_demarrage(m):
    m.accueil()
    m.ouvrir_cle()
    demande = "Mot de passe de theo :"
    m.ordre("login theo", (demande, THEO), motif="nom ou mot de passe faux\n")
    m.ordre("login theo", (demande, NEUF), motif=OUVERTS)
    m.invite("theo", "#")
    dire("compte retrouvé après redémarrage")
    m.taper("clear\n")
    m.taper("audit\n")
    m.attendre(r"premier compte  theo\n(.*\n)*.*connexion  theo\n(.*\n)*.*compte créé  lea  par theo\n.*groupe créé  projet  par theo\n"
               r".*ajouté à un groupe  lea  par theo\n.*mot de passe changé  theo\n.*déconnexion  theo\n"
               r".*mots de passe faux  \?\n.*mots de passe faux  theo\n.*connexion  theo\nnsh> _")
    dire("journal de sécurité complet")
    verrou_et_cle(m)
    compte_ordinaire(m)


def verrou_et_cle(m):
    demande = "Mot de passe de theo :"
    # Verrou : écran masqué, frappes perdues pour nsh, bon mot de passe exigé.
    m.ordre("echo visible", motif="visible\n")
    # Windows+L, puis Ctrl+Alt+L : même verrou. Ctrl+L n'efface que l'écran.
    m.touche("meta_l", "l")
    verrou = r"Session verrouillée\.\n\n"
    m.attendre(rf"\ANovaOS.*\n\n{verrou}{demande}\s*\Z")
    m.touche("esc")
    m.taper(FAUX + "\n")
    m.attendre(rf"\ANovaOS.*\n\n{verrou}Mot de passe faux\. {demande}\s*\Z", 60)
    m.touche("ctrl", "l")
    m.touche("ctrl", "o")
    m.taper(NEUF + "\n")
    m.attendre(r"^nsh> echo visible\nvisible\nnsh> _?\s*\Z", 60)
    m.touche("ctrl", "alt", "l")
    m.attendre(rf"{verrou}{demande}\s*\Z")
    m.taper(NEUF + "\n")
    m.attendre(r"^nsh> echo visible\nvisible\nnsh> _?\s*\Z", 60)
    m.touche("ctrl", "l")
    m.attendre(r"\ANovaOS.*\n(.*\n){0,2}nsh> _?\s*\Z")
    m.taper("lock\n")
    m.attendre(rf"{verrou}{demande}\s*\Z")
    # Clé retirée, session verrouillée : le bon mot de passe suffit encore.
    m.qmp("device_del", id="demarrage")
    time.sleep(2)
    m.taper(NEUF + "\n")
    m.invite("theo", "#")
    m.ordre("useradd x", motif="clé des comptes fermée.*\n")
    dire("verrou, avec et sans la clé")
    # QEMU a fermé l'image avec l'appareil : la rouvrir.
    m.qmp("blockdev-add", **{"driver": "raw", "node-name": "retour", "file": {"driver": "file", "filename": str(m.d.parent / "cle.img")}})
    m.qmp("device_add", driver="usb-storage", id="demarrage2", drive="retour", bus="xhci.0")
    m.rouvrir_cle()
    m.ordre("whoami", motif="theo\n")
    m.ordre("usermod -L lea", motif=r"Compte lea suspendu\.\n")
    m.taper("logout\n")
    m.accueil()
    m.ordre("login lea", ("Mot de passe de lea :", LEA), motif="nom ou mot de passe faux\n")
    m.ordre("login theo", (demande, NEUF), motif=OUVERTS)
    m.ordre("usermod -U lea", motif=r"Compte lea rétabli\.\n")
    m.ordre("audit", motif=r"(.*\n)*.*session verrouillée  theo\n.*session déverrouillée  theo\n(.*\n)*")
    dire("compte suspendu puis rétabli")


def compte_ordinaire(m):
    demande = "Mot de passe de theo :"
    # Le journal de démarrage se dépose sur la même clé.
    time.sleep(1.5)
    m.touche("ctrl", "o")
    m.attendre(r"^Journal (écrit et )?relu dans BOOT0001", 90)
    m.taper("logout\n")
    m.accueil()
    # Celui que l'administrateur a donné ne sert qu'à choisir le sien.
    m.ordre("login lea", ("Mot de passe de lea :", LEA), (CHOISIR, LEA), ("Encore une fois :", LEA),
            (r"Différent de celui qu'on t'a donné\. " + CHOISIR, LEA_NEUF), ("Encore une fois :", LEA_NEUF), m.coffre, motif=OUVERTS)
    m.invite("lea", "%")
    m.ordre("useradd x", motif="réservé à un administrateur\n")
    m.ordre("audit", motif="réservé à un administrateur\n")
    m.ordre("id theo", motif="réservé à un administrateur\n")
    dire("compte ordinaire sans pouvoir")
    m.taper("logout\n")
    m.accueil()
    # Sixième erreur : huit secondes d'attente, plus que la frappe du bon mot de passe.
    manques = 0
    while manques < 6:
        m.ordre("login theo", (demande, FAUX), motif=r"(nom ou mot de passe faux|trop d'essais, attends \d+ s)\n")
        if "trop d'essais" in m.ecran():
            time.sleep(4)
        else:
            manques += 1
    m.ordre("login theo", (demande, NEUF), motif=r"trop d'essais, attends \d+ s\n")
    time.sleep(9)
    m.ordre("login theo", (demande, NEUF), motif=OUVERTS)
    m.invite("theo", "#")
    dire("essais ralentis")


def deux_cles(m):
    """Deux clés au démarrage, dont une copie : aucune ne s'ouvre sans accord."""
    m.attendre(r"^Clé de démarrage à confirmer\n", 90)
    time.sleep(8)
    journal = (m.d / "com1").read_text(errors="replace")
    if journal.count("USB cle de demarrage reconnue") != 2 or "COMPTES lus" in journal:
        raise Echec("clé ouverte sans accord")
    m.taper("theo\n")
    m.attendre(r"^Clé de démarrage à confirmer\n.*\n\n\n\n\n  Éteindre\n  Redémarrer\n")
    m.rouvrir_cle()
    m.accueil()
    dire("deux clés : un accord est demandé")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    for n, essai in enumerate((premier_demarrage, second_demarrage, deux_cles), 1):
        autre = Path(sys.argv[1]).resolve() if essai is deux_cles else None
        m = Poste(cle, dossier / f"demarrage{n}", False, garder=True, autre=autre)
        try:
            essai(m)
            journal = (m.d / "com1").read_text(errors="replace")
            octets = cle.read_bytes()
            for mot in (THEO, LEA, FAUX, NEUF, LEA_NEUF, *Poste.codes):
                if mot in journal or mot.encode() in octets:
                    raise Echec("mot de passe hors de la saisie")
            if "Panique" in journal or "service fini" in journal:
                raise Echec("service ou noyau tombé")
        except Echec as e:
            sys.exit(f"ECHEC démarrage {n} : {e}")
        finally:
            m.arreter()
    print("OK")


if __name__ == "__main__":
    main()
