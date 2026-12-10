# SPDX-License-Identifier: MIT
"""Vérifier les témoins archivés, y compris les longueurs DD et les deux captures."""
from pathlib import Path
import json
import re
import subprocess as sp
import sys
from temoins import V, REV, RECU, exige, reçu, sha

a = Path(sys.argv[1]).resolve()
reçu(a)
for action in ("stockage","carte"):
    sortie = sp.check_output([sys.executable,"-B",Path(__file__).with_name("temoins.py"),action,a])
    exige(sortie==(a/(action+".json")).read_bytes(),action)
sys.path.insert(0,str(V.parents[1]/"tests/vtd_natif"))
import verifier_double as v

c = json.loads((a/"carte.json").read_bytes())
d = a/"preuves/suite"
o = json.loads((d/"controle.json").read_bytes())["ovmf"]
v.confinement(o)
texte = (d/"serie.log").read_text()
v.titulaires(texte.splitlines())
trames = v.trames((d/"ethernet.pcap").read_bytes())
tx = [f for f in trames if f[6:12]==v.LOCAL]
rx = [f for f in trames if f[6:12]!=v.LOCAL]
livrées = v.trames((d/"livraison.pcap").read_bytes())
v.livraison(tx,livrées,o["liaison"])
bilan = v.verifier_echange(trames,o)
exige(bilan["tours"]==[96]*3 and len(bilan["pertes_tx_base_un"])==3,"tours")
for sens,attendu in (("TX",tx),("RX",rx)):
    tailles = re.findall(r"^VTDM 82574 DD "+sens+r" octets=(\d+) ",texte,re.M)
    exige(list(map(int,tailles))==list(map(len,attendu)),sens)
profils = {}
for nom,cas in zip(c["provenance"]["profils"],c["cas"],strict=True):
    p = a/"preuves"/nom
    profils[nom] = dict(serie=sha(p/"serie.log"),controle=sha(p/"controle.json"),
                        cycles=[{k:x[k] for k in ("incarnation","irq_invite","remappages","cadres_rendus")}
                                for x in cas.get("cycles",[]) if "cadres_rendus" in x])
print(json.dumps(dict(revision=REV,recu=RECU,noyau=c["noyau"],profils=profils,
                      suite=dict(tx=len(tx),rx=len(rx),livrees=len(livrées),
                                 capture=sha(d/"ethernet.pcap"),livraison=sha(d/"livraison.pcap")),
                      stockage=json.loads((a/"stockage.json").read_bytes())),
                 indent=2,sort_keys=True,ensure_ascii=False))
