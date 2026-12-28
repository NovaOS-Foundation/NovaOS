#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Session nsh d'un PC sous QEMU : écran relu trame par trame, clavier simulé.

Usage : session_pc.py ISO_OU_IMAGE DOSSIER_NEUF [clavier-usb]

L'ISO vient de `scripts/iso.sh` sans scénario, l'image de `boot/novalogs/cle.py`.
Aucun disque n'est fourni : NovaOS n'a que son disque en mémoire. OVMF_CODE et
OVMF_VARS désignent les magasins du micrologiciel.
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

# Police 8 × 16 de la session en 1920 × 1080 : un octet par rangée, cases de 9 × 18.
LARGE, HAUT = 8, 16
PAS, LIGNE = LARGE + 1, HAUT + 2
TRAMES = (Path(__file__).resolve().parents[1] / "kernel/src/hardware/framebuffer/spleen-8x16.bin").read_bytes()
TAILLE = HAUT
SIGNES = [chr(c) for c in (*range(32, 127), *range(160, 256))] + list("ŒœŸ€")
LUS, GRAS = {}, {}
for i, signe in enumerate(SIGNES):
    trame = TRAMES[TAILLE * i:TAILLE * i + TAILLE]
    LUS.setdefault(b"".join(bytes((r, 0)) for r in trame), signe)
    # Le gras ajoute un point à droite de chaque trait, sans fermer les jours de la lettre.
    GRAS.setdefault(b"".join((r << 8 | r << 7 & ~(r << 9)).to_bytes(2) for r in trame), signe)
# Le tiret long est un trait sans dessin dans la police. Un souligné suit la dernière rangée.
LONG, SOULIGNE = 8, 16
LUS[bytes(2 * LONG) + b"\xff\0" + bytes(2 * (TAILLE - LONG - 1))] = "—"
# Une invite ordinaire du PC : le compte, l'heure, le dossier, puis la saisie sur la seconde ligne.
INVITE = r"[a-z0-9-]+@novaos \[\d\d:\d\d:\d\d\] \[/[^\n]*\]\n-> [%#] "
BLANC, BLEU, VERT = (255, 255, 255), (105, 155, 255), (80, 225, 110)
FOND = bytes((5, 12, 22))

# Position des touches d'un clavier AZERTY, sous leurs noms QEMU.
TOUCHES = {c: (c,) for c in "bcdefghijklnoprstuvxy"}
TOUCHES |= {"a": ("q",), "q": ("a",), "z": ("w",), "w": ("z",), "m": ("semicolon",), " ": ("spc",), "\n": ("ret",), "\x1b": ("esc",),
            ",": ("m",), ";": ("comma",), ":": ("dot",), "!": ("slash",), ".": ("shift", "comma"), "/": ("shift", "dot"),
            "|": ("alt_r", "6"), "=": ("equal",), "$": ("bracket_right",), "*": ("backslash",), "%": ("shift", "apostrophe"),
            "{": ("alt_r", "4"), "}": ("alt_r", "equal"), "[": ("alt_r", "5"), "]": ("alt_r", "minus"), ")": ("minus",), "~": ("alt_r", "2"),
            "#": ("alt_r", "3"), "@": ("alt_r", "0"), ">": ("shift", "less"), "+": ("shift", "equal"), "\x03": ("ctrl", "c")}
TOUCHES |= {c.upper(): ("shift", *TOUCHES[c]) for c in "abcdfghilmnoprstuy"}
TOUCHES |= {c: (k,) for c, k in zip("&é\"'(-è_çà", "1234567890")} | {k: ("shift", k) for k in "1234567890"}


class Echec(Exception):
    pass


