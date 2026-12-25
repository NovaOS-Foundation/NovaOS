# SPDX-License-Identifier: MIT
"""Relire les seules traces hôtes. Aucun exécutable ni archive de PC en entrée."""
from pathlib import Path
import hashlib
import json
import sys


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def verifier(a):
    # Les noms des voisins de NovaDrivers incluent le dossier de tests ajouté.
    # Contrôler chaque reçu complet et ses voisins avant comparaison des fournisseurs.
    attendus = {
        "recu.json": ("275a776b4d556d81f1f38a0e0b7b7e52914acc5d90860c1737ec9b9d9a959e05",
                      "32444f7af1125fd5822f07c5e475b8c7ccdcd539c46be4b218e6febe87f47f78"),
        "recu-final.json": ("4fb81bfc50be02db032589956752788eea5f53b0f82af1770941cc4b0636047d",
                            "cb7dbd7578c478f65627ca820983dba94822d0a7435aaa7f4ed5c1da45182017"),
    }
    entrees = []
    for nom, revision in (("recu.json","ef69423e5c12129a6bea27b36faa87b80f893e30"),
                          ("recu-final.json","77806df9c38e8da7123489f4c8df041191646c52")):
        contenu = (a/nom).read_bytes()
        exiger(hashlib.sha256(contenu).hexdigest()==attendus[nom][0], nom)
        r = json.loads(contenu)
        exiger(r["novaDrivers"].pop("neighbours_sha256")==attendus[nom][1],"Voisins NovaDrivers")
        exiger(r.pop("novaOS")==revision and len(r)==9, "Assemblage")
        for fournisseur in r.values():
            if "history" in fournisseur:
                brut = bytes.fromhex(fournisseur.pop("history")["commit"])
                objet = b"commit "+str(len(brut)).encode()+b"\0"+brut
                exiger(hashlib.sha1(objet).hexdigest()==revision,"Historique")
            if "novaOS" in fournisseur:
                exiger(fournisseur.pop("novaOS")==revision,"Filiation")
        entrees.append(r)
    exiger(entrees[0]==entrees[1] and entrees[0]["novaKernel"]["commit"]==
           "1125e002c50faa0c605ce2cf6ac429963b076989","Neuf fournisseurs")
    verrous = (a/"verrous").read_bytes()
    exiger(verrous==(a/"verrous-final").read_bytes() and len(verrous.splitlines())==9,"Verrous")
    mesures = (a/"lignes-arm64").read_bytes()
    exiger(mesures==(a/"lignes-x86_64").read_bytes(),"Divergence entre architectures")
    for mode in ("arm64","x86_64"):
        exiger("1 passed; 0 failed" in (a/("test-"+mode)).read_text(), mode)
    lignes = mesures.decode().splitlines()
    exiger(len(lignes)==66 and lignes[0].startswith("DRHD Témoins Darwin")
           and lignes[-1].startswith("DRHD 35 passes hôtes"), "Périmètre")
    refus, groupes = {}, {}
    champs = ("Boot EFI ouverture exclusion-EFI décodeur chipset PI enveloppe "
              "description-native réserve bilan méthode continuité").split()
    for ligne in lignes[1:-1]:
        titre,*faits = ligne.split(" | ")
        prefixe,nom,*role = titre.split()
        exiger(prefixe=="DRHD","Source")
        if not role:
            exiger(nom not in refus and len(faits)==2 and faits[0]=="lot écarté",nom)
            refus[nom]=faits[1]
            continue
        unite, = role
        groupe = groupes.setdefault(nom,{})
        exiger(unite not in groupe and [v.partition("=")[0] for v in faits]==champs,nom)
        etat = dict(v.split("=",1) for v in faits)
        exiger(etat["méthode"]=="non établie" and etat["continuité"]=="inconnue",nom)
        groupe[unite]=etat
    exiger(len(groupes)==29 and all(set(g)=={"GFX","DÉFAUT"} for g in groupes.values()),"Couverture")
    attendu = {"chevauchement":"carte initiale refusée avant confrontation",
               "fin":"carte initiale refusée avant confrontation",
               "clé":"carte ou clé modifiée au retour",
               "carte-même-clé":"carte ou clé modifiée au retour",
               "retrait-incertain":"retrait precedent incertain",
               "retour-à-la-même-époque":"changement de période signalé"}
    exiger(refus==attendu and not groupes.keys() & refus.keys(),"Invalidation")
    exiger(groupes["UC+WB"]==groupes["ordre-carte"]==groupes["ordre-unités"]
           and groupes["partage"]==groupes["partage-inversé"],"Ordre")
    def unit(nom):
        return groupes[nom]["DÉFAUT"]
    def valeurs(nom,*cles):
        return tuple(unit(nom)[c] for c in cles)
    oui = "concordant"
    cache = "cache EFI autre que UC seul"
    exiger(valeurs("UC+WB","Boot","EFI","bilan")== (oui,cache,cache) and
           unit("UC+WB-avec-décodeurs")["description-native"]==cache,"Cache concurrent")
    exiger(valeurs("réservé","Boot","EFI","chipset","bilan")==
           ("type hors MMIO","EFI type autre que MMIO",oui,"type hors MMIO"),"Réserve")
    exiger(valeurs("Runtime-sans-PI","EFI","description-native","bilan")==
           ("ressource runtime EFI",oui,"titre PI individuel absent"),"Absence de titre")
    accords = {(nom,u) for nom,g in groupes.items() for u,v in g.items()
               if v["bilan"]=="accord descriptif seul"}
    exiger(accords=={("Runtime-titre","DÉFAUT")} |
           {(n,u) for n in ("partage","partage-inversé") for u in ("GFX","DÉFAUT")},"Portée")
    for nom in ("dernière-sans-PI","dernière-étrangère","dernière-exclue","alias-PI"):
        exiger(all(v["enveloppe"]!=oui for v in groupes[nom].values()),nom)
    print("Neuf verrous identiques. Darwin ARM64 et Rosetta concordants.")
    print("Par ISA, 35 passes, 58 résultats individuels sur 29 passes, 6 lots écartés.")
    print("UC+WB compté sous Boot, refus de cache confirmé par le noyau.")
    print("Cinq accords descriptifs de page avec fixtures PI, permutation comprise.")
    print("Méthode non établie, continuité inconnue. Aucun emprunt ni accès VT-d.")


if __name__=="__main__":
    verifier(Path(sys.argv[1]))
