#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cartes à puce PIV des comptes d'un PC sous QEMU.

Usage : piv_pc.py IMAGE_DE_CLE DOSSIER_NEUF connexion|force

« connexion » : clé neuve préparée par NovaOS, verrou au retrait, code PIN faux puis bloqué,
seconde carte, retrait.
« force » : carte exigée par un administrateur, puis une clé FIDO2 à sa place, et cartes refusées.
Les clés sont simulées par `cle_fido.py`. Il faut le paquet Python « cryptography ».
L'image vient de `boot/novalogs/cle.py`. OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import shutil
import sys
from pathlib import Path

from cle_fido import Cle, Piv
from comptes_pc import CHOISIR, OUVERTS, THEO, dire
from fido_pc import BRANCHER, LEA, RETIRER, VERROU, Jeu
from session_pc import Echec

PIN, AUTRE = "246813", "97531086"
CODE = "Code PIN de ta clé :"
USINE = "Code PIN d'usine : choisis le tien, 6 à 8 chiffres :"
INSCRITE = r"Carte {} inscrite\. La retirer du PC verrouille l'écran\.\n"


class Poste(Jeu):
    def ajouter_carte(self, nom, cle, pin, neuve=False, premiere=False, preuve=None):
        ligne = f"piv --add {nom}"
        self.lancer(ligne)
        self.secret(r"Nouvelle carte PIV\. Mot de passe de theo :", THEO)
        if preuve:
            self.secret(CODE, preuve)
            self.demande(r"C'est bien toi\. Retire cette clé, puis branche celle à inscrire :")
        else:
            self.demande("Branche la clé à inscrire :")
        self.brancher(cle)
        self.secret(USINE if neuve else CODE, pin)
        if neuve:
            self.secret("Encore une fois :", pin)
        if premiere:
            self.noter()
        self.fini(ligne, INSCRITE.format(nom))

    def par_carte(self, compte, mot, pin, motif=OUVERTS):
        self.lancer(f"login {compte}")
        self.secret(f"Mot de passe de {compte} :", mot)
        self.secret(CODE, pin)
        self.fini(f"login {compte}", motif)

    def rouvrir(self, pin, avant=""):
        """Code PIN donné sur l'écran masqué."""
        self.attendre(rf"{VERROU}{avant}{CODE}\s*\Z", 30)
        self.taper(pin + "\n")


def connexion(m):
    bureau, tiroir, autre = Cle(piv=Piv()), Cle(piv=Piv(AUTRE, decrit=False)), Cle(piv=Piv(PIN))
    m.premier_compte()
    m.editer("note", "note de theo")
    m.ordre("piv", motif=r"Aucune carte PIV\. .*\n")
    m.ajouter_carte("bureau", bureau, PIN, neuve=True, premiere=True)
    if (bureau.piv.pin, bureau.piv.puk) != (PIN.encode().ljust(8, b"\xff"),) * 2:
        raise Echec("codes de la carte")
    m.ordre("piv", motif="bureau\nUne seule carte : .*\n")
    m.ordre("fido", motif=r"Aucune clé de sécurité\. .*\n")
    dire("clé neuve préparée et inscrite")
    # Son retrait masque l'écran ; elle revient avec le mot de passe et son code.
    m.retirer()
    m.deverrouiller()
    m.attendre(rf"{VERROU}Branche ou rebranche ta clé de sécurité :\s*\Z", 30)
    m.brancher(autre)
    m.rouvrir(PIN)
    m.attendre(rf"{VERROU}Clé non inscrite pour ce compte\. Retire-la, puis branche la tienne :\s*\Z", 30)
    m.brancher(bureau)
    m.rouvrir("111111")
    m.rouvrir(PIN, r"Code PIN faux, encore 2 essais\. ")
    m.ouvert()
    m.ordre("cat note", motif="note de theo\n?")
    dire("écran rouvert avec le code PIN")
    # Une carte d'une autre marque, qui ne décrit pas ses clés.
    m.ajouter_carte("tiroir", tiroir, AUTRE, preuve=PIN)
    m.ordre("piv", motif="bureau\ntiroir\n")
    m.sortir()
    m.par_carte("theo", THEO, AUTRE)
    m.invite("theo", "#")
    m.sortir()
    dire("connexion avec la seconde carte")
    # Trois codes faux : la carte se bloque, le code de secours reste.
    m.lancer("login theo")
    m.secret("Mot de passe de theo :", THEO)
    m.secret(CODE, "111111")
    m.secret(r"Code PIN faux, encore 2 essais\. " + CODE, "111111")
    m.secret(r"Dernier essai avant blocage ! " + CODE, "111111")
    m.demande(r"Code PIN bloqué\. " + RETIRER)
    m.taper("\n")
    m.secret("Code de secours :", m.codes[-1].lower())
    m.noter()
    m.fini("login theo", OUVERTS)
    m.brancher(bureau)
    m.lancer("piv --remove tiroir")
    m.secret(r"Retirer la carte tiroir\. Mot de passe de theo :", THEO)
    m.secret(CODE, PIN)
    m.fini("piv --remove tiroir", r"Carte tiroir retirée du compte\.\n")
    m.lancer("piv --remove bureau")
    m.secret(r"Retirer la carte bureau\. Mot de passe de theo :", THEO)
    m.secret(CODE, PIN)
    m.noter()
    m.fini("piv --remove bureau", r"Carte bureau retirée du compte\.\n")
    m.ordre("audit", motif=r"(.*\n)*.*carte PIV ajoutée  theo.*\n(.*\n)*.*carte PIV retirée  theo.*\n")
    m.sortir()
    m.entrer("theo", THEO)
    m.ordre("cat note", motif="note de theo\n?")
    dire("carte bloquée, code de secours, puis retrait des cartes")
    for cle in (bureau, tiroir, autre):
        if cle.fautes:
            raise Echec(f"clavier de la clé ouvert, ou message faux : {cle.fautes}")


