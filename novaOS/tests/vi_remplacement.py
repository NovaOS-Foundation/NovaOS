#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""vi enregistre par-dessus un fichier existant, puis coupure à chaque écriture du disque.

QEMU consigne dans l'ordre chaque écriture et chaque FLUSH du disque virtuel (pilote
blklogwrites). Le banc reconstruit ensuite le disque tel qu'une coupure pouvait le
laisser, et l'outil hôte NovaFS y relit les fichiers. Chaque fichier doit être entier,
dans une version connue, et jamais antérieure à celle que vi a annoncée enregistrée.

Trois disques par écriture : tout ce qui précède est arrivé ; seule cette écriture
est arrivée depuis le dernier FLUSH ; elle est coupée entre deux secteurs. Une coupure
au milieu d'un secteur reste hors du banc : NovaFS refuse alors le montage, comme
pour toute autre écriture. Voir novafs-p9-ancres-dechirees.md.

Usage : vi_remplacement.py [--secteur 512|4096]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

import cli
from cli import HOST, ROOT, Terminal

BLOCS = 1024
PETIT = "un\ndeux\n".encode()
GRAND = b"".join(b"ligne %05d du grand fichier\n" % i for i in range(5000))
AUTRE = b"ancien contenu\n"
GROS = b"g" * 63 + b"\n"
GROS *= 2_300_000 // 64


def image_neuve(dossier, secteur, fichiers):
    ordres = []
    for nom, octets in fichiers.items():
        ordres.append(f"create /{nom}")
        ordres += [f"write /{nom} {i} {octets[i:i + 32768].hex()}" for i in range(0, len(octets), 32768)]
    image = dossier / "volume.raw"
    with (dossier / "base.raw").open("x+b") as brut, image.open("xb") as sortie:
        r = subprocess.run([HOST, "script", str(BLOCS), str(secteur)], input=("\n".join(ordres) + "\n").encode(),
                           stdout=brut, stderr=subprocess.PIPE, check=True)
        ids = re.search(rb"FS=(\w+) LV=(\w+)", r.stderr).groups()
        brut.seek(0)
        subprocess.run([HOST, "migrate-content-p9", str(BLOCS), str(secteur), *ids], stdin=brut, stdout=sortie, check=True)
    return image, ids


class Volume:
    """Lecteur hôte, indépendant de l'invité."""

    def __init__(self, image, secteur, ids):
        self.image, self.secteur, self.ids = image, secteur, ids
        self.hote("verify", *ids)
        fentes = re.findall(rb"slot=(\d+) g\xc3\xa9n\xc3\xa9ration=(\d+)", self.hote("inspect"))
        self.fente = max(fentes, key=lambda f: int(f[1]))[0]

    def hote(self, ordre, *arguments):
        with self.image.open("rb") as brut:
            r = subprocess.run([HOST, ordre, str(BLOCS), str(self.secteur), *arguments], stdin=brut, capture_output=True)
        assert r.returncode == 0, (ordre, arguments, r.stderr)
        return r.stdout

    def lire(self, nom):
        return self.hote("salvage", *self.ids, self.fente, "/" + nom)


class Session(Terminal):
    def envoyer(self, texte):
        self.vm.stdin.write(texte.encode())

    def voir(self, texte):
        return self.until(texte.encode())

    def ouvrir(self, commande):
        self.envoyer(commande + "\n")
        self.voir("vi [NORMAL]")

    def quitter(self, ordre=":q"):
        self.envoyer(ordre + "\r")
        self.voir("[statut sortie 0]")
        self.voir("nsh> ")

    def enregistrer(self, ordre=":w"):
        self.envoyer(ordre + "\r")
        assert "Saisir OUI" not in self.voir("fichier enregistré").decode(errors="replace")


def consigner(commande, journal):
    """Placer blklogwrites entre le format brut et le fichier du disque."""
    def machine(arch, secteur, image, *reste, **options):
        cmd, env = commande(arch, secteur, image, *reste, **options)
        i, = [i for i, a in enumerate(cmd) if str(a).startswith("if=none,id=d,file=")]
        cmd[i] = cmd[i].replace(f"file={image.resolve()}", ",".join((
            "file.driver=blklogwrites", "file.file.driver=file", f"file.file.filename={image.resolve()}",
            "file.log.driver=file", f"file.log.filename={journal}", f"file.log-sector-size={secteur}")))
        return cmd, env
    return machine


