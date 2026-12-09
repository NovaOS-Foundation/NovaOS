# SPDX-License-Identifier: MIT
"""Échange NV25 entre deux ports modélisés, sans interface réseau de l'hôte."""
import argparse
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import select
import struct
import subprocess
import time

from premier_echange import corroborer, exiger, lire_json, trame, verifier

STATION = bytes.fromhex("020000000001")
PAIR = bytes.fromhex("020000000002")
PROFILS = ("tgp", "alx", "82574")
ORIGINE = "modele-Nic-Bus-sans-materiel"
ROLES = ("station", "pair")


def empreinte(data):
    return sha256(data).hexdigest()


def octets(s, taille):
    exiger(type(s) is str and len(s) == 2 * taille, "taille hexadécimale")
    data = bytes.fromhex(s)
    exiger(data.hex() == s, "hexadécimal canonique")
    return data


def repondre(recue):
    """Le pair ne reçoit pas le défi en argument. Il le lit sur son propre RX."""
    exiger(len(recue) == 60 and recue[:18] == PAIR + STATION + b"\x88\xb5NV25"
           and recue[34] == 1 and any(recue[18:34])
           and sha256(recue[:35]).digest()[:25] == recue[35:], "requête NV25 du pair")
    reponse = recue[6:12] + recue[:6] + recue[12:34] + b"\x02"
    return reponse + sha256(reponse).digest()[:25]


def enregistrer(path, objet):
    with path.open("x", encoding="utf-8") as f:
        json.dump(objet, f, sort_keys=True, indent=2)
        f.write("\n")


