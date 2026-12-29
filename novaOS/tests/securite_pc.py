#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Ce qui ferme un PC à qui n'a pas de compte, sous QEMU.

Usage : securite_pc.py IMAGE_DE_CLE DOSSIER_NEUF accueil|usb|cles|attente|inactivite|abandon

« accueil » : éteindre, redémarrer, clé absente, comptes illisibles.
« usb » : ports bloqués pour un compte, puis pour tout le serveur, redémarrage compris.
« cles » : une autre clé USB et une clé de sécurité dès le démarrage, ports bloqués, puis un bus qui échoue.
« attente » : l'attente après des mots de passe faux survit à une coupure.
« inactivite » : écran verrouillé 15 minutes après la dernière frappe.
« abandon » : au bout du même temps, l'écran de connexion oublie ce qui est commencé.
Les clés de sécurité sont simulées par `cle_fido.py`. L'image vient de `boot/novalogs/cle.py`.
OVMF_CODE et OVMF_VARS comme pour `session_pc.py`.
"""
import re
import shutil
import sys
import time
from pathlib import Path

from cle_fido import Cle
from comptes_pc import ACCUEIL, CHOISIR, OUVERTS, THEO, dire
from fido_pc import INSCRITE, LEA, VERROU, Jeu
from session_pc import Echec

FAUX = "mauvais mot"
BLOQUES = r"^Ports USB bloqués par un administrateur\."
ECARTE = r"^Appareil USB refusé : ports bloqués par un administrateur\."
LIMITE = 15 * 60


class Poste(Jeu):
    def premier(self):
        self.accueil()
        self.ouvrir_cle()
        p = r"Premier compte, administrateur\. Mot de passe de theo :"
        self.ordre("useradd theo", (p, THEO), ("Encore une fois :", THEO), self.coffre, motif=OUVERTS)

    def pret(self):
        self.accueil()
        self.ouvrir_cle()

    def choisir(self, n):
        """Éteindre (1) ou Redémarrer (2), puis la raison donnée par QEMU."""
        self.accueil()
        for _ in range(n):
            self.touche("down")
        self.attendre(r"^> (Éteindre|Redémarrer)")
        self.f.write('{"execute": "send-key", "arguments": {"keys": [{"type": "qcode", "data": "ret"}]}}\n')
        self.f.flush()
        self.p.wait(30)
        return re.search(r'"SHUTDOWN".*"reason": "([a-z-]+)"', self.f.read())[1]

    def appareil(self, attendu, pilote="usb-kbd", **options):
        """Branche un appareil, attend ce que NovaOS en dit, puis le retire."""
        self.qmp("device_add", driver=pilote, id="essai", bus="xhci.0", **options)
        self.attendre(attendu, 30)
        time.sleep(1)
        self.attendre(attendu, 1)
        self.qmp("device_del", id="essai")
        time.sleep(1.5)

    def journal(self):
        return (self.d / "com1").read_text(errors="replace")


CLAVIER = r"^Clavier USB bloqué.*"


def disque(m, nom):
    m.qmp("blockdev-add", driver="null-co", size=1 << 30, **{"node-name": nom, "read-zeroes": True})
    return {"pilote": "usb-storage", "drive": nom}


def accueil(ouvrir):
    m = ouvrir()
    m.premier()
    m.taper("logout\n")
    if (raison := m.choisir(1)) != "guest-shutdown":
        raise Echec(f"extinction : {raison}")
    dire("extinction demandée à l'écran de connexion")
    m = ouvrir()
    m.pret()
    # Clé retirée : seule l'alimentation reste, et Entrée ne la choisit pas toute seule.
    m.taper("theo")
    # Rebranchée dans les cinq secondes du démarrage, la clé s'ouvrirait sans rien demander.
    time.sleep(8)
    m.qmp("device_del", id="demarrage")
    m.attendre(r"^Clé de démarrage absente\n.*\n\n\n\n\n  Éteindre\n  Redémarrer\n", 30)
    m.taper("\n")
    m.touche("down")
    m.attendre("^> Éteindre")
    m.touche("down")
    m.attendre("^> Redémarrer")
    m.qmp("blockdev-add", **{"driver": "raw", "node-name": "retour", "file": {"driver": "file", "filename": str(m.d.parent / "cle.img")}})
    m.qmp("device_add", driver="usb-storage", id="demarrage2", drive="retour", bus="xhci.0")
    m.rouvrir_cle()
    m.touche("esc")
    m.touche("up")
    m.touche("up")
    m.accueil()
    if (raison := m.choisir(2)) != "guest-reset":
        raise Echec(f"redémarrage : {raison}")
    dire("clé retirée, rebranchée, puis redémarrage")
    # Les deux copies du registre abîmées : ni anonyme, ni nouvel administrateur.
    cle = m.d.parent / "cle.img"
    b = bytearray(cle.read_bytes())
    lieux = [x.start() for x in re.finditer(b"NVCPT005", b) if x.start() % 4096 == 0]
    if len(lieux) != 2:
        raise Echec(f"copies du registre : {lieux}")
    for lieu in lieux:
        b[lieu + 60] ^= 1
    cle.write_bytes(b)
    m = ouvrir()
    m.attendre(r"^Comptes illisibles\nPersonne ne peut se connecter.*\n\n\n\n\n  Éteindre\n  Redémarrer\n", 90)
    m.taper("theo\n")
    time.sleep(2)
    m.attendre(r"^Comptes illisibles\n", 1)
    if m.p.poll() is not None or "Nom :" in m.ecran() or "administrateur" in m.ecran():
        raise Echec("comptes illisibles : écran ouvert")
    m.arreter()
    dire("comptes illisibles : personne n'entre")


def usb(ouvrir):
    m = ouvrir()
    cle = Cle()
    m.premier()
    m.ordre("usb", motif="Ports USB ouverts : .*\n")
    m.ordre("useradd lea", ("Mot de passe provisoire de lea :", "provisoire 1"), ("Encore une fois :", "provisoire 1"), motif=r"Compte lea créé\.\n.*\n")
    m.ordre("usb --block personne", motif="compte ou groupe introuvable\n")
    m.ordre("usb --block lea", motif=r"Ports USB bloqués pendant les sessions de lea\.\n")
    m.ordre("users", motif="theo  administrateur  groupes : theo\nlea  utilisateur  groupes : lea  USB bloqué\n")
    m.appareil(CLAVIER)
    m.sortir()
    m.ordre("login lea", ("Mot de passe de lea :", "provisoire 1"), (CHOISIR, LEA), ("Encore une fois :", LEA), m.coffre, motif=OUVERTS)
    m.attendre(BLOQUES)
    m.ordre("usb", motif="Ports USB bloqués pour ton compte\\.\nRestent admis : .*\n")
    for ordre in ("usb --unblock", "usb --unblock lea", "usb --block"):
        m.ordre(ordre, motif="réservé à un administrateur\n")
    m.appareil(ECARTE)
    m.appareil(ECARTE, **disque(m, "un"))
    # Aucun pilote ne sert une souris : elle est refusée ici comme ailleurs.
    m.appareil(r"^Appareil USB refusé", "usb-mouse")
    # Une clé de sécurité sert à se connecter : elle s'inscrit et s'utilise quand même.
    m.lancer("fido --add bureau")
    m.secret(r"Nouvelle clé de sécurité\. Mot de passe de lea :", LEA)
    m.demande("Branche la clé à inscrire :")
    m.brancher(cle)
    m.noter()
    m.fini("fido --add bureau", INSCRITE.format("bureau"))
    dire("ports bloqués pour lea, sauf sa clé de sécurité")
    m.sortir()
    m.attendre(r"^Ports USB débloqués\.")
    m.appareil(CLAVIER)
    m.entrer("theo", THEO)
    m.ordre("usb --block", motif="Ports USB bloqués pour tout le serveur.*\n")
    m.ordre("usb", motif="Ports USB bloqués pour tout le serveur\\.\nRestent admis : .*\n")
    m.appareil(ECARTE)
    m.sortir()
    m.appareil(ECARTE)
    m.appareil(ECARTE, **disque(m, "deux"))
    m.entrer("lea", LEA)
    m.sortir()
    dire("ports bloqués pour tout le serveur, écran de connexion compris")
    # La clé de démarrage retirée puis rebranchée reste admise.
    m.qmp("device_del", id="demarrage")
    m.attendre(r"^Clé de démarrage absente\n", 30)
    m.qmp("blockdev-add", **{"driver": "raw", "node-name": "retour", "file": {"driver": "file", "filename": str(m.d.parent / "cle.img")}})
    m.qmp("device_add", driver="usb-storage", id="demarrage2", drive="retour", bus="xhci.0")
    m.rouvrir_cle()
    m.entrer("theo", THEO)
    m.sortir()
    m.debrancher()
    dire("clé de démarrage rebranchée malgré le blocage")
    # Au redémarrage, le clavier USB présent depuis le début reste admis après son code.
    m = ouvrir(usb=True)
    for n, chiffre in enumerate(m.attendre(r"clavier USB : (\d{6})", 90)[1]):
        m.attendre(rf"\({n}/6 reçus\)")
        m.taper(chiffre)
    m.attendre("^Clavier USB accepté|^Clé|^Ports USB bloqués", 30)
    m.touche("shift")
    m.pret()
    m.brancher(cle)
    m.entrer("lea", LEA)
    m.sortir()
    m.retirer()
    m.appareil(ECARTE, **disque(m, "trois"))
    m.entrer("theo", THEO)
    m.ordre("usb", motif="Ports USB bloqués pour tout le serveur\\.\n.*\n")
    question = r"Débloquer les ports USB du serveur\. Mot de passe de theo :"
    m.ordre("usb --unblock", (question, FAUX), motif="nom ou mot de passe faux\n")
    m.appareil(ECARTE, **disque(m, "quatre"))
    m.ordre("usb --unblock", (question, THEO), motif=r"Ports USB du serveur débloqués\. .*\n")
    # Un seul support s'ouvre à la fois, et la clé de démarrage l'est : un clavier prouve le déblocage.
    m.appareil(CLAVIER)
    m.ordre("usb --unblock lea", (r"Débloquer les ports USB de lea\. Mot de passe de theo :", THEO), motif=r"Ports USB débloqués pour lea\.\n")
    m.ordre("audit", motif=r"(.*\n)*.*  ports USB bloqués  lea  par theo\n(.*\n)*.*  ports USB du serveur bloqués  theo\n(.*\n)*"
            r".*  ports USB du serveur débloqués  theo\n.*  ports USB débloqués  lea  par theo\n")
    m.arreter()
    dire("blocage gardé au redémarrage, levé avec le mot de passe")


def cles(ouvrir):
    m = ouvrir()
    cle = Cle()
    m.premier()
    m.ajouter("bureau", cle)
    m.ordre("usb --block", motif="Ports USB bloqués pour tout le serveur.*\n")
    m.arreter()
    cle.retirer()
    vide = m.d.parent / "autre.img"
    with open(vide, "wb") as f:
        f.truncate(64 << 20)
    for avant in (True, False):
        m = ouvrir(autre=vide, autre_avant=avant)
        m.brancher(cle)
        # Aucun geste : la clé de démarrage est trouvée, l'autre écartée.
        m.accueil()
        for _ in range(2):
            m.entrer("theo", THEO)
            m.sortir()
        m.retirer()
        time.sleep(1)
        m.brancher(cle)
        m.entrer("theo", THEO)
        m.sortir()
        m.debrancher()
        cle.retirer()
        if m.journal().count("COMPTES lus sur la cle") != 1:
            raise Echec("clé de démarrage ouverte plus d'une fois")
        dire(f"autre clé USB branchée {'avant' if avant else 'après'} celle du démarrage : connexion avec la clé de sécurité")
    # Bus capricieux : la clé de sécurité n'est jamais rebranchée, elle finit par servir.
    m = ouvrir()
    cle.refus = {"rapport": 3}
    m.brancher(cle)
    m.accueil()
    m.entrer("theo", THEO)
    m.sortir()
    for panne in ({"envoi": 1}, {"reponse": 1}, {"reponse": 1, "repos": 1}):
        cle.refus = dict(panne)
        m.entrer("theo", THEO)
        m.sortir()
        if any(cle.refus.values()):
            raise Echec(f"panne non jouée : {cle.refus}")
    m.debrancher()
    dire("clé de sécurité mal lue au démarrage, puis échanges coupés : connexion sans la rebrancher")


def attente(ouvrir):
    m = ouvrir()
    m.premier()
    m.sortir()
    demande = "Mot de passe de theo :"
    for _ in range(4):
        m.ordre("login theo", (demande, FAUX), motif="nom ou mot de passe faux\n")
        time.sleep(1.5)
    # Aussitôt refusé, l'essai est déjà sur la clé : la coupure ne l'efface pas.
    m.debrancher()
    dire("quatre erreurs, puis coupure")
    m = ouvrir()
    m.pret()
    manques = 4
    while manques < 7:
        m.ordre("login theo", (demande, FAUX), motif=r"(nom ou mot de passe faux|trop d'essais, attends \d+ s\.?)\n")
        if "Trop d'essais" in m.ecran():
            time.sleep(4)
        else:
            manques += 1
    m.debrancher()
    m = ouvrir()
    m.pret()
    # L'attente entière recommence : le bon mot de passe attend aussi.
    m.ordre("login theo", (demande, THEO), motif=r"trop d'essais, attends \d+ s\n")
    reste = int(re.search(r"attends (\d+) s", m.ecran())[1])
    dire(f"redémarré : il reste {reste} s d'attente")
    if not 1 <= reste <= 16:
        raise Echec(f"attente après redémarrage : {reste} s")
    time.sleep(reste + 1)
    m.entrer("theo", THEO)
    m.ordre("audit", motif=r"(.*\n)*.*mots de passe faux  theo  \(7 fois\)\n.*connexion  theo\n")
    m.sortir()
    # Une connexion réussie remet le compte à zéro, au redémarrage aussi.
    m.debrancher()
    m = ouvrir()
    m.pret()
    m.entrer("theo", THEO)
    m.arreter()
    dire("connexion réussie, plus d'attente")


def inactivite(ouvrir):
    m = ouvrir()
    m.premier()
    m.ordre("echo visible", motif="visible\n")
    time.sleep(120)
    m.touche("shift")
    m.taper("a")
    m.touche("backspace")
    debut = time.monotonic()
    while "aucune activite" not in m.journal():
        if time.monotonic() - debut > LIMITE + 60:
            raise Echec("écran encore ouvert")
        time.sleep(0.5)
    duree = time.monotonic() - debut
    m.attendre(rf"\ANovaOS.*\n\n{VERROU}Mot de passe de theo :\s*\Z", 5)
    if "visible" in m.ecran() or not LIMITE - 10 < duree < LIMITE + 10:
        raise Echec(f"écran verrouillé après {duree:.0f} s")
    m.taper(THEO + "\n")
    m.attendre(r"^nsh> echo visible\nvisible\nnsh> _?\s*\Z", 60)
    m.arreter()
    dire(f"écran verrouillé après {duree:.0f} s sans frappe, rouvert avec le mot de passe")


def abandon(ouvrir):
    m = ouvrir()
    m.premier()
    m.sortir()
    m.nommer("login theo")
    m.attendre("Mot de passe de theo :")
    m.taper("cheval")
    debut = time.monotonic()
    time.sleep(LIMITE - 20)
    m.attendre(r"Mot de passe de theo : \*{6}", 1)
    m.attendre(ACCUEIL + r"Nom : (theo)?_\n(.*\n)*Flèches", 60)
    m.arreter()
    dire(f"saisie oubliée après {time.monotonic() - debut:.0f} s")


ESSAIS = {f.__name__: f for f in (accueil, usb, cles, attente, inactivite, abandon)}


def main():
    if len(sys.argv) != 4 or sys.argv[3] not in ESSAIS:
        sys.exit(__doc__)
    dossier = Path(sys.argv[2]).resolve()
    dossier.mkdir()
    shutil.copyfile(sys.argv[1], dossier / "cle.img")
    machines = []

    def ouvrir(usb=False, **autre):
        machines.append(Poste(dossier / "cle.img", dossier / f"demarrage{len(machines) + 1}", usb, garder=True, **autre))
        return machines[-1]
    try:
        ESSAIS[sys.argv[3]](ouvrir)
        for m in machines:
            if "Panique" in m.journal() or "COMPTES service fini" in m.journal():
                raise Echec("noyau ou service des comptes tombé")
    except Echec as e:
        sys.exit(f"ECHEC {sys.argv[3]}, démarrage {len(machines)} : {e}")
    finally:
        for m in machines:
            if m.p.poll() is None:
                m.p.kill()
    print("OK")


if __name__ == "__main__":
    main()