def entrees(journal, secteur):
    """Écritures (début, octets) et FLUSH (None), avec leur fin dans le journal."""
    b = journal.read_bytes()
    magie, version, _, taille = struct.unpack_from("<QQQI", b)
    assert (magie, version, taille) == (0x6A736677736872, 1, secteur)
    at, suite = secteur, []
    while at + 32 <= len(b):
        debut, n, drapeaux, _ = struct.unpack_from("<QQQQ", b, at)
        at += secteur
        assert drapeaux in (0, 1), "seulement des écritures et des FLUSH"
        if drapeaux == 1:
            assert n == 0
            suite.append((None, at))
        elif n:
            suite.append(((debut * secteur, b[at:at + n * secteur]), at + n * secteur))
            at += n * secteur
        else:
            break  # Fin des entrées.
    return suite


def coupures(secteur, dossier):
    """Enregistrements répétés, puis relecture de chaque disque possible."""
    versions = {"petit": [PETIT], "grand": [GRAND], "autre": [AUTRE]}
    image, ids = image_neuve(dossier, secteur, {n: v[0] for n, v in versions.items()})
    depart = image.read_bytes()
    journal = dossier / "ecritures.log"
    journal.touch()
    acquis = []
    ordinaire, cli.machine = cli.machine, consigner(cli.machine, journal)
    try:
        with Session("x86_64", secteur, image, "vi-remplacement", test=True) as t:
            t.until(b"nsh> ")

            def note(nom, octets):
                versions[nom].append(octets)
                acquis.append((journal.stat().st_size, nom, len(versions[nom]) - 1))

            t.ouvrir("vi petit")
            for i, ordre in enumerate((":w", ":w!", ":w /petit")):
                t.envoyer("iA\x1b")
                t.enregistrer(ordre)
                note("petit", b"A" * (i + 1) + PETIT)
            t.quitter()
            t.ouvrir("vi grand")
            t.envoyer("iZ\x1b")
            t.enregistrer()
            note("grand", b"Z" + GRAND)
            t.quitter()
            t.ouvrir("vi petit")
            t.envoyer(":w! autre\r")
            t.voir("nsh : remplacer le fichier existant « autre » ? Saisir OUI puis Entrée : ")
            t.envoyer("OUI\r")
            t.voir("fichier enregistré")
            note("autre", versions["petit"][-1])
            t.quitter()
            t.exit()
    finally:
        cli.machine = ordinaire
    suite = entrees(journal, secteur)

    def poser(disque, ecriture, octets=None):
        debut, donnees = ecriture
        donnees = donnees[:octets]
        disque[debut:debut + len(donnees)] = donnees

    def disques():
        stable, cache, sur, attendus = bytearray(depart), bytearray(depart), 0, dict.fromkeys(versions, 0)
        for ecriture, fin in suite:
            if ecriture is None:
                stable, sur = bytearray(cache), fin
                for position, nom, rang in acquis:
                    if position <= sur:
                        attendus[nom] = rang
                yield "FLUSH", bytes(stable), dict(attendus)
                continue
            dechire = bytearray(cache)
            poser(dechire, ecriture, max(secteur, len(ecriture[1]) // 2 // secteur * secteur))
            seule = bytearray(stable)
            poser(seule, ecriture)
            poser(cache, ecriture)
            for genre, disque in (("dechiree", dechire), ("seule", seule), ("toutes", cache)):
                yield genre, bytes(disque), dict(attendus)

    def relire(cas):
        genre, octets, attendus = cas
        with tempfile.NamedTemporaryFile(dir="/dev/shm" if Path("/dev/shm").is_dir() else dossier) as f:
            f.write(octets)
            f.flush()
            v = Volume(Path(f.name), secteur, ids)
            rangs = {}
            for nom, connues in versions.items():
                lu = v.lire(nom)
                assert lu in connues, (genre, nom, len(lu), lu[:80])
                rangs[nom] = connues.index(lu)
                assert rangs[nom] >= attendus[nom], (genre, nom, "version annoncée perdue")
        return tuple(rangs.values())

    # Deux disques identiques ne sont relus qu'une fois, avec l'attente la plus forte.
    uniques = {}
    total = 0
    for genre, octets, attendus in disques():
        total += 1
        avant = uniques.get(octets)
        if avant:
            attendus = {n: max(attendus[n], avant[1][n]) for n in attendus}
        uniques[octets] = (genre, attendus)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        vus = set(pool.map(relire, ((g, o, a) for o, (g, a) in uniques.items())))
    assert {nom: {v[i] for v in vus} for i, nom in enumerate(versions)} == {
        nom: set(range(len(v))) for nom, v in versions.items()}, "chaque version doit apparaître"

    # Un disque coupé en pleine copie se rouvre, et le même fichier s'enregistre encore.
    milieu = next(fin for fin, nom, _ in acquis if nom == "grand")
    copie = [e for e, fin in suite if fin <= milieu and e]
    reprise = dossier / "reprise.raw"
    disque = bytearray(depart)
    for e in copie[:-6]:
        poser(disque, e)
    reprise.write_bytes(disque)
    assert Volume(reprise, secteur, ids).lire("grand") == GRAND
    with Session("x86_64", secteur, reprise, "vi-remplacement-reprise", test=True) as t:
        t.until(b"nsh> ")
        t.ouvrir("vi grand")
        t.envoyer("iR\x1b")
        t.enregistrer()
        t.quitter()
        t.exit()
    assert Volume(reprise, secteur, ids).lire("grand") == b"R" + GRAND
    return dict(ecritures=sum(e is not None for e, _ in suite), flush=sum(e is None for e, _ in suite),
                disques=total, disques_distincts=len(uniques), reprise=True)


def usages(secteur, dossier):
    image, ids = image_neuve(dossier, secteur, {"grand": GRAND, "autre": AUTRE, "gros": GROS, "petit": PETIT})
    with Session("x86_64", secteur, image, "vi-remplacement-usages", test=True) as t:
        t.until(b"nsh> ")
        # La place manque pour deux exemplaires : l'ancien reste, le texte aussi.
        t.ouvrir("vi gros")
        t.envoyer("iZ\x1b:w\r")
        t.voir("espace insuffisant")
        t.quitter(":q!")
        t.line("rm gros")
        # Suite non lue : elle vient du nouveau fichier après chaque enregistrement.
        t.ouvrir("vi grand")
        t.envoyer("iZ\x1b")
        t.enregistrer()
        t.envoyer("iéé\x1b")
        t.enregistrer()
        t.envoyer("Goqueue\x1b")
        t.enregistrer()
        t.envoyer("ggx")
        t.enregistrer(":w!")
        # 4 Mio de volume, plus de 6 Mio enregistrés : la place des anciens est rendue.
        for _ in range(40):
            t.envoyer("iB\x1b")
            t.enregistrer()
        t.quitter()
        # Sans « ! », sans OUI ou vers un répertoire : rien ne change.
        t.line("mkdir d")
        t.ouvrir("vi petit")
        t.envoyer(":w autre\r")
        t.voir("fichier existant : ajouter ! pour le remplacer")
        t.envoyer(":w! autre\r")
        t.voir("Saisir OUI puis Entrée : ")
        t.envoyer("oui\r")
        t.voir("destination non autorisée")
        t.envoyer(":w! d\r")
        t.voir("est un répertoire")
        t.quitter()
        # Un autre acteur remplace le fichier ouvert : conflit, même avec « ! ».
        t.ouvrir("vi vi-essai.nsh")
        t.envoyer("iprive\x1b")
        t.quitter(":wq")
        t.ouvrir("@probe vi-concurrence")
        t.envoyer("iX\x1b:w\r")
        t.voir("conflit : la source a changé")
        t.envoyer("j:w!\r")
        t.voir("conflit : la source a changé")
        t.quitter(":q!")
        t.ouvrir("@probe vi-revoque")
        t.envoyer("iX\x1b:w\r")
        t.voir("capacité révoquée")
        t.quitter(":q!")
        t.line("ls -a", absent=[b".nova-copie-"])
        t.line("cp petit autre", has=["existe déjà"])
        t.exit()
    v = Volume(image, secteur, ids)
    attendus = {"grand": b"B" * 40 + "é".encode() + b"Z" + GRAND + b"\nqueue", "autre": AUTRE, "petit": PETIT, "vi-essai.nsh": b"tiers\n"}
    for nom, octets in attendus.items():
        lu = v.lire(nom)
        assert lu == octets, (nom, len(lu), len(octets), lu[:60], lu[-60:])
    return dict(espace_insuffisant=True, suite_relue=True, enregistrements_de_suite=44, conflit=True, revocation=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--secteur", type=int, choices=(512, 4096), default=512)
    p.add_argument("--partie", choices=("coupures", "usages"))
    a = p.parse_args()
    for partie in (coupures, usages):
        if a.partie in (None, partie.__name__):
            with tempfile.TemporaryDirectory(prefix="nova-vi-") as d:
                r = dict(secteur=a.secteur, partie=partie.__name__, **partie(a.secteur, Path(d).resolve()))
            (ROOT / "build" / f"vi-remplacement-{partie.__name__}-{a.secteur}.json").write_text(json.dumps(r) + "\n")
            print(r, flush=True)
