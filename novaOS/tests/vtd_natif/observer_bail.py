# SPDX-License-Identifier: MIT
"""Observations additionnelles, sans écriture invitée. Le pair est relié par AF_UNIX."""
import time

from mesure_foundation import empreinte, exiger, page
from observer_retrait import adresse_irq, empreintes


def adapter(source):
    """Complément de l'observateur épinglé APRES_QI, dans la seule copie de travail."""
    def unique(avant, apres):
        nonlocal source
        exiger(source.count(avant) == 1, "Point d'observation différent")
        source = source.replace(avant, apres)

    unique("    fin=Event()", """    import observer_bail as bail
    perte=symbols["nova_vtd_perte_observable"]
    if mode=="multi-piloteperdu":
        points[perte]="perte"
        points[symbols["nova_vtd_coupure_observable"]]="coupe"
    if mode in ("multi-neuf","multi-reprise"):points[symbols["nova_vtd_marques_observables"]]="marques"
    suivi_mode="multi-msi" if mode in ("multi-neuf","multi-reprise") else mode
    fin=Event()""")
    unique("suivi.reprendre(d,q,run,journal,mode)", "suivi.reprendre(d,q,run,journal,suivi_mode)")
    unique("while not fin.wait(.001):pair.avancer()", """if run.name!="retard":
                while not fin.wait(.001):pair.avancer()""")
    unique('                if nom=="nova_start":', '''                if nom=="marques":
                    bail.temoin(q,run,journal)
                    d.remove(pc)
                    continue
                if nom in ("perte","coupe"):
                    vue=tables(q,run,mode,3)
                    bail.observer(d,elf,q,run,journal,nom,vue)
                    if nom=="perte" and run.name=="retard":bail.repondre(pair)
                    d.remove(pc)
                    continue
                if nom=="nova_start":''')
    unique("                    suivi.jalon(d,run,journal,mode,n,elf)",
           """                    suivi.jalon(d,run,journal,suivi_mode,n,elf)
                    if mode!="multi-faute" and n in (2,3,4,8,9):
                        bail.observer(d,elf,q,run,journal,n,fermes[-1]["tables"])""")
    return source


def temoin(q, run, journal):
    journal["borne_cpu"] = dict(traces=empreintes(run), retraits=len(journal["reemplois"]))
    journal["marques_cpu"] = [empreinte(page(q, run, p)) for p in journal["reemplois"][0]["cadres"]]


def observer(d, elf, q, run, journal, etape, tables, cadres=None):
    from observateur import lecture
    from multidomaines import compteurs
    if cadres is None:
        cadres = tables["domaines"]["56"]["cadres"]
    io, base, taille = journal["bars"]["38/0"]
    exiger(io == 0 and base and taille == 0x20000, "BAR du 82574")
    # Ne pas lire ICR (acquittement). Les têtes et queues ne sont pas destructives.
    indices = [lecture(q, base + i, 4) for i in (0x3810, 0x3818, 0x2810, 0x2818)]
    pages = [page(q, run, p) for p in cadres]
    brut = bytes.fromhex(d.command(f"m{adresse_irq(elf):x},8"))
    exiger(len(brut) == 8, "Suivi IRQ incomplet")
    journal.setdefault("baux", []).append(dict(
        etape=etape, irq=int.from_bytes(brut, "little"), traces=empreintes(run), tables=tables, indices=indices,
        commande=lecture(q, 0xe0038004, 4) & 65535, compteurs=compteurs(q),
        pages=[empreinte(p) for p in pages],
        anneaux={k: p[:n].hex() for k, p, n in zip(
            ("tx", "rx", "emis", "recu"), pages, (128, 128, 60, 60), strict=True)}))


def repondre(pair):
    # Le thread ordinaire ne lit jamais cette paire dans le profil retard.
    # Aucune trame n'est fabriquée par l'observateur. Pair lit la soumission
    # effective et construit sa réponse normale une fois la révocation observée.
    exiger(not pair.echanges, "Réponse anticipée")
    fin = time.monotonic() + 2
    while not pair.echanges and time.monotonic() < fin:
        pair.avancer()
    exiger(len(pair.echanges) == 2, "Échange différé absent")
