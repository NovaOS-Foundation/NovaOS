# SPDX-License-Identifier: MIT
"""Relire une série NET4 brute, sans VM et sans modifier les traces."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tests/vtd_natif"))
from lire_pages import booléen, exige, lire
from lire_notifications import vérifier


def bornes(texte):
    # Les lecteurs de pages et d'avis contrôlent les colonnes détaillées.
    # Garder leur ordre relatif avec LOT, y compris les refus avant armement.
    for ligne in texte.splitlines():
        if ligne.startswith(("LOT", "TIT reserve ", "TIT solde ", "TIT portal ",
                             "PAG reserve ", "PAG controle ", "PAG solde ", "PAG rendu ",
                             "ANX plan ", "ANX W ", "ANX bilan ", "ANX actif ", "ANX fin ",
                             "NET4 arret ", "FILES7 ", "NTF fin ", "NET3 retrait ")):
            yield ligne
        elif re.match(r"NTF (envoi|recolte) g=\d+ s=1 ", ligne):
            yield ligne


def rapprocher(flux, baux):
    it = iter(flux)
    clés, pilotes, conservés = set(), set(), set()
    lots = []

    def prendre(motif):
        ligne = next(it, "")
        m = re.fullmatch(motif, ligne)
        exige(m is not None, f"attendu {motif}, lu {ligne}")
        return m

    for g in range(2, 47):
        b = baux[g-10] if g >= 10 else None
        intel = b["famille"] == "TGP" if b else g % 2 == 0
        n = 258 if intel else 259
        if b:
            exige((g, n) == (b["g"], b["pages"]), "ordre ou taille")
            pag = prendre(rf"PAG reserve g={g} intel={booléen(intel)} canal=(\d+) "
                          rf"prive=([0-9a-f]+) cartes={n} cpu=noyau")
        m = prendre(rf"LOT reserve g={g} pid=([1-9]\d*) cle=([1-9]\d*) cadre=([0-9a-f]+) "
                    rf"registre=([0-9a-f]+) pages={n} intel={booléen(intel)}")
        pid, clé, cadre, registre = m.groups()
        exige(clé not in clés and pid not in pilotes, "identité déjà utilisée dans cette série")
        clés.add(clé)
        pilotes.add(pid)
        # L'allocateur peut redonner l'adresse d'une table libérée.
        exige(0 < int(registre, 16) < 2**64 and registre not in conservés, "registre retenu ou nul")
        lot = dict(g=g, pilote=int(pid), clé=int(clé), cadre=cadre, registre=registre,
                   famille="TGP" if intel else "ALX", cadres=n+1)
        lots.append(lot)
        if not b or g in (20, 21):
            prendre(rf"TIT reserve g={g} pid=\d+,{pid},\d+ cle={clé} n={n}")
        if not b:
            prendre(f"TIT portal g={g} pid={pid} inhibe=1 depots=0")
            prendre(rf"TIT solde g={g} pid={pid} sortie=\d+ motif=\w+ rendus={n+1} retenus=0")
            lot.update(état="Inhibé", rendu=True)
            continue

        exige(pag.groups() == (clé, cadre), "registre et pages discordants")
        f = b["faute"]
        publié = f == 0 or 2 <= f <= 8
        prendre(rf"ANX plan g={g} pid={pid} intel={int(intel)} faute={f} .*")
        prendre(f"PAG controle g={g} complet={booléen(publié)} ancienne=refusee")
        état = "Reserve"
        révocation = False
        if publié:
            prendre(f"LOT publie g={g} pid={pid} pages={n}")
            état = "Publie"
        bilan = next(it, "")
        écritures = 0
        while bilan.startswith(f"ANX W g={g} "):
            exige(publié, "écriture avant publication")
            écritures += 1
            bilan = next(it, "")
        exige(bilan.startswith(f"ANX bilan g={g} e={écritures} "), "bilan de programmation")
        if f in (0, 6):
            exige(écritures == 10 and " programme=true " in bilan, "plan incomplet")
            prendre(f"LOT copie g={g} pid={pid} programme=1 octets=128")
            état = "Programme"
        if f == 6:
            prendre(f"LOT revoke g={g} apres_copie=1 arme=0")
            révocation = True
        if not f:
            prendre(f"LOT arme g={g} pid={pid} seconde=refusee")
            prendre(f"ANX actif g={g} pid={pid} copie=128")
            for sens, cause in enumerate((1, 128) if intel else (32768, 65536)):
                prendre(f"NTF envoi g={g} s=1 pid={pid} cause={cause} attend=0 intx=masque")
                prendre(f"NTF recolte g={g} s=1 cause={cause} ipc=1 ack={'icr' if intel else 'w1c'} reste=0")
                if sens == 0:
                    prendre(f"LOT distinct g={g} tx_solde=1 rx_du=1")
            prendre(rf"FILES7 avant g={g} .*")
            if g in (16, 17):
                prendre(f"LOT revoke g={g} encours=1,1 avant_mort=1")
                révocation = True
            if b["dette_par_sens"]:
                prendre(rf"NET4 arret g={g} pid={pid} attente=rx impose=125 .*")
            prendre(rf"FILES7 g={g} .*")
            état = "Ferme" if b["rendu"] else "Arme"
        motif = "Revocation" if révocation else "Sortie"
        rendu = booléen(b["rendu"])
        prendre(rf"NTF fin g={g} pid={pid} .* recoltes={b['tx']+b['rx']} cause=0 purge=1")
        prendre(f"LOT fin g={g} pid={pid} registre={registre} etat={état} "
                f"motif={motif} purge=true rendre={rendu}")
        prendre(rf"ANX fin g={g} .* rendre={rendu}")
        prendre(rf"PAG solde g={g} cadres={n} traductions=\d+ rendre={rendu}")
        if b["rendu"]:
            prendre(f"PAG rendu g={g} n={n}")
        else:
            conservés.add(registre)
        if g in (20, 21):
            prendre(f"TIT solde g={g} garde=perdue rendus=0 retenus={n+1}")
        if not f:
            prendre(f"NET3 retrait g={g} portails=revoques cadre={'rendu' if b['rendu'] else 'retenu'}")
        lot.update(état=état, motif=motif, rendu=b["rendu"], écritures=écritures,
                   tx=b["tx"], rx=b["rx"], dette_par_sens=b["dette_par_sens"])
    exige(next(it, None) is None, "borne en surnombre")
    return lots


def contre(flux, baux):
    # Altérations en mémoire exclusivement. Le lecteur LOT lui-même doit refuser.
    cas = []
    for préfixe, ancien, nouveau in (
        ("LOT reserve g=10 ", "cle=", "cle=1"),
        ("LOT reserve g=11 ", "cadre=", "cadre=f"),
        ("LOT publie g=10 ", "pid=", "pid=1"),
        ("LOT copie g=11 ", "128", "127"),
        ("LOT distinct g=10 ", "rx_du=1", "rx_du=0"),
        ("LOT revoke g=30 ", "arme=0", "arme=1"),
        ("LOT fin g=16 ", "Revocation", "Sortie"),
        ("LOT fin g=17 ", "false", "true"),
        ("LOT fin g=19 ", "registre=", "registre=f"),
    ):
        i = next(i for i, x in enumerate(flux) if x.startswith(préfixe))
        cas.append(flux[:i] + [flux[i].replace(ancien, nouveau)] + flux[i+1:])
    for préfixe in ("LOT reserve g=2 ", "LOT publie g=24 ", "LOT arme g=11 ",
                    "LOT revoke g=31 ", "LOT fin g=10 "):
        i = next(i for i, x in enumerate(flux) if x.startswith(préfixe))
        cas.extend((flux[:i]+flux[i+1:], flux[:i]+[flux[i+1],flux[i]]+flux[i+2:],
                    flux[:i]+[flux[i]]+flux[i:]))
    for essai in cas:
        try:
            rapprocher(essai, baux)
        except ValueError:
            continue
        raise ValueError("altération acceptée")
    return len(cas)


def bilan(fichier, niveau):
    brut = Path(fichier).read_bytes()
    texte = brut.decode()
    baux = lire(texte, niveau, "net4")
    avis = vérifier(texte, baux, "net4")
    flux = list(bornes(texte))
    lots = rapprocher(flux, baux)
    totaux = {}
    for nom, groupe in (("inhibés", lots[:8]), ("actifs", lots[8:18]), ("refus", lots[18:])):
        totaux[nom] = dict(lots=len(groupe),
                           rendus=sum(b["cadres"] for b in groupe if b["rendu"]),
                           retenus=sum(b["cadres"] for b in groupe if not b["rendu"]))
    exige(sum(x["retenus"] for x in totaux.values()) == baux[-1]["retenues"], "total retenu")
    dettes = sum(b["dette_par_sens"] for b in baux)
    for sens in ("tx", "rx"):
        soldés = sum(b[sens] for b in baux)
        totaux[sens] = dict(engagés=soldés+dettes, soldés=soldés, dus=dettes)
    return dict(niveau=niveau, sha256=sha256(brut).hexdigest(), totaux=totaux,
                avis=avis, altérations_refusées=contre(flux, baux), lots=lots)


if __name__ == "__main__":
    print(json.dumps(bilan(*sys.argv[1:]), ensure_ascii=False, indent=2))
