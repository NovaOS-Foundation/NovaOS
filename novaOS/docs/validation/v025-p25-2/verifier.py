# SPDX-License-Identifier: MIT
"""Relecture indépendante du laboratoire P25-2. Aucun accès aux magasins EFI."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
from transcription import verifier, exiger


def lire(p):
    return p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix(p.suffix+".gz").read_bytes())


def pixels(data, lignes, alphabet):
    # Profil VGA de ce banc seulement. Vérifier les cellules 8x19 de chaque
    # ligne utile, y compris les blancs. Le curseur sous la dernière est exclu.
    entete = b"P6\n1280 800\n255\n"
    exiger(data.startswith(entete) and len(data) == len(entete)+1280*800*3, "VGA")
    for j, ligne in enumerate(lignes):
        exiger(len(ligne) <= 78 and j < 24, "Cadre")
        for i, lettre in enumerate(ligne.ljust(80)):
            k = len(entete)+3*((105+19*j)*1280+240+8*i)
            forme = b"".join(data[t:t+24] for t in range(k,k+19*3840,3840))
            exiger(alphabet.setdefault(lettre,forme) == forme, "Glyphe variable "+repr(lettre))
    exiger(not any(alphabet[" "]) and len(set(alphabet.values())) == len(alphabet), "Collision de glyphes")


def graphe(xs, m):
    def unique(motif):
        lignes = [r for s in xs if (r := re.fullmatch(motif,s))]
        exiger(len(lignes)==1, motif)
        return lignes[0].groups()
    racine,bus = unique(r"ROOT (\d+) A(\d+) C\1 10 N1")
    agent,nic = unique(r"ROOT "+racine+r" A(\d+) C(\d+) 08 N1")
    exiger(agent != bus and f"PCI {nic} A{agent} C{nic} 10 N1" in xs, "Agent fictif distinct")
    enfants = {r[1] for s in xs if (r:=re.fullmatch(f"PCI {nic} A{agent} "+r"C(\d+) 08 N1",s))}
    exiger(len(enfants)==1+int(m), "Enfants")
    def image(a):
        return unique(f"B{a} D{a} "+r"I(\d+) VER [0-9A-F]{8} R=DANS IMAGE")[0]
    ib, ia = image(bus), image(agent)
    exiger(ib!=ia and ia!=agent, "Images distinctes")
    part = xs[xs.index("CHARGEMENT I"+ib)+1:]
    exiger(part[:2] == ["VOLUME FV 7CB8BDC9-F8EB-4F34-AAEA-3EE4AF6516A1",
                        "FICHIER FV 93B80004-9FB3-11D4-9A3A-0090273FC14D"], "PciBusDxe du profil épinglé")
    exiger({"RESERVE GESTION BUS","RESERVE BOOT INCONNU","RESERVE STOCKAGE OU BOOT"}<=set(xs), "Réserves")
    if m:
        autre,disque=unique(r"\d+ A(\d+) C(\d+) 08 N1 A0171001-2435-4AB0-8828-010203040506")
        exiger(autre!=agent and image(autre)==ia and any(s.startswith(f"DEPENDANCE H{disque} BLOC=1") for s in xs), "Lien stockage indirect")
        exiger({"RESERVE ENFANT","RESERVE IMAGE PARTAGEE"}<=set(xs), "Ambiguïtés")
    else:
        exiger("RESERVE IMAGE PARTAGEE" not in xs, "Image du pilote unique")


def rejeter(texte):
    try:
        verifier(texte)
    except ValueError:
        return
    raise ValueError("Transcription altérée acceptée")


def campagne(root):
    r=json.loads((root/"controle.json").read_text())
    images=json.loads((root.parent/"images.json").read_text())
    exiger(r["retrait_sous_verrou"] and r["verrou"]["liberation"] and r["original"]==r["original_final"],"Original ou retrait")
    precedent=r["original"]
    alphabet={}
    bilan={}
    for nom,p in zip(("commun","D","M","X","Y"),r["passages"],strict=True):
        exiger(p["profil"]==nom and p["image"]==images[nom]["image"] and p["sortie"]==0 and
               p["arret"]==dict(guest=True,reason="guest-shutdown"), "Démarrage")
        exiger(p["avant"]["fichier"]==precedent and p["avant"]["bases"]==p["apres"]["bases"]
               and {"PK","KEK","db","dbx"}<=p["avant"]["bases"].keys(), "Bases")
        precedent=p["apres"]["fichier"]
        texte=re.sub(r"\x1b\[[0-9;?]*[A-Za-z]","",(root/nom/"serie.log").read_text())
        texte=texte.split("NOVAOS P25-2 / OBSERVATION / A8 FERME\n")[1]
        lignes=[s.rstrip() for s in texte.splitlines() if s.strip()]
        debut=0
        for i,h in enumerate(p["ppm_a_relire"],1):
            fin=lignes.index(f'PHOTO {i}/{len(p["ppm_a_relire"])} PRETE')+1
            photo=lire(root/nom/f"{i}.ppm")
            exiger(hashlib.sha256(photo).hexdigest()==h,"Photo")
            pixels(photo,lignes[debut:fin],alphabet)
            debut=fin
        exiger(debut==len(lignes),"Fin écran")
        if nom in ("D","M"):
            xs,_=verifier(texte)
            exiger(xs==p["ecran"],"Transcription")
            graphe(xs,nom=="M")
            rejeter(texte.replace("SS BRUT","SS FAUX"))
            rejeter(texte[texte.index("PHOTO 1/"):])
            rejeter(texte.replace("PHOTO 1/","PHOTO 2/"))
            rejeter(texte.replace("FIN P25-2","FIN INCONNUE"))
            rejeter(texte.replace("  ID ","  ID 0",1))
        else:
            rejeter(texte)
            exiger(p["ecran"]==["STOP "+dict(commun="PROFIL PCI ABSENT",X="POSITION DOUBLE",Y="SOUS-SYSTEME HORS CIBLE")[nom]],"Refus")
        bilan[nom]=dict(image=p["image"],ecran=p["ecran"],photos=p["ppm_a_relire"],secondes=[round(x,2) for x in p["durees_hote"]],arret=p["arret"])
    exiger(precedent==r["final"]["fichier"],"Dernière copie")
    print(json.dumps(dict(portee="Q35 TCG uniquement, profils PCI fictifs, aucune observation PC",
                          ovmf=r["code"],glyphes=len(alphabet),passages=bilan),indent=2))


if __name__=="__main__":
    campagne(Path(sys.argv[1]))
