# SPDX-License-Identifier: MIT
"""Relire une campagne à sa révision. Sortie limitée aux mesures et identités."""
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE = "3be0fee92b2f6a52209990fd5d3e8cd22782ae6c"
FINAL = "70d6012cc9c5affa91d93de408161cbc834d8d83"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def report(system, evidence, profile, build_log):
    rev = {"direct": BASE, "net2": FINAL, "legacy": FINAL}[profile]
    sys.path.insert(0,str(system/"novaOS/tests/vtd_natif"))
    from isolation_q35 import relire
    receipt = system/"components/.novacoreutils.json"
    check(read(receipt)["novaOS"]==rev, "révision")
    result = dict(revision=rev,profile=profile,receipt=digest(receipt))
    old = read(Path(__file__).resolve().parents[1]/"v025-pcie-voisins/isolation.json")
    builds = [json.loads(line) for line in build_log.read_text().splitlines()
              if line.startswith('{"acteur.elf":')]
    for (arch,level), build in zip((("q35","Ring3"),("arm","EL0")), builds, strict=True):
        folder = evidence/arch
        path = folder/"serie.log"
        text = path.read_text()
        control = read(folder/"controle.json")
        if arch=="q35":
            end = read(folder/"retrait.json")
            check(control["verrou_libere"] and end["verrou_libere"] and end["copie_supprimee"],arch)
            journal = control["ovmf"]
            before,after = journal["avant"],journal["apres"]
            check(before["fichier"]==end["original"] and len(end["controles"])==1,"copie Q35")
            check(not before["exceptions"] and after["exceptions"]==dict(certdb="04000000",VendorKeysNv="01"),"OVMF")
            files = read(folder/"entrees.json")
            source,receipt_hash = files["revision"],files[".novacoreutils.json"]
            kernel,actor,image = files["novaos"],files["acteur.elf"],files["image"]
        else:
            journal = control
            check(control["retrait"] and control["avant"]==control["apres"] and control["verrou"]["liberation"],arch)
            before,after = (control["controle"][k] for k in ("avant","apres"))
            source,receipt_hash = control["revision"],control["recu"]
            kernel,actor,image = control["kernel"],control["acteur"],control["cd"]
        check(source==rev and receipt_hash==digest(receipt),"provenance")
        keys = {"PK","KEK","db","dbx"} | ({"SecureBootEnable","CustomMode"} if arch=="q35" else set())
        check(keys == set(before["bases"]) and before["bases"]==after["bases"],"bases")
        cmd = journal["commande"]
        for flag,value in (("-nic","none"),("-m","384"),("-smp","1")):
            check(cmd.count(flag)==1 and cmd[cmd.index(flag)+1]==value,flag)
        verdict = relire(text,level)
        check(json.loads(json.dumps(verdict))==journal["resultat"],"relecture")
        check(len(verdict.get("net2",[]))==(0 if profile=="legacy" else 2),"profil")
        check(build=={"acteur.elf":actor,"novaos":kernel,".novacoreutils.json":receipt_hash},"construction")
        check((folder/"negatifs").read_text().strip()==str(verdict)+" 30 altérations refusées","témoin négatif")
        if profile!="legacy":
            n = 65 if profile=="direct" else 71
            check((folder/"contre").read_text().strip()==f"{n} altérations refusées","refus")
        lines = [x for x in path.read_bytes().splitlines(keepends=True) if x.startswith(b"BAIL ")]
        bail = b"".join(lines)
        check(len(lines)==1771 and sha256(bail).hexdigest()==old[arch]["bail_sha256"],"témoin historique")
        for r in verdict.get("net2",[]):
            a,c,b = r["pages"]
            check(0<=a-b<=(1 if profile=="direct" and arch=="arm" and r["profil"]=="TGP" else 0),"solde pages")
            check(all(0<m["pages_libres"]<=a for m in r["mesures"]),"échantillons")
        result[arch]=dict(kernel=kernel,actor=actor,image=image,serial=digest(path),
                          bail=sha256(bail).hexdigest(),protected_unchanged=True,verdict=verdict)
    return result


if __name__=="__main__":
    print(json.dumps(report(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4])),indent=2))