class PC:
    def __init__(self, support, dossier, usb, garder=False, autre=None, autre_avant=False):
        dossier.mkdir()
        self.d = dossier
        # Le clavier USB de QEMU rend un changement par lecture et perd les suivants.
        # Une machine chargée perd aussi une frappe d'avance : attendre l'invite avant de taper.
        self.pas, self.accord = (0.12, 0.4) if usb else (0.05, 0.05)
        qmp, magasin = dossier / "qmp", dossier / "vars.fd"
        magasin.write_bytes(Path(os.environ["OVMF_VARS"]).read_bytes())
        c = ["qemu-system-x86_64", "-machine", "q35,kernel-irqchip=split", "-cpu", "max", "-smp", "4", "-m", "512M", "-nodefaults",
             "-no-reboot", "-display", "none", "-vga", "std", "-net", "none",
             "-device", "intel-iommu,intremap=on,eim=off,aw-bits=48,caching-mode=on,device-iotlb=off",
             "-drive", f"if=pflash,format=raw,readonly=on,file={os.environ['OVMF_CODE']}", "-drive", f"if=pflash,format=raw,file={magasin}",
             "-serial", f"file:{dossier / 'com1'}", "-qmp", f"unix:{qmp},server=on,wait=off", "-device", "qemu-xhci,id=xhci"]
        if usb:
            c += ["-device", "usb-kbd,bus=xhci.0"]
        # NovaOS regarde les ports dans l'ordre : celui de la seconde clé compte.
        seconde = ["-drive", f"if=none,id=autre,format=raw,snapshot=on,file={autre}", "-device", "usb-storage,id=seconde,drive=autre,bus=xhci.0"] if autre else []
        if autre_avant:
            c += seconde
        if support.suffix == ".img":
            c += ["-drive", f"if=none,id=cle,format=raw,snapshot={'off' if garder else 'on'},file={support}", "-device", "usb-storage,id=demarrage,drive=cle,bootindex=1,bus=xhci.0"]
        else:
            c += ["-cdrom", str(support)]
        if not autre_avant:
            c += seconde
        self.p = subprocess.Popen(c, stderr=open(dossier / "qemu.out", "wb"))
        for _ in range(100):
            self.s = socket.socket(socket.AF_UNIX)
            try:
                self.s.connect(str(qmp))
                break
            except OSError:
                time.sleep(0.1)
        self.f = self.s.makefile("rw")
        self.f.readline()
        self.qmp("qmp_capabilities")

    def qmp(self, ordre, **arguments):
        self.f.write(json.dumps({"execute": ordre, "arguments": arguments}) + "\n")
        self.f.flush()
        while True:
            r = json.loads(self.f.readline())
            if "return" in r:
                return r["return"]
            if "error" in r:
                raise Echec(r["error"])

    def touche(self, *noms):
        self.qmp("send-key", keys=[{"type": "qcode", "data": n} for n in noms], **{"hold-time": 15})
        time.sleep(self.pas if len(noms) == 1 else self.accord)

    def taper(self, texte):
        for c in texte:
            self.touche(*TOUCHES[c])

    def cases(self):
        """Chaque ligne de l'écran : signe, couleur et graisse de ses cases, ou « souligné »."""
        photo = self.d / "ecran.ppm"
        self.qmp("screendump", filename=str(photo))
        b = photo.read_bytes()
        m = re.match(rb"P6\n(\d+) (\d+)\n255\n", b)
        w, h, pixels = int(m[1]), int(m[2]), b[m.end():]

        def case(x, y):
            trame, encre = bytearray(), None
            rangee = pixels[(o := ((y + SOULIGNE) * w + x) * 3):o + 3 * PAS]
            souligne = rangee != FOND * PAS and all(pixels[(o := ((y + SOULIGNE - 1) * w + x) * 3 + 3 * i):o + 3] == FOND for i in range(PAS))
            if not souligne and all(pixels[(o := ((y + j) * w + x) * 3):o + 3 * PAS] == FOND * PAS for j in range(HAUT)):
                return " ", None, False
            for j in range(HAUT):
                o = ((y + j) * w + x) * 3
                # Le gras déborde d'un point sur la colonne libre.
                points = [pixels[o + 3 * i:o + 3 * i + 3] for i in range(PAS)]
                encre = encre or next((tuple(p) for p in points if p != FOND), None)
                trame += sum((p != FOND) << 15 - i for i, p in enumerate(points)).to_bytes(2)
            # Le curseur souligne le bas de sa case : seul, il se lit « _ ».
            sans = bytes(trame[:-2]) + b"\0\0"
            if souligne:
                return LUS.get(bytes(trame), "\ufffd"), encre, "souligné"
            for t in (bytes(trame), sans):
                if any(t) or t == trame:
                    for table, gras in ((LUS, False), (GRAS, True)):
                        if t in table:
                            return table[t], encre, gras
            return "\ufffd" if any(sans) else "_", encre, False
        if (w, h) != (1920, 1080):
            # Micrologiciel et chargeur : la session vient ensuite.
            return [[(c, None, False) for c in f"écran de {w} × {h}"]]
        return [[case(x, y) for x in range(PAS, w - PAS, PAS)] for y in range(0, h, LIGNE)]

    def ecran(self):
        return "\n".join("".join(c[0] for c in ligne).rstrip() for ligne in self.cases())

    def formes(self, debut):
        """Suites de même forme sur la dernière ligne qui commence ainsi, espaces exclus."""
        ligne = [c for c in self.cases() if "".join(s for s, _, _ in c).startswith(debut)][-1]
        suites = []
        for signe, encre, gras in ligne:
            if signe in " _":
                continue
            if suites and suites[-1][1:] == (encre, gras):
                suites[-1] = (suites[-1][0] + signe, encre, gras)
            else:
                suites.append((signe, encre, gras))
        return suites

    def attendre(self, motif, delai=20):
        """« nsh> » désigne l'invite du PC. Écrire « nsh>\\s » pour l'invite sans PROMPT."""
        motif = motif.replace("nsh> ", INVITE)
        fin = time.monotonic() + delai
        while time.monotonic() < fin and self.p.poll() is None:
            if m := re.search(motif, e := self.ecran(), re.M):
                return m
            time.sleep(0.1)
        raise Echec(f"absent de l'écran : {motif}\n{e}")

    def commande(self, ligne, motif=""):
        """Écran effacé, ligne tapée, réponse exacte entre les deux invites."""
        self.taper("clear\n")
        self.attendre(r"^nsh> _?\s*\Z")
        self.taper(ligne + "\n")
        return self.attendre(rf"^nsh> {re.escape(ligne)}\n{motif}^nsh> _?\s*\Z")

    def arreter(self):
        self.qmp("quit")
        self.p.wait(10)


