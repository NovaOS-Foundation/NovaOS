# SPDX-License-Identifier: MIT
"""Relire une capture OEM commune à TX et RX, hors invité.

On reprend les octets et les contrôles d'ouverture et de retrait de
l'observateur. L'ordre des événements reste celui de la série brute.
"""
import re
from typing import NamedTuple

import lire_independant_oem as obs
from oem_avis_q35 import INITIAL, verifier

PREFIXES = (*obs.PREFIXES, "MIX ")


class Scenario(NamedTuple):
    temoin: str
    rangs: tuple = ()
    fin_rx: bool = False
    recolte_rx: bool = False
    incident: str = ""


ESSAIS = {
    # Les lettres désignent la première fin puis la première récolte.
    "mix-tt": Scenario("obs-court", (1,)),
    "mix-tr": Scenario("obs-court", (1,), False, True),
    "mix-rt": Scenario("obs-court", (1,), True),
    "mix-rr": Scenario("obs-court", (1,), True, True),
    "mix-tour": Scenario("obs-asym", (256, 257), True),
    "mix-separe": Scenario("obs-court"),
    "mix-rx": Scenario("obs-rx"),
    "mix-due": Scenario("obs-due"),
    "mix-ferme": Scenario("obs-court", (1,), incident="ferme"),
    "mix-sans": Scenario("obs-court", (1,), incident="sans"),
    "mix-intercale": Scenario("obs-court", (1,), incident="intercale"),
}


