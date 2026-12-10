# SPDX-License-Identifier: MIT
"""Recalcul public sur les soldes publiables. Les événements exigent preuves.py."""
import json
from pathlib import Path
from statistics import median
import sys


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def review(data):
    runs = data["runs"]
    expected = [(p, m, n) for p, n in (("net4",384),("net4",4096),("net3",384),("net2",384))
                for m in ("q35","arm")]
    check([(r["profile"],r["machine"],r["MiB"]) for r in runs] == expected, "profils")
    for i, r in enumerate(runs):
        profile, machine, ram = expected[i]
        check(r["build"][".novacoreutils.json"] == data["receipt"], "reçu")
        check(r["bail"] == runs[i%2]["bail"], "BAIL")
        check(r["negatifs"] == 30 and r["contre"] == dict(net2=71,net3=166,net4=783)[profile], "refus")
        if i in (2,3):
            check(r["build"] == runs[i-2]["build"], "identité aux deux tailles")
        rows = r["cycles"]
        check(len(rows) == dict(net2=2,net3=4,net4=10)[profile], "cycles")
        ids = set()
        held = 0
        previous = None
        for g, c in enumerate(rows,10):
            ids.update(c["processus"])
            check(len(c["processus"]) == 3 and len(ids) == 3*(g-9), "processus")
            check(c["profil"] == ("ALX" if g%2 else "TGP"), "famille")
            a, busy, b = c["pages"]
            check(0 < busy < min(a,b), "charge")
            if profile == "net2":
                continue
            lost = int(g in (12,13,16,17))
            held += lost
            check(c["generation"] == g and c["cadre"] == ("retenu" if lost else "rendu"), "cadre")
            check(c["tx_du"] == c["rx_du"] == lost, "dettes")
            if profile != "net4":
                continue
            check(c["retenus_total"] == held and c["sortie_imposee"] == bool(lost), "sorties")
            check(c["reprise_de"] == (g-2 if g in (14,15,18,19) else None), "reprise")
            p,q,x,y,u,v,cost,start,end = c["tas"]
            check((start,end)==(a,b) and min(c["tas"])>0, "points de mesure")
            check(previous is None or previous == (a+p,x,u,cost), "entre baux")
            check(a+p == b+q+lost and y-x == 2*lost and v-u == cost*lost, "solde")
            previous = b+q,y,v,cost
        print(profile,machine,ram,len(rows),"groupes")
        if machine == "q35":
            sample = r["ALX_256"]
            t = sample["ticks"]
            check(len(t)==3*len(rows)//2 and min(t)>0, "échantillon")
            m = median(t)
            mad = median(abs(x-m) for x in t)
            check((m,mad)==(sample["median"],sample["mad"]), "dispersion")
            print("ALX 256",min(t),m,max(t),"MAD",mad,"µs",62.5*m,"octets/s/sens",round(4096000/m))


if __name__ == "__main__":
    review(json.loads(Path(sys.argv[1]).read_bytes()))
