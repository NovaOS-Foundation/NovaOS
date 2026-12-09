# SPDX-License-Identifier: MIT
"""Observations Q35 en lecture seule. La fenêtre terminale reprend la VM par QMP."""
from hashlib import sha256
import io
from pathlib import Path
import struct
import subprocess
import tarfile
import time

NOVA = Path(__file__).resolve().parents[2]
BASE = NOVA.parent.parent
PARTAGE = BASE.parents[2] / "OS-worktrees"


def exiger(ok, motif):
    if not ok:
        raise ValueError(motif)


def empreinte(data):
    return sha256(data).hexdigest()


def original_inactif():
    from developpement import ARCHIVE_OFF, ARCHIVE_OFF_SHA, OFF
    archive = ARCHIVE_OFF.read_bytes()
    exiger(empreinte(archive) == ARCHIVE_OFF_SHA, "Archive 5M")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as t:
        ref = t.extractfile("inactif.fd").read()
    exiger(empreinte(ref) == OFF, "Original 5M inactif")
    return {"inactif": ref}


def fermeture(elf):
    # Le contrôle d'unicité interdit de deviner une adresse après changement de chaîne.
    lignes = subprocess.check_output(
        ["/opt/homebrew/opt/llvm/bin/llvm-nm", "-C", "--defined-only", elf], text=True)
    suffixe = " t <novaos::hardware::physical_dma::port_82574::Port>::fermer"
    adresse, = [int(x.split()[0], 16) for x in lignes.splitlines() if x.endswith(suffixe)]
    return adresse


def page(q, run, adresse):
    from observateur import page_physique
    return struct.pack("<512Q", *page_physique(q, run, adresse))


def anneaux(q, run, tables):
    # Ordre IOVA vérifié par la marche de tables, jamais l'ordre des cadres physiques.
    mapping = tables["iova"]
    exiger(set(mapping) == set("1234") and sorted(mapping.values()) == tables["cadres_ethernet"],
           "Correspondance des quatre pages")
    return {nom: page(q, run, mapping[str(i)])[:n].hex()
            for i, (nom, n) in enumerate((("tx", 16), ("rx", 16), ("emis", 60), ("recu", 60)), 1)}


def silence(q, run, journal, mode):
    from observateur import lecture, niv, stats
    delai = mode == "delai"
    avant = journal["tables_avant"]

    def echantillon():
        tables = niv(q, run, feuilles=(3, 3, 1, 2) if delai else (), route=False)
        exiger(tables == journal["tables_apres"], "Tables modifiées après le verdict")
        pages = avant["cadres_ethernet"] + avant["tables_domaine"]
        lignes = (run / "qemu.log").read_bytes().splitlines()
        return dict(commande=lecture(q, 0xe0038004, 4) & 65535, disque=stats(q),
                    pages=[empreinte(page(q, run, a)) for a in pages],
                    capture=empreinte((run / "ethernet.pcap").read_bytes()),
                    evenements=sum(x.startswith((b"e1000e_", b"vtd_")) for x in lignes),
                    tables=tables)

    q.call("stop")
    exiger(not q.call("query-status")["running"], "Début de fenêtre")
    debut = echantillon()
    q.call("cont")
    try:
        exiger(q.call("query-status")["running"], "Reprise QMP")
        t = time.monotonic_ns()
        time.sleep(2)
        duree = time.monotonic_ns() - t
        exiger(q.call("query-status")["running"], "VM arrêtée pendant la fenêtre")
    finally:
        q.call("stop")
    exiger(not q.call("query-status")["running"], "Fin de fenêtre")
    return dict(debut=debut, fin=echantillon(), duree_hote_ns=duree, vm_en_marche_aux_bornes=True)
