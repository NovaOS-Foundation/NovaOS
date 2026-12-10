# SPDX-License-Identifier: MIT
"""Construire l'entrée autonome réelle, avec son édition de liens. Aucun démarrage."""
import os
from pathlib import Path
import subprocess as sp
import sys
import hashlib

root = Path.cwd()
out = Path(sys.argv[1]).resolve()
if "OS-build" not in out.parts or out.exists():
    raise ValueError(out)
source = root/"novaOS/tests/ethernet_pci/courtier_invite.rs"
ld = root/"novaOS/user/gestionnaire-4d/acteur.ld"
cmd = [os.environ["RUSTC"], "--edition=2024", "--target=x86_64-unknown-none",
       "-Cpanic=abort", "-Copt-level=s", "-Coverflow-checks=yes",
       "-Crelocation-model=static", "-Cno-redzone=yes", "-Cstrip=symbols",
       "-Clink-arg=-zmax-page-size=4096", f"-Clink-arg=-T{ld}", str(source), "-o", str(out)]
print(cmd, flush=True)
r = sp.run(cmd, capture_output=True, text=True)
print(r.stderr)
if sys.argv[2:] == ["--attendre-e0432"]:
    if not r.returncode or 'error[E0432]: unresolved import `crate::phy`' not in r.stderr or out.exists():
        raise ValueError("contre-exemple absent")
else:
    r.check_returncode()
    print(hashlib.sha256(out.read_bytes()).hexdigest())
