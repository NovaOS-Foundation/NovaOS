# SPDX-License-Identifier: MIT
"""Comparer les trajets reconstruits par deux hôtes aux relevés passifs historiques."""
import argparse
import json
from pathlib import Path
import subprocess

from decodeurs_observes import CAS, exiger, intervalle, mots, pont, projeter, relire, sid


def rid(bdf):
    return f"{sid(bdf):04x}" if bdf else "-"


def booleen(b):
    return str(b).lower()


def portee(cap, ctl, bit):
    if cap is None or not cap & bit:
        return "Inconnue"
    return "Active" if ctl & bit else "Inactive"


def reconstruire(dossier, releves):
    attendus, bilan = [], {}
    for n, digest, nom, nic, _ in CAS:
        rows = relire.decoder((dossier / f"{n}.bin").read_bytes())["enregistrements"]
        conf = {x["bdf"]: mots(x) for x in rows if x["type"] == "fonction_native"}
        ports = {p: w for p, w in conf.items() if w[8] >> 8 == 0x060400}
        exiger(len(ports) == (4 if nom == "TGP" else 3), "Population des ponts")
        debut, fin = [int(x, 16) for x in releves[nom]["bar"]]
        donnees = bilan[nom] = dict(source=digest, carte=nic, admission=False,
            alias="inconnus", dma_irq="non_demontres", ponts={}, trajets=[],
            exclusions=["PI", "SPI"] if nom == "TGP" else ["GM107"])
        regles, fenetres = {}, []
        for p, w in sorted(ports.items()):
            chaine = []
            i = 256
            while i:
                exiger(i not in chaine and i % 4 == 0 and 256 <= i <= 4092, "Liste étendue")
                chaine.append(i)
                i = w[i] >> 20
            positions = [i for i in chaine if w[i] & 65535 == 13]
            exiger(len(positions) <= 1, "ACS répété")
            acs = positions[0] if positions else 0
            retour = any(a > b for a, b in zip(chaine, chaine[1:]))
            ident = (w[0], w[8] & 255)
            cap = ctl = None
            disposition = "Indeterminee"
            if ident in ((0xa1108086, 241), (0xa1138086, 241)):
                exiger(acs == 320, "Décalage SPT")
                disposition, cap, ctl = "Separee", w[324], w[328]
            elif ident in ((0xa0bf8086, 32), (0xa0b08086, 32)):
                exiger(acs == 544, "Décalage PCH-LP")
                disposition, cap, ctl = "Compacte", w[548] & 65535, w[548] >> 16
            zones = list(pont(w))
            hors = all(fin <= a or b <= debut for a, b in zones)
            fenetres.extend((a, b, p) for a, b in zones)
            regles[p] = [portee(cap, ctl, b) for b in (4, 8, 2)]
            heritage = f"{w[60] >> 16:x}" if 60 in w else "-"
            regles[p].extend(portee(cap, ctl, b) for b in (1, 16))
            donnees["ponts"][p] = dict(bridge_control=heritage, id=f"{ident[0]:08x}", revision=f"{ident[1]:02x}",
                disposition=disposition, cap=cap, ctl=ctl, retour=retour, opaque=True,
                entetes=len(chaine), position_acs=acs or None, hors_bar_nic=hors,
                memoire=bool(w[4] & 2), fenetres=[[hex(a), hex(b)] for a, b in zones])
            bits = "- -" if cap is None else f"{cap:x} {ctl:x}"
            attendus.append(f"LECTURE {nom} {rid(p)} {ident[0]:08x} {ident[1]:02x} "
                f"{len(chaine)} {booleen(retour)} true {acs} {disposition} {bits} {booleen(hors)} {heritage}")

        def parent(bdf):
            bus = sid(bdf) >> 8
            if not bus:
                return None
            candidats = [p for p, w in ports.items() if (w[24] >> 8 & 255) == bus]
            exiger(len(candidats) == 1, "Parent immédiat")
            return candidats[0]

        plages = {p: [] for p in conf}
        for x in rows:
            if x["type"] != "descripteur" or x["champs"]["espace"] != 0:
                continue
            p = x["contexte"].get("bdf")
            if p is None:
                continue
            z = intervalle(x)
            if z is None:
                continue
            a, b = z
            touches = [(l, h, q) for l, h, q in fenetres if l < b and a < h]
            if parent(p) is None:
                exiger(not touches, "Chevauchement racine")
            else:
                exiger(len(touches) == 1, "Décodage absent ou partagé")
                l, h, q = touches[0]
                exiger(l <= a < b <= h and q == parent(p) and conf[q][4] & 2, "Destination PI")
            plages[p].append((a, b))
        for peer in sorted(set(conf) - {nic}):
            for src, dst in ((nic, peer), (peer, nic)):
                entree, sortie = parent(src), parent(dst)
                r = regles.get(entree, ["Racine"] * 5)
                inverse = regles.get(sortie, ["Racine"] * 5)
                exclus = len(ports) - int(sortie is not None)
                z = [f"{a:x}+{b-a:x}/{exclus}" for a, b in sorted(plages[dst])]
                controles = r[:3] + [inverse[1], r[3], inverse[3], r[4], inverse[4]]
                donnees["trajets"].append(dict(de=src, vers=dst, entree=entree, sortie=sortie,
                    RR_CR_TB_entree=r[:3], CR_retour=inverse[1], SV=controles[4:6], UF=controles[6:],
                    plages_PI_et_nombre_ports_exclus=z, verdict="refus_alias_non_etablis"))
                attendus.append(f"TRAJET {nom} {rid(src)} {rid(dst)} {rid(entree)} {rid(sortie)} "
                                 + " ".join(controles) + " alias-refuse " + (",".join(z) or "-"))
    return attendus, bilan


def comparer(attendus, lignes):
    exiger(len(attendus) == len(set(attendus)) == 77, "Sept ponts et soixante-dix sens")
    exiger(sorted(attendus) == sorted(lignes), "Trajet, destination, couverture ou lecture")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rapports", type=Path)
    parser.add_argument("hotes", type=Path)
    args = parser.parse_args()
    releves, flux = projeter(args.rapports)
    attendus, bilan = reconstruire(args.rapports, releves)
    for arch, isa in (("aarch64", "-arm64"), ("x86_64", "-x86_64")):
        trace = subprocess.check_output(["/usr/bin/arch", isa, args.hotes/arch/"validation",
            "--ignored", "--exact", "fin_bail::partage::decodeurs_observes", "--nocapture"], input=flux).decode()
        exiger("1 passed; 0 failed" in trace, "Relecture Rust")
        lignes = [x for x in trace.splitlines() if x.startswith(("LECTURE ", "TRAJET "))]
        comparer(attendus, lignes)
        # Contre-épreuves de lecture. Les captures restent intactes.
        for motif, remplacement in [("TRAJET ALX 0300 0100", "TRAJET ALX 0100 0300"),
                                      ("Separee f 0", "Separee f f"), (" true ", " false "),
                                      ("alias-refuse", "alias-inconnu"), ("+40000/2", "+40000/3")]:
            modifie = "\n".join(lignes).replace(motif, remplacement, 1).splitlines()
            exiger(modifie != lignes, "Contre-exemple absent")
            try:
                comparer(attendus, modifie)
            except ValueError:
                continue
            raise AssertionError("Altération acceptée")
    print(json.dumps(bilan, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
