# SPDX-License-Identifier: MIT
"""Relance terminale Q35 sous le domaine hérité. Aucun chemin hôte fourni par la VM."""
import gzip
import hashlib
import json
import sys
import observation as obs
import voisins
from observation import exige

MODES = ("nvme", "ahci")
CAS = {"n":"Lu", "e":"Erreur", "m":"IrqAbsente", "d":"Delai",
       "s":"Interrompu", "c":"Contenu"}
PLUS = ("relais", "premiere", "terminal")


def plan(action):
    if action == "matrice":
        return [(3, "n", x) for x in (4096, 16384, 32768, 65536, 131072)]
    if action == "campagne":
        return [(3, c, 384) for c in CAS] + [(11, "-", 384), (15, "-", 384)]
    exige(action in CAS, "scénario")
    return [(3, action, 384)]


def contenu(i, cas):
    b = bytearray(voisins.secteur(i))
    if i == 14 and cas == "c":
        b[-1] ^= 1
    return bytes(b)


def sentinelle(i):
    return hashlib.sha256(f"volume réservé {i}".encode()).digest()*16


def disque(d, mode, preuve):
    cas = preuve["suite"]
    args = voisins.disque(d, mode, preuve)
    p = d/"temoin.raw"
    with p.open("r+b") as f:
        for i in (13, 14, 15, 16383):
            f.seek(512*i)
            f.write(contenu(i, cas) if i < 15 else sentinelle(i))
    preuve["temoin"] = hashlib.sha256(p.read_bytes()).hexdigest()
    # Second volume distinct sur le même contrôleur. Aucun ordre invité
    # ne lui est destiné. Vérifier également ses compteurs dans le calque.
    second = d/"reserve.raw"
    with second.open("xb") as f:
        f.truncate(8<<20)
        for i in (0,12,13,14,16383):
            f.seek(512*i)
            f.write(sentinelle(i+100))
    preuve["reserve"] = hashlib.sha256(second.read_bytes()).hexdigest()
    opt = "readonly=on" if mode == "nvme" else "snapshot=on"
    return args[:2] + ["-drive",f"if=none,id=reserve,format=raw,{opt},file={second}"] + (
        ["-device","nvme,id=controleur,addr=06.0,serial=NOVALAB,msix_qsize=2,ioeventfd=off",
         "-device","nvme-ns,drive=preuve,bus=controleur,nsid=1",
         "-device","nvme-ns,drive=reserve,bus=controleur,nsid=2"]
        if mode == "nvme" else args[2:] + ["-device","ide-hd,drive=reserve,bus=controleur.1"])


def observer(d, cmd, lire, n, cas, mode, brut, scenario):
    # L'observateur ne modifie aucune table ni aucune donnée de la VM.
    # Le ralentisseur QEMU borne la seconde lecture du seul scénario d.
    if n < 10:
        voisins.observer(d, cmd, lire, n, cas, mode, brut)
    nom = (obs.POINTS + PLUS)[n]
    stats, = [x["stats"] for x in cmd("query-blockstats") if x.get("device") == "preuve"]
    reserve, = [x["stats"] for x in cmd("query-blockstats") if x.get("device") == "reserve"]
    etat = dict(stats=stats, reserve=reserve, pci=voisins.topologie(cmd("query-pci")))
    if n >= 9:
        etat["edu"] = lire(0x6002000,4096).hex()
    if n >= 10:
        extra = lire(voisins.S,32768)
        (d/(nom+".voisin")).write_bytes(gzip.compress(extra,mtime=0))
        dev, = [x for x in etat["pci"] if x[:2] == [6,0]]
        nv = mode == "nvme"
        bar, = [x[2] for x in dev[4] if x[0] == (0 if nv else 5)]
        # Registres non destructifs des seuls modèles Q35 du profil vérifié.
        initial = json.loads((d/"noyau.json").read_text())
        exige(bar == voisins.compteurs(9,mode,initial) and etat["pci"] == initial["pci"], "BAR déplacé")
        offsets = (20,28,36,40,44,48,52) if nv else (4,8,256,264,272,276,280,288,304,308,312)
        etat["regs"] = [int.from_bytes(lire(bar+i,4),"little") for i in offsets]
        if n == 10 and scenario == "d":
            cmd("block_set_io_throttle", device="preuve", bps=0, bps_rd=512,
                bps_wr=0, iops=0, iops_rd=0, iops_wr=0)
            etat["limite_lecture"] = 512
    (d/(nom+".bloc")).write_text(json.dumps(etat,sort_keys=True)+"\n")


def main():
    import garde, retrait
    mode, action = sys.argv[1:]
    exige(mode in MODES, "profil")
    if action == "construire":
        retrait.construire((voisins.CAS,garde.compacter),mode,suite=True)
        return
    import laboratoire
    racine = retrait.OUT
    prefixe = "suite_"+mode
    t = json.loads((racine/(prefixe+".json")).read_bytes())
    essais = plan(action)
    images = [(racine/f"{prefixe}-{i}.efi",t["images"][str(i)]["pe"]) for i,_,_ in essais]
    laboratoire.campagne(racine/(prefixe+"-"+action),images,[m for _,_,m in essais],
                         vtd=True,scenarios=[c for _,c,_ in essais])


if __name__ == "__main__":
    main()