class Chronologie(obs.ChronologieObservation):
    def __init__(self, texte, profil):
        super().__init__(texte, profil)
        self.lignes = (l for l in texte.splitlines() if l.startswith(PREFIXES))
        self.comptes = [0]*6  # Dépôts, récoltes et soldes TX, puis RX.
        self.sommes = [INITIAL, INITIAL]
        self.indices = []
        self.spontanees = []
        self.attente = None
        self.envois = 0
        self.captures = []

    def portal(self, op, rx=False, issue="Maintenu"):
        self.exiger(f"OEM portal pid={self.pid} op={op} rx={str(bool(rx)).lower()} "
                    f"issue={issue} comptes={self.comptes}")

    def depot(self, t):
        k = 3*t.sens
        verifier(self.comptes[k:k+3] == [t.rang-1]*3, "Un seul encours par sens")
        self.comptes[k] += 1
        self.portal(1, t.sens)

    def perime(self, t):
        if t.rang in (257, 513):
            self.portal(2, t.sens, "Refus")
            self.exiger(f"NOVA perime rx={t.sens} rang={t.rang} ancien={t.rang-256} refuse=1")

    def notifier(self, t, cause, differe=False):
        self.exiger(f"OEM IPC envoi pid={self.pid} rang={t.rang} rx={str(bool(t.sens)).lower()} "
                    f"cause={cause} bloque_pret={str(differe).lower()}")
        self.envois += 1

    def recolter(self, ligne, groupe=False):
        t, _, _, _, _, cumul, remise = ligne
        k, n = 3*t.sens, len(t.f)
        verifier(self.comptes[k:k+3] == [t.rang, t.rang-1, t.rang-1], "Récolte unique après dépôt")
        self.exiger(f"OEM plage rang={t.rang} rx={str(bool(t.sens)).lower()} "
                    f"utile={n} observes={n} bords=intacts")
        self.comptes[k+1] += 1
        self.portal(3, t.sens)
        self.sommes[t.sens] = cumul
        self.exiger(f"OEM IPC recolte pid={self.pid} rang={t.rang} index={t.index} "
                    f"rx={str(bool(t.sens)).lower()} empreinte={cumul:016x}")
        self.exiger(remise)
        self.comptes[k+2] += 1
        self.portal(4, t.sens)
        if groupe:
            self.exiger(f"MIX solde pid={self.pid} rx={t.sens} rang={t.rang} comptes={self.comptes}")
        self.portal(4, t.sens, "Refus")
        if t.rang in obs.BORNES:
            self.indices.append([t.sens, t.rang, t.index, n])

    def simple(self, ligne):
        t, depot, pair, retour, cause, _, _ = ligne
        differe = t.numero == 2
        if differe:
            self.depot(t)
            self.attente, = self.lire(rf"LIEN attente pid={self.pid} fil=([1-9]\d*) rx=true")
            self.exiger("NOVA attente rx=22 tx=26 bloque=1")
        if t.numero:
            if t.numero > 1:
                self.exiger(obs.source(t, self.comptes[0]))
            self.spontanees.append([t.rang, self.comptes[0], len(t.f)])
        for texte in ((pair, depot) if t.sens else (depot, pair)):
            self.exiger(texte)
        if differe:
            self.exiger(retour)
            self.exiger("NOVA signal rx=22 issue=Maintenu")
            self.exiger(f"LIEN attente confirmee pid={self.pid} fil={self.attente} rx=true")
        else:
            self.depot(t)
            self.perime(t)
            self.exiger(retour)
            self.portal(2, t.sens)
        self.notifier(t, cause, differe)
        if differe:
            self.exiger("NOVA reveil rx=22 pret=1")
        self.recolter(ligne)

    def capture(self, emission, reception, famille):
        # TGP ne relit pas ICR. Seul le modèle signale le résidu.
        # Sur ALX les deux bits doivent figurer dès le premier ISR.
        tx, rx = emission[0], reception[0]
        brut = emission[4] | reception[4]
        acces = (f"avant=Some({brut}) w1c=Some({brut}) residu=Some(0)" if famille == "alx"
                 else "avant=None w1c=None residu=Some(0)")
        self.exiger(f"MIX capture tx={tx.rang} rx={rx.rang} brut={brut:08x} {acces} ok=1")
        for ligne in (emission, reception):
            retour = ligne[3].partition(" cause=")[0]
            self.exiger(f"{retour} cause={brut:08x}")

    def mixte(self, emission, reception, scenario, famille):
        tx, rx = emission[0], reception[0]
        bit_t, bit_r = emission[4], reception[4]
        brut = bit_t | bit_r
        self.exiger(emission[1])    # Descripteur TX avant la fin.
        self.exiger(emission[2])    # Trame au pair.
        if scenario.incident in ("sans", "intercale"):
            self.depot(tx)
            if scenario.incident == "sans":
                # RX non engagé. Un bit ne fournit ni rang ni fin de descripteur.
                avant = "None"
            else:
                # ALX, le second bit ne figure pas dans le premier prélèvement.
                avant = f"Some({brut})"
                brut = bit_t
            self.exiger(f"MIX capture tx={tx.rang} rx=0 brut={brut:08x} avant={avant} "
                        "w1c=None residu=None ok=0")
            self.portal(2, False, "Conserve(Reprise)")
            self.captures.append(dict(tx=tx.rang, rx=0, brut=f"{brut:08x}", ok=False, w1c=None))
            return False
        if not scenario.fin_rx:
            self.exiger(f"MIX fin rx=0 rang={tx.rang} avant=00000000 apres={bit_t:08x}")
        self.depot(tx)
        self.exiger(reception[2])   # Réponse, avant le retour de la carte.
        self.exiger(reception[1])
        if scenario.fin_rx:
            self.exiger(f"MIX fin rx=1 rang={rx.rang} avant=00000000 apres={bit_r:08x}")
            self.exiger(f"MIX fin rx=0 rang={tx.rang} avant={bit_r:08x} apres={brut:08x}")
        else:
            self.exiger(f"MIX fin rx=1 rang={rx.rang} avant={bit_t:08x} apres={brut:08x}")
        self.depot(rx)
        self.perime(tx)
        self.perime(rx)

        self.capture(emission, reception, famille)
        self.portal(2)
        self.notifier(tx, brut)
        self.exiger(f"MIX avis pid={self.pid} tx={tx.rang} rx={rx.rang} doublon=refuse")

        premier, second = (reception, emission) if scenario.recolte_rx else (emission, reception)
        self.recolter(premier, groupe=True)
        self.captures.append(dict(tx=tx.rang, rx=rx.rang, index=[tx.index, rx.index],
                                  brut=f"{brut:08x}", ok=True, w1c=brut if famille == "alx" else None,
                                  fin="rx" if scenario.fin_rx else "tx",
                                  recolte="rx" if scenario.recolte_rx else "tx",
                                  intermediaire=self.comptes.copy()))
        if scenario.incident == "ferme":
            self.exiger(f"MIX fermeture pid={self.pid} comptes={self.comptes}")
            return False
        self.recolter(second, groupe=True)
        return True

    def annulation(self, client, bps, purge, famille):
        # La demande TX est interrompue au niveau du service. Même si la
        # carte a achevé TX, seule RX1 est livrée jusqu'au client NovaNet.
        _, octets, _, session = obs.observations(obs.ESSAIS["obs-rx"], famille)
        for role, acteur in (("client", client), ("service", self.pid)):
            self.exiger(f"NOVA bilan role={role} pid={acteur} bps={bps} tx=0 rx=1 "
                        f"octets_tx=0 octets_rx={octets[1]} fnv_tx={INITIAL:016x} "
                        f"fnv_rx={session[1]:016x} etat=3")
            # tracer(3) ne passe pas par Bilan::fin. Ces zéros ne sont
            # pas un décompte des fragments effectivement échangés.
            self.exiger(f"NOVA fragments role={role} pid={acteur} valeurs={[0]*10}")
        restants = {client, self.pid}
        collecte = False
        for _ in range(3 + int(purge is not None)):
            ligne = next(self.lignes, "")
            if ligne == purge:
                verifier(self.pid in restants, "Purge tardive")
                purge = None
            elif ligne == f"NOVA client pid={client} resultat=Exit(0)":
                verifier(client not in restants and not collecte, "Collecte du client")
                collecte = True
            else:
                m = re.fullmatch(r"PROC pid=([1-9]\d*) niveau=Ring3 pc=0x[0-9a-f]+ sortie=0", ligne)
                verifier(m and m[1] in restants, "Sortie de processus après incident")
                restants.remove(m[1])
        verifier(not restants and collecte and purge is None, "Processus et purge après incident")
        return dict(bps=bps, tx=0, rx=1, octets=octets, etat="annule",
                    empreintes=[f"{x:016x}" for x in session], fragments=None)


