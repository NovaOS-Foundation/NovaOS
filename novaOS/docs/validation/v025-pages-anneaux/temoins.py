# SPDX-License-Identifier: MIT
"""Relire les témoins du candidat avec les contrôles historiques à identités explicites."""
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

REV = "1f4961b3ebfb762e209aab41d3193f0fd9019887"
KERNEL = "fe9c48d1a1f8d05d3f32aa0ac161600309d32844"
DRIVERS = "a06e57caa4de18776c406208b76339e7399a2721"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"
RECU = "f33c771b923079c734e5b7018cd01fac2903d9d253efa3e1ec15ab7669deadfa"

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


def stockage(a):
    reçu(a)
    p = V/"v025-pcie-autonome/relire.py"
    exige(sha(p)=="6f06017ae7aff28a8f48676a844d271a984414a2d60ae41bf9ba595af6a523ba", "lecteur PCIe")
    # Comme au lot 7, spécialiser uniquement les identités. Le fichier
    # historique reste à sa révision. Drivers y est une constante littérale.
    s = p.read_text()
    ancien = '"b45d81074acc65425c54c52d57370d24b0d0ab0e"'
    exige(s.count(ancien)==1, "ancre Drivers")
    r = ModuleType("stockage_invite")
    r.__file__ = str(p)
    exec(compile(s.replace(ancien,json.dumps(DRIVERS)),str(p),"exec"),r.__dict__)
    r.REV, r.KERNEL = REV, KERNEL
    return {m:r.fichier(a,m,"campagne") for m in ("nvme","ahci")}


if __name__=="__main__":
    action = sys.argv[1]
    a = Path(sys.argv[2]).resolve()
    reçu(a)
    if action=="stockage":
        print(json.dumps(stockage(a),sort_keys=True,indent=2))
    elif action=="conserver":
        sys.path.insert(0,str(V/"v025-net5"))
        import conserver
        conserver.REV = REV
        conserver.garder(Path(sys.argv[3]),a/"preuves")
    elif action=="carte":
        sys.path.insert(0,str(V/"v025-net5"))
        import rapprocher
        rapprocher.REV, rapprocher.RECU = REV, RECU
        print(json.dumps(rapprocher.relire(a/"preuves",False),sort_keys=True,indent=2))
    else:
        raise ValueError(action)
