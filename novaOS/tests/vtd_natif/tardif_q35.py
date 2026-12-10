# SPDX-License-Identifier: MIT
"""Q35 seul. Observer les cadres initiaux même après retrait du contexte."""
import importlib.util
import os
import struct
import sys

import bail_q35 as lot
import observer_bail
from mesure_foundation import empreinte, exiger

CAS = ("multi-attente", "multi-scelle", "multi-pendant-msix")
BASE = "4968e6ab29d9b00e5e429e337a0ea59e8c6938cf73ddb350c82f8645eecc2923"


def adapter(s):
    exiger(empreinte(s.encode()) == BASE, "Observateur de départ")
    def point(a, b):
        nonlocal s
        exiger(s.count(a) == 1, "Point lot 6 ambigu")
        s = s.replace(a, b)
    point("import observer_bail as bail", "import tardif_q35 as bail")
    point('if mode=="multi-piloteperdu":', 'if mode=="multi-attente":')
    point('if nom=="perte" and run.name=="retard":bail.repondre(pair)', '')
    point('if mode!="multi-faute" and n in (2,3,4,8,9):', 'if n in (2,3,4,13,14,15,16,17,8,9):')
    point('bail.observer(d,elf,q,run,journal,n,fermes[-1]["tables"])',
          'bail.observer(d,elf,q,run,journal,n,fermes[-1]["tables"],pair)')
    return s


def observer(d, elf, q, run, journal, etape, tables, pair=None):
    from observateur import lecture
    if etape == 2:
        # Activer uniquement les traces du processus QEMU, pendant l'arrêt TCG
        # antérieur au premier dépôt. Aucun registre invité n'est modifié.
        etats = []
        for nom in ("e1000e_core_write", "e1000e_tx_disabled", "e1000e_tx_descr", "e1000e_rx_descr"):
            q.call("trace-event-set-state", name=nom, enable=True)
            etat, = q.call("trace-event-get-state", name=nom)
            exiger(etat["name"] == nom and etat["state"] == "enabled", "Trace indisponible")
            etats.append(etat)
        journal["traces_controleur"] = etats
        journal["pages_initiales"] = tables["domaines"]["56"]["cadres"]
    observer_bail.observer(d, elf, q, run, journal, etape, tables, journal["pages_initiales"])
    x = journal["baux"][-1]
    bar = journal["bars"]["38/0"][1]
    x["moteurs"] = [lecture(q, bar + off, 4) for off in (0x400, 0x100)]
    if run.name == "multi-pendant-msix":
        # Parcourir les capacités de la fonction observée, puis contrôler
        # BIR et bornes avant de lire Vector Control et PBA. Ne jamais lire ICR.
        def pci(off):
            return lecture(q, 0xe0038000 + off, 4)
        cap = pci(0x34) & 255
        vus, mx = set(), []
        while cap:
            exiger(64 <= cap <= 252 and cap % 4 == 0 and cap not in vus, "Chaîne PCI")
            vus.add(cap)
            mot = pci(cap)
            if mot & 255 == 0x11:
                mx.append((cap, mot >> 16))
            cap = (mot >> 8) & 255
        (cap, ctl), = mx
        exiger(cap <= 244, "Capacité MSI-X tronquée")
        table, pba = pci(cap + 4), pci(cap + 8)
        io, base, n = journal["bars"]["38/3"]
        exiger(io == 0 and base and table & 7 == pba & 7 == 3
               and (table & ~7) + 16 <= n and (pba & ~7) + 8 <= n, "BAR MSI-X")
        x["msix"] = dict(cap=cap, ctl=ctl, table=table, pba=pba,
                         masque=lecture(q, base + (table & ~7) + 12, 4),
                         attente=lecture(q, base + (pba & ~7), 8))
    if etape == 13:
        # Entrée distincte vers le backend, sans écriture mémoire invitée.
        # Sa présence sur le fil doit être vérifiée séparément de la notification.
        exiger(len(pair.echanges) == 2, "Échange initial absent")
        tardive = bytes.fromhex(pair.echanges[1])[:14] + b"TARD" + bytes(42)
        pair.lien.sendall(struct.pack(">I", len(tardive)) + tardive)
        journal["stimulus_pair"] = tardive.hex()


def collecte(run):
    # Contrôle de complétude seulement. Verdict indépendant par relire_tardif.
    d = lot.lire(run / "controle.json")
    exiger(d["essai"] == run.name in CAS and d["verrou_libere"], "Fin de collecte")
    exiger([x["etape"] for x in d["ovmf"]["baux"]] == (
        [2, 3, "perte", "coupe", 8, 9] if run.name == CAS[0] else
        [2, 3, 4, 13, 14, 8, 9] if run.name == CAS[1] else [2, 3, 15, 16, 17, 8, 9]
    ), "Bornes manquantes")


def charger(preparer):
    banc = lot.charger(preparer)
    import multidomaines as multi

    exiger(not set(CAS).intersection(banc.MULTI), "Collision de scénarios")
    banc.MULTI = (*banc.MULTI, *CAS)
    path = lot.f.ADAPT / "observation6.py"
    source = adapter((lot.f.ADAPT / "multidomaines.py").read_text()).encode()
    if preparer:
        with path.open("xb") as f:
            f.write(source)
    exiger(not path.is_symlink() and path.read_bytes() == source, "Adaptation modifiée")
    spec = importlib.util.spec_from_file_location("observation6", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Cette instance est réservée aux trois profils ci-dessus. Les profils
    # historiques gardent intégralement leur observateur et leur verdict.
    multi.suivre, multi.verifier = module.suivre, collecte
    return banc


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] == ["campagne"]:
        lot.lancer(CAS, preparer=charger, script=__file__)
    elif len(sys.argv) == 3 and sys.argv[1] == "demarrer" and sys.argv[2] in CAS:
        exiger(os.environ.get("NOVA_CONFINER_BANC") == "1", "Confinement IP")
        charger(False).executer(lot.f.R, lot.f.R / sys.argv[2], sys.argv[2])
    else:
        raise SystemExit("tardif_q35.py campagne")
