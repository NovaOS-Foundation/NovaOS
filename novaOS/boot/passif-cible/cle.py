# SPDX-License-Identifier: MIT
"""Identification uniquement, pour une future opération autorisée sur macOS."""
import json
import plistlib
import re
import subprocess
import sys


def identite(nom, liste, p):
    entiers = [p[k] for k in ("WholeDisk", "Whole") if k in p]
    if not (re.fullmatch(r"disk[1-9][0-9]*", nom)
            and liste.get("WholeDisks", []).count(nom) == 1
            and p.get("DeviceIdentifier") == nom and p.get("DeviceNode") == "/dev/"+nom
            and entiers and all(v is True for v in entiers)
            and p.get("ParentWholeDisk", nom) == nom
            and p.get("VirtualOrPhysical", "Physical") == "Physical"
            and p.get("WritableMedia", True) is True
            and p.get("Internal") is False
            and p.get("BusProtocol") == "USB" and p.get("DeviceBlockSize") == 512
            and p.get("TotalSize", p.get("Size")) == 4_005_560_320
            and p.get("Size", 4_005_560_320) == 4_005_560_320
            and p.get("Writable") is True and p.get("MediaReadOnly") is not True
            and p.get("MediaName") and p.get("DeviceTreePath")):
        raise ValueError("Support non confirmé, arrêter / unconfirmed medium, stop")
    return json.dumps([nom, p["MediaName"], p["DeviceTreePath"], 4_005_560_320, 512])


if __name__ == "__main__":
    nom, = sys.argv[1:]
    if not re.fullmatch(r"disk[1-9][0-9]*", nom):
        raise SystemExit("Disque entier requis / whole disk required")

    def lire(*args):
        return plistlib.loads(subprocess.check_output(["/usr/sbin/diskutil", *args]))

    print(identite(nom, lire("list", "-plist", "external", "physical"),
                   lire("info", "-plist", "/dev/"+nom)))
