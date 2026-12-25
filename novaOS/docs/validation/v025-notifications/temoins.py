# SPDX-License-Identifier: MIT
"""Relire les témoins du candidat avec les contrôles historiques à identités explicites."""
import hashlib
import json
from pathlib import Path

REV = "5c907112ac6237ef5c0733d3e652aea2e5863f29"
KERNEL = "db59f6da6b7187e3448488669130d39ebae37146"
DRIVERS = "a06e57caa4de18776c406208b76339e7399a2721"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"

RECU = "6ee52aff93d1ab98b651c6e8e07bc1ec5d2ebf16fa01a1c068bbd1de6652feef"

V = Path(__file__).resolve().parents[1]


def exige(ok, motif):
    if not ok:
        raise ValueError(motif)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def reçu(a):
    p = a/"tech.json"
    exige(sha(p)==RECU, "reçu différent")
    d = json.loads(p.read_bytes())
    exige(len(d)==10 and (d["novaOS"],d["novaKernel"]["commit"],d["novaDrivers"]["commit"],
          d["novaNet"]["commit"])==(REV,KERNEL,DRIVERS,NET), "identités")
