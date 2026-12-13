# SPDX-License-Identifier: MIT
"""Relire le plan I219 proposé dans l’invité Q35 sans carte réseau."""
import argparse
import copy
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alias_nvme
from registre_nvme import BAR, PAGE
from superviseur_nvme import BORNES, MODES, piece, verifier
from vtd_edu import require


# Paramètres du plan de laboratoire. L’inventaire réel ne doit contenir
# aucune de ces deux fonctions. Il ne valide pas leur fenêtre parente.
TGP = 0x81000000
TAILLE = 128 * 1024
CIBLE, TIERS = (0, 1, 0), (0, 2, 0)
AHCI = (0, 31, 2)
NVME = (0, 6, 0)


def topologie(pci, base, tgp):
    # La sélection Q35 est fermée. Comparer les étendues en espace mémoire
    # PCI, y compris les pages sans alias. Les ports I/O sont distincts.
    require(0 < tgp <= (1 << 48) - TAILLE and tgp % TAILLE == 0, "Limites du plan")
    fonctions = set()
    memoire = {}
    for d in pci:
        adresse = d["bus"], d["slot"], d["function"]
        require(adresse not in fonctions and adresse not in (CIBLE, TIERS), "Fonction déjà occupée")
        fonctions.add(adresse)
        require(d["class_info"]["class"] >> 8 != 2
                and (d["id"]["vendor"], d["id"]["device"]) != (0x8086, 0x15fc),
                "Contrôleur réseau observé")
        for r in d["regions"]:
            if r["type"] == "io":
                continue
            debut, octets = r["address"], r["size"]
            require(r["type"] == "memory" and 0 < debut <= (1 << 48) - octets
                    and octets > 0, "Étendue mémoire indisponible")
            require(debut + octets <= tgp or tgp + TAILLE <= debut, "Recouvrement du plan TGP")
            cle = adresse, r["bar"]
            require(cle not in memoire, "BAR ambigu")
            memoire[cle] = debut, octets
        if adresse == AHCI:
            require(d["class_info"]["class"] == 0x0106, "Classe AHCI")
    require((AHCI, 5) in memoire, "BAR5 AHCI absent")
    if base is None:
        require(NVME not in fonctions, "Contrôleur NVMe inattendu")
    else:
        require(memoire.get((NVME, 0)) == (base, BAR), "Désaccord NVMe et QMP")
        for cle, (debut, octets) in memoire.items():
            if cle != (NVME, 0):
                require(debut + octets <= base or base + BAR <= debut, "Recouvrement du BAR NVMe")


def bornes(bilan, serie):
    # L’identité du titulaire et l’époque proviennent de l’emprunt et des
    # processus vérifiés sur cette même série. QMP ne donne aucun PID.
    lignes = [l for l in serie.splitlines() if l.startswith(("NVME ", "ALIAS NVME ", "VUES NVME "))]
    indices = [i for i, l in enumerate(lignes) if l.startswith("NVME registre ")]
    baux = bilan["baux"]
    require(len(indices) == len(baux) * len(BORNES), "Nombre de repères du registre")
    resultat = []
    for rang, bail in enumerate(baux):
        pid, epoque = bail["pilote"], bail["epoque"]
        base = bilan["bar"]
        for j, borne in enumerate(BORNES):
            identite = f"{borne} pid={pid} epoque={epoque}"
            i = indices[rang * len(BORNES) + j]
            require(lignes[i].startswith(f"NVME registre {identite} "), "Bail du registre")
            debut = f"VUES NVME {identite}"
            if borne == "fin":
                suite = f"etat={bail['fin']} disponible=false"
            else:
                # Le tiers ne chevauche que la dernière page du BAR complet.
                # La deuxième feuille NVMe reste dans les 8 Kio du préfixe.
                suite = (f"sid=48 index=0 base={base:#x} etendue={BAR} mapping={2*PAGE} feuilles=2 "
                         f"tgp={TGP:#x} tiers={base+BAR-PAGE:#x} plan=TGP-propose offsets=0,0x5000 "
                         "ethernet_feuilles=0 disjoint=ok alias=ConflitVirtuel suffixe=ConflitPci")
            groupe = [f"{debut} {suite}"]
            if borne == "prepare" and rang:
                ancien = baux[rang - 1]
                require(ancien["fin"] == "retire" and ancien["pilote"] != pid
                        and ancien["epoque"] < epoque, "Succession sans retrait confirmé")
                groupe.append(f"VUES NVME ancien pid={ancien['pilote']} epoque={ancien['epoque']} "
                              f"nouveau_pid={pid} nouvelle_epoque={epoque} disponible=false "
                              "ancien_pid_seul=false ancienne_epoque_seule=false")
            require(lignes[i+1:i+1+len(groupe)] == groupe, f"{bilan['profil']} {identite}")
            resultat.extend(groupe)
    require(serie.count("VUES NVME") == len(resultat), "Vue supplémentaire ou hors borne")
    return resultat


