# SPDX-License-Identifier: MIT
"""OEM Q35, un seul lot et une nouvelle époque par démarrage, aucune NIC."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys

CAS = {"tgp": ("TGP", 0), "alx": ("ALX", 0),
       "perte-tgp": ("TGP", 1), "perte-alx": ("ALX", 1),
       "revocation": ("ALX", 3), "wait": ("TGP", 2)}


def exiger(x, raison):
    if not x:
        raise ValueError(raison)


def relire(texte, cas, *, lien_requis=False):
    famille, mode = CAS[cas]
    texte = texte.replace("\r", "")
    exiger(not any(x in texte for x in ("Panique", "Erreur fatale", "ABORT adresse=",
                                          "Exception noyau", "ASSERT [BdsDxe]")), "Faute")
    lignes = [x for x in texte.splitlines() if x.startswith(("OEM ", "SMP arret "))]
    def ligne(motif):
        s = lignes.pop(0) if lignes else ""
        m = re.fullmatch(motif, s)
        exiger(m, f"Attendu {motif}, reçu {s!r}")
        return m.groups()
    pid, canal = ligne(rf"OEM debut famille={famille} cas={mode} pid=(\d+) canal=(\d+) droits=SEND")
    pages = 258 + (famille == "ALX")
    unite, inc, ep, premier, dernier = ligne(
        rf"OEM reserve pid={pid} canal={canal} unite=([0-9a-f]+) incarnation=(\d+) epoque=(\d+) "
        rf"did=1 index=6 pages={pages} tables=5 premier=([0-9a-f]+) dernier=([0-9a-f]+)")
    exiger(int(inc) and int(ep) and int(canal) and len({unite, premier, dernier}) == 3, "Lot")
    exiger(all(int(x, 16) and int(x, 16) % 4096 == 0 for x in (unite, premier, dernier)), "Alignement")
    def qi(i):
        debut, fin, premier, second = [
            (0, 48, "800000031", "100e2"), (48, 80, "600000014", "0"),
            (80, 112, "600000014", "0"), (112, 160, "800010031", "100e2"),
            (160, 208, "800010031", "100e2")][i-1]
        retour = 0 if i == 5 and mode == 2 else i
        ligne(f"OEM QI n={i} tete={debut} fin={fin} op={premier} suivant={second} retour={retour}")
    qi(1)
    qi(2)
    ligne(f"OEM publication pid={pid} issue=Publie")
    tiers, = ligne(rf"OEM tiers pid=(\d+) titulaire={pid} sans_effet=1")
    exiger(tiers != pid, "Tiers distinct")
    ligne(f"OEM perime pid={pid} avant_effet=1")
    b = [0]*6
    def appel(op, rx=False, resultat="Maintenu"):
        ligne(f"OEM portal pid={pid} op={op} rx={str(rx).lower()} issue={resultat} comptes={re.escape(str(b))}")
    appel(5, resultat="Programme")
    ligne(f"OEM copie pid={pid} programmation=128")
    dialogue = lien_requis or "LIEN observe " in texte
    if dialogue:
        appel(6)
    if mode == 3:
        ligne(f"OEM armement pid={pid} issue=Refus prises=0")
    else:
        ligne(f"OEM armement pid={pid} issue=Maintenu prises=1")
        if dialogue:
            appel(6, resultat="Refus")
        b[0] = 1
        appel(1)
        appel(2)
        b[1] = 1
        appel(3)
        b[3] = 1
        appel(1, True)
        b[2] = 1
        appel(4)
        appel(4, resultat="Refus")
        if mode == 1:
            ligne(f"OEM mort imposee pid={pid} code=125")
        else:
            appel(2, True)
            b[4] = 1
            appel(3, True)
            b[5] = 1
            appel(4, True)
            for i in [3, 4, 5]:
                qi(i)
            appel(8, resultat=r"Conserve\(Retrait\(DmaAvant\)\)" if mode == 2 else "Rendu")
    code = 125 if mode == 1 else 0
    ligne(rf"OEM collecte pid={pid} resultat=Exit\({code}\) comptes={re.escape(str(b))} prises={int(mode != 3)}")
    retenu = mode != 0
    nb = pages if retenu else 0
    index = r"Some\(\(6, 86\)\)" if retenu else "None"
    present = str(mode in (1, 3)).lower()
    seq = 2 if mode in (1, 3) else 5
    ligne(f"OEM bilan pid={pid} unite={unite} pages={nb} tables={5 if retenu else 0} index={index} "
          f"contexte={present} route={present} seq={seq} voisin=true rendu={str(not retenu).lower()}")
    if retenu:
        ligne(f"OEM readmission refusee pid={pid}")
    ligne(f"OEM fin cas={mode}")
    ligne("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    exiger(not lignes, "Événement supplémentaire")
    sorties = re.findall(r"^PROC pid=(\d+) niveau=Ring3 pc=0x[0-9a-f]+ sortie=(\d+)$", texte, re.M)
    exiger(sorties == [(tiers, "0")] + ([] if mode == 1 else [(pid, "0")]), "Sorties Ring 3")
    return dict(cas=cas, famille=famille, pid=pid, tiers=tiers, canal=canal, unite=unite,
                incarnation=inc, epoque=ep, pages=pages, retenues=nb, comptes=b, sequence=seq)


def campagne(q, cas_exerces=CAS, lecteur=__file__):
    b = q.f.charger(True)
    from mmio import accord
    racine = q.f.R
    images = {}
    for cas in cas_exerces:
        dst = racine / cas
        dst.mkdir(mode=0o700)
        images[cas] = q.image(b, dst, oem=cas)
    precedent = b.OFF
    q.f.creer(b, next(iter(images.values())))
    try:
        for cas, sha in images.items():
            dst = racine / cas
            accord(racine, "initialisation-ovmf-a8", fichier=precedent,
                   firmware=b.FW_SHA, image=sha, essai=str(dst))
            sp.run([sys.executable, "-B", lecteur, "boot", cas, precedent, sha], check=True)
            j = json.loads((dst / "controle.json").read_text())
            f = j["ovmf"]
            exiger(j["verrou_libere"] and f["avant"]["fichier"] == precedent
                   and f["avant"]["bases"] == f["apres"]["bases"]
                   and f["resultat"]["cas"] == cas, "Concordance campagne")
            precedent = f["apres"]["fichier"]
            print(cas, f["resultat"], flush=True)
    finally:
        b.retirer(racine)
        exiger(not q.f.BANQUE.exists() and b.h(b.FW.read_bytes()) == b.FW_SHA
               and b.h(q.original_inactif()["inactif"]) == b.OFF, "Clôture du magasin")


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "relire":
        serie = Path(sys.argv[2])
        print(json.dumps(relire(serie.read_text(errors="replace"), serie.parent.name, lien_requis=True)))
    else:
        sys.path.insert(0, str(Path.cwd() / "novaOS/tests/vtd_natif"))
        import isolation_q35 as q
        if sys.argv[1:] == ["campagne"]:
            campagne(q)
        elif len(sys.argv) == 5 and sys.argv[1] == "boot" and sys.argv[2] in CAS:
            q.demarrer(q.f.charger(False), q.f.R/sys.argv[2], sys.argv[4], sys.argv[3],
                       lecteur=Path(__file__).resolve())
        else:
            raise SystemExit("campagne | relire série")
