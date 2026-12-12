# SPDX-License-Identifier: MIT
"""Relire les dix démarrages Q35 et leurs reçus, sans lancer de machine."""
import hashlib
import json
from pathlib import Path
import re
import sys

TESTS = Path(__file__).resolve().parents[3] / "tests/vtd_natif"
sys.path.insert(0, str(TESTS))
from oem_avis_q35 import relire, verifier

CAS = [f"{profil}-{famille}" for profil in
       ("trames", "capacite", "longueur", "mort-trames", "avis") for famille in ("tgp", "alx")]


def lire(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verifier_solde(serie, cas, pid):
    profil, famille = cas.rsplit("-", 1)
    prefixe = f"OEM portal pid={pid} "
    bilans = re.findall(r"^" + prefixe + r"op=8 rx=false issue=Rendu comptes=.*$", serie, re.M)
    nominal = profil in ("trames", "avis")
    verifier(len(bilans) == int(nominal), "nombre de restitutions")
    if profil == "trames":
        lignes = serie.splitlines()
        for rang in (1, 2):
            for rx in ("false", "true"):
                tokens = [f"OEM IPC envoi pid={pid} rang={rang} rx={rx} ",
                          f"OEM plage rang={rang} rx={rx} ",
                          f"OEM IPC recolte pid={pid} rang={rang} index={rang-1} rx={rx} "]
                positions = [[i for i, l in enumerate(lignes) if l.startswith(t)] for t in tokens]
                verifier(all(len(p) == 1 for p in positions)
                         and positions[0][0] < positions[1][0] < positions[2][0], "ordre de récolte")
        for rx in ("false", "true"):
            verifier(serie.count(prefixe + f"op=4 rx={rx} issue=Refus ") == 2, "double solde")
    if profil == "capacite":
        verifier(prefixe + "op=3 rx=true issue=Conserve(Reprise)" in serie, "capacité insuffisante")
    if profil == "longueur":
        verifier(prefixe + "op=2 rx=true issue=Conserve(Reprise)" in serie, "longueur discordante")
    if profil == "mort-trames":
        bit = 128 if famille == "tgp" else 65536
        verifier(f"OEM IPC purge pid={pid} attente=true bits={bit} attentes=0 envois=2 recus=1" in serie,
                 "avis RX pendant la mort du titulaire")
    return "rendu" if nominal else "conservation"


def reception(archive, reference):
    q = archive / "q35"
    elf = reference / "elf-1"
    produits = {n: sha(elf/n) for n in ("novaos", "NOVAOS.ELF", "acteur.elf")}
    acteur = (elf / "acteur.elf").read_bytes()
    verifier(all((elf/n).read_bytes().count(acteur) == 1 for n in ("novaos", "NOVAOS.ELF")), "acteur incorporé")
    limine = hashlib.blake2b((elf/"NOVAOS.ELF").read_bytes()).hexdigest()
    revision = (archive / "mesure-1").read_text().strip()
    verifier(revision == (reference / "mesure-1").read_text().strip(), "révision mesurée")
    composition = sha(archive / "provenance-1.json")
    verifier(composition == sha(reference / "provenance-1.json"), "composition")
    verifier(sha(TESTS / "oem_avis_q35.py") == sha(q / "oem_avis_q35.py"), "lecteur figé")
    fige = (q / "fige").read_text().splitlines()
    avant = (q / "avant").read_text().splitlines()
    verifier(avant == (q / "apres").read_text().splitlines()
             and avant == [line.split("  ", 1)[1] + ": OK" for line in fige], "entrées figées")
    m = lire(q / "retrait.json")
    verifier(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "fin de campagne")
    verifier({"PK","KEK","db","dbx"} <= m["bases"].keys(), "bases UEFI")
    verifier([c["essai"] for c in m["controles"]] == CAS, "ordre ou couverture")
    precedent = m["original"]
    resultats = {}
    for c in m["controles"]:
        cas = c["essai"]
        p = q / cas
        entrees = lire(p / "entrees.json")
        verifier(all(entrees[n] == h for n,h in produits.items()) and entrees["revision"] == revision
                 and entrees[".novacoreutils.json"] == composition, "identité des entrées")
        conf = (p / "limine.conf").read_text()
        verifier("boot():/NOVAOS.ELF#" + limine in conf and
                 conf.splitlines()[-1].strip() == "cmdline: ethernet-oem-ram-" + cas, "image sélectionnée")
        j = lire(p / "controle.json")
        f = j["ovmf"]
        verifier(j["verrou_libere"] and precedent == c["avant"] == f["avant"]["fichier"]
                 and c["apres"] == f["apres"]["fichier"] and c["bases_verifiees"]
                 and f["avant"]["bases"] == f["apres"]["bases"] == m["bases"]
                 and c["initialisations"] == {"certdb":"04000000","VendorKeysNv":"01"}, "reçu firmware")
        precedent = c["apres"]
        cmd = f["commande"]
        verifier(all(cmd[cmd.index(k)+1] == v for k,v in
                     [("-m","384"), ("-smp","1"), ("-nic","none"), ("-machine","q35,accel=tcg,smm=on,sata=off")])
                 and [cmd[i+1].split(",")[0] for i,x in enumerate(cmd) if x == "-device"] == ["virtio-blk-pci"],
                 "profil Q35")
        serie = (p / "serie.log").read_text(errors="strict")
        b = relire(serie, cas)
        verifier(b == f["resultat"], "verdict à chaud")
        issue = verifier_solde(serie, cas, b["pid"])
        resultats[cas] = dict(issue=issue, comptes=b["comptes"], pages_conservees=b["retenues"],
                              empreintes_octets=b["empreintes"], serie=sha(p/"serie.log"), image=entrees["image"])
    return dict(revision=revision, composition=composition, produits=produits, essais=resultats,
                controles_firmware=len(m["controles"]), copie_retiree=True, verrou_libere=True)


if __name__ == "__main__":
    print(json.dumps(reception(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
