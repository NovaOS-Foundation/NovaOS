# SPDX-License-Identifier: MIT
"""Projection sans chemins des relectures complètes. Aucune VM."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys

from relire7 import exiger, relire, sha
from lot7 import ICI, REV, KERNEL, DRIVERS, NET


def dialogue(root):
    sys.path.insert(0,str(ICI.parents[2] / "tests/vtd_natif"))
    import verifier_double as v
    d = root / "f/complet/preuves/suite"
    o = json.loads((d/"controle.json").read_bytes())["ovmf"]
    v.confinement(o)
    serie = (d/"serie.log").read_text()
    v.titulaires(serie.splitlines())
    p = (d/"ethernet.pcap").read_bytes()
    trames = v.trames(p)
    dates = v.horodatages(p)
    exiger(len(dates) == len(trames), "horloge")
    tx = [f for f in trames if f[6:12] == v.LOCAL]
    rx = [f for f in trames if f[6:12] != v.LOCAL]
    livrees = v.trames((d/"livraison.pcap").read_bytes())
    v.livraison(tx,livrees,o["liaison"])
    bilan = v.verifier_echange(trames,o)
    exiger(bilan["tours"] == [96]*3 and len(bilan["pertes_tx_base_un"]) == 3, "dialogue")
    for sens, attendu in (("TX",tx),("RX",rx)):
        tailles = re.findall(r"^VTDM 82574 DD " + sens + r" octets=(\d+) ",serie,re.M)
        exiger(list(map(int,tailles)) == list(map(len,attendu)),sens)
    return dict(tx=len(tx),rx=len(rx),livrees=len(livrees),pertes=o["liaison"]["pertes_tx_base_un"],
                empreinte=o["liaison"]["livres_sha256"],silence_tcp_ms=bilan["silence_ms"],intervalle_max_us=max(b-a for a,b in zip(dates,dates[1:])))


def bilan(root):
    def lire(option, groupe):
        env = dict(os.environ, NOVA_PROFIL_RETRAIT_Q35="bail5")
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", ICI / "lot7.py", option, root / groupe], env=env))

    modules = Path(os.environ["PYTHONPATH"]).resolve(strict=True)
    subprocess.run([sys.executable,"-B","components/novacoreutils.py","check"],
                   cwd=modules.parents[2], stdout=subprocess.DEVNULL, check=True)
    recu = modules.parents[2] / "components/.novacoreutils.json"
    exiger(sha(recu) == sha(root / "g/tech.json"), "modules hors assemblage")
    x = relire(root)
    g = lire("lire-g", "g")
    f = lire("lire-f", "f")
    for mode in ("complet", "matrice", "tardif"):
        exiger(f[mode]["provenance"]["recu"] == x["recu"], mode)
    essais = []
    for r in x["cas"]:
        d = r["observations"][-1]
        q = r["conservation"]
        essais.append([r["profil"],r["panne"],int(r["mio"]),int(r["inc"]),
                       d["tx"],d["rx"],int(d["cause"]),int(d["lectures"]),
                       int(d["anciens"]),int(r["pages"]) if q else 0,
                       q["prets"] if q else None,q["autres"] if q else None])
    invites = []
    for v in x["invites"]:
        invites.append(dict(machine=v["machine"], profil=v["profile"], mio=v["MiB"],
                            noyau=v["build"]["novaos"], acteur=v["build"]["acteur.elf"],
                            bail=v["bail"], serie=v["serial"],
                            generations=[c["generation"] for c in v["cycles"]],
                            conserves=[c["generation"] for c in v["cycles"] if c["cadre"]=="retenu"],
                            cout_tas=sorted({c["tas"][6] for c in v["cycles"] if "tas" in c}),
                            refus=[v["contre"],v["negatifs"],v.get("refus_lecture",0)]))
    cles = ("profil","mio","communs","rendus","retenus","annonces_remappages")
    stockage = ("cas","efi","mio","verdict","lectures_acceptees","irq","remappages")
    trajets = json.loads((root / "g/trajets.json").read_bytes())
    for nom,n in (("TGP",40),("ALX",30)):
        exiger(not trajets[nom]["admission"] and len(trajets[nom]["trajets"])==n,nom)
    return dict(NovaOS=REV,NovaKernel=KERNEL,NovaDrivers=DRIVERS,NovaNet=NET,
                recu=x["recu"],dialogue=dialogue(root),hotes=x["hotes"],invites=invites,
                refus_pcie={k:len(v["trajets"]) for k,v in trajets.items()},
                stockage={m:[{k:r[k] for k in stockage if k in r} for r in g[m]]
                          for m in ("nvme","ahci")},
                q35={m:[{k:r[k] for k in cles if k in r} for r in f[m]["cas"]]
                     for m in ("complet","matrice","tardif")},
                colonnes=["profil","panne","mio","incarnation","tx","rx","cause","lectures",
                          "anciens_refuses","pages_conservees","prets_conserves","autres"],
                cas_par_hote=essais)


if __name__ == "__main__":
    print(json.dumps(bilan(Path(sys.argv[1])), ensure_ascii=False, sort_keys=True, indent=1))