def avis_usb(m):
    """En plein écran, un avis USB prend la première ligne puis la rend."""
    m.qmp("device_add", driver="usb-mouse", id="souris", bus="xhci.0")
    m.attendre(r"\AAppareil USB refusé.*\nmonde\n~\n")
    m.attendre(r"\Abonjour\nmonde\n~\n")
    m.qmp("blockdev-add", driver="null-co", size=1 << 30, **{"node-name": "vide", "read-zeroes": True})
    m.qmp("device_add", driver="usb-storage", drive="vide", id="cle2", bus="xhci.0")
    m.attendre(r"\AClé USB port \d, vient d'être branchée.*\nmonde\n~\n")
    time.sleep(6)  # Une question reste jusqu'à sa réponse.
    m.attendre(r"\AClé USB port \d, vient d'être branchée.*\nmonde\n~\n", 1)
    m.touche("ctrl", "n")
    m.attendre(r"\AClé USB refusée\.\nmonde\n~\n")
    m.attendre(r"\Abonjour\nmonde\n~\n")


def essai_manuel(m):
    """Présentation d'une page : titres à gauche en gras, retrait, colonne, gras et souligné."""
    for langue, titre, sections, option in (
        ("fr", "Manuel général des commandes", ("NOM", "SYNOPSIS", "DESCRIPTION", "DROITS NÉCESSAIRES", "CODE DE RETOUR", "EXEMPLES", "LIMITES"), "Ne jamais"),
        ("en", "General Commands Manual", ("NAME", "SYNOPSIS", "DESCRIPTION", "RIGHTS", "EXIT STATUS", "EXAMPLES", "CAVEATS"), "Never ask"),
    ):
        # Le français est la langue de départ, sans rien régler.
        if langue != "fr":
            m.commande(f"export LANG={langue}")
        m.taper("man cp\n")
        m.attendre(rf"\ACP\(1\) +{titre} +CP\(1\)\n\n")
        lignes = m.cases()
        textes = ["".join(c[0] for c in ligne).rstrip() for ligne in lignes]
        for section in sections:
            if m.formes(section) != [(section.replace(" ", ""), BLANC, True)] or textes[textes.index(section) - 1]:
                raise Echec(f"titre {section} : {m.formes(section)}")
        for texte in textes[1:-1]:
            if texte and texte not in sections and not texte.startswith("     ") and not texte.startswith("NovaOS"):
                raise Echec(f"texte sans retrait : {texte}")
        # Commande et options en gras, arguments soulignés, crochets ordinaires.
        forme = lignes[textes.index("SYNOPSIS") + 1]
        for signe, encre, gras in forme:
            attendu = {"[": False, "]": False, "-": True, "_": "souligné"}.get(signe)
            if attendu is not None and gras != attendu:
                raise Echec(f"synopsis : {signe} {gras}")
        # Chaque description commence dans la même colonne.
        debut = next(t for t in textes if t.startswith("     -f, --force")).index(option)
        for tag in ("-i, --interactive", "-n, --no-clobber", "-v, --verbose", "-r, -R, --recursive", "--"):
            ligne = next(t for t in textes if t.startswith(f"     {tag} "))
            if ligne[debut - 2:debut] != "  " or ligne[debut] == " ":
                raise Echec(f"colonne : {ligne}")
        # Une recherche va à la ligne trouvée, q rend l'invite.
        m.taper("/libre\n" if langue == "fr" else "/zzz\n")
        m.attendre(r"(introuvable|not found)")
        m.taper("q")
        m.attendre(r"^nsh> _")
    m.commande("export LANG=fr")


