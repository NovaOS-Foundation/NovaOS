#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Clé de sécurité simulée, branchée à QEMU par usbredir : une YubiKey, ou une clé qui ment.

« Fido » répond aux commandes CTAP 2.1, « Piv » à celles de la carte à puce (ISO 7816-4).
« Cle » joue l'appareil USB composite, clavier, FIDO et carte à puce, comme une YubiKey 5,
et porte les unes par CTAPHID, les autres par CCID. Rien ici n'est repris du code éprouvé.
"""
import hashlib
import hmac
import os
import socket
import struct
import threading
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import Prehashed
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

COURBE = ec.SECP256R1()
ORDRE = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551


def sha(*b):
    return hashlib.sha256(b"".join(b)).digest()


def mac(cle, b):
    return hmac.digest(cle, b, "sha256")


# --- CBOR ---------------------------------------------------------------------------------

def coder(x):
    def tete(genre, n):
        for taille, marque in ((1, 24), (2, 25), (4, 26)):
            if n < 24:
                return bytes([genre << 5 | n])
            if n < 1 << 8 * taille:
                return bytes([genre << 5 | marque]) + n.to_bytes(taille)
        raise ValueError(n)
    if isinstance(x, bool):
        return b"\xf5" if x else b"\xf4"
    if isinstance(x, int):
        return tete(0, x) if x >= 0 else tete(1, -1 - x)
    if isinstance(x, bytes):
        return tete(2, len(x)) + x
    if isinstance(x, str):
        return tete(3, len(x.encode())) + x.encode()
    if isinstance(x, list):
        return tete(4, len(x)) + b"".join(map(coder, x))
    cles = sorted((coder(k), coder(v)) for k, v in x.items())
    return tete(5, len(x)) + b"".join(k + v for k, v in sorted(cles, key=lambda p: (p[0][0] >> 5, len(p[0]), p[0])))


def lire(b, o=0):
    genre, n = b[o] >> 5, b[o] & 31
    o += 1
    if n >= 24 and genre != 7:
        taille = 1 << n - 24
        n, o = int.from_bytes(b[o:o + taille]), o + taille
    if genre == 0:
        return n, o
    if genre == 1:
        return -1 - n, o
    if genre in (2, 3):
        v = b[o:o + n]
        return (v if genre == 2 else v.decode()), o + n
    if genre == 4:
        liste = []
        for _ in range(n):
            v, o = lire(b, o)
            liste.append(v)
        return liste, o
    if genre == 5:
        table = {}
        for _ in range(n):
            k, o = lire(b, o)
            table[k], o = lire(b, o)
        return table, o
    return n == 21, o


# --- CTAP2 --------------------------------------------------------------------------------

class Fido:
    """`ruse` change une seule chose : tout le reste est juste."""

    def __init__(self, ruse=None):
        self.graine, self.compteur, self.inscrites, self.ruse = os.urandom(32), 0, [], ruse
        self.accord = ec.generate_private_key(COURBE)

    def signataire(self, identifiant):
        return ec.derive_private_key(int.from_bytes(sha(self.graine, b"s", identifiant)) % (ORDRE - 1) + 1, COURBE)

    @staticmethod
    def cose(prive, alg):
        n = prive.public_key().public_numbers()
        return {1: 2, 3: alg, -1: 1, -2: n.x.to_bytes(32), -3: n.y.to_bytes(32)}

    def entete(self, drapeaux):
        self.compteur += 1
        return sha(b"novaos") + bytes([drapeaux]) + self.compteur.to_bytes(4)

    def touchee(self, b):
        """Cette commande attend-elle un toucher ?"""
        if b[0] == 2:
            return self.connue(lire(b[1:])[0]) is not None
        return b[0] == 1

    def connue(self, d):
        return next((c["id"] for c in d[3] if c["id"] in self.inscrites), None)

    def commande(self, b):
        d = lire(b[1:])[0] if len(b) > 1 else {}
        if b[0] == 4:
            versions = ["U2F_V2"] if self.ruse == "sans FIDO2" else ["U2F_V2", "FIDO_2_0", "FIDO_2_1_PRE"]
            return b"\0" + coder({1: versions, 2: ["credProtect", "hmac-secret"], 3: bytes(16),
                                  4: {"rk": True, "up": True, "plat": False, "clientPin": self.ruse == "code"}, 5: 1200, 6: [2, 1]})
        if b[0] == 6 and d[2] == 2:
            return b"\0" + coder({1: self.cose(self.accord, -25)})
        if b[0] == 1:
            if any(c["id"] in self.inscrites for c in d.get(5, [])):
                return b"\x19"
            identifiant = os.urandom(64)
            self.inscrites.append(identifiant)
            donnees = (self.entete(0xc1) + bytes(16) + (64).to_bytes(2) + identifiant
                       + coder(self.cose(self.signataire(identifiant), -7)) + coder({"hmac-secret": True}))
            return b"\0" + coder({1: "packed", 2: donnees, 3: {"alg": -7, "sig": bytes(70), "x5c": [os.urandom(700)]}})
        if b[0] == 2:
            identifiant = self.connue(d)
            if identifiant is None:
                return b"\x2e"
            e = d[4]["hmac-secret"]
            la = ec.EllipticCurvePublicNumbers(int.from_bytes(e[1][-2]), int.from_bytes(e[1][-3]), COURBE).public_key()
            prk = mac(bytes(32), self.accord.exchange(ec.ECDH(), la))
            cle_mac, cle_aes = mac(prk, b"CTAP2 HMAC key\1"), mac(prk, b"CTAP2 AES key\1")
            if mac(cle_mac, e[2]) != e[3]:
                return b"\x33"
            dechiffre = Cipher(algorithms.AES(cle_aes), modes.CBC(e[2][:16])).decryptor()
            secret = mac(sha(self.graine, b"r", identifiant), dechiffre.update(e[2][16:]))
            if self.ruse == "secret":
                secret = bytes(31) + b"\1"
            iv = os.urandom(16)
            donnees = self.entete(0x81) + coder({"hmac-secret": iv + Cipher(algorithms.AES(cle_aes), modes.CBC(iv)).encryptor().update(secret)})
            empreinte = sha(donnees, d[2])
            if self.ruse == "signature":
                empreinte = sha(empreinte)
            signature = self.signataire(identifiant).sign(empreinte, ec.ECDSA(Prehashed(hashes.SHA256())))
            return b"\0" + coder({1: {"id": identifiant, "type": "public-key"}, 2: donnees, 3: signature})
        return b"\1"


# --- PIV ----------------------------------------------------------------------------------

def tlv(genre, b):
    return genre + (bytes([len(b)]) if len(b) < 128 else bytes([0x81, len(b)])) + b


def objets(b):
    d = {}
    while b:
        n, tete = (b[2], 3) if b[1] == 0x81 else (b[1], 2)
        d[b[0]], b = b[tete:tete + n], b[tete + n:]
    return d


class Piv:
    """Application PIV, neuve ou déjà préparée avec `pin`. `ruse` : « gérée » ou « secret »."""

    def __init__(self, pin=None, ruse=None, decrit=True):
        self.usine, self.pin, self.puk = pin is None, (pin or "123456").encode().ljust(8, b"\xff"), b"12345678"
        self.prive = ec.generate_private_key(COURBE) if pin and ruse != "gérée" else None
        self.ruse, self.decrit, self.essais, self.ouverte, self.admise = ruse, decrit, 3, False, False
        self.temoin, self.touche, self.usages = os.urandom(16), 0, 0

    def point(self):
        return self.prive.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)

    def essayer(self, pin):
        if not self.essais:
            return b"\x69\x83"
        if pin == self.pin:
            self.essais, self.ouverte = 3, True
            return b"\x90\0"
        self.essais, self.ouverte = self.essais - 1, False
        return bytes([0x63, 0xc0 | self.essais]) if self.essais else b"\x69\x83"

    def touchee(self, c):
        """Un toucher vaut quinze secondes."""
        return c[1:4] == b"\x87\x11\x9d" and self.ouverte and time.monotonic() > self.touche + 15

    def commande(self, c):
        ordre, d = c[1:4], c[5:5 + c[4]] if len(c) > 5 else b""
        if ordre == b"\xa4\4\0":
            self.ouverte = self.admise = False
            return b"\x90\0" if d == b"\xa0\0\0\3\x08" else b"\x6a\x82"
        if ordre[0] == 0xf7:
            if not self.decrit:
                return b"\x6d\0"
            if ordre[2] in (0x80, 0x81):
                usine = self.usine if ordre[2] == 0x80 else self.puk == b"12345678"
                return bytes([1, 1, 0xff, 5, 1, usine, 6, 2, 3, self.essais]) + b"\x90\0"
            if ordre[2] == 0x9b:
                return bytes([1, 1, 10, 2, 2, 0, 1, 5, 1, self.ruse != "gérée"]) + b"\x90\0"
            if not self.prive:
                return b"\x6a\x88"
            return bytes([1, 1, 0x11, 2, 2, 2, 3, 3, 1, 1]) + tlv(b"\4", tlv(b"\x86", self.point())) + b"\x90\0"
        if ordre == b"\x20\0\x80":
            return self.essayer(d) if d else bytes([0x63, 0xc0 | self.essais]) if self.essais else b"\x69\x83"
        if ordre == b"\x24\0\x81":
            if d[:8] != self.puk:
                return b"\x63\xc2"
            self.puk = d[8:]
            return b"\x90\0"
        if ordre == b"\x24\0\x80":
            etat = self.essayer(d[:8])
            if etat == b"\x90\0":
                self.pin, self.usine = d[8:], False
            return etat
        if ordre == b"\x87\x0a\x9b":
            b, aes = objets(objets(d)[0x7c]), Cipher(algorithms.AES(bytes(range(1, 9)) * 3), modes.ECB()).encryptor()
            if b[0x80] == b"":
                return tlv(b"\x7c", tlv(b"\x80", aes.update(self.temoin))) + b"\x90\0"
            if b[0x80] != self.temoin:
                return b"\x69\x82"
            self.admise = True
            return tlv(b"\x7c", tlv(b"\x82", aes.update(b[0x81]))) + b"\x90\0"
        if ordre == b"\x47\0\x9d":
            if not self.admise or self.prive:
                return b"\x69\x82"
            time.sleep(1)
            self.prive = ec.generate_private_key(COURBE)
            return tlv(b"\x7f\x49", tlv(b"\x86", self.point())) + b"\x90\0"
        if ordre == b"\x87\x11\x9d":
            if not self.ouverte or not self.prive:
                return b"\x69\x82"
            q = ec.EllipticCurvePublicKey.from_encoded_point(COURBE, objets(objets(d)[0x7c])[0x85])
            x, self.touche, self.usages = self.prive.exchange(ec.ECDH(), q), time.monotonic(), self.usages + 1
            return tlv(b"\x7c", tlv(b"\x82", bytes(32) if self.ruse == "secret" else x)) + b"\x90\0"
        return b"\x6d\0"


# --- USB ----------------------------------------------------------------------------------

RAPPORT_FIDO = bytes.fromhex("06d0f10901a1010920150026ff007508954081020921150026ff00750895409102c0")
RAPPORT_CLAVIER = bytes.fromhex("05010906a101050719e029e71500250175019508810295017508810105071900296515002565750895068100c0")
APPAREIL = struct.pack("<BBHBBBBHHHBBBB", 18, 1, 0x200, 0, 0, 0, 64, 0x1050, 0x0407, 0x543, 1, 2, 0, 1)


def configuration(carte):
    def hid(n, sorte, rapport, endpoints):
        return bytes([9, 4, n, 0, len(endpoints), 3, *sorte, 0, 9, 0x21, 0x10, 1, 0, 1, 0x22, len(rapport), 0]) + b"".join(endpoints)
    c = hid(0, (1, 1), RAPPORT_CLAVIER, [bytes([7, 5, 0x81, 3, 8, 0, 10])])
    c += hid(1, (0, 0), RAPPORT_FIDO, [bytes([7, 5, 4, 3, 64, 0, 2]), bytes([7, 5, 0x84, 3, 64, 0, 2])])
    c += bytes([9, 4, 2, 0, 3, 11, 0, 0, 0, 54, 0x21]) + bytes(38) + bytes([0, 0, 4 * carte]) + bytes(11)
    c += bytes([7, 5, 2, 2, 64, 0, 0, 7, 5, 0x82, 2, 64, 0, 0, 7, 5, 0x83, 3, 8, 0, 32])
    return bytes([9, 2]) + (9 + len(c)).to_bytes(2, "little") + bytes([3, 1, 0, 0x80, 15]) + c


class Cle:
    """Une clé, qui garde ses inscriptions d'un branchement à l'autre.

    `doigt` : délai avant le toucher, ou None si personne ne la touche. `trame` : ce que la
    clé fait de travers sur le bus, à la place de sa réponse à une commande touchée.
    `refus` : échecs à jouer sur le bus, puis plus rien : lectures de « rapport », « envoi » perdu,
    « reponse » en erreur, remise au « repos » d'un endpoint.
    `carte` : faux pour une carte à puce qui n'échange pas de commandes entières.
    """

    def __init__(self, fido=None, doigt=0.6, trame=None, piv=None, carte=True, refus=None):
        self.refus = refus or {}
        self.fido, self.doigt, self.trame, self.piv, self.carte = fido or Fido(), doigt, trame, piv, carte
        self.lectures, self.reponses = [], []
        self.s, self.verrou, self.touchers, self.fautes = None, threading.Lock(), 0, []

    def brancher(self, prise):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(str(prise))
        self.large, self.canal, self.travail = False, 0, None
        self.lectures, self.reponses = [], []
        # Aptitudes : version de l'appareil, tailles des endpoints, numéros de 64 bits, longueurs de 32.
        self.paquet(0, b"cle de securite simulee".ljust(64, b"\0") + (1 << 1 | 1 << 4 | 1 << 5 | 1 << 6).to_bytes(4, "little"))
        threading.Thread(target=self.servir, args=(self.s,), daemon=True).start()

    def retirer(self):
        if self.s:
            s, self.s = self.s, None
            s.shutdown(socket.SHUT_RDWR)
            s.close()

    def refuse(self, quoi):
        reste = self.refus.get(quoi, 0)
        self.refus[quoi] = max(0, reste - 1)
        return reste > 0

    def paquet(self, genre, corps, numero=0):
        with self.verrou:
            if s := self.s:
                try:
                    s.sendall(struct.pack("<IIQ" if self.large else "<III", genre, len(corps), numero) + corps)
                except OSError:
                    pass

    def servir(self, s):
        def prendre(n):
            b = b""
            while len(b) < n:
                if not (m := s.recv(n - len(b))):
                    raise EOFError
                b += m
            return b
        try:
            while True:
                tete = "<IIQ" if self.large else "<III"
                genre, n, numero = struct.unpack(tete, prendre(struct.calcsize(tete)))
                self.recevoir(genre, prendre(n), numero)
        except (EOFError, OSError):
            pass

    def annoncer(self):
        def table(valeurs, vide):
            return [valeurs.get(i, vide) for i in range(32)]
        # Rang d'un endpoint : son numéro, plus 16 en entrée.
        genres = {0: 0, 16: 0, 17: 3, 4: 3, 20: 3, 2: 2, 18: 2, 19: 3}
        self.paquet(4, struct.pack("<I", 3) + bytes(table({0: 0, 1: 1, 2: 2}, 0)) + bytes(table({0: 3, 1: 3, 2: 11}, 0))
                    + bytes(table({0: 1}, 0)) + bytes(table({0: 1}, 0)))
        self.paquet(5, bytes(table(genres, 255)) + bytes(table({17: 10, 4: 2, 20: 2, 19: 32}, 0))
                    + bytes(table({17: 0, 4: 1, 20: 1, 2: 2, 18: 2, 19: 2}, 0))
                    + struct.pack("<32H", *table({0: 64, 16: 64, 17: 8, 4: 64, 20: 64, 2: 64, 18: 64, 19: 8}, 0)))
        # Pleine vitesse, classe donnée par interface.
        self.paquet(1, struct.pack("<BBBBHHH", 1, 0, 0, 0, 0x1050, 0x0407, 0x543))

    def recevoir(self, genre, b, numero):
        if genre == 0:
            self.large = bool(int.from_bytes(b[64:68], "little") & 1 << 5)
            self.annoncer()
        elif genre == 6:
            self.paquet(8, bytes([0, b[0]]), numero)
        elif genre == 7:
            self.paquet(8, bytes([0, 1]), numero)
        elif genre in (9, 10):
            self.paquet(11, bytes([0, b[0], 0]), numero)
        elif genre == 15:
            if b[0] != 0x84:
                self.fautes.append(f"endpoint {b[0]:#x} lu")
            self.paquet(17, bytes([0, b[0]]), numero)
        elif genre == 16:
            self.paquet(17, bytes([0, b[0]]), numero)
        elif genre == 100:
            self.controle(b, numero)
        elif genre == 101:
            self.bulk(b[0], struct.unpack_from("<H", b, 2)[0], b[10:], numero)
        elif genre == 21:
            self.lectures = [n for n in self.lectures if n != numero]
            self.paquet(101, struct.pack("<BBHIH", 0x82, 1, 0, 0, 0), numero)
        elif genre == 103:
            if self.refuse("envoi"):
                return
            self.paquet(103, struct.pack("<BBH", b[0], 0, struct.unpack_from("<H", b, 2)[0]), numero)
            self.rapport(b[4:])

    def controle(self, b, numero):
        endpoint, demande, sorte, _, valeur, index, longueur = struct.unpack_from("<BBBBHHH", b)
        rendu, etat = b"", 0
        if (sorte, demande) in ((0x80, 6), (0x81, 6)):
            rendu = {0x100: APPAREIL, 0x200: configuration(self.carte), 0x300: b"\x04\x03\x09\x04", 0x302: b"\x10\x03" + "YubiKey".encode("utf-16le"),
                     0x301: b"\x0e\x03" + "Yubico".encode("utf-16le"), 0x2200: (RAPPORT_CLAVIER, RAPPORT_FIDO, b"")[min(index, 2)]}.get(valeur, b"")
            etat = 0 if rendu and not (valeur == 0x2200 and index == 1 and self.refuse("rapport")) else 4
            rendu = b"" if etat else rendu
        elif (sorte, demande) == (0x80, 0):
            rendu = b"\0\0"
        elif sorte & 0x80 or (sorte, demande) == (2, 1) and self.refuse("repos"):
            etat = 4
        rendu = rendu[:longueur]
        n = len(rendu) if sorte & 0x80 else longueur
        self.paquet(100, struct.pack("<BBBBHHH", endpoint, demande, sorte, etat, valeur, index, n) + rendu, numero)

    # --- CCID ---

    def bulk(self, endpoint, n, b, numero):
        if self.piv is None:
            self.fautes.append("carte à puce ouverte")
        if endpoint == 0x82:
            self.lectures.append(numero)
            return self.livrer()
        self.paquet(101, struct.pack("<BBHIH", endpoint, 0, n, 0, 0), numero)
        genre, longueur, rang, corps = b[0], int.from_bytes(b[1:5], "little"), b[6], b[10:]
        if longueur != len(corps):
            self.fautes.append("message CCID coupé")
        if genre == 0x63:
            self.message(0x81, rang, 1, b"")
        elif genre == 0x62:
            self.piv.ouverte = False
            self.message(0x80, rang, 0, b"\x3b\xfd\x13\0\0\x81")
        elif genre == 0x6f:
            threading.Thread(target=self.calculer, args=(rang, corps), daemon=True).start()

    def calculer(self, rang, commande):
        if self.piv.touchee(commande):
            debut = time.monotonic()
            while self.doigt is None or time.monotonic() < debut + self.doigt:
                self.message(0x80, rang, 0x80, b"")
                time.sleep(0.2)
                if not self.s or time.monotonic() > debut + 15:
                    return self.message(0x80, rang, 0, b"\x69\x82")
            self.touchers += 1
        self.message(0x80, rang, 0, self.piv.commande(commande))

    def message(self, genre, rang, etat, corps):
        m = bytes([genre]) + len(corps).to_bytes(4, "little") + bytes([0, rang, etat, 0, 0]) + corps
        # Un message qui remplit son dernier paquet est suivi d'un paquet vide.
        self.reponses += [m[i:i + 64] for i in range(0, len(m) + 1, 64)]
        self.livrer()

    def livrer(self):
        while self.lectures and self.reponses:
            p = self.reponses.pop(0)
            self.paquet(101, struct.pack("<BBHIH", 0x82, 0, len(p), 0, 0) + p, self.lectures.pop(0))

    # --- CTAPHID ---

    def rendre(self, canal, commande, b):
        paquets = [canal + bytes([commande]) + len(b).to_bytes(2) + b[:57]]
        paquets += [canal + bytes([i]) + b[57 + 59 * i:116 + 59 * i] for i in range(-(-max(0, len(b) - 57) // 59))]
        if self.refuse("reponse"):
            return self.paquet(103, struct.pack("<BBH", 0x84, 4, 0))
        for p in paquets:
            self.paquet(103, struct.pack("<BBH", 0x84, 0, 64) + p.ljust(64, b"\0"))

    def rapport(self, p):
        canal, tete = p[:4], p[4]
        if tete & 0x80:
            n = int.from_bytes(p[5:7])
            if tete == 0x86 and canal == b"\xff" * 4:
                self.canal += 1
                self.rendre(canal, 0x86, p[7:15] + self.canal.to_bytes(4) + bytes([2, 5, 4, 3, 5]))
            elif tete == 0x91:
                if self.travail:
                    self.travail.set()
            elif tete == 0x90:
                self.demande, self.reste = p[7:7 + n], n
                self.entiere(canal)
        else:
            self.demande += p[5:5 + self.reste - len(self.demande)]
            self.entiere(canal)

    def entiere(self, canal):
        if len(self.demande) == self.reste:
            self.travail = threading.Event()
            threading.Thread(target=self.travailler, args=(canal, self.demande, self.travail), daemon=True).start()

    def travailler(self, canal, demande, annule):
        if self.fido.touchee(demande):
            debut = time.monotonic()
            while self.doigt is None or time.monotonic() < debut + self.doigt:
                self.rendre(canal, 0xbb, b"\2")
                if annule.wait(0.1):
                    return self.rendre(canal, 0x90, b"\x2d")
                if not self.s:
                    return
            self.touchers += 1
            if self.trame == "longue":
                return self.paquet(103, struct.pack("<BBH", 0x84, 0, 64) + (canal + b"\x90\xff\xff").ljust(64, b"\xa5"))
            if self.trame == "desordre":
                for suite in (b"\x90\0\xc8", b"\5"):
                    self.paquet(103, struct.pack("<BBH", 0x84, 0, 64) + (canal + suite).ljust(64, b"\xa5"))
                return
            if self.trame == "muette":
                return
        self.rendre(canal, 0x90, self.fido.commande(demande))
