# SPDX-License-Identifier: MIT
"""Relire séparément debugcon EFI, série NovaKernel et journal de campagne."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys

HERE = Path(__file__).resolve().parent
PAGE = 0x06001000
ABSENT = 2**63 + 14
ERREUR = 2**63 + 7


def exiger(ok, raison):
    if not ok:
        raise ValueError(raison)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(items):
    d = dict(items)
    exiger(len(d) == len(items), "champ répété")
    return d


def lire(p):
    return json.loads(p.read_bytes(), object_pairs_hook=unique)


def photo():
    verifier = runpy.run_path(str(HERE.parents[2]/"boot/passif-gestion/complement.py"))["verifier"]
    texte = (HERE/"msi.txt").read_text()
    _, h = verifier(texte, "HORS CIBLE DYNABOOK")
    exiger(h.lower() == sha(b"STOP HORS CIBLE DYNABOOK"), "empreinte écran")
    try:
        verifier(texte)
    except ValueError:
        return h.lower()
    raise ValueError("refus pris pour un extrait positif")


def rapprocher(cas, image, lignes, serie):
    # Aucun verdict du producteur ne sert d'oracle. Reconstituer les champs
    # à partir des ouvertures, de l'ordre des appels et de l'injection prévue.
    pos = 0

    def prendre():
        nonlocal pos
        exiger(pos < len(lignes), "trace écourtée")
        pos += 1
        return lignes[pos-1]

    def egal(x):
        lu = prendre()
        exiger(lu == x, f"cas {cas} ligne {pos}, attendu {x}, lu {lu}")

    def champ(nom):
        tag, sep, valeur = prendre().partition(" ")
        exiger(tag == nom and sep, nom)
        return valeur

    def tableau(texte):
        try:
            v = ast.literal_eval(texte)
        except (ValueError, SyntaxError) as err:
            raise ValueError("tableau") from err
        exiger(type(v) is list and repr(v) == texte, "tableau canonique")
        return v

    def binding():
        a, i, bas, haut, rappels = champ("BIND").split(" ", 4)
        a, i, bas, haut = map(int, (a, i, bas, haut))
        ptr = tableau(rappels)
        exiger(0 < bas < haut and len(set(ptr)) == len(ptr) == 3 and
               all(type(p) is int and bas <= p < haut for p in ptr), "rappels")
        return a, i, bas, haut, ptr

    def ouvertures(j):
        n, brut = champ("OPEN").split(" ", 1)
        v = tableau(brut)
        exiger(int(n) == j and len(v) <= 16, "protocole")
        for row in v:
            exiger(type(row) is tuple and len(row) == 4 and
                   all(type(x) is int and x >= 0 for x in row) and row[0] and row[3], "ouverture")
        exiger(v == sorted(v), "ordre")
        return v

    def disques():
        vus = {}
        while pos < len(lignes) and lignes[pos].startswith("BLOCK "):
            h = int(champ("BLOCK"))
            exiger(h > 0 and h not in vus, "Block I/O")
            vus[h] = ouvertures(9)
        exiger(1 <= len(vus) <= 32, "inventaire bloc")
        return vus

    egal(f"DOUBLE {cas}")
    egal("IMAGE "+image)
    premier = binding()
    avant = ouvertures(0)
    second = binding()
    autre = ouvertures(1)
    c, n, e, x = map(int, champ("GRAPHE").split())
    a, b = premier[0], second[0]
    exiger(len({a,b,c,n,e,x}) == 6 and min(a,b,c,n,e,x) > 0, "identités")
    exiger(premier[1] == a and premier[1:] == second[1:], "image partagée")
    parent = [(a,c,16,1)]
    annexe = [(a,x,16,1)]
    exiger(avant == sorted(parent+[(a,e,8,1)]) and autre == sorted([(b,n,16,1),(b,e,8,1)])
           and ouvertures(3) == annexe, "enfant partagé")
    stock = disques()
    exiger(not stock.keys() & {a,b,c,n,e,x}, "voisin distinct")
    masque = 0
    perte = False
    demandes = 0 if cas == 14 else 2 if cas == 10 else 1
    generation = 16 if cas == 9 else 17 if demandes else 0
    moment = 2 if cas == 3 else 3 if demandes else 0
    statut = ABSENT if cas == 1 else 0
    for i in range(4):
        if (cas, i) in ((6,1),(12,2)):
            egal("PERTE "+("ROUTE" if cas == 6 else "DMA")+"_RAM RESTAUREE")
            perte = True
        egal(f"BORNE {i} REPRISE_EFI {ABSENT} PAGE {PAGE} PERTE {int(perte)}")
        exiger(disques() == stock and ouvertures(1) == autre, "voisin ou autre binding")
        if not perte:
            masque |= 1 << i
        egal(f"RAM {i} Some((17, {PAGE})) Some((17, 65)) (2, 200704, 66) MASQUE {masque}")
        if i+1 == moment:
            egal(f"DIFFERE {moment} {PAGE} {generation}")
            egal("FREE_POOL_CPU 0")
            if demandes == 2:
                egal(f"DIFFERE {moment} {PAGE} {generation}")
            perte |= cas in (9,10)
        if i == 1:
            egal("STOP 1 0")
        if i == 2:
            egal(f"STOP 0 {ERREUR if cas == 1 else 0}")
            egal(f"DISCONNECT {statut}")
    exiger(binding() == premier and binding() == second, "bindings après Stop")
    cible, aux = ouvertures(0), ouvertures(3)
    exiger(cible == (avant if cas == 11 else parent if cas in (1,2) else [])
           and aux == (annexe if cas in (1,2,8,11) else []), "résidus")
    egal(f"APRES_SOLDE {ABSENT} {PAGE}")
    reste = len(cible)+len(aux)
    bloque = bool(statut or reste or perte or not demandes)
    dma, irq = int(bloque or cas == 4), int(bloque or cas == 5)
    solde = 0 if dma or irq else 17
    r = [0x32544552564f4e,2,17,a,b,a,c,n,e,PAGE,12,statut,reste,1,1,int(perte),
         demandes,demandes,dma,irq,dma,irq,solde,17,4,len(stock),1,generation,
         moment,int(bool(demandes)),masque,1]
    egal(f"DOSSIER {r}")
    egal("SHA "+sha(struct.pack("<32Q", *r)))
    if cas == 13:
        egal("INJECTION RAPPEL_APRES_SCELLEMENT")
    egal("RELAIS LIMINE")
    exiger(pos == len(lignes), "suite EFI")
    ferme = cas in (0,3)
    decision = "FERME_RAM" if ferme else "QUARANTAINE"
    attendu = [f"RETRAIT LU {i} {r[4*i:4*i+4]}" for i in range(8)]
    attendu.append(f"RETRAIT NVS2 EBS1 INTACT SHA={int(cas!=7)} STABLE={int(cas!=13)} "
                   f"LOT=17 FIN={decision} RETENU SANS_LIVE")
    exiger(serie == attendu, "lecture autonome")
    return dict(cas=cas, decision=decision, residus=reste, dma_ram=dma, irq_ram=irq,
                blocs=len(stock), fiche_liberee=bool(demandes), perte=perte)


def refus(f):
    try:
        f()
    except ValueError:
        return 1
    raise ValueError("altération admise")


def campagne(archive):
    d = archive/"double"
    ctrl = lire(d/"controle.json")
    builds = lire(archive/"double.json")
    recu = archive/"tech.json"
    exiger(builds["receipt"] == sha(recu.read_bytes()) and builds["revision"] == lire(recu)["novaOS"],
           "provenance")
    exiger(ctrl["verrou"]["liberation"] and ctrl["retrait_sous_verrou"]
           and ctrl["original"] == ctrl["original_final"], "magasin")
    bases = ctrl["final"]["bases"]
    exiger({"PK","KEK","db","dbx"} <= bases.keys(), "variables protégées")
    precedent = ctrl["original"]
    exiger(len(ctrl["passages"]) == len(builds["images"]) == 15, "effectif")
    resultats = []
    for i, p in enumerate(ctrl["passages"]):
        src = d/str(i)
        raw = (src/"trace").read_bytes()
        uart = (src/"serie.log").read_bytes()
        exiger(p["profil"] == str(i) and p["sortie"] == 33 and p["trace"] == sha(raw)
               and p["image"] == builds["images"][str(i)]["image"], "entrées")
        cmd = p["commande"]
        exiger(cmd[cmd.index("-nic")+1] == "none" and cmd[cmd.index("-m")+1] == "384"
               and any("id=esp,format=raw,readonly=on" in x for x in cmd), "profil VM")
        init = {"certdb":"04000000", "VendorKeysNv":"01"}
        exiger(p["avant"]["fichier"] == precedent and p["avant"]["bases"] == bases == p["apres"]["bases"]
               and p["avant"]["exceptions"] == (init if i else {}) and p["apres"]["exceptions"] == init,
               "chaîne des variables")
        precedent = p["apres"]["fichier"]
        lignes = raw.decode("ascii").splitlines()
        serie = [s for s in uart.decode("ascii").splitlines() if s.startswith("RETRAIT ")]
        def lire_cas(x, y):
            return rapprocher(i, builds["double"], x, y)
        r = lire_cas(lignes, serie)
        omissions = sum(refus(lambda: lire_cas(lignes[:j]+lignes[j+1:], serie)) for j in range(len(lignes)))
        omissions += sum(refus(lambda: lire_cas(lignes, serie[:j]+serie[j+1:])) for j in range(len(serie)))
        # Altérations ciblées à longueur de journal inchangée.
        changements = 0
        for prefixe in ("OPEN 1 ", "OPEN 9 ", "APRES_SOLDE ", "DISCONNECT ", "SHA "):
            j = max(k for k, s in enumerate(lignes) if s.startswith(prefixe))
            faux = lignes.copy()
            faux[j] = prefixe+("[]" if prefixe.startswith("OPEN") else "1")
            changements += refus(lambda: lire_cas(faux, serie))
        changements += refus(lambda: lire_cas(lignes, serie[:-1]+[serie[-1].replace("RETENU","RENDU")]))
        resultats.append(dict(**r, omissions=omissions, substitutions=changements,
                              trace=sha(raw), serie=sha(uart)))
    exiger(precedent == ctrl["final"]["fichier"], "dernière copie")
    return dict(msi=photo(), memoire=memoire(archive), revision=builds["revision"], noyau=builds["kernel"],
                pilote=builds["double"], ovmf=ctrl["code"], cas=resultats)


def memoire(archive):
    d = archive/"memoire"
    c = lire(d/"controle.json")
    builds = lire(archive/"double.json")
    ref = lire(archive/"double/controle.json")
    m = lire(archive/"matrice.json")
    tech = lire(archive/"tech.json")
    for cle in ("novaKernel", "novaDrivers"):
        exiger(m[cle]["commit"] == tech[cle]["commit"], "fournisseur de la matrice")
    exiger(c["verrou"]["liberation"] and c["retrait_sous_verrou"] and
           c["code"] == ref["code"] and c["original"] == c["original_final"] == ref["original"],
           "origine matrice")
    precedent = c["original"]
    bases = ref["final"]["bases"]
    init = {"certdb":"04000000", "VendorKeysNv":"01"}
    resultats = []
    for i, (taille, p) in enumerate(zip((4096,16384,32768,65536,131072), c["passages"], strict=True)):
        cmd = p["commande"]
        exiger(cmd[cmd.index("-m")+1] == str(taille) and cmd[cmd.index("-nic")+1] == "none"
               and any("id=esp,format=raw,readonly=on" in x for x in cmd), "profil RAM")
        exiger(p["avant"]["fichier"] == precedent and p["avant"]["bases"] == bases == p["apres"]["bases"]
               and p["avant"]["exceptions"] == (init if i else {}) and p["apres"]["exceptions"] == init,
               "variables matrice")
        precedent = p["apres"]["fichier"]
        raw = (d/str(i)/"trace").read_bytes()
        uart = (d/str(i)/"serie.log").read_bytes()
        exiger(p["profil"] == str(i) and p["sortie"] == 33 and p["trace"] == sha(raw)
               and p["image"] == builds["images"]["3"]["image"], "image constante")
        serie = [s for s in uart.decode("ascii").splitlines() if s.startswith("RETRAIT ")]
        verdict = rapprocher(3, builds["double"], raw.decode("ascii").splitlines(), serie)
        resultats.append(dict(mio=taille, decision=verdict["decision"], trace=sha(raw), serie=sha(uart)))
    exiger(precedent == c["final"]["fichier"], "fin matrice")
    return dict(lanceur=m["novaOS"], image=builds["images"]["3"]["image"], passages=resultats)


if __name__ == "__main__":
    print(json.dumps(campagne(Path(sys.argv[1])), indent=2))
