# SPDX-License-Identifier: MIT
"""Périmètre exact des assemblages vérifiés et identité des produits invités."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"v025-retrait-court"))
from identite import inventaire, exiger


def comparer(b):
    roots = [b/n for n in ("base","temoin","system")]
    recu = "components/.novacoreutils.json"
    revisions = ["fb8bad276c91077371eb95243d60472b31955efa", "6134e31c675f7dfc8c393331bbb31b950d114885", "0c80b211615222116a5166f19c37e13131211db0"]
    for i, root in enumerate(roots):
        r = json.loads((root/recu).read_bytes())
        exiger(r["novaOS"] == revisions[i], "révision intégrateur")
        exiger(r["novaKernel"]["commit"] == ("c05bd53625aeaa4c105df13bcbb33488677d3a75" if i==2 else "22104022e1666f8262b17a5d2ddda0817c0caaf4"), "Kernel")
        exiger(r["novaDrivers"]["commit"] == ("e4f86417a1c883184ce6ae2ea537f3563861a077" if i==2 else "1f06b218a384a04feb01ea3ddfb92acab393b17d"), "Drivers")
        exiger(r["novaNet"]["providers"]["NovaDrivers"] == r["novaDrivers"]["commit"], "composition")
    x,t,y = map(inventaire,roots)
    exiger(x.keys()==t.keys()==y.keys(),"périmètre")
    f = "novaOS/tests/ethernet_pci/"
    commun = {recu,"components/.novacoreutils.sha256"}
    exiger({p for p in x if x[p]!=t[p]}==commun|{f+"courtier_invite.rs"}, "témoin PHY")
    delta = {p:[t[p],y[p]] for p in t if t[p]!=y[p]}
    exiger(delta.keys()==commun|{"components/novakernel.lock.json","components/novadrivers.lock.json",
            "novaOS/kernel/src/hardware/physical_dma/port_oem.rs",f+"modele.rs",f+"partage.rs",f+"fin_bail.rs"},sorted(delta))
    exiger(all(x[p][0]==t[p][0]==y[p][0] for p in x),"modes")
    identiques = {p:x[p] for p in x if x[p]==t[p]==y[p]}
    return dict(revisions=revisions,identiques=len(identiques),delta=delta,
                phy=[x[f+"courtier_invite.rs"],t[f+"courtier_invite.rs"]],
                commun_sha256=hashlib.sha256(json.dumps(identiques,sort_keys=True).encode()).hexdigest())


if __name__=="__main__":
    print(json.dumps(comparer(Path(sys.argv[1])),indent=2,sort_keys=True))
