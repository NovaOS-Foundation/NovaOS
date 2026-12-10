# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur documentaire sur copies de relevés, sans démarrage."""
from pathlib import Path
import json
import shutil
import sys
import tempfile
from preuves import check, report


def main():
    system, original, build = map(Path, sys.argv[1:])
    report(system, original, "net2", build)
    with tempfile.TemporaryDirectory(dir=system.parent) as tmp:
        dst = Path(tmp)
        for arch in ("q35", "arm"):
            (dst/arch).mkdir()
            files = ["controle.json", "serie.log", "negatifs", "contre"]
            if arch == "q35":
                files.extend(["retrait.json", "entrees.json"])
            for name in files:
                shutil.copyfile(original/arch/name, dst/arch/name)
        tests = [
            ("q35/retrait.json", ("copie_supprimee",), False, "q35"),
            ("q35/controle.json", ("ovmf","apres","bases","db"), None, "bases"),
            ("arm/controle.json", ("controle","apres","bases","PK"), "inconnue", "bases"),
            ("arm/controle.json", ("acteur",), "0"*64, "construction"),
            ("q35/entrees.json", ("revision",), "0"*40, "provenance"),
            ("arm/controle.json", ("resultat","cycles"), 0, "relecture"),
        ]
        for name, keys, value, error in tests:
            path = dst/name
            raw = path.read_bytes()
            obj = node = json.loads(raw)
            for k in keys[:-1]:
                node = node[k]
            check(node[keys[-1]] != value, "mutation sans effet")
            node[keys[-1]] = value
            path.write_text(json.dumps(obj))
            try:
                report(system, dst, "net2", build)
            except ValueError as exc:
                check(str(exc) == error, str(exc))
            else:
                raise AssertionError(keys)
            path.write_bytes(raw)
        print(len(tests), "altérations de pièces refusées")


if __name__ == "__main__":
    main()
