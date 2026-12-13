# SPDX-License-Identifier: MIT
"""Relecture privée du seul R05 5725. Les mots ne sortent que par stdin."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ethernet_pci"))
from decodeurs_observes import exiger, intervalle, mots, pont, relire, sid
from rejouer_remise import PRE, analyser

CAS = ("hardware::physical_dma::natif::reservation_cas::transition::"
       "continuite_efi::prise_froide::relais::projection::r05_dynabook")
SOURCE = 5725
SHA = "52a257efaa4d2d2f01caa119df223ada261858c8585bbb3dbe38238eee3b0d7f"


def unique(elements, motif):
    valeurs = list(elements)
    exiger(len(valeurs) == 1, motif)
    return valeurs[0]


def lire(dossier):
    ref = unique((r for r in json.loads((PRE / "unites.json").read_bytes())
                  if r["source"] == SOURCE), "Référence R05")
    exiger(ref["sha256"] == SHA, "Révision R05")
    # Vérifie aussi les deux séries optiques et leur égalité au binaire.
    bilan = analyser(dossier, ref)
    brut = (dossier / f"{SOURCE}.bin").read_bytes()
    exiger(sha256(brut).hexdigest() == bilan["source"] == SHA, "Source R05")
    doc = relire.decoder(brut)
    exiger(not doc["budget_epuise"], "Collecte incomplète")
    return doc["enregistrements"], bilan["stockage"]


def succes(ligne):
    return int(ligne["statut_efi"], 16) == 0


def liste(lignes, contexte):
    s = [x for x in lignes if x.get("contexte") == contexte]
    exiger(len(s) >= 2 and s[0]["type"] == "appel" and s[-1]["type"] == "fin_liste"
           and all(succes(x) for x in s)
           and all(x["type"] == "descripteur" and not x["indicateur"] for x in s[1:-1]),
           "Liste EFI incomplète")
    racine = contexte["protocole"] == "racine"
    exiger(s[0]["indicateur"] == int(racine) and s[-1]["brut"] == "7900"
           and s[-1]["indicateur"] == (8 if len(s) == 2 else 0), "Fin de liste EFI")
    return s[0], s[1:-1]


def memoire(d):
    # Sous-ensemble exact du relevé. Les codes privés de source et de rôle
    # suivent normalisation_pci.h, sans prétendre relire l'annexe originale.
    c = d["champs"]
    exiger(c["tag"] == "8a" and c["flags"] == 0 and c["attributs"] in (0, 6)
           and c["espace"] == 0 and c["granularite"] in (32, 64), "Descripteur mémoire")
    plage = intervalle(d)  # vérifie aussi la translation nulle
    exiger(plage is not None and plage[1] < 2**64, "Étendue mémoire")
    return plage


def fonctions(lignes, racine):
    fs = relire.topologie(lignes)
    ns = [x for x in lignes if x["type"] == "fonction_native"]
    efi = {f["bdf"]: f for f in fs}
    natif = {f["bdf"]: f for f in ns}
    enumeration = unique((x for x in lignes if x["type"] == "enumeration"
                          and not x["indicateur"]), "Énumération EFI")
    exiger(succes(enumeration) and enumeration["valeur"] == len(fs) == len(efi)
           and len(ns) == len(natif) and natif.keys() == efi.keys()
           and sorted(f["ordinal"] for f in fs) == list(range(len(fs))), "Population PCI")
    config = {b: mots(f) for b, f in natif.items()}
    for b, f in efi.items():
        c = dict(protocole="fonction", ordinal=f["ordinal"], bdf=b)
        en_tete = [x for x in lignes if x.get("contexte") == c]
        exiger([x["type"] for x in en_tete] == ["fonction", "parent"] + ["configuration_pci"] * 16
               and [x["index"] for x in en_tete[2:]] == list(range(0, 64, 4))
               and all(succes(x) for x in en_tete)
               and f["racine"] == racine["index"], "Parent ou en-tête EFI")
        reg = f["registres"]
        exiger(f["type_entete"] in (0, 1)
               and (f["type_entete"] == 1) == (f["classe"] == 0x060400)
               and all(config[b].get(o) == reg[f"{o:02x}"] for o in (0, 8, 12, 24)),
               "Identité ou topologie discordante")
    return efi, natif, config


def bar0(lignes, f):
    # collecte_pci.h incrémente séparément l'index PI et le rang DWORD.
    # Position dans appel.valeur proposée par le collecteur, pas par EFI.
    # Les appels restants sont vides dans ce relevé, avec fin indicateur 8.
    # Leur absence de descripteur ne donne aucune autorité sur ces BAR.
    bdf = f["bdf"]
    slots = f["barres_configuration"]
    enfant = None
    for i in range(6 if not f["type_entete"] else 2):
        appel, ds = liste(lignes, dict(protocole="fonction", ordinal=f["ordinal"], bdf=bdf,
                                       appel="GetBarAttributes", index_bar=i))
        exiger(appel["index"] == i and appel["valeur"] ==
               (slots[i]["offset"] if i < len(slots) else 0xffffffff), "Index PI ou position")
        if i or f["type_entete"]:
            exiger(not ds, "Ressource supplémentaire")
            continue
        d = unique(ds, "Descripteur enfant absent ou ambigu")
        bas, fin = memoire(d)
        n = fin - bas
        exiger(slots[0]["type"] == "memoire64" and d["champs"]["granularite"] == 64
               and not d["champs"]["attributs"] and slots[0]["base_pci"] == bas
               and not (n & (n - 1)) and bas % n == 0, "Affectation BAR0")
        enfant = appel["index"], appel["valeur"], (bas, fin)
    return enfant


def projeter(lignes, stockage):
    racine = unique((x for x in lignes if x["type"] == "racine"), "Racine unique")
    exiger(succes(racine) and racine["valeur"] == 0, "Segment")
    efi, natif, config = fonctions(lignes, racine)
    bilan = unique((x for x in lignes if x["type"] == "bilan_natif"), "Bilan absent ou multiple")
    exiger(bilan["fonctions"] == len(efi) and not bilan["retrait_incertain"]
           and not bilan["veto"] and not bilan["arret"], "Bilan natif indisponible ou incertain")
    nvme = unique((b for b in stockage if efi[b]["classe"] == 0x010802), "Fonction NVMe")
    bus = sid(nvme) >> 8
    ponts = {b: w[24] for b, w in config.items() if efi[b]["type_entete"] == 1}
    parent = unique((b for b, v in ponts.items() if (v >> 8 & 255) <= bus <= (v >> 16 & 255)),
                    "Pont absent ou ambigu")
    exiger((sid(parent) >> 8) == (ponts[parent] & 255) == 0 and bus == (ponts[parent] >> 8 & 255),
           "Filiation directe")
    for b in (parent, nvme):
        w = config[b]
        exiger(natif[b]["resultat"] == "observation_locale"
               and set(range(16, 40, 4) if b == nvme else (16, 20, 24, 32, 36, 40, 44)) <= w.keys(),
               "Mots natifs incomplets")
        exiger(all(efi[b]["registres"][f"{o:02x}"] == v for o, v in w.items() if o < 64),
               "Désaccord EFI et ECAM")
    bar0(lignes, efi[parent])
    index, offset, bar = bar0(lignes, efi[nvme])
    _, ds = liste(lignes, dict(protocole="racine", ordinal=racine["index"], appel="Configuration"))
    bus_efi = unique((d["champs"] for d in ds if d["champs"]["espace"] == 2), "Bus racine")
    exiger(bus_efi["tag"] == "8a" and not bus_efi["flags"] and not bus_efi["attributs"]
           and bus_efi["minimum"] == 0 < bus <= (ponts[parent] >> 16 & 255) <= bus_efi["maximum"] < 256
           and bus_efi["longueur"] == bus_efi["maximum"] + 1 and not bus_efi["translation_brute"],
           "Portée des bus")
    zones = sorted(memoire(d) for d in ds if d["champs"]["espace"] == 0)
    exiger(all(x[1] <= y[0] for x, y in zip(zones, zones[1:])), "Fenêtres racine ambiguës")
    # Pour la projection du registre, calcul depuis le mot PCI EFI 20h.
    # Le même décodage côté natif doit montrer cette seule fenêtre active.
    v = efi[parent]["registres"]["20"]
    fenetre = ((v & 0xfff0) << 16, (v & 0xfff00000) + 0x100000)
    exiger(list(pont(config[parent])) == [fenetre]
           and fenetre[0] <= bar[0] < bar[1] <= fenetre[1]
           and sum(lo <= fenetre[0] and fenetre[1] <= hi for lo, hi in zones) == 1,
           "Couverture pont et racine")

    segment = racine["valeur"]
    entete = (SOURCE, segment, sid(nvme), sid(parent), index, offset, len(efi))
    flux = [entete]
    for b in sorted(efi, key=sid):
        r = efi[b]["registres"]
        flux.append((sid(b), r["00"], r["08"], r["0c"], r["18"]))
    for b in sorted(config, key=sid):
        flux.append((sid(b), len(config[b])))
        flux.extend(sorted(config[b].items()))

    # Source, rôle, registre selon ressources_mmio.h. Pour une racine
    # l'emplacement zéro est le codage d'annexe, pas le RID d'un titulaire.
    plages = [(lo, lo, hi-lo, segment, 0, 0, 4, 0) for lo, hi in zones]
    for (lo, hi), b, source, role, reg in ((fenetre, parent, 4, 4, 32),
                                          (bar, nvme, 1, 1, offset)):
        plages.append((lo, lo, hi-lo, segment, sid(b), source, role, reg))
    flux.append((len(plages),))
    flux.extend(plages)
    flux.append((bus_efi["minimum"], bus_efi["maximum"]))
    texte = "\n".join(" ".join(map(str, ligne)) for ligne in flux) + "\n"
    return entete, bar[1] - bar[0], texte.encode("ascii")


def attendre(entete, octets):
    _, segment, nvme, parent, index, offset, _ = entete
    return (f"R05 projection segment={segment} nvme={nvme} pont={parent} index_pi={index} "
            f"offset={offset} mots=6 octets={octets} local=accord visite_absente=8 rejeu_global=incomplet "
            "periode=absente stockage=absent reference=refus")


def relire_sortie(sortie, attendu):
    ligne = unique((s for s in sortie.splitlines() if "R05 projection" in s), "Trace manquante ou double")
    exiger(ligne in (attendu, f"test {CAS} ... {attendu}")
           and sortie.count("test result: ok. 1 passed; 0 failed;") == 1, "Trace ou bilan discordant")
    return ligne.removeprefix(f"test {CAS} ... ")


def contre_epreuves(lignes, stockage, entete, attendu):
    # Intervenir après vérification des empreintes. Ces copies ne passent
    # jamais pour d'autres acquisitions et ne sont pas envoyées au noyau.
    _, _, cible, pont_sid, *_ = entete
    cas = {
        "parent": "Parent ou en-tête EFI",
        "filiation": "Pont absent ou ambigu",
        "mot_absent": "Mots natifs incomplets",
        "mot_haut": "Désaccord EFI et ECAM",
        "index": "Index PI ou position",
        "position": "Index PI ou position",
        "statut": "Liste EFI incomplète",
        "double": "Descripteur enfant absent ou ambigu",
        "role": "Descripteur mémoire",
        "translation": "PI non admis",
        "taille": "Affectation BAR0",
        "racine": "Couverture pont et racine",
        "fin": "Bilan natif indisponible ou incertain",
        "incertain": "Bilan natif indisponible ou incertain",
    }
    for nom, motif in cas.items():
        copie = deepcopy(lignes)

        def entree(type_ligne, adresse=cible, index=0):
            return unique((x for x in copie if x["type"] == type_ligne and x["index"] == index
                           and x.get("contexte", x).get("bdf") is not None
                           and sid(x.get("contexte", x)["bdf"]) == adresse), nom)

        def mot(adresse, offset):
            return unique((m for m in entree("fonction_native", adresse)["mots"]
                           if m["offset"] == offset), nom)

        enfant = entree("descripteur")
        champs = enfant["champs"]
        if nom in ("fin", "incertain"):
            b = unique((x for x in copie if x["type"] == "bilan_natif"), nom)
            if nom == "fin":
                b["arret"] = "échec tardif"
            else:
                b["retrait_incertain"] = True
        elif nom == "parent":
            entree("parent")["valeur"] += 1
        elif nom == "filiation":
            # Deux mots concordants ne suffisent pas si le bus de
            # destination n'est plus desservi par ce pont.
            entree("configuration_pci", pont_sid, 24)["valeur"] = 0
            mot(pont_sid, 24)["brut"] = "00000000"
        elif nom == "mot_absent":
            entree("fonction_native")["mots"].remove(mot(cible, 20))
        elif nom == "mot_haut":
            mot(cible, 20)["brut"] = "00000001"
        elif nom == "index":
            entree("appel")["index"] += 1
        elif nom == "position":
            entree("appel")["valeur"] += 4
        elif nom == "statut":
            entree("appel")["statut_efi"] = "8000000000000003"
        elif nom == "double":
            copie.insert(copie.index(enfant), enfant)
        elif nom == "role":
            champs["flags"] |= 2
        elif nom == "translation":
            champs["translation_brute"] = 4096
        elif nom == "taille":
            champs["longueur"] -= 4096
            champs["maximum"] -= 4096
        elif nom == "racine":
            c = unique((x["champs"] for x in copie if x["type"] == "descripteur"
                        and x["contexte"].get("protocole") == "racine"
                        and x["champs"]["minimum"] <= champs["minimum"] <= x["champs"]["maximum"]), nom)
            c["maximum"] = champs["maximum"] - 4096
            c["longueur"] = c["maximum"] + 1 - c["minimum"]
        try:
            projeter(copie, stockage)
        except ValueError as refus:
            exiger(str(refus) == motif, f"{nom} refusé pour un autre motif ({refus})")
        else:
            raise ValueError(f"{nom} accepté")

    # Contre-épreuves du lecteur sur textes uniquement.
    sortie = f"test {CAS} ... {attendu}\ntest result: ok. 1 passed; 0 failed;"
    exiger(relire_sortie(sortie, attendu) == attendu, "Trace du témoin")
    essais = (sortie.replace("local=", "local=autre_"),
              sortie.replace("reference=refus", "reference=accord"),
              sortie.replace("global=incomplet", "global=accord"),
              sortie.replace("offset=16", "offset=20"),
              sortie.replace("1 passed", "0 passed"),
              sortie + "\n" + attendu)
    for essai in essais:
        try:
            relire_sortie(essai, attendu)
        except ValueError:
            continue
        raise ValueError("Trace altérée acceptée")
    print(f"R05 copies_refusees={len(cas)} textes_refuses={len(essais)}", flush=True)


def verifier(archives, executables):
    lignes, stockage = lire(archives / "v025-r05-physique")
    entete, octets, flux = projeter(lignes, stockage)
    attendu = attendre(entete, octets)
    print(f"R05 source={SOURCE} sha256={SHA} fonctions={entete[-1]} "
          f"projection_sha256={sha256(flux).hexdigest()}", flush=True)
    bilan = unique((x for x in lignes if x["type"] == "bilan_natif"), "Bilan R05")
    print(f"R05 bilan_archive fonctions={bilan['fonctions']} unites={bilan['unites']} "
          f"retraits={bilan['retraits']} incertain={bilan['retrait_incertain']}", flush=True)
    contre_epreuves(lignes, stockage, entete, attendu)
    lectures = []
    for cpu, mode in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        sortie = subprocess.check_output(
            ["/usr/bin/arch", mode, executables / cpu, "--ignored", "--exact", CAS, "--nocapture"],
            input=flux,
        ).decode()
        lecture = relire_sortie(sortie, attendu)
        print(cpu, lecture, flush=True)
        lectures.append(lecture)
    exiger(lectures[0] == lectures[1], "Divergence entre hôtes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("executables", type=Path)
    args = parser.parse_args()
    verifier(args.archives, args.executables)
