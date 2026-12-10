# SPDX-License-Identifier: MIT
"""Relire la campagne P25-2B brute ou conservée avec les captures gzip."""
import hashlib
import json
from pathlib import Path
import re
import sys

ici = Path(__file__).resolve().parent
sys.path[:0] = [str(ici.parents[2]/"boot/passif-gestion"), str(ici.parent/"v025-p25-2")]
from complement import exiger, laboratoire, verifier
from verifier import lire, pixels


def refuse(texte):
    try:
        verifier(texte)
    except ValueError:
        return
    raise ValueError("Transcription altérée acceptée")


def campagne(root):
    r = json.loads((root/"controle.json").read_text())
    images = json.loads((root.parent/"images.json").read_text())
    exiger(images["commun"] == {k:v for k,v in json.loads((ici/"identite.json").read_text()).items()
                               if k not in ("gzip","compressed")}, "Image")
    exiger(r["retrait_sous_verrou"] and r["verrou"]["liberation"] and
           r["original"] == r["original_final"], "Retrait")
    precedent = r["original"]
    alphabet = {}
    mesures = {}
    for nom,p in zip(("commun","D","M","X","Y"),r["passages"],strict=True):
        exiger(p["profil"] == nom and p["image"] == images[nom]["image"] and p["sortie"] == 0
               and p["arret"] == dict(guest=True,reason="guest-shutdown"), "Extinction")
        exiger(p["avant"]["fichier"] == precedent and p["avant"]["bases"] == p["apres"]["bases"]
               and {"PK","KEK","db","dbx"} <= p["avant"]["bases"].keys(), "Bases")
        precedent = p["apres"]["fichier"]
        d = root/nom
        serie = (d/"serie.log").read_text()
        xs = laboratoire(serie,nom)
        exiger(xs == p["ecran"], "Journal")
        events = [json.loads(x) for x in (d/"qmp.log").read_text().splitlines()]
        exiger([e["data"] for e in events if e.get("event") == "SHUTDOWN"] == [p["arret"]], "QMP")
        texte = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", serie).split("NOVAOS P25-2B / OBSERVATION / A8 FERME")[1]
        lignes = [s.rstrip() for s in texte.splitlines() if s.strip()]
        debut = 0
        n = len(p["ppm_a_relire"])
        for i,h in enumerate(p["ppm_a_relire"],1):
            fin = lignes.index(f"PHOTO {i}/{n} PRETE")+1
            photo = lire(d/f"{i}.ppm")
            exiger(hashlib.sha256(photo).hexdigest() == h, "Capture")
            pixels(photo,lignes[debut:fin],alphabet)
            debut = fin
        exiger(debut == len(lignes) and len(p["durees_hote"]) == n and min(p["durees_hote"]) >= 15, "Durée")
        if nom == "D":
            _,h = verifier(texte)
            for faux in (texte.replace("PAGE 2/", "PAGE 1/"), texte.replace("P25-2B","P25-2"),
                         texte.replace(h, "0"*64), texte.replace("G1=", "G2="),
                         texte.replace("PHOTO 2/", "PHOTO 3/"), texte+texte):
                refuse(faux)
        else:
            refuse(texte)
        mesures[nom] = dict(image=p["image"], pages=n, arret=p["arret"], lignes=len(xs),
                            debut=xs[:3], secondes=[round(t,2) for t in p["durees_hote"]],
                            ecran=hashlib.sha256("\n".join(xs).encode()).hexdigest())
    return dict(passages=mesures, glyphes=len(alphabet))


if __name__ == "__main__":
    print(json.dumps(campagne(Path(sys.argv[1])), indent=2))
