# SPDX-License-Identifier: MIT
"""Relire les preuves locales avant retrait des produits. Pas de nouvelle VM."""
from contextlib import redirect_stdout
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys


def check(ok, where):
    if not ok:
        raise ValueError(where)


def main(build, evidence):
    os.environ["NOVA_PROFIL_RETRAIT_Q35"] = "cuivre"
    tests = build / "system/novaOS/tests"
    sys.path[:0] = [str(tests/"ethernet_pci"), str(tests/"vtd_natif")]
    from tester_isolation import verifier

    previous = runpy.run_path(str(Path(__file__).resolve().parents[1] / "v025-isolation/verifier.py"))
    tech = "de70a3a0b3c5af877a997c4b8ea8dbe2752efe4c"
    reader = "b16b5f9b1d4c948751715556883bda1170ca8fbc"
    for record, key, revision, receipt in [
            ("guest-banc/entrees", ".novacoreutils.json", tech, "tech"),
            ("guest-arm/controle", "recu", tech, "tech"),
            ("observations/provenance", "recu", reader, "lecteur")]:
        raw = (evidence / (receipt + ".json")).read_bytes()
        obs = json.loads((evidence / (record + ".json")).read_bytes())
        check(obs["revision"] == json.loads(raw)["novaOS"] == revision, record)
        check(obs[key] == hashlib.sha256(raw).hexdigest(), receipt)
    for folder, level in [("guest-banc", "Ring3"), ("guest-arm", "EL0")]:
        with redirect_stdout(sys.stderr):
            verifier((evidence / folder / "serie.log").read_text(), level)
    guests = previous["invites"](evidence)
    binaries = previous["binaires"](build)
    check({n for n, b in binaries.items() if not b["identite_charge"]} == {"products/q35"}, "ELF")
    check(all((b["avant"] == b["apres"]) == b["identite_charge"] for b in binaries.values()), "octets")
    proof = json.loads((evidence / "observations/provenance.json").read_text())
    check(proof["elf"] == binaries["products/q35"]["apres"], "Q35")
    check(proof["pilote"] == "3b9badd543bf872e28f79d1bda243f1e732c7346ab31bcef2a839b8ff23a6f5c", "pilote")
    check(set(guests) == {"Ring3", "EL0", "multi-msi", "multi-msix", "multi-faute",
                         "multi-piloteperdu", "irqinattendue"}, "profils")
    print(json.dumps(dict(construction=tech, lecteur=reader, elf=binaries, invites=guests),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
