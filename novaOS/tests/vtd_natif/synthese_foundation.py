# SPDX-License-Identifier: MIT
"""Projection filtrée et contre-épreuves sur copies des seules observations."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile

from relire_foundation import campagne, exiger, lire, relire, trames


def contre(root, mode, chemin, valeur, motif):
    with tempfile.TemporaryDirectory() as tmp:
        dossier = Path(tmp) / mode
        dossier.mkdir()
        for nom in ("controle.json", "serie.log", "qemu.log", "ethernet.pcap"):
            shutil.copyfile(root / mode / nom, dossier / nom)
        p = dossier / "controle.json"
        d = lire(p)
        obj = d["ovmf"]
        for cle in chemin[:-1]:
            obj = obj[cle]
        exiger(obj[chemin[-1]] != valeur, "Contre-exemple inchangé")
        obj[chemin[-1]] = valeur
        p.write_text(json.dumps(d))
        try:
            relire(dossier)
        except ValueError as exc:
            if motif not in str(exc):
                raise
            return dict(profil=mode, champ=chemin, refus=str(exc))
        raise ValueError(f"Altération acceptée {mode} {chemin}")


def synthese(root):
    cas = campagne(root)
    exiger(cas == lire(root / "resultats.json"), "Relecture différente")
    retrait = lire(root / "retrait.json")
    noyau, = {lire(root / c["profil"] / "entrees.json")["noyau"] for c in cas}
    for c in cas:
        run = root / c["profil"]
        o = lire(run / "controle.json")["ovmf"]
        if "defi" in c:
            c["correlation_sha256"] = sha256(bytes.fromhex(c.pop("defi"))).hexdigest()
            a = o["anneaux"]
            c["descripteurs"] = {k: a[k] for k in ("tx", "rx")}
            c["fil_sha256"] = [sha256(f).hexdigest() for f in trames((run/"ethernet.pcap").read_bytes())]
            c["dma_sha256"] = [sha256(bytes.fromhex(a[k])).hexdigest()
                               for k in (("emis", "recu") if c["rx_dd"] else ("emis",))]
            exiger(c["fil_sha256"] == c["dma_sha256"], "Octets différents")
        if "silence" in o:
            e = o["silence"]["debut"]
            c["commande_pci_finale"] = e["commande"]
            c["pages_stables"] = len(e["pages"])
            c["evenements_traces"] = e["evenements"]
        if "jalons" in o:
            c["disques"] = {k: o[k] for k in ("compteurs_entree", "compteurs_fin")}
        if c["profil"] == "suite":
            c["tx"] = o["liaison"]["tx"]
            c["sha256"]["livraison.pcap"] = sha256((run/"livraison.pcap").read_bytes()).hexdigest()
        c["extraits"] = [s for s in o["noyau"] if s.startswith((
            "VTDM quarantaine ", "VTDM faute DMA materielle ", "VTDM IRQ hors session ",
            "VTDM pilote Ring3 resultat=", "VTDM disque apres panne NIC ",
            "VTDM Ethernet v1 client=", "VTDM application SDK UDP Exit(", "VTDM serveur SDK TCP Exit(",
            "VTDM 82574 DD TX/RX="))]
    refus = [contre(root, *c) for c in (
        ("delai", ["anneaux", "tx"], "00300000000000003c00000b00000000", "complétion locale TX"),
        ("delai", ["anneaux", "rx"], "00"*16, "RX complété"),
        ("msix", ["anneaux", "recu"], "00"*60, "DMA RX"),
        ("msix", ["silence", "fin", "evenements"], -1, "Activité"),
        ("msix", ["silence", "vm_en_marche_aux_bornes"], False, "Fenêtre"),
        ("msix", ["tables_apres", "wait"], 7, "invalidations"),
        ("piloteperdu", ["tables_apres", "routes"], 1, "Quarantaine"),
        ("dmafaute", ["faute", "cause"], 0, "Faute hors domaine"),
        ("irqinattendue", ["compteurs_fin", "wr_operations"], 1, "disque protégé"),
        ("msix", ["pair"], [], "Désaccord pair/PCAP"),
    )]
    return dict(construction=lire(root/"provenance.json"), noyau_charge=noyau, scenarios=cas,
                refus_relecture=refus, original=retrait["original"], firmware=retrait["firmware"],
                copie_supprimee=retrait["copie_supprimee"], verrou_libere=retrait["verrou_libere"],
                retrait_sha256=sha256((root/"retrait.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(synthese(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
