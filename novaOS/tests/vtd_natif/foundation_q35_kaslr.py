# SPDX-License-Identifier: MIT
"""Campagne 82574L Foundation depuis la 0.25.1 (KASLR obligatoire).

Le banc d'origine, ses empreintes, ses accords et ses verdicts restent inchangés dans
l'arbre désigné par NOVA_SYSTEME. Deux écarts, en mémoire seulement :
1. « kaslr: yes » dans l'entrée Limine scellée ;
2. la classe GDB traduit les adresses de liaison (glissement_q35.py).
"""
import inspect
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import glissement_q35
SYSTEME = Path(os.environ["NOVA_SYSTEME"]).resolve(strict=True)
sys.path.insert(0, str(SYSTEME / "novaOS/tests/vtd_natif"))
import foundation_q35 as f

f.exiger(Path(f.__file__).parent == SYSTEME / "novaOS/tests/vtd_natif", "Banc d'un autre arbre")
f.__file__ = str(Path(__file__).resolve())
charger_origine = f.charger


def adapter(banc):
    source = inspect.getsource(banc.medium)
    ancien = 'f"\\n    cmdline: vtd-natif-{mode}\\n"'
    f.exiger(source.count(ancien) == 1, "Entrée Limine du banc")
    exec(compile(source.replace(ancien, 'f"\\n    kaslr: yes\\n    cmdline: vtd-natif-{mode}\\n"'),
                 "banc_courant.medium+kaslr", "exec"), banc.__dict__)
    return banc


def brancher(banc, elf, run):
    live = banc.regression.live
    courant = []
    class Qmp(live.Qmp):
        def __init__(self, proc):
            super().__init__(proc)
            courant.append(self)
    live.Debug = glissement_q35.classe(live.Debug, lambda: courant[-1], elf, run)
    live.Qmp = Qmp


def charger(preparer, **options):
    return adapter(charger_origine(preparer, **options))


f.charger = charger

if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        f.lancer()
    elif len(sys.argv) == 3 and sys.argv[1] == "demarrer" and sys.argv[2] in f.CAS:
        mode = sys.argv[2]
        f.exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP obligatoire")
        banc = charger(False)
        brancher(banc, f.R / "cargo/x86_64-unknown-none/release/novaos", f.R / mode)
        banc.executer(f.R, f.R / mode, mode)
    else:
        raise SystemExit("Entrée : foundation_q35_kaslr.py campagne")