def essai_effacer(m):
    """Ctrl+L efface l'écran et garde la ligne en cours, curseur compris."""
    m.taper("echo avant\n")
    m.attendre(r"^avant\n")
    m.taper("echo xsuite")
    for _ in range(5):
        m.touche("left")
    m.touche("ctrl", "l")
    m.attendre(r"\ANovaOS v.*\n(.*\n){2}nsh> echo xsuite\s*\Z")
    m.touche("backspace")
    m.taper("\n")
    m.attendre(r"^nsh> echo suite\nsuite\nnsh> _")


def essai_invite(m):
    """PROMPT : couleurs de départ, dossier suivi, valeur changée, texte jamais exécuté."""
    m.commande("mkdir d")
    m.commande("cd d")
    m.attendre(r"^anonyme@novaos \[\d\d:\d\d:\d\d\] \[/d\]\n-> % _")
    compte, (heure, *forme), dossier = m.formes("anonyme@")
    if compte != ("anonyme@novaos", VERT, True):
        raise Echec(f"compte dans l'invite : {compte}")
    if not re.fullmatch(r"\[\d\d:\d\d:\d\d\]", heure) or forme != [BLEU, True] or dossier != ("[/d]", BLANC, False):
        raise Echec(f"première ligne de l'invite : {heure} {forme} {dossier}")
    if (seconde := m.formes("->")) != [("->", BLEU, False), ("%", BLEU, True)]:
        raise Echec(f"seconde ligne de l'invite : {seconde}")
    # L'heure avance d'une invite à l'autre.
    time.sleep(1.1)
    m.taper("\n")
    m.attendre(rf"^anonyme@novaos {re.escape(heure)} \[/d\]\n-> %\nanonyme@novaos \[(?!{re.escape(heure[1:-1])})")
    m.commande("cd /")
    m.commande("rmdir d")
    # La valeur s'affiche telle qu'elle est écrite.
    m.commande("echo $PROMPT", re.escape("%B%F{green}%n@%m%b %B%F{blue}[%*]%b %F{white}[%~]%f\n%F{blue}->%B %#%b%f") + "\n")
    # Invite sur deux lignes tapée au clavier : l'apostrophe ouverte attend la suite.
    m.taper("clear\n")
    m.attendre(r"^nsh> _?\s*\Z")
    m.taper("PROMPT='%F{green}%B%D{%H:%M}%b $(ls) %~%f\n")
    m.attendre(r"^\.\.\.> _")
    m.taper("%F{2}> '\n")
    m.attendre(r"^\d\d:\d\d \$\(ls\) /\n> _")
    heure, reste = m.formes(time.strftime("%H", time.gmtime()))
    if heure[1:] != (VERT, True) or reste != ("$(ls)/", VERT, False):
        raise Echec(f"invite changée : {heure} {reste}")
    # La correction d'une ligne ne réécrit que la seconde ligne de l'invite.
    m.taper("echo xok")
    for _ in range(2):
        m.touche("left")
    m.touche("backspace")
    m.taper("\n")
    m.attendre(r"^\d\d:\d\d \$\(ls\) /\n> echo ok\nok\n\d\d:\d\d \$\(ls\) /\n> _")
    # Invite plus longue qu'une ligne d'édition : la saisie passe dessous.
    m.taper("clear\n")
    m.taper("PROMPT='" + "0123456789" * 7 + "'\n")
    m.attendre(r"^(0123456789){7}\n_")
    m.taper("echo long\n")
    m.attendre(r"^(0123456789){7}\necho long\nlong\n(0123456789){7}\n_")
    # Sans PROMPT, l'invite simple. Une apostrophe oubliée se quitte par Ctrl+C.
    m.taper("unset PROMPT\n")
    m.attendre(r"^nsh>\s_")
    m.taper("echo 'a\n")
    m.attendre(r"^\.\.\.> _")
    m.taper("\x03\n")
    m.attendre(r"^saisie refusée : argument invalide\nnsh>\s_")


