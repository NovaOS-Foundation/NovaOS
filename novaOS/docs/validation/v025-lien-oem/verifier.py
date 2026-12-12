# SPDX-License-Identifier: MIT
"""Relire la réception du lien OEM sur les produits exacts, sans démarrer QEMU."""
import hashlib
import json
from pathlib import Path
import re
import sys

TESTS = Path(__file__).resolve().parents[3] / "tests/vtd_natif"
sys.path.insert(0, str(TESTS))
from oem_avis_q35 import relire, verifier

PROFILS = ("trames", "incomplet", "cent", "proposition", "relecture", "copie",
           "retour", "resolution", "coupure", "fermeture", "bmsr-final",
           "capacite", "longueur", "mort-trames", "avis")
CAS = [f"{profil}-{famille}" for profil in PROFILS for famille in ("tgp", "alx")]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def refuser(texte, cas, ancien, nouveau):
    verifier(texte.count(ancien) == 1, "borne de la mutation")
    try:
        relire(texte.replace(ancien, nouveau), cas, lien_requis=True)
    except ValueError:
        return
    raise ValueError(f"{cas} : mutation acceptée")


def reception(a):
    q = a / "q35-final"
    elf = a / "elf-3"
    produits = {n: sha(elf/n) for n in ("novaos", "NOVAOS.ELF", "acteur.elf")}
    acteur = (elf / "acteur.elf").read_bytes()
    verifier(all((elf/n).read_bytes().count(acteur) == 1 for n in ("novaos", "NOVAOS.ELF")), "acteur incorporé")
    limine = hashlib.blake2b((elf/"NOVAOS.ELF").read_bytes()).hexdigest()
    revision = (a/"mesure-3").read_text().strip()
    provenance = sha(a/"provenance-3.json")
    verifier(sha(TESTS/"oem_avis_q35.py") == sha(q/"oem_avis_q35.py"), "lecteur figé")
    fige = (q/"fige").read_text().splitlines()
    controles = [ligne.split("  ", 1)[1] + ": OK" for ligne in fige]
    verifier(all((q/n).read_text().splitlines() == controles for n in ("avant", "apres")), "entrées figées")
    m = lire(q/"retrait.json")
    verifier(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "fin de campagne")
    verifier({"PK","KEK","db","dbx"} <= m["bases"].keys(), "bases UEFI")
    verifier([c["essai"] for c in m["controles"]] == CAS, "ordre ou couverture")
    precedent = m["original"]
    resultats = {}
    for c in m["controles"]:
        cas = c["essai"]
        profil, famille = cas.rsplit("-", 1)
        p = q/cas
        entrees = lire(p/"entrees.json")
        verifier(all(entrees[n] == h for n,h in produits.items()) and entrees["revision"] == revision
                 and entrees[".novacoreutils.json"] == provenance, "entrées de l'image")
        conf = (p/"limine.conf").read_text()
        verifier("boot():/NOVAOS.ELF#" + limine in conf and
                 conf.splitlines()[-1].strip() == "cmdline: ethernet-oem-ram-" + cas, "sélection")
        j = lire(p/"controle.json")
        f = j["ovmf"]
        verifier(j["verrou_libere"] and precedent == c["avant"] == f["avant"]["fichier"]
                 and c["apres"] == f["apres"]["fichier"] and c["bases_verifiees"]
                 and f["avant"]["bases"] == f["apres"]["bases"] == m["bases"]
                 and c["initialisations"] == {"certdb":"04000000","VendorKeysNv":"01"}, "magasin par démarrage")
        precedent = c["apres"]
        cmd = f["commande"]
        verifier(all(cmd[cmd.index(k)+1] == v for k,v in [("-m","384"), ("-smp","1"), ("-nic","none"),
                     ("-machine","q35,accel=tcg,smm=on,sata=off")])
                 and [cmd[i+1].split(",")[0] for i,x in enumerate(cmd) if x=="-device"]==["virtio-blk-pci"],
                 "profil Q35")
        texte = (p/"serie.log").read_text()
        b = relire(texte, cas, lien_requis=True)
        verifier(b == f["resultat"], "verdict à chaud")
        rendus = len(re.findall(r"^OEM portal .* op=8 rx=false issue=Rendu ", texte, re.M))
        verifier(rendus == int(profil in ("trames", "avis")), "unicité du rendu")
        if profil == "trames":
            refuser(texte,cas,"octets=128","octets=127")
            refuser(texte,cas,"epoque=1 source=1 bmsr=24","epoque=1 source=2 bmsr=24")
        elif profil == "bmsr-final":
            refuser(texte,cas,"bmsr=0/24/0 ","bmsr=0/24/24 ")
        elif profil == "retour":
            refuser(texte,cas,"epoque=1 source=3 bmsr=24","epoque=1 source=1 bmsr=24")
        resultats[cas] = dict(prises=int(profil in ("trames","capacite","longueur","mort-trames","avis")),
                              rendus=rendus, pages_conservees=b["retenues"],
                              comptes=b.get("comptes",[0]*6), serie=sha(p/"serie.log"), image=entrees["image"])
    return dict(revision=revision, composition=provenance, produits=produits, essais=resultats,
                controles_firmware=len(m["controles"]), copie_retiree=True, verrou_libere=True)


if __name__ == "__main__":
    print(json.dumps(reception(Path(sys.argv[1])), indent=2, sort_keys=True))
