# SPDX-License-Identifier: MIT
"""Observations additionnelles, sans écriture invitée. Le pair est relié par AF_UNIX."""
import time

from mesure_foundation import empreinte, exiger, page
from observer_retrait import empreintes


def adapter(source):
    """Complément de l'observateur épinglé APRES_QI, dans la seule copie de travail."""
    def unique(avant, apres):
        nonlocal source
        exiger(source.count(avant) == 1, "Point d'observation différent")
        source = source.replace(avant, apres)

    unique("    fin=Event()", """    import observer_bail as bail
    perte=symbols["nova_vtd_perte_observable"]
    if mode=="multi-piloteperdu":points[perte]="perte"
    fin=Event()""")
    unique("while not fin.wait(.001):pair.avancer()", """if run.name!="retard":
                while not fin.wait(.001):pair.avancer()""")
    unique('                if nom=="nova_start":', '''                if nom=="perte":
                    vue=tables(q,run,mode,3)
                    bail.observer(q,run,journal,"perte",vue)
                    if run.name=="retard":bail.repondre(pair)
                    d.remove(pc)
                    continue
                if nom=="nova_start":''')
    unique("                    suivi.jalon(d,run,journal,mode,n,elf)",
           """                    suivi.jalon(d,run,journal,mode,n,elf)
                    if mode!="multi-faute" and n in (2,3,4,8,9):
                        bail.observer(q,run,journal,n,fermes[-1]["tables"])""")
    return source


def observer(q, run, journal, etape, tables):
    from observateur import lecture
    from multidomaines import compteurs
    nic = tables["domaines"]["56"]
    io, base, taille = journal["bars"]["38/0"]
    exiger(io == 0 and base and taille == 0x20000, "BAR du 82574")
    # Ne pas lire ICR (acquittement). Les têtes et queues ne sont pas destructives.
    indices = [lecture(q, base + i, 4) for i in (0x3810, 0x3818, 0x2810, 0x2818)]
    pages = [page(q, run, p) for p in nic["cadres"]]
    journal.setdefault("baux", []).append(dict(
        etape=etape, traces=empreintes(run), tables=tables, indices=indices,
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
