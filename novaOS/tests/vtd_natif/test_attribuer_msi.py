# SPDX-License-Identifier: MIT
"""Contre-épreuves du lecteur MSI. Aucun accès à une VM ou au matériel."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import attribuer_msi as m


IR = dict(index=6, vecteur=86, destination=0)
VOISIN = m.rr.route(dict(index=5, vecteur=81, destination=0))
APIC = b"apic_deliver_irq dest 0 dest_mode 0 delivery_mode 0 vector 86 trigger_mode 0"
MSI = b"e1000e_irq_msi_notify MSI notify 0x1"


class Lecteur(unittest.TestCase):
    def test_sans_mesure(self):
        ligne = m.obs.RAPPELS_MSI["multi-msi"] + b"\n"
        with patch.object(m.rr, "MESURE_MSI", False):
            a, _ = m.rr.intervalle(ligne, VOISIN, m.rr.route(IR))
            with self.assertRaises(ValueError):
                m.rr.attribution("multi-msi", a, 1, 1, [])
        with patch.object(m.rr, "MESURE_MSI", True):
            with self.assertRaises(ValueError):
                m.rr.intervalle(ligne, VOISIN)
            a, n = m.rr.intervalle(ligne, VOISIN, m.rr.route(IR))
            self.assertEqual((a, n), ([], 0))

    def test_pas_de_bijection_msi(self):
        # Exemples de syntaxe uniquement, sans attribution à une exécution.
        suite = ["annonce:1", "remappage", "apic", "rappel", "remappage", "apic"]
        with patch.object(m.obs, "MESURE_MSI", True):
            for irq in (1, 2):
                b = m.rapprocher("multi-msi", [dict(evenements=suite, irq_depuis_admission=irq)])
                self.assertEqual([b[k] for k in ("annonces", "remappages", "rappels", "appels_apic")],
                                 [1, 2, 1, 2])
            for seq in (suite[1:], suite[2:], suite[3:]):
                with self.assertRaises(ValueError):
                    m.rapprocher("multi-msi", [dict(evenements=seq, irq_depuis_admission=1)])
            with self.assertRaises(ValueError):
                m.rapprocher("multi-msi", [dict(evenements=suite, irq_depuis_admission=3)])

    def test_source_et_borne(self):
        route = m.rr.route(IR)
        retard = m.obs.RAPPELS_MSI["multi-msi"]
        with patch.object(m.obs, "MESURE_MSI", True):
            for ligne in (MSI, APIC, route, retard):
                with self.assertRaises(ValueError):
                    m.evenements("multi-msi", ligne + b"\n", IR, VOISIN, False)
            for ligne in (MSI + b"0", APIC.replace(b"dest 0", b"dest 1"),
                          APIC.replace(b"trigger_mode 0", b"trigger_mode 1"),
                          route.replace(b"4056", b"4051"), retard + b" ",
                          m.obs.RAPPELS_MSI["multi-msix"]):
                with self.assertRaises(ValueError):
                    m.evenements("multi-msi", ligne + b"\n", IR, VOISIN, True)

    def test_61_bits(self):
        self.assertEqual(m.compteur({"irq_portal": 6 << 61 | m.MASQUE, "etape": "retour"}, 6),
                         m.MASQUE)
        for brut in (True, -1, 1 << 64, 7 << 61):
            with self.assertRaises(ValueError):
                m.compteur({"suivi_irq": brut}, 6)


def contre_epreuves(root, profil="mesure"):
    """Muter uniquement les copies en mémoire. Les altérations de texte
    recalculent les SHA des préfixes pour atteindre le contrôle sémantique.
    """
    positif = m.controles(root, profil)
    refus = []
    for mode in m.obs.NOMINAUX:
        run = root / mode
        ovmf = m.lire(run / "controle.json")["ovmf"]
        fichiers = {k: (run / k).read_bytes() for k in m.obs.TRACES}
        if profil == "historique":
            cycles = m.rr.scenario(run, False)["cycles"]
            messages = [None, None]
            ancien, suivant = positif["scenarios"][mode]["cycles"]
            if mode == "multi-msi":
                m.exiger(ancien["ecart_au_dd"] == 1 and suivant["ecart_au_dd"] == 0
                         and ancien["bornes"][1]["remappages_depuis_admission"] == 4,
                         "Triplets MSI de référence")
            m.exiger(all(b["irq_cumule"] is None for c in (ancien, suivant) for b in c["bornes"]),
                     "Mesure historique inventée")
        else:
            cycles = m.bail.multi(run)["cycles"]
            messages = m.avis.relire(run)

        for i, (cycle, message) in enumerate(zip(cycles, messages, strict=True)):
            j, k = 1+8*i, 1+4*i
            def essai(nom, changer):
                o, f, c, msg = copy.deepcopy((ovmf, fichiers, cycle, message))
                changer(o, f, c, msg)
                m.exiger((o, f, c, msg) != (ovmf, fichiers, cycle, message), "Mutation inopérante")
                try:
                    m.attribution(mode, o, f, c, msg)
                except ValueError as exc:
                    refus.append([mode, i+1, nom, str(exc)])
                else:
                    raise ValueError(f"{mode} {i+1} {nom} accepté")

            def texte(cle, avant, apres):
                def modifier(o, f, c, msg):
                    borne = o["ordre"][j]["traces"][cle][0]
                    fin = o["ordre"][j+2]["traces"][cle][0]
                    m.exiger(len(avant) == len(apres) and avant in f[cle][borne:fin], "Motif absent")
                    f[cle] = f[cle][:borne] + f[cle][borne:].replace(avant, apres, 1)
                    for e in o["ordre"] + o.get("receptions", []):
                        n = e["traces"][cle][0]
                        e["traces"][cle][1] = m.empreinte(f[cle][:n])
                return modifier

            essai("adresse", texte("qemu.log", b"fee000d0", b"fee000b0"))
            essai("vecteur", texte("qemu.log", b"data 0x4056", b"data 0x4051"))
            essai("DD", texte("serie.log", b"DD TX/RX=1/1", b"DD TX/RX=0/1"))
            icr = positif["scenarios"][mode]["cycles"][i]["icr"][2:].encode()
            essai("ICR", texte("serie.log", b"ICR="+icr, b"ICR="+b"0"*len(icr)))
            essai("époque", lambda o, f, c, a: c.update(epoque=c["epoque"]-1))
            essai("domaine", lambda o, f, c, a: c.update(did=2))
            essai("index", lambda o, f, c, a: c.update(index_irq=5))
            essai("titulaire", lambda o, f, c, a: c.update(pid=99))
            essai("cumul", lambda o, f, c, a: c.update(irq_invite=c["irq_invite"]+1))
            essai("voisin", lambda o, f, c, a: o["jalons"][k+2]["compteurs"]["donnees"].update(rd_operations=0))
            if message:
                essai("avis précédent", lambda o, f, c, a: a.update(generation=i))
                essai("double solde", lambda o, f, c, a: a.update(soldes=2))
                essai("avis après DD", lambda o, f, c, a: a.update(irq=a["base"]+c["irq_invite"]+1))
                essai("incident", lambda o, f, c, a: o["ordre"][j+3].update(suivi_irq=3 << 61))
            if m.obs.MESURE_MSI:
                essai("appel absent", lambda o, f, c, a: o["ordre"][j+2].pop("irq_portal"))
                essai("avant DD", lambda o, f, c, a: o["ordre"][j+2].update(
                    irq_portal=(4 << 61)+a["base"]+c["irq_invite"]-1))
                essai("retour non scellé", lambda o, f, c, a: o["ordre"][j+4].update(irq_portal=2 << 61))
                essai("après gel", lambda o, f, c, a: o["ordre"][j+4].update(
                    irq_portal=o["ordre"][j+4]["irq_portal"]+1))
                essai("APIC", texte("qemu.log", APIC, APIC.replace(b"dest 0", b"dest 1")))
                rappel = m.obs.RAPPELS_MSI[mode]
                if positif["scenarios"][mode]["cycles"][i]["rappels"]:
                    essai("rappel", texte("qemu.log", rappel, rappel[:-1]+b"?"))
    return refus


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        print(json.dumps(contre_epreuves(Path(sys.argv[1]), *sys.argv[2:]), ensure_ascii=False))
