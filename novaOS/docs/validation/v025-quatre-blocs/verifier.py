# SPDX-License-Identifier: MIT
"""Réception hors ligne des accès IRQ, des avis Ring 3 et du magasin inactif."""
import hashlib
import json
from pathlib import Path
import re
import sys

TESTS = Path(__file__).resolve().parents[3] / "tests/vtd_natif"
sys.path.insert(0, str(TESTS))
from oem_avis_q35 import relire, verifier
from intercale_q35 import CAS as INTERCALES, relire as relire_intercale

# Nombre de captures achevées par sens, fixé indépendamment du relevé de la régie.
PROFILS = {"trames": 2, "avis": 2, "mort-avis": 1, "ferme-avis": 1, "wait-avis": 2, "relecture": 0}
CAS = [f"{profil}-{famille}" for profil in PROFILS for famille in ("tgp", "alx")]


def sha(fichier):
    return hashlib.sha256(fichier.read_bytes()).hexdigest()


def lire(fichier):
    return json.loads(fichier.read_bytes())


def captures(texte, profil, famille, pid):
    compte = PROFILS[profil]
    masque = (0x81 if famille == "tgp" else 0x18000) if compte else 0
    w1c = 2 * compte if famille == "alx" else 0
    lignes = re.findall(r"^OEM causes RAM .*$", texte, re.M)
    verifier(lignes == [f"OEM causes RAM pid={pid} tx={compte} rx={compte} masque={masque:x} w1c={w1c}"],
             "captures attribuées au processus et à la famille")
    return {"tx": compte, "rx": compte, "masque": masque, "w1c": w1c}


def recevoir(archive, numero):
    verifier(numero in (1, 2), "numéro de la campagne")
    intercale = numero == 2
    cas_attendus = list(INTERCALES) if intercale else CAS
    lecteur = "intercale_q35.py" if intercale else "oem_avis_q35.py"
    q = archive / ("q35-intercale" if intercale else "q35-final")
    elf = archive / f"elf-{numero}"
    produits = {nom: sha(elf / nom) for nom in ("acteur.elf", "novaos", "NOVAOS.ELF")}
    acteur = (elf / "acteur.elf").read_bytes()
    verifier(all((elf / nom).read_bytes().count(acteur) == 1 for nom in ("novaos", "NOVAOS.ELF")),
             "acteur incorporé aux deux produits")
    revision = (archive / f"mesure-{numero}").read_text().strip()
    assemblage = sha(archive / f"provenance-{numero}.json")
    limine = hashlib.blake2b((elf / "NOVAOS.ELF").read_bytes()).hexdigest()
    verifier(sha(TESTS / lecteur) == sha(q / lecteur), "lecteur de campagne")
    figes = [x.split("  ", 1)[1] + ": OK" for x in (q / "fige").read_text().splitlines()]
    verifier(figes and all((q / n).read_text().splitlines() == figes for n in ("avant", "apres")),
             "entrées gelées")
    m = lire(q / "retrait.json")
    verifier(m["copie_supprimee"] and m["verrou_libere"] and not m["avant_ouverture"], "fermeture du banc")
    verifier([v["essai"] for v in m["controles"]] == cas_attendus and {"PK", "KEK", "db", "dbx"} <= m["bases"].keys(),
             "sélection et bases du magasin")
    precedent = m["original"]
    essais = {}
    for c in m["controles"]:
        cas = c["essai"]
        profil, famille = cas.rsplit("-", 1)
        d = q / cas
        entrees = lire(d / "entrees.json")
        verifier(all(entrees[nom] == empreinte for nom, empreinte in produits.items())
                 and entrees["revision"] == revision and entrees[".novacoreutils.json"] == assemblage, "ELF et verrous")
        verifier(entrees["BOOTX64.EFI"] == sha(d / "BOOTX64.EFI"), "chargeur enrôlé pour ce scénario")
        selection = (d / "limine.conf").read_text()
        verifier(f"boot():/NOVAOS.ELF#{limine}" in selection
                 and selection.splitlines()[-1].strip() == f"cmdline: ethernet-oem-ram-{cas}", "chargement")
        j = lire(d / "controle.json")
        f = j["ovmf"]
        verifier(j["verrou_libere"] and precedent == c["avant"] == f["avant"]["fichier"]
                 and c["apres"] == f["apres"]["fichier"] and c["bases_verifiees"]
                 and f["avant"]["bases"] == f["apres"]["bases"] == m["bases"]
                 and c["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, "firmware")
        precedent = c["apres"]
        cmd = f["commande"]
        verifier(all(cmd[cmd.index(k) + 1] == v for k, v in (
                    ("-machine", "q35,accel=tcg,smm=on,sata=off"), ("-m", "384"), ("-smp", "1"), ("-nic", "none")))
                 and [cmd[i + 1].split(",")[0] for i, x in enumerate(cmd) if x == "-device"] == ["virtio-blk-pci"],
                 "machine et voisin de démarrage")
        serie = (d / "serie.log").read_text()
        if intercale:
            b = relire_intercale(serie, cas)
            verifier(b == f["resultat"], "verdict à chaud")
            evenement, = re.findall(r"^OEM intercale RAM .*$", serie, re.M)
            for champ in ("brut", "avant", "ajout", "apres", "fins", "w1c", "residu", "terminee"):
                altere = serie.replace(evenement, evenement.replace(" " + champ + "=", " " + champ + "=9"))
                try:
                    relire_intercale(altere, cas)
                except ValueError:
                    continue
                raise ValueError(f"{cas} : chronologie altérée acceptée pour {champ}")
            rendus = len(re.findall(r"^OEM portal .* op=8 rx=false issue=Rendu ", serie, re.M))
            verifier(rendus == int(b["rendu"]), "unicité du rendu")
            essais[cas] = dict(bilan=b, rendus=rendus, image=entrees["image"], serie=sha(d / "serie.log"))
            continue
        b = relire(serie, cas, lien_requis=True)
        verifier(b == f["resultat"], "verdict à chaud")
        releve = captures(serie, profil, famille, b["pid"])
        rendus = len(re.findall(r"^OEM portal .* op=8 rx=false issue=Rendu ", serie, re.M))
        verifier(rendus == int(profil in ("trames", "avis")), "unicité du rendu")
        for marque in (" pid=", " tx=", " masque=", " w1c="):
            altere = re.sub(r"^OEM causes RAM .*$", lambda m: m[0].replace(marque, marque + "9"), serie, flags=re.M)
            try:
                captures(altere, profil, famille, b["pid"])
            except ValueError:
                continue
            raise ValueError(f"{cas} : mutation acceptée pour {marque}")
        essais[cas] = dict(captures=releve, bilan=b, rendus=rendus, image=entrees["image"], serie=sha(d / "serie.log"))
    return dict(revision=revision, assemblage=assemblage, produits=produits, essais=essais,
                mutations_refusees=(8 if intercale else 4) * len(essais), controles_firmware=len(essais))


if __name__ == "__main__":
    print(json.dumps(recevoir(Path(sys.argv[1]), int(sys.argv[2])), indent=2, sort_keys=True))