def force(m):
    m.premier_compte()
    # Cartes qui ne peuvent pas servir. Rien n'y est changé.
    ligne = "piv --add x"
    for piv, motif in ((Piv(PIN, "gérée"), "la carte à puce de cette clé est déjà gérée ailleurs.*\n"), (Piv(PIN, "secret"), "réponse de la clé refusée.*\n")):
        m.lancer(ligne)
        m.secret(r"Nouvelle carte PIV\. Mot de passe de theo :", THEO)
        m.demande("Branche la clé à inscrire :")
        m.brancher(Cle(piv=piv))
        m.secret(CODE, PIN)
        m.fini(ligne, motif)
        m.retirer()
    # Carte à puce que le pilote n'ouvre pas.
    m.lancer(ligne)
    m.secret(r"Nouvelle carte PIV\. Mot de passe de theo :", THEO)
    m.demande("Branche la clé à inscrire :")
    m.brancher(Cle(carte=False))
    m.fini(ligne, "cette clé ne convient pas : il lui faut une carte à puce PIV.*\n")
    m.retirer()
    m.ordre("piv", motif=r"Aucune carte PIV\. .*\n")
    dire("cartes refusées")
    m.ordre("useradd lea --force piv", ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"), motif=r"Compte lea créé\.\n(.*\n)+")
    m.sortir()
    sienne = Cle(piv=Piv())
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", "provisoire 1")
    m.secret(CHOISIR, LEA)
    m.secret("Encore une fois :", LEA)
    m.repondre(r"Chiffrer ton dossier personnel \? .* \[O/n\]", "")
    m.demande(r"Un administrateur exige une carte PIV\. Branche la clé à inscrire :")
    m.brancher(sienne)
    m.secret(USINE, PIN)
    m.secret("Encore une fois :", PIN)
    m.noter()
    m.fini("login lea", OUVERTS)
    m.invite("lea", "%")
    m.editer("intime", "note de lea")
    m.ordre("piv --remove piv", motif="un administrateur exige cette méthode.*\n")
    m.sortir()
    m.par_carte("lea", LEA, PIN)
    m.ordre("cat intime", motif="note de lea\n?")
    m.sortir()
    dire("carte exigée à la création")
    # La même clé passe d'une méthode à l'autre.
    m.entrer("theo", THEO)
    m.invite("theo", "#")
    m.ordre("usermod --force yubikey lea", motif="lea devra utiliser la méthode yubikey.*\n")
    m.sortir()
    m.lancer("login lea")
    m.secret("Mot de passe de lea :", LEA)
    m.secret(CODE, PIN)
    m.fini("login lea", OUVERTS)
    m.invite("lea", "%")
    m.ordre("piv", motif=r"Aucune carte PIV\. .*\n")
    m.ordre("fido", motif="yubikey\nUne seule clé : .*\n")
    m.ordre("cat intime", motif="note de lea\n?")
    m.sortir()
    m.connecter("lea", LEA)
    m.retirer()
    m.attendre(rf"{VERROU}Mot de passe de lea :\s*\Z", 5)
    dire("clé FIDO2 exigée à la place de la carte")


def main():
    essais = {"connexion": connexion, "force": force}
    if len(sys.argv) != 4 or sys.argv[3] not in essais:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    cle = dossier / "cle.img"
    shutil.copyfile(sys.argv[1], cle)
    m = Poste(cle, dossier / sys.argv[3], False, garder=True)
    try:
        essais[sys.argv[3]](m)
        serie, octets = (m.d / "com1").read_text(errors="replace"), cle.read_bytes()
        for mot in (THEO, LEA, "note de theo", "note de lea", *Poste.codes):
            if mot in serie or mot.encode() in octets:
                raise Echec("secret hors de la saisie, ou fichier en clair sur la clé")
        if PIN in serie or AUTRE in serie:
            raise Echec("code PIN dans le journal")
        if "Panique" in serie or "service fini" in serie:
            raise Echec("service ou noyau tombé")
    except Echec as e:
        sys.exit(f"ECHEC {sys.argv[3]} : {e}")
    finally:
        m.debrancher()
    print("OK")


if __name__ == "__main__":
    main()
