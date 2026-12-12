# SPDX-License-Identifier: MIT
"""Relire les deux chronologies ALX avec le Port et le pilote du profil OEM."""
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
from oem_avis_q35 import relire as relire_trames, verifier, verifier_lien

CAS = ("intercale-meme-alx", "intercale-autre-alx")


def relire(texte, cas):
    verifier(cas in CAS, "scénario ALX")
    texte = texte.replace("\r", "")
    verifier(not re.search(r"Panique|Erreur fatale|ABORT adresse=|Exception noyau|ASSERT \[BdsDxe\]", texte),
             "incident noyau")

    def unique(motif):
        lignes = re.findall("^" + motif + "$", texte, re.M)
        verifier(len(lignes) == 1, (motif, lignes))
        return lignes[0]

    pid, canal = unique(r"OEM debut famille=ALX cas=10 pid=(\d+) canal=(\d+) droits=SEND")
    unite, inc = unique(rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation=(\d+) epoque=\d+ did=1 index=6 pages=259 tables=5 premier=[0-9a-f]+ dernier=[0-9a-f]+")
    meme = cas == CAS[0]
    ajout, apres, residu = ("8000", "8000", "0") if meme else ("10000", "18000", "10000")
    unique(rf"OEM intercale RAM pid={pid} rang_tx=1 brut=8000 avant=8000 ajout={ajout} apres={apres} fins=\[1, 0\] w1c=8000 residu={residu} terminee={int(meme)}")
    if meme:
        relire_trames(texte, "trames-alx", lien_requis=True)
        unique(rf"OEM causes RAM pid={pid} tx=2 rx=2 masque=18000 w1c=4")
        # La double assertion de TX au rang 1 aboutit à un seul avis et un seul solde.
        unique(rf"OEM IPC envoi pid={pid} rang=1 rx=false cause=32768 bloque_pret=false")
        unique(rf"OEM portal pid={pid} op=4 rx=false issue=Maintenu comptes=\[1, 1, 1, 1, 0, 0\]")
    else:
        verifier_lien(texte, unique, "alx", 10, pid, inc)
        unique(rf"OEM publication pid={pid} issue=Publie")
        unique(rf"OEM armement pid={pid} issue=Maintenu prises=1")
        unique(rf"OEM pair TX rang=1 deposes=60 octets_exacts=true")
        unique(rf"OEM portal pid={pid} op=1 rx=false issue=Maintenu comptes=\[1, 0, 0, 0, 0, 0\]")
        unique(rf"OEM portal pid={pid} op=2 rx=false issue=Conserve\(Reprise\) comptes=\[1, 0, 0, 0, 0, 0\]")
        unique(rf"OEM collecte pid={pid} resultat=Exit\(12\) comptes=\[1, 0, 0, 0, 0, 0\] prises=1")
        unique(rf"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie=12")
        unique(rf"OEM causes RAM pid={pid} tx=0 rx=0 masque=0 w1c=0")
        verifier("OEM IPC envoi " not in texte and "OEM IPC recolte " not in texte, "avis ou récolte indus")
        unique(rf"OEM bilan pid={pid} unite={unite} pages=259 tables=5 index=Some\(\(6, 86\)\) contexte=true route=true seq=2 voisin=true rendu=false")
        unique(rf"OEM readmission refusee pid={pid}")
        unique(r"OEM fin cas=10")
        unique(r"SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    return dict(cas=cas, pid=pid, incarnation=inc, brut=0x8000, ajout=int(ajout, 16),
                apres=int(apres, 16), w1c=0x8000, residu=int(residu, 16), rendu=meme)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "relire":
        serie = Path(sys.argv[2])
        print(json.dumps(relire(serie.read_text(errors="replace"), serie.parent.name)))
    else:
        import isolation_q35 as q
        import oem_q35
        if sys.argv[1:] == ["campagne", *CAS]:
            oem_q35.campagne(q, CAS, str(Path(__file__).resolve()))
        elif len(sys.argv) == 5 and sys.argv[1] == "boot" and sys.argv[2] in CAS:
            q.demarrer(q.f.charger(False), q.f.R / sys.argv[2], sys.argv[4], sys.argv[3],
                       lecteur=Path(__file__).resolve())
        else:
            raise SystemExit("deux scénarios ALX requis dans l'ordre documenté")