def relire(texte, cas):
    nom, famille = cas.rsplit("-", 1)
    verifier(nom in ESSAIS and famille in ("tgp", "alx"), "Profil mixte OEM")
    scenario = ESSAIS[nom]
    verifier(nom != "mix-intercale" or famille == "alx", "Relecture W1C réservée à ALX")
    p = obs.ESSAIS[scenario.temoin]
    selection = [l for l in texte.splitlines() if l.startswith("MIX profil ")]
    verifier(selection == [f"MIX profil cas={cas}"], "Sélection absente, discordante ou répétée")
    premiere = next((l for l in texte.splitlines() if l.startswith(PREFIXES)), None)
    verifier(premiere == selection[0], "Sélection tardive")
    if not scenario.rangs:
        verifier([l for l in texte.splitlines() if l.startswith("MIX ")] == selection,
                 "Capture mixte dans un témoin historique")
        bilan = obs.relire(texte, f"{scenario.temoin}-{famille}")
        bilan["cas"] = cas
        bilan["baux"][0]["captures"] = []
        bilan["baux"][0]["envois"] = bilan["baux"][0]["recus"]
        return bilan
    c = Chronologie(texte, p)
    c.exiger(selection[0])
    pages = 258 + int(famille == "alx")
    bail = obs.ouverture(c, famille, 10, 1, pages, [])
    c.pid = pid = bail["pid"]
    lien = obs.lire_lien(c, famille, 10, pid, 1, 1, obs.TOUTES, c.portal)
    lignes, octets, fragments, session = obs.observations(p, famille)
    flux = iter(lignes)
    for ligne in flux:
        t = ligne[0]
        if not t.sens and t.rang == 1:
            c.exiger("OEM longueur TX refusee avant depot utile=2049")
            c.exiger("NOVA filtre TX refuse rang=1 avant_effet=1")
        if not t.sens and t.rang in scenario.rangs:
            suite = next(flux, None)
            verifier(suite and suite[0].sens and suite[0].source == t.rang, "Réponse du même TX")
            if not c.mixte(ligne, suite, scenario, famille):
                break
        else:
            c.simple(ligne)
    tx, rx = c.comptes[2], c.comptes[5]
    rendu = not scenario.incident
    if rendu:
        verifier(tx == p.fin_tx and rx == tx-6+p.offres, "Flux incomplet")
        verifier(c.comptes == [tx]*3 + [rx]*3, "Dette au retrait")
        verifier(len(c.captures) == len(scenario.rangs) and c.envois == tx+rx-len(c.captures),
                 "Nombre de captures et d'envois du profil")
        c.exiger(f"OBS controle inc=1 files={c.comptes} recoltes={[tx, tx, rx, rx]}")
        c.invalidations(True)
        c.exiger(f"OBS retrait inc=1 tx={tx} rx={rx} purges=2")
        c.portal(8, False, "Rendu")
    reveils = int(c.attente is not None)
    recus = c.envois - int(scenario.incident == "ferme")
    purge = (f"OEM IPC purge pid={pid} attente={str(not rendu).lower()} bits=0 attentes=0 envois={c.envois} "
             f"recus={recus} reveils={reveils} tx={c.sommes[0]:016x} rx={c.sommes[1]:016x}")
    if rendu:
        service = obs.processus(c, pid, bail["client"], lien["mbits"]*1_000_000,
                                p, tx, rx, octets, fragments, session, purge)
    else:
        if scenario.incident == "ferme":
            verifier(c.comptes == [1, 1, 1, 2, 1, 1], "RX encore dû après TX")
            c.exiger(purge)
            purge = None
            rx = 2  # Deux origines RX capturées, une seule soldée.
        else:
            verifier(c.comptes == [1, 0, 0, 1, 1, 1], "TX sans retour attribué")
        service = c.annulation(bail["client"], lien["mbits"]*1_000_000, purge, famille)
    if scenario.incident == "intercale":
        c.exiger(f"OEM intercale RAM pid={pid} rang_tx=1 brut=8000 avant=8000 ajout=10000 "
                 "apres=18000 fins=[1, 1] w1c=ffffffffffffffff residu=ffffffffffffffff terminee=0")
    masque = 0x18000 if famille == "alx" else 0x81
    w1c = c.envois if famille == "alx" else 0
    c.exiger(f"OEM causes RAM pid={pid} tx={tx} rx={rx} masque={masque:x} w1c={w1c}")
    c.exiger(f"OEM collecte pid={pid} resultat=Exit(0) comptes={c.comptes} prises=1")
    retenues = 0 if rendu else pages
    index = "None" if rendu else "Some((6, 86))"
    present = str(not rendu).lower()
    c.exiger(f"OEM bilan pid={pid} unite={bail['unite']} pages={retenues} tables={0 if rendu else 5} "
             f"index={index} contexte={present} route={present} seq={c.rang} voisin=true rendu={str(rendu).lower()}")
    if not rendu:
        c.exiger(f"OEM readmission refusee pid={pid}")
    c.exiger("OEM fin cas=10")
    c.exiger("SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0")
    verifier(next(c.lignes, None) is None, "Événement supplémentaire")
    resultat = dict(**bail, **lien, comptes=c.comptes, service=service, captures=c.captures,
                    empreintes=[f"{x:016x}" for x in c.sommes], recus=recus, envois=c.envois, reveils=reveils,
                    spontanees=c.spontanees, indices=c.indices, attente=c.attente,
                    causes_ram=dict(tx=tx, rx=rx, masque=f"{masque:x}", w1c=w1c),
                    incident=scenario.incident, rendu=rendu, retenues=retenues, invalidations=c.rang)
    return dict(cas=cas, famille=famille, baux=[resultat], invalidations=c.rang)
