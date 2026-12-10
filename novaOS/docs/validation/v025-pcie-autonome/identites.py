# SPDX-License-Identifier: MIT
"""Projection publiable des identités mesurées, sans chemin ni journal privé."""
from pathlib import Path
import json
import sys
from relire import lire, sha, exiger, REV, KERNEL

a=Path(sys.argv[1])
t=lire(a/"tech.json")
exiger(t["novaOS"]==REV and t["novaKernel"]["commit"]==KERNEL,"révisions")
d=dict(NovaOS=REV,NovaKernel=KERNEL,arbre=t["novaKernel"]["tree"],
       verrou=t["novaKernel"]["lock_sha256"],recu=sha((a/"tech.json").read_bytes()))
for m in ("nvme","ahci"):
    b=lire(a/("suite_"+m+".json"))
    exiger(b["receipt"]==d["recu"] and b["revision"]==REV,"construction")
    d[m]=dict(noyau=b["kernel"],pe={k:v["pe"] for k,v in b["images"].items()})
    for x in ("campagne","matrice"):
        r=a/("suite_"+m+"-"+x)
        d[m][x]=[{f:sha((r/str(i)/f).read_bytes()) for f in ("trace","serie.log","unite.log")}
                 for i,_ in enumerate(lire(r/"controle.json")["passages"])]
print(json.dumps(d,indent=2,sort_keys=True))