@contextmanager
def extremite(exe, profil, role, dossier):
    # Nombres fictifs propres à l'ouverture. Aucune valeur ne vaut un titre matériel.
    boot = secrets.token_hex(16)
    epoch = secrets.randbelow(2**64 - 1) + 1
    with (dossier / (role + ".jsonl")).open("xb") as trace:
        with subprocess.Popen([str(exe), profil, role, boot, str(epoch)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
            def lire(commande=None):
                if commande is not None:
                    process.stdin.write((commande + "\n").encode("ascii"))
                    process.stdin.flush()
                # Un échange à la fois, sans file de réponses anticipées.
                limite = time.monotonic() + 5
                brut = bytearray()
                while not brut.endswith(b"\n"):
                    reste = limite - time.monotonic()
                    exiger(reste > 0 and select.select([process.stdout], [], [], reste)[0],
                           "processus muet " + role)
                    bloc = os.read(process.stdout.fileno(), 4096)
                    exiger(bloc, "fin prématurée " + role)
                    trace.write(bloc)
                    trace.flush()
                    brut.extend(bloc)
                ligne = lire_json(brut)
                exiger("refus" not in ligne, f"{role} refuse {ligne}")
                return ligne

            try:
                debut = lire()
                exiger((debut["role"], debut["profil"], debut["demarrage"],
                        debut["compteurs"]["bail"]) == (role, profil, boot, epoch),
                       "identité à l'ouverture")
                yield lire
                process.stdin.close()
                exiger(process.wait(timeout=5) == 0 and not process.stdout.read(),
                       "fin du témoin " + role)
            finally:
                # Sur interruption du pont, EOF fait retirer le modèle encore ouvert.
                if not process.stdin.closed:
                    process.stdin.close()
                if process.poll() is None:
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                trace.write(process.stdout.read())


def livrer(destination, fil):
    return destination("rx " + fil.hex())


def traverser(source, destination, demande, capture, pont):
    # Le pont enregistre les octets sortis de Nic, distincts de la copie TX
    # avant consommation et de la copie RX lue après la complétion distante.
    sortie = source("tx " + demande.hex())
    fil = octets(sortie["fil"], 60)
    pont["sorties"] += 1
    sec, ns = divmod(time.time_ns(), 10**9)
    capture.write(struct.pack("<IIII", sec, ns, len(fil), len(fil)) + fil)
    capture.flush()
    pont["captures"] += 1
    entree = livrer(destination, fil)
    if entree is None:
        pont["pertes"] += 1
        raise ValueError("perte dans le pont")
    recue = octets(entree["rx"], 60)
    pont["livraisons"] += 1
    # Une capture et même une livraison ne rendent aucun crédit au port.
    source("completion")
    return recue


def executer(exe, station, pair, dossier):
    dossier.mkdir(mode=0o700, exist_ok=False)
    defi = secrets.token_bytes(16)
    exiger(any(defi), "défi nul")
    enregistrer(dossier / "essai.json", dict(origine=ORIGINE, defi=defi.hex(),
                                             station=station, pair=pair))
    pont = dict(sorties=0, captures=0, livraisons=0, pertes=0)
    with ExitStack() as contextes:
        contextes.callback(enregistrer, dossier / "pont.json", pont)
        s = contextes.enter_context(extremite(exe, station, "station", dossier))
        p = contextes.enter_context(extremite(exe, pair, "pair", dossier))
        capture = contextes.enter_context((dossier / "pont.pcap").open("xb"))
        capture.write(struct.pack("<IHHIIII", 0xa1b23c4d, 2, 4, 0, 0, 60, 1))
        recue = traverser(s, p, trame(PAIR, STATION, defi, 1), capture, pont)
        retour = traverser(p, s, repondre(recue), capture, pont)
        exiger(retour == trame(STATION, PAIR, defi, 2), "réponse NV25 de la station")
        s("retrait")
        p("retrait")
        s("silence")
        p("silence")
    # Ne produire le bilan qu'après les sorties normales ET la relecture.
    bilan, preuve = rapprocher(dossier)
    enregistrer(dossier / "bilan-v1.json", bilan)
    enregistrer(dossier / "modele.json", preuve)
    return preuve


def champs(objet, *noms):
    exiger(type(objet) is dict and set(objet) == set(noms), "champs du relevé")


def egal(entree, attendu, cause):
    # JSON distingue un compteur entier de true, 1.0 ou "1".
    exiger(json.dumps(entree, sort_keys=True) == json.dumps(attendu, sort_keys=True), cause)


def relever(dossier, role, profil):
    lignes = (dossier / (role + ".jsonl")).read_bytes().splitlines()
    exiger(len(lignes) == 6, "journal incomplet ou surnuméraire " + role)
    debut, un, deux, trois, retrait, fin = map(lire_json, lignes)
    champs(debut, "role", "profil", "demarrage", "compteurs")
    exiger(debut["role"] == role and debut["profil"] == profil and profil in PROFILS
           and any(octets(debut["demarrage"], 16)), "provenance " + role)
    tx, credit, rx = (un, deux, trois) if role == "station" else (deux, trois, un)
    avant = debut["compteurs"]
    apres = trois["compteurs"]
    ferme = fin["compteurs"]
    champs(avant, "tx", "rx", "pertes", "erreurs", "bail")
    # Le modèle ouvre un port neuf par processus. Le comparateur v1 accepte
    # aussi des compteurs initiaux non nuls pour les autres producteurs.
    egal(avant, dict(tx=0, rx=0, erreurs=0, pertes=0, bail=avant["bail"]), "port neuf")
    initial_tx = avant if role == "station" else dict(avant, rx=1)
    egal(tx["compteurs"], initial_tx, "crédit prématuré " + role)
    egal(credit["compteurs"], dict(initial_tx, tx=1), "progression TX " + role)
    egal(rx["compteurs"], dict(avant, rx=1, tx=int(role == "station")), "progression RX " + role)
    egal(retrait, dict(acquits=2, quarantaine=0, compteurs=apres), "retrait " + role)
    egal(fin, dict(sondes_refusees=True, compteurs=apres), "silence " + role)
    champs(rx, "rx", "irq_rx", "retour", "compteurs")
    alx = profil == "alx"
    champs(tx, "tx", "fil", "compteurs")
    champs(credit, "irq_tx", "credit", "compteurs",
           "consommations_modele" if alx else "dd")
    egal([credit["credit"], credit["irq_tx"], rx["irq_rx"]],
         [1, 0x8000, 0x10000] if alx else [1, 1, 0x80], "crédit ou IRQ")
    if alx:
        egal(credit["consommations_modele"], 1, "consommation ALX modélisée")
        attendu = struct.pack("<IIII", 1 << 16, 0, 0, 0x80000040)
    else:
        # Descripteurs de la première case du modèle verrouillé, hors FCS.
        exiger(octets(credit["dd"], 16) == struct.pack("<QHBBI", 0x100000, 60, 0, 11, 1),
               "descripteur TX Intel")
        attendu = struct.pack("<QIHxx", 0, 3, 60)
    exiger(octets(rx["retour"], 16) == attendu, "descripteur RX")
    exiger(tx["tx"] == tx["fil"], "copie TX et sortie du contrôleur")
    return dict(tx=empreinte(octets(tx["tx"], 60)), rx=empreinte(octets(rx["rx"], 60)),
                avant=avant, apres=apres, ferme=ferme), debut["demarrage"]


def rapprocher(dossier):
    essai = lire_json((dossier / "essai.json").read_bytes())
    champs(essai, "origine", "defi", *ROLES)
    exiger(essai["origine"] == ORIGINE, "origine du banc")
    defi = octets(essai["defi"], 16)
    station, a = relever(dossier, "station", essai["station"])
    pair, b = relever(dossier, "pair", essai["pair"])
    exiger(a != b, "identités de démarrage confondues")
    bilan = dict(version=1, defi=defi.hex(), station=station, pair=pair)
    with (dossier / "pont.pcap").open("rb") as f:
        cap = verifier(f, STATION, PAIR, defi, station["tx"], station["rx"])
    preuve = corroborer(cap, defi, bilan)
    pont = lire_json((dossier / "pont.json").read_bytes())
    egal(pont, dict(sorties=2, captures=2, livraisons=2, pertes=0), "pont incomplet")
    preuves = ("pont.json", "essai.json", "station.jsonl", "pair.jsonl", "pont.pcap")
    preuve.update(origine=ORIGINE, confinement_physique_demontre=False,
                  sources={n: empreinte((dossier / n).read_bytes()) for n in preuves})
    return bilan, preuve


def relire(dossier):
    bilan, preuve = rapprocher(dossier)
    egal(lire_json((dossier / "bilan-v1.json").read_bytes()), bilan, "bilan publié")
    egal(lire_json((dossier / "modele.json").read_bytes()), preuve, "preuve publiée")
    return preuve


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="action", required=True)
    produire = modes.add_parser("echanger")
    produire.add_argument("executable", type=Path)
    produire.add_argument("station", choices=PROFILS)
    produire.add_argument("pair", choices=PROFILS)
    produire.add_argument("sortie", type=Path)
    modes.add_parser("relire").add_argument("sortie", type=Path)
    args = cli.parse_args()
    if args.action == "echanger":
        executer(args.executable.resolve(strict=True), args.station, args.pair, args.sortie)
    print(json.dumps(relire(args.sortie), sort_keys=True))
