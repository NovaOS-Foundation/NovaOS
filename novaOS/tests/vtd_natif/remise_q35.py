# SPDX-License-Identifier: MIT
"""Q35, entrée explicite du seul profil de contrôle fermé."""
import json
import os
from pathlib import Path
import sys

from lire_remise_invitee import CAS, relire, selection


def main(args):
    os.umask(0o077)
    if len(args) == 2 and args[0] == "relire":
        serie = Path(args[1])
        print(json.dumps(relire(serie.read_text(errors="replace"), serie.parent.name)))
        return
    sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
    import isolation_q35 as q
    import oem_q35

    lecteur = Path(__file__).resolve()
    if args[:1] == ["campagne"] and len(args) > 1:
        oem_q35.campagne(q, selection(args[1:]), str(lecteur))
    elif len(args) == 4 and args[0] == "boot" and args[1] in CAS:
        q.demarrer(q.f.charger(False), q.f.R / args[1], args[3], args[2], lecteur=lecteur)
    else:
        raise SystemExit("campagne cas... | relire série")


if __name__ == "__main__":
    main(sys.argv[1:])
