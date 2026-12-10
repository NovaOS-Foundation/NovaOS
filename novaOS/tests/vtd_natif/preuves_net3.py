# SPDX-License-Identifier: MIT
"""Relire chaque série avec son lecteur d'origine. Ne lire aucun magasin."""
from hashlib import sha256
import json
from pathlib import Path
import statistics as st
import subprocess as sp
import sys
from series_net3 import PINS, schedule, require, read, V


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def unique_build(log, index):
    entries=[json.loads(line) for line in log.read_text().splitlines() if line.startswith('{"acteur.elf":')]
    require(len(entries)==2,"deux ISA")
    return entries[index]


def check_boot(path, system, level, journal, name, old):
    serial=path/"serie.log"
    reader=system/V/("isolation_q35.py" if level=="Ring3" else "isolation_arm.py")
    verdict=json.loads(sp.check_output([sys.executable,"-B",reader,"relire",serial]))
    require(verdict==journal["resultat"],"relecture")
    cmd=journal["commande"]
    for flag,val in (("-nic","none"),("-smp","1"),("-m","384")):
        require(cmd.count(flag)==1 and cmd[cmd.index(flag)+1]==val,flag)
    bail=[x for x in serial.read_bytes().splitlines(keepends=True) if x.startswith(b"BAIL ")]
    require(len(bail)==1771 and sha256(b"".join(bail)).hexdigest()==old["bail_sha256"],"BAIL")
    rows=verdict["net3" if name=="net3" else "net2"]
    require(len(rows)==(4 if name=="net3" else 2),"cycles")
    for i,r in enumerate(rows):
        require((r["tx"],r["rx"],r["octets_tx"],r["octets_rx"])==(410,404,71434,71066),"comptes")
        require(r["dialogue_sha256"]=="519f6401499f225b0bb550018737d636512eb542564823bb99d81e86c0f5ca8c"
                and r["concordance_charge"]=="e284698f63254f24","trames")
        require(r["profil"]==("TGP" if i%2==0 else "ALX") and r["niveau"]==level,"profil")
        if name=="net3":
            a,c,b=r["pages"]
            require((r["generation"],r["tx_du"],r["rx_du"],r["cadre"])==
                    (10+i,i//2,i//2,"retenu" if i>=2 else "rendu"),"prêts")
            require(a==b if i<2 else a>b,"solde à examiner")
    return dict(serial=digest(serial),reader=digest(reader),cycles=rows)


def stats(values):
    med=st.median(values)
    return dict(n=len(values),minimum=min(values),median=med,maximum=max(values),
                mad=st.median(abs(t-med) for t in values))


def analyse(runs,clock):
    # Un point par démarrage, mêmes deux premières incarnations pour les trois versions.
    values={}
    out={}
    for name in PINS:
        for i,port in enumerate(("TGP","ALX")):
            for n in (16,256):
                obs=[]
                for run in runs:
                    if run["name"]==name and run["clock"]==clock:
                        ticks=[m["ticks"] for m in run["cycles"][i]["mesures"] if m["utile"]==n]
                        require(len(ticks)==3 and min(ticks)>0,"séries")
                        obs.append(st.median(ticks))
                require(len(obs)==(6 if clock=="tcg" else 3),"effectif")
                key=f"{name}-{port}-{n}"
                values[key]=obs
                out[key]=dict(ticks=obs,summary=stats(obs),mean_us=62.5*st.median(obs),
                              bytes_per_second=16000*n/st.median(obs))
    for name,base in (("net2","direct"),("net3","net2")):
        for port in ("TGP","ALX"):
            for n in (16,256):
                k=f"{name}-{port}-{n}"
                delta=[a-b for a,b in zip(values[k],values[f"{base}-{port}-{n}"],strict=True)]
                out[k]["paired_ticks_vs_"+base]=dict(values=delta,summary=stats(delta))
    return out


def report(z,systems):
    here=Path(__file__).resolve().parents[2]/"docs/validation"
    old=read(here/"v025-pcie-voisins/isolation.json")
    out=dict(versions={},runs=[])
    for name,pin in PINS.items():
        system=systems[name]
        receipt=system/"components/.novacoreutils.json"
        folder=z/name if name!="net3" else z
        meta=read(folder/"entrees.json")
        require(read(receipt)["novaOS"]==meta["revision"]==pin,"révision")
        require(meta[".novacoreutils.json"]==digest(receipt),"reçu")
        build=unique_build(folder/"build",0)
        require(all(meta[k]==v for k,v in build.items()),"construction Q35")
        out["versions"][name]=meta
    path=z/"arm"
    j=read(path/"controle.json")
    require(j["retrait"] and j["avant"]==j["apres"] and j["verrou"]["liberation"],"retrait Arm")
    before,after=(j["controle"][k]["bases"] for k in ("avant","apres"))
    require(before==after==dict.fromkeys(("PK","KEK","db","dbx"),"absente"),"bases Arm")
    require(j["revision"]==PINS["net3"] and j["recu"]==out["versions"]["net3"][".novacoreutils.json"],"Arm")
    require(unique_build(z/"build",1)=={"acteur.elf":j["acteur"],"novaos":j["kernel"],
                                       ".novacoreutils.json":j["recu"]},"construction Arm")
    out["arm"]=dict(image=j["cd"],kernel=j["kernel"],actor=j["acteur"],
                    **check_boot(path,systems["net3"],"EL0",j,"net3",old["arm"]))
    end=read(z/"retrait.json")
    require(end["copie_supprimee"] and end["verrou_libere"] and not end["avant_ouverture"],"retrait Q35")
    previous=end["original"]
    for (tag,name,icount),entry in zip(schedule(),end["controles"],strict=True):
        folder=z/tag
        c=read(folder/"controle.json")
        j=c["ovmf"]
        before,after=j["avant"],j["apres"]
        require(c["verrou_libere"] and entry["essai"]==tag and entry["bases_verifiees"],"verrou")
        require(previous==before["fichier"]==entry["avant"] and entry["apres"]==after["fichier"],"chaîne")
        require(before["bases"]==after["bases"]==end["bases"] and
                {"PK","KEK","db","dbx"}<=set(end["bases"]),"bases Q35")
        allowed=dict(certdb="04000000",VendorKeysNv="01")
        require(after["exceptions"]==allowed and before["exceptions"]==(allowed if out["runs"] else {}),"variables")
        previous=after["fichier"]
        cmd=j["commande"]
        require(cmd[cmd.index("-machine")+1]=="q35,accel=tcg,smm=on,sata=off" and
                cmd[cmd.index("-cpu")+1]=="max,-x2apic","profil Q35")
        require(cmd.count("-icount")==int(icount) and
                (not icount or cmd[cmd.index("-icount")+1]=="shift=1,align=off,sleep=off"),"horloge")
        r=check_boot(folder,systems[name],"Ring3",j,name,old["q35"])
        out["runs"].append(dict(tag=tag,name=name,clock="icount" if icount else "tcg",**r))
    out["measurements"]={c:analyse(out["runs"],c) for c in ("tcg","icount")}
    return out


if __name__=="__main__":
    z=Path(sys.argv[1]).resolve()
    systems=dict(zip(PINS,map(lambda p:Path(p).resolve(),sys.argv[2:]),strict=True))
    print(json.dumps(report(z,systems),indent=2))