def essai(m, usb, avis):
    if usb:
        for n, chiffre in enumerate(m.attendre(r"clavier USB : (\d{6})", 60)[1]):
            m.attendre(rf"\({n}/6 reçus\)")
            m.taper(chiffre)
        # Sur l'image de clé, la question de la clé remplace aussitôt cet avis.
        m.attendre("Clavier USB accepté|Clé USB port")
        m.touche("shift")  # QEMU oublie le relâchement en cours quand le clavier est repris.
    m.attendre(r"^nsh> _", 60)
    m.commande("echo é à ç", "é à ç\n")
    m.commande("ls", "bienvenue.txt\ndocuments\n")
    m.commande("cat documents/poeme.txt", r"Le ciel est.*\n(.*\n)+Paul Verlaine, Sagesse\n")
    m.commande("wc documents/poeme.txt", "6 22 123 documents/poeme.txt\n")
    m.commande("cat documents/poeme.txt | wc -l", "6\n")
    m.commande("head -n 2 documents/nombres.txt", "Ligne 1\nLigne 2\n")
    m.commande("tail -n 2 documents/nombres.txt", "Ligne 199\nLigne 200\n")
    m.commande("cp bienvenue.txt copie.txt")
    m.commande("mkdir d")
    m.commande("mv copie.txt d/b.txt")
    m.commande("ls d", "b.txt\n")
    m.commande("rm d/b.txt")
    m.commande("rmdir d")
    m.commande("cat absent", "introuvable\nstatut 20\n")
    # Défilement complet.
    m.taper("cat documents/nombres.txt\n")
    m.attendre(r"^Ligne 199\nLigne 200\nnsh> _")
    # more : page suivante, puis q rend l'invite.
    m.taper("more documents/nombres.txt\n")
    m.attendre(r"^Ligne 1\nLigne 2\n")
    m.attendre(r"^--More--")
    m.taper(" ")
    m.attendre(r"^--More--\nLigne 2\d\n(.*\n)+--More--")
    m.taper("q")
    m.attendre(r"^--More--\nnsh> _")
    # vi : tout l'écran sans l'en-tête, écrire, se déplacer aux flèches, enregistrer.
    m.taper("vi essai.txt\n")
    m.attendre(r"\A_\n~\n(~\n)+vi \[NORMAL\] essai.txt \[nouveau\] 1:1\s*\Z")
    m.taper("ibonjour\nmonde\x1b")
    m.attendre(r"\Abonjour\nmonde\n~\n")
    m.touche("up")
    m.attendre(r"\[modifié\] 1:")
    if avis:
        avis_usb(m)
    m.taper(":wq!\n")
    m.attendre(r"\ANovaOS v(.*\n)+nsh> vi essai.txt\nnsh> _\s*\Z")
    m.commande("cat essai.txt", "bonjour\nmonde\n")
    # Le fichier ouvert est remplacé, avec ou sans « ! ».
    for ordre, lettre in (("wq", "a"), ("wq!", "b"), ("x", "c"), ("x!", "d")):
        m.taper("vi essai.txt\n")
        m.attendre(r"\A.onjour\nmonde\n~\n")
        m.taper(f"xi{lettre}\x1b:{ordre}\n")
        m.attendre(r"nsh> vi essai.txt\nnsh> _\s*\Z")
        m.commande("cat essai.txt", f"{lettre}onjour\nmonde\n")
    m.taper("vi essai.txt\n")
    m.attendre(r"\Adonjour\nmonde\n~\n")
    for ordre, lettre in (("w", "e"), ("w!", "f")):
        m.taper(f"i{lettre}\x1b:{ordre}\n")
        m.attendre("fichier enregistré")
    m.taper(":q\n")
    m.attendre(r"nsh> vi essai.txt\nnsh> _\s*\Z")
    m.commande("cat essai.txt", "fedonjour\nmonde\n")
    # Un autre fichier existant demande « ! », puis OUI.
    m.commande("cp bienvenue.txt copie.txt")
    m.taper("vi essai.txt\n")
    m.attendre(r"\Afedonjour\n")
    m.taper(":w copie.txt\n")
    m.attendre("fichier existant : ajouter ! pour le remplacer")
    m.taper(":w! copie.txt\n")
    m.attendre(r"remplacer le fichier existant « copie.txt » \? Saisir OUI")
    m.taper("NON\n")
    m.attendre("destination non autorisée")
    m.taper(":w! copie.txt\n")
    m.attendre(r"remplacer le fichier existant « copie.txt » \? Saisir OUI")
    m.taper("OUI\n")
    m.attendre("fichier enregistré")
    m.taper(":q\n")
    m.attendre(r"Entrée : OUI\nnsh> _\s*\Z")
    m.commande("cat copie.txt", "fedonjour\nmonde\n")
    m.taper("vi deux.txt\n")
    m.attendre(r"\[nouveau\] 1:1")
    m.taper("ia\x1b:w!\n")
    m.attendre("fichier enregistré")
    m.taper(":wq\n")
    m.attendre(r"nsh> vi deux.txt\nnsh> _")
    m.commande("cat deux.txt", "a\n?")
    # Édition de la ligne : flèches, début, fin, suppression, historique.
    m.taper("clear\n")
    m.attendre(r"^nsh> _?\s*\Z")
    m.taper("xcho ok")
    m.touche("home")
    m.touche("delete")
    m.taper("e")
    m.touche("end")
    m.taper("a\n")
    m.attendre(r"^nsh> echo oka\noka\nnsh> _")
    m.touche("up")
    m.attendre(r"^nsh> echo oka_?\s*\Z")
    m.taper("\n")
    essai_effacer(m)
    essai_manuel(m)
    essai_invite(m)
    # Sessions suivantes : mêmes fichiers, aucune page perdue.
    for n in range(4):
        m.taper("exit\n")
        m.attendre(r"Nouvelle session\.\nnsh> _")
        m.commande("cat essai.txt", "fedonjour\nmonde\n")
    journal = (m.d / "com1").read_text(errors="replace")
    libres = [int(x) for x in re.findall(r"phase=services_admis .* libres=(\d+)", journal)]
    # Relevé pendant le lancement : quelques dizaines de pages varient d'une session à
    # l'autre. Une perte les ferait baisser pour de bon. La première est relevée avant que les
    # comptes de la clé de démarrage soient lus, et ne compte pas.
    if len(libres) != 5 or max(libres[3:]) < libres[1] - 24:
        raise Echec(f"pages libres par session : {libres}")
    if journal.count("SESSION fin ok=true servie=true") != 4 or "Panique" in journal:
        raise Echec("fin de session")
    return libres


def main():
    if len(sys.argv) not in (3, 4) or sys.argv[3:] not in ([], ["clavier-usb"]):
        sys.exit(__doc__)
    m = PC(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), len(sys.argv) == 4)
    try:
        print("OK, pages libres par session :", essai(m, len(sys.argv) == 4, len(sys.argv) == 3 and sys.argv[1].endswith(".iso")))
    except Echec as e:
        sys.exit(f"ECHEC {e}")
    finally:
        m.arreter()


if __name__ == "__main__":
    main()
