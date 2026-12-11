# SPDX-License-Identifier: MIT
"""Relire la réception OEM Q35 et ses contre-épreuves, sans lancer de VM."""
import hashlib
import json
from pathlib import Path
import re
import sys

TESTS = Path(__file__).resolve().parents[3] / "tests/vtd_natif"
sys.path.insert(0,str(TESTS))
from oem_avis_q35 import CAS, relire, verifier


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def chronologie(serie, cas):
    lignes = serie.replace("\r","").splitlines()
    def positions(motif):
        return [i for i,l in enumerate(lignes) if re.fullmatch(motif,l)]
    def avant(a,b):
        x,y = positions(a),positions(b)
        verifier(len(x)==len(y)==1 and x[0]<y[0], (a,b))
    p = r"OEM IPC "
    for i, l in enumerate(lignes):
        m = re.fullmatch(p+r"recolte pid=(\d+) rang=(\d+) index=\d+ rx=(true|false) empreinte=[0-9a-f]{16}",l)
        if m:
            pid,rang,rx = m.groups()
            avant(p+rf"envoi pid={pid} rang={rang} rx={rx} cause=\d+ bloque_pret=(true|false)",re.escape(l))
    q = r"OEM portal pid=\d+ op=8 rx=false issue=.*"
    k = positions(q)
    perdu = cas.startswith(("mort-", "ferme-"))
    verifier(len(k)==int(not perdu), "nombre de décisions terminales")
    if perdu:
        avant(p+r"purge .*", p+r"tiers apres purge .*")
        avant(p+r"tiers apres purge .*",r"OEM readmission refusee .*")
    else:
        avant(r"OEM QI n=5 .*",q)
    avant(p+r"purge .*",r"OEM fin cas=\d+")


def qualifier(archive, campagne, mesure):
    q = archive/campagne
    elf = archive/f"elf-{mesure}"
    source = TESTS/"oem_avis_q35.py"
    verifier(h(source)==h(q/"oem_avis_q35.py"), "lecteur figé")
    avant = (q/"avant").read_text().splitlines()
    verifier(avant == (q/"apres").read_text().splitlines() and len(avant)==len((q/"fige").read_text().splitlines())
             and all(x.endswith(": OK") for x in avant), "manifestes avant/après")
    magasin = lire(q/"retrait.json")
    verifier(magasin["copie_supprimee"] and magasin["verrou_libere"] and not magasin["avant_ouverture"], "clôture")
    verifier({"PK","KEK","db","dbx"} <= magasin["bases"].keys(), "bases firmware")
    revisions = (archive/f"mesure-{mesure}").read_text().strip()
    composition = h(archive/f"provenance-{mesure}.json")
    hashes = {k:h(elf/k) for k in ("acteur.elf","novaos","NOVAOS.ELF")}
    acteur = (elf/"acteur.elf").read_bytes()
    verifier(all((elf/k).read_bytes().count(acteur)==1 for k in ("novaos","NOVAOS.ELF")), "acteur incorporé")
    precedent = magasin["original"]
    essais, series = {}, {}
    for c in magasin["controles"]:
        cas = c["essai"]
        verifier(cas in CAS and cas not in essais, "scénario")
        d = q/cas
        entrees = lire(d/"entrees.json")
        verifier(all(entrees[k]==v for k,v in hashes.items()) and entrees["revision"]==revisions
                 and entrees[".novacoreutils.json"]==composition, "produits")
        limine = (d/"limine.conf").read_text()
        verifier(hashlib.blake2b((elf/"NOVAOS.ELF").read_bytes()).hexdigest() in limine
                 and limine.splitlines()[-1].strip()==f"cmdline: ethernet-oem-ram-{cas}", "chargement")
        j = lire(d/"controle.json")
        f = j["ovmf"]
        verifier(j["verrou_libere"] and precedent==c["avant"]==f["avant"]["fichier"] and c["apres"]==f["apres"]["fichier"]
                 and c["bases_verifiees"] and f["avant"]["bases"]==f["apres"]["bases"]==magasin["bases"]
                 and c["initialisations"]=={"certdb":"04000000","VendorKeysNv":"01"}, "firmware")
        precedent = c["apres"]
        cmd = f["commande"]
        verifier(all(cmd[cmd.index(k)+1]==v for k,v in [("-smp","1"),("-m","384"),("-nic","none"),("-machine","q35,accel=tcg,smm=on,sata=off")])
                 and [cmd[i+1].split(",")[0] for i,x in enumerate(cmd) if x=="-device"]==["virtio-blk-pci"], "banc")
        serie = (d/"serie.log").read_text(errors="replace")
        b = relire(serie,cas)
        chronologie(serie,cas)
        verifier(b==f["resultat"], "verdict")
        series[cas] = serie
        essais[cas] = dict(b,serie=h(d/"serie.log"),image=entrees["image"])
    verifier(set(essais)==set(CAS), "campagne incomplète")
    contre = [
        ("avis-tgp","cause=128 bloque_pret=true","cause=128 bloque_pret=false"),
        ("257-tgp","rang=257 index=0 rx=false","rang=257 index=255 rx=false"),
        ("513-alx","rang=513 index=0 rx=true empreinte=","rang=513 index=0 rx=true empreinte=f"),
        ("avis-alx","op=4 rx=true issue=Maintenu comptes=[2, 1, 1, 2, 2, 2]","op=4 rx=true issue=Maintenu comptes=[2, 2, 1, 2, 2, 2]"),
        ("mort-avis-alx","bits=65536 attentes=0","bits=0 attentes=0"),
        ("ferme-avis-tgp","bits=0 attentes=1","bits=0 attentes=0"),
        ("wait-avis-alx","fin=208 op=800010031 suivant=100e2 retour=0","fin=208 op=800010031 suivant=100e2 retour=5"),
        ("mort-avis-tgp","reception=vide","reception=avis"),
        ("513-tgp","voisin=true","voisin=false"),
    ]
    for cas, avant, apres in contre:
        s = series[cas]
        verifier(s.count(avant)==1, "mutation non appliquée")
        try:
            modifie = s.replace(avant,apres)
            relire(modifie,cas)
            chronologie(modifie,cas)
        except ValueError:
            continue
        raise ValueError(f"mutation acceptée dans {cas}")
    return dict(revision=revisions, composition=composition, elf=hashes, essais=essais, mutations_refusees=len(contre))


if __name__=="__main__":
    print(json.dumps(qualifier(Path(sys.argv[1]),sys.argv[2],sys.argv[3]),indent=2,sort_keys=True))
