# SPDX-License-Identifier: MIT
"""Relire le lot invité sans QEMU ni magasin de variables."""
from hashlib import sha256
import contextlib
import io
import json
from pathlib import Path
import re
import sys

from qualifier import exiger, trames, verifier

CAS = ("msix", "delai", "piloteperdu", "dmafaute", "irqinattendue",
       "sata", "nvme", "xhci", "multi-faute", "icmp", "udp4", "suite")
FENETRES = ("msix", "delai", "icmp", "udp4", "suite")


def unique(paires):
    d = dict(paires)
    exiger(len(d) == len(paires), "Clé répétée")
    return d


def lire(p):
    return json.loads(p.read_bytes(), object_pairs_hook=unique)


def comparer_anneaux(mode, a, capture):
    succes = mode == "msix"
    exiger(mode in ("msix", "delai") and len(capture) == 1 + succes, "Sens attendus")
    tx, rx = (bytes.fromhex(a[k]) for k in ("tx", "rx"))
    exiger(len(tx) == len(rx) == 16 and int.from_bytes(tx[:8], "little") == 0x3000
           and tx[8:12] == b"\x3c\0\0\x0b" and tx[12] & 1 and not tx[12] & 14,
           "Descripteur ou complétion locale TX")
    exiger(bytes.fromhex(a["emis"]) == capture[0], "DMA TX différent du fil")
    exiger(len(bytes.fromhex(a["recu"])) == 60, "Taille du prélèvement RX")
    if succes:
        exiger(rx[8] & 3 == 3 and not rx[11] and rx[12:14] == b"\x3c\0"
               and bytes.fromhex(a["recu"]) == capture[1], "Réception complète ou DMA RX")
    else:
        exiger(rx == (0x4000).to_bytes(16, "little"), "RX complété ou modifié sans réponse")


def verifier_silence(o, pcap):
    s = o["silence"]
    e = s["debut"]
    exiger(s["vm_en_marche_aux_bornes"] is True and s["duree_hote_ns"] >= 2_000_000_000,
           "Fenêtre non observée")
    exiger(e == s["fin"] and not e["commande"] & 4 and e["disque"] == o["compteurs_fin"]
           and e["tables"] == o["tables_apres"] and e["tables"]["routes"] == 0
           and len(e["pages"]) == 8 and e["capture"] == sha256(pcap).hexdigest(),
           "Activité, BME, tables ou témoin après verdict")


def pertes(o, capture, livrees):
    # Le profil série publie une complétion distincte, ordonnée par sens.
    # qualifier.verifier contrôle aussi index modulo huit, IRQ, tailles et protocole.
    local = bytes.fromhex("525400123456")
    tx = [f for f in capture if f[6:12] == local]
    retraits = o["liaison"]["pertes_tx_base_un"]
    exiger(len(retraits) == 3 and retraits == sorted(set(retraits))
           and all(1 <= i <= len(tx) for i in retraits), "Positions des pertes")
    exiger(livrees == [f for i, f in enumerate(tx, 1) if i not in retraits],
           "Projection du lien après pertes")
    dd = [s for s in o["noyau"] if s.startswith("VTDM 82574 DD TX octets=")]
    exiger(len(dd) == len(tx), "Une complétion par émission")
    return [dict(rang_tx=i, trame=sha256(tx[i-1]).hexdigest(), credit=dd[i-1]) for i in retraits]


def relire(run):
    d = lire(run / "controle.json")
    mode = d["profil"]
    exiger(mode == run.name and mode in CAS, "Profil du dossier")
    o = d["ovmf"]
    exiger(o["confinement_ip"] is True and o["liaison_locale"] == "AF_UNIX sous verrou NovaOS",
           "Confinement du banc")
    serie = (run / "serie.log").read_text(errors="replace").splitlines()
    exiger(o["noyau"] == [x for x in serie if x.startswith(("VTDM", "PROC pid="))],
           "Journal série divergent")
    pcap = (run / "ethernet.pcap").read_bytes()
    capture = trames(pcap)
    resultat = dict(profil=mode, terminal=o["noyau"][-1], trames=len(capture))
    if mode == "multi-faute":
        from multidomaines import verifier as voisin
        voisin(run)
        resultat["jalons"] = [j["etape"] for j in o["jalons"]]
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            resultat.update(verifier(run))
        resultat["disque"] = o["compteurs_fin"]
        if "tables_apres" in o:
            t = o["tables_apres"]
            resultat.update(wait=t["wait"], routes=t["routes"], feuilles=t.get("feuilles", []))
    if mode in FENETRES:
        verifier_silence(o, pcap)
        resultat["silence_ns"] = o["silence"]["duree_hote_ns"]
    if mode in ("msix", "delai"):
        operations = re.findall(r"^VTDM port pid=(\d+) op=([234]) resultat=(.*)$",
                                "\n".join(serie), re.M)
        attendues = [("2", "Err(Denied)"), ("2", "Ok(())")]
        attendues += ([("3", "Ok(())"), ("4", "Ok(())")] if mode == "msix"
                      else [("3", "Err(Quarantined)")])
        exiger(len({pid for pid, _, _ in operations}) == 1
               and [(op, statut) for _, op, statut in operations] == attendues, "Séquence du port")
        comparer_anneaux(mode, o["anneaux"], capture)
        resultat.update(tx_dd=True, rx_dd=mode == "msix", defi=capture[0][18:34].hex())
        if mode == "msix":
            exiger(any(re.fullmatch(r"VTDM 82574 DD TX/RX=1/1 octets=60/60 IRQ=4 ICR=\w+ index=0", x)
                       for x in o["noyau"]), "Complétion conjointe absente")
    if mode == "suite":
        livrees = trames((run / "livraison.pcap").read_bytes())
        resultat.update(livrees=len(livrees), pertes=pertes(o, capture, livrees))
    noms = ["controle.json", "ethernet.pcap", "serie.log", "qemu.log"]
    if mode == "suite":
        noms.append("livraison.pcap")
    resultat["sha256"] = {n: sha256((run / n).read_bytes()).hexdigest() for n in noms}
    return resultat


def campagne(root):
    retrait = lire(root / "retrait.json")
    exiger(retrait["copie_supprimee"] and retrait["verrou_libere"]
           and not (root / "inactif/admission.fd").exists(), "Retrait du magasin")
    exiger(tuple(m["essai"] for m in retrait["controles"]) == CAS, "Campagne incomplète")
    precedent = retrait["original"]
    for m in retrait["controles"]:
        o = lire(root / m["essai"] / "controle.json")["ovmf"]
        exiger(m["bases_verifiees"] and m["avant"] == precedent == o["avant"]["fichier"]
               and m["apres"] == o["apres"]["fichier"]
               and o["avant"]["bases"] == o["apres"]["bases"] == retrait["bases"],
               "Chaîne de confiance")
        precedent = m["apres"]
    provenance = lire(root / "provenance.json")
    noyaux = set()
    for mode in CAS:
        entree = lire(root / mode / "entrees.json")
        d = lire(root / mode / "controle.json")
        exiger(all(d[k] == entree[k] for k in ("profil", "noyau", "image"))
               and entree["image"] == provenance["images"][mode], "Image ou noyau différent")
        noyaux.add(d["noyau"])
    exiger(len(noyaux) == 1, "Noyaux différents")
    return [relire(root / mode) for mode in CAS]


if __name__ == "__main__":
    print(json.dumps(campagne(Path(sys.argv[1])), indent=2, sort_keys=True))
