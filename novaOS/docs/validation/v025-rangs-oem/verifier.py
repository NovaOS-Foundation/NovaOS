# SPDX-License-Identifier: MIT
"""Relire les traces et les reçus hôtes. Aucun accès à une unité réelle."""
from pathlib import Path
import hashlib
import json
import re
import sys
import runpy

OS = "215f91dd7862122675aaa1164b06d0cef9f9fcb1"
NOYAU = "62e8dc4c498f5fa09706b10ba62edcb6f3523b57"
DOSSIER = Path(__file__).resolve().parent


def h(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


DRIVERS = "08cd874e0e1d09a7bddf27edc492485c585638a8"
NET = "2ec802c3eac30bafda509eaa32a383b2714567de"


from functools import lru_cache


@lru_cache(maxsize=1)
def cumuls():
    # FNV-1a sert au rapprochement de la trace. Le banc compare les 64 octets.
    valeurs = {}
    for rx in (False, True):
        total = 0xcbf29ce484222325
        for rang in range(1, 514):
            tete = bytes([2 if rx else 4] * 6 + [4 if rx else 2] * 6 + [136, 181, 165 if rx else 90])
            corps = bytes((rang >> (8 * (i % 8)) & 255) ^ i ^ (85 if rx else 170) for i in range(49))
            for x in tete + corps:
                total = ((total ^ x) * 1099511628211) % (1 << 64)
            valeurs[rx, rang] = f"{total:016x}"
    return valeurs


def tours(alx, pages):
    lignes = []
    def borne(nom, rx, n, comptes):
        j = (n - 1) % 256
        addr = (0x200000 if rx else 0x100000) + 2048 * j
        lignes.append(f"OEM borne alx={alx} serie={nom} rx={str(rx).lower()} rang={n} "
                      f"index={j} tampon={addr} fin={n} prochain={n % 256} "
                      f"journal={comptes} cumul={cumuls()[rx, n]}")

    for nom in ("PremierRetour", "DeuxRetours", "Asymetrique", "AncienneFin", "FinPrematuree",
                "Occupee", "Absente", "Rupture", "Perte", "Cause", "SansWait"):
        certain = nom in ("PremierRetour", "DeuxRetours", "Asymetrique")
        if nom in ("PremierRetour", "DeuxRetours"):
            dernier = 513 if nom == "DeuxRetours" else 257
            for n in (255, 256, 257, 511, 512, 513):
                if n > dernier:
                    break
                fini, du = [n] * 3, [n, n - 1, n - 1]
                borne(nom, n % 2 == 1, n, du + fini if n % 2 else fini + du)
                borne(nom, n % 2 == 0, n, fini * 2)
            journal = [dernier] * 6
        elif nom == "Asymetrique":
            for n, rx in [(255, [1, 1, 1]), (256, [2, 1, 1]), (257, [3, 3, 3])]:
                borne(nom, False, n, [n] * 3 + rx)
            journal = [257] * 3 + [3] * 3
        else:
            for n in (255, 256):
                borne(nom, True, n, [1] * 3 + [n] * 3)
            if nom in ("Cause", "SansWait"):
                journal = [1] * 3 + [257] * 3
                borne(nom, True, 257, journal)
            elif nom in ("Occupee", "Rupture"):
                journal = [1] * 3 + [256] * 3
            else:
                journal = [1, 1, 1, 257, 256, 256]
        verdict = {"Perte": "Refus", "SansWait": "Conserve(Retrait(DmaAvant))"}.get(
            nom, "Rendu" if certain else "Conserve(Reprise)")
        retour = int(certain or nom == "SansWait")
        rendu = pages if certain else 0
        fins = [journal[2], {"AncienneFin": 1, "Absente": 257}.get(nom, journal[5])]
        indices = [n % 256 for n in fins]
        qi = [48, 80, 112, 160, 208] if retour else [48, 80]
        lignes.append(f"OEM tours alx={alx} cas=Tours({nom}) issue={verdict} armements=1 "
                      f"partiel={[0]*6} journal={journal} avis={journal[2]+journal[5]} "
                      f"fins={fins} indices={indices} incarnation=1 did=1 index=6 pages={pages} "
                      f"prises={retour} ranges={retour} purges={2*retour} qi={qi} rendu={rendu} "
                      f"reserve={pages-rendu} voisin=ok double=refus")
    return lignes


def serie(texte):
    # Le lecteur historique conserve ses propres révisions et attentes.
    precedent = runpy.run_path(str(DOSSIER.parent / "v025-activite-oem/verifier.py"))
    ancien = precedent["serie"](texte)
    resultats = {}
    for isa, bloc in zip(("aarch64", "x86_64"), texte.split("x86_64 sans_retrait E0599"), strict=True):
        lignes = re.findall(r"OEM (?:borne|tours) .+$", bloc, re.M)
        attendues = tours("false", 263) + tours("true", 264)
        exiger(lignes == attendues, (isa, "tours"))
        resultats[isa] = lignes
    exiger(resultats["aarch64"] == resultats["x86_64"], "accord")
    return dict(court=ancien, tours=resultats["aarch64"])


def versions(avant, apres):
    exiger(avant["novaOS"] == "c214cb984c0bcd4fb404ae962bc4a1f9e618ee8b"
           and avant["novaKernel"]["commit"] == "baefdd93792ba07eea714bb2304108d848779c3c", "base")
    exiger(apres["novaOS"] == OS and apres["novaKernel"]["commit"] == NOYAU, "révisions")
    exiger(avant.keys() == apres.keys() and len(avant) == 10, "assemblage")
    exiger(avant["novaDrivers"]["commit"] == DRIVERS
           and apres["novaDrivers"]["commit"] == DRIVERS and apres["novaNet"]["commit"] == NET, "pilotes")
    for k in avant.keys() - {"novaOS", "novaKernel"}:
        x, y = avant[k], apres[k]
        if k == "novaNet":
            # Le reçu enregistre aussi les fournisseurs effectivement assemblés.
            for recu in (avant, apres):
                exiger(recu[k]["providers"] == {
                    nom: recu[nom[0].lower() + nom[1:]]["commit"]
                    for nom in ("NovaNet", "NovaDrivers", "NovaSDK")
                }, "fournisseurs NovaNet")
        autres = x.keys() - {"novaOS", "history"}
        if k == "novaNet":
            autres.remove("providers")
        exiger(x.keys() == y.keys() and all(x[f] == y[f] for f in autres), k)


def lire(a):
    texte = (a / "reservations").read_text()
    cas = serie(texte)
    avant, apres = (json.loads((a / n).read_bytes()) for n in ("tech-avant.json", "recu.json"))
    versions(avant, apres)

    def verrous(nom):
        return {n: v for v, n in (l.split() for l in (a / nom).read_text().splitlines())}

    x, y = verrous("verrous-avant"), verrous("verrous-apres")
    cle = "components/novakernel.lock.json"
    pilotes = "components/novadrivers.lock.json"
    exiger(len(x) == 9 and x.keys() == y.keys() and {k for k in x if x[k] != y[k]} == {cle}, "delta")
    for d, e in ((x, avant), (y, apres)):
        exiger(d[pilotes] == e["novaDrivers"]["lock_sha256"], "pilotes")
        exiger(d[cle] == e["novaKernel"]["lock_sha256"], "verrou")
    hotes = {}
    for isa in ("aarch64", "x86_64"):
        hotes[isa] = h(a / "hotes-exacts" / isa)
        exiger(re.findall("^" + isa + r" ([0-9a-f]{64})$", texte, re.M) == [hotes[isa]], isa)
        for fichier, nombre in ((f"vtd-{isa}.log", 51), (f"prise-{isa}", 1)):
            exiger(f"test result: ok. {nombre} passed; 0 failed;" in (a / fichier).read_text(), fichier)
    host = (a / "host.log").read_text()
    exiger(host.count("55 passed; 0 failed; 2 ignored;") == 2, "ethernet")
    for test in ("restitution_courte", "bilan_par_famille_et_reemploi"):
        exiger(host.count("test fin_bail::partage::" + test + " ... ok\n") == 2, test)
    exiger((a / "dmar").read_text().count("declarations_privees ... ok") == 2, "DMAR")
    trajets = json.loads((a / "trajets.json").read_bytes())
    for nom, n in (("TGP", 40), ("ALX", 30)):
        t = trajets[nom]
        exiger(not t["admission"] and len(t["trajets"]) == n
               and all(x["verdict"].startswith("refus") for x in t["trajets"]), nom)
    exiger("GM107" in trajets["ALX"]["exclusions"], "GM107")
    exiger("48 sélecteurs" in (a / "abi").read_text(), "ABI")
    exiger((a / "successeurs").read_text().rstrip().endswith("OK"), "successeurs")
    return dict(novaOS=OS, novaKernel=NOYAU, novaDrivers=DRIVERS, novaNet=NET, hotes=hotes, cas=cas, fichiers={n: h(a / n) for n in
                ("reservations", "recu.json", "tech-avant.json", "verrous-avant", "verrous-apres",
                 "abi", "trajets.json", "successeurs", "dmar", "host.log")})


if __name__ == "__main__":
    print(json.dumps(lire(Path(sys.argv[1])), indent=2, sort_keys=True))