def mutations(bilans, series, vues, pci):
    # Les pièces et les observations historiques restent intactes. Chaque
    # copie doit être refusée par le contrôle ajouté lors de cette édition.
    nombre = 0

    def essayer(mode, avant, apres):
        nonlocal nombre
        original = series[mode]
        modifie = original.replace(avant, apres, 1)
        require(modifie != original, f"Mutation sans cible {mode} {avant}")
        try:
            bornes(bilans[mode], modifie)
        except ValueError:
            nombre += 1
            return
        raise ValueError(f"Mutation acceptée {mode} {avant}")

    debut, actif, avant, fin, suivant, ancien, _, _, dernier = vues["lecture"]
    premier, second = bilans["lecture"]["baux"]
    base = bilans["lecture"]["bar"]
    for champ, faux in (
        ("pid", premier["bloc"]), ("epoque", second["epoque"]), ("sid", 8), ("index", 5),
        ("base", f"{TGP:#x}"), ("etendue", 8192), ("mapping", BAR), ("feuilles", 4),
        ("tgp", "0x80000000"), ("tiers", f"{base+PAGE:#x}"), ("tiers", f"{base+BAR:#x}"),
        ("plan", "TGP-reel"), ("offsets", "0,0x1000"), ("ethernet_feuilles", 1),
        ("disjoint", "refus"), ("alias", "ConflitPci"), ("suffixe", "ConflitVirtuel"),
    ):
        essayer("lecture", debut, re.sub(rf" {champ}=\S+", f" {champ}={faux}", debut))
    essayer("lecture", actif, "")
    essayer("lecture", avant, f"{avant}\n{avant}")
    essayer("lecture", fin, fin.replace("disponible=false", "disponible=true"))
    essayer("lecture", dernier, fin)
    essayer("lecture", fin, fin.replace("retire", "quarantaine"))
    essayer("lecture", suivant, debut)
    essayer("lecture", ancien, "")
    for champ, faux in (
        ("pid", second["pilote"]), ("epoque", second["epoque"]),
        ("nouveau_pid", premier["pilote"]), ("nouvelle_epoque", premier["epoque"]),
        ("disponible", "true"), ("ancien_pid_seul", "true"), ("ancienne_epoque_seule", "true"),
    ):
        essayer("lecture", ancien, re.sub(rf" {champ}=\S+", f" {champ}={faux}", ancien))
    # Les mêmes lignes, dans le même ordre entre elles, mais avant la preuve
    # du registre ou après la transition terminale.
    for vue, repere in ((actif, "NVME registre actif "), (avant, "NVME retrait ")):
        copie = series["lecture"].splitlines()
        a = copie.index(vue)
        b = next(i for i, ligne in enumerate(copie) if ligne.startswith(repere))
        copie[a], copie[b] = copie[b], copie[a]
        essayer("lecture", series["lecture"], "\n".join(copie))
    garde = vues["retrait"][-1]
    essayer("retrait", garde, garde.replace("quarantaine", "retire"))
    essayer("retrait", garde, garde.replace("disponible=false", "disponible=true"))
    essayer("retrait", garde, f"{garde}\n{ancien}")
    essayer("client", vues["client"][-1], "")
    essayer("absent", "NVME admission", f"{debut}\nNVME admission")

    def refuser(devices, tgp, motif):
        nonlocal nombre
        try:
            topologie(devices, base, tgp)
        except ValueError as erreur:
            require(str(erreur) == motif, "Autre motif de refus QMP")
            nombre += 1
            return
        raise ValueError("Mutation QMP acceptée " + motif)

    # Reconstituer sur copie le recouvrement AHCI constaté à la première
    # base envisagée, puis déplacer le BAR5 sur la dernière page du plan.
    copie = copy.deepcopy(pci)
    ahci, = (d for d in copie if (d["bus"], d["slot"], d["function"]) == AHCI)
    bar, = (r for r in ahci["regions"] if r["bar"] == 5)
    bar["address"] = 0x80000000
    refuser(copie, 0x80000000, "Recouvrement du plan TGP")
    bar["address"] = TGP + TAILLE - PAGE
    refuser(copie, TGP, "Recouvrement du plan TGP")
    bar["address"] = TGP + TAILLE
    topologie(copie, base, TGP)
    ahci["class_info"]["class"] = 0x0200
    refuser(copie, TGP, "Contrôleur réseau observé")
    ahci["class_info"]["class"] = 0x0106
    for bus, slot, fonction in (CIBLE, TIERS):
        ahci.update(bus=bus, slot=slot, function=fonction)
        refuser(copie, TGP, "Fonction déjà occupée")
    return nombre


def relire(dossier):
    alias_nvme.relire(dossier)
    bilans, series, vues, pci = {}, {}, {}, {}
    for mode in MODES:
        cellule = json.loads((dossier / mode / "bilan.json").read_bytes())
        bilan, _ = verifier(mode, cellule)
        bilans[mode] = bilan
        pci[mode] = json.loads(piece(cellule, "pci.json"))
        topologie(pci[mode], bilan["bar"], TGP)
        series[mode] = piece(cellule, "serie.log", bilan["sha256_serie"]).decode(errors="replace")
        vues[mode] = bornes(bilan, series[mode])
        print(mode, "bornes et réexamens", len(vues[mode]))
    require([len(vues[m]) for m in MODES] == [9, 4, 4, 0], "Nombre de vues par série")
    nombre = mutations(bilans, series, vues, pci["lecture"])
    print("12 contrôles du plan TGP, 24 vérifications des deux feuilles NVMe, aucune feuille Ethernet.")
    print("3 retraits, 1 quarantaine et 3 refus du bail antérieur ou de ses identités croisées.")
    print(nombre, "mutations des vues rejetées sur copies.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("q35", type=Path)
    relire(cli.parse_args().q35)
