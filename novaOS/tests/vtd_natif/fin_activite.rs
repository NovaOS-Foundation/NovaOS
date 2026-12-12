// SPDX-License-Identifier: MIT
//! Observation des files du contrôleur OEM RAM, pour la seule variante privée.
//! Un encours par sens. Aucun accès au matériel, aucune opération sur un lot.
//! Les confirmations de commande et WAIT restent à FileRetrait. Les bornes
//! d'observation ci-dessous sont celles de ses appelants, jamais des substituts
//! aux reçus de la file ou à la décision sérialisée du dépôt.
#[cfg(not(test))]
use super::{Bilan, BorneActive, BorneRetrait, C, Regie, SeqCst, Suivi};
use core::cell::Cell;

#[cfg(test)]
#[allow(dead_code, unused_imports)]
#[path = "../../kernel/src/hardware/physical_dma/port_oem.rs"]
mod port_oem;
#[cfg(test)]
#[allow(dead_code)]
#[path = "../../kernel/src/hardware/physical_dma/suivi_irq.rs"]
mod suivi_irq;
#[cfg(test)]
use port_oem::{acquits::Cible as C, retrait::BorneRetrait};
#[cfg(test)]
use suivi_irq::{Suivi, files::Bilan};

// Un reçu de dépôt n'est ni une observation DMA, ni la prise du crédit.
// Conserver les rangs absolus, y compris au retour d'une case à l'indice zéro.
#[derive(Default, Debug, Eq, PartialEq)]
struct File {
    poses: u64,
    queue: u8,
    fins: u64,
    tete: u8,
    taille: u16,
    captures: u64,
    relues: u64,
    soldes: u64,
}

enum Evenement {
    Pose,
    Fin {
        rang: u64,
        index: u64,
        taille: u16,
        cause: u32,
    },
    Capture(u64),
    Relecture(u64),
    Solde(u64),
}

impl File {
    fn enregistrer(&mut self, evenement: Evenement, bit: u32) -> Option<()> {
        match evenement {
            Evenement::Pose => {
                (self.poses == self.soldes).then_some(())?;
                self.poses = self.poses.checked_add(1)?;
                // Indice de l'anneau matériel représenté, exactement 256 cases.
                self.queue = self.queue.wrapping_add(1);
            }
            Evenement::Fin {
                rang,
                index,
                taille,
                cause,
            } => {
                (rang == self.poses
                    && rang == self.fins.checked_add(1)?
                    && index == u64::from(self.tete)
                    && (60..=1514).contains(&taille)
                    && cause == bit)
                    .then_some(())?;
                self.tete = self.tete.wrapping_add(1);
                self.taille = taille;
                self.fins = rang;
            }
            Evenement::Capture(rang) => {
                (rang == self.fins && rang == self.captures.checked_add(1)?).then_some(())?;
                self.captures = rang;
            }
            Evenement::Relecture(rang) => {
                (rang == self.captures && rang == self.relues.checked_add(1)?).then_some(())?;
                self.relues = rang;
            }
            Evenement::Solde(rang) => {
                (rang == self.relues && rang == self.soldes.checked_add(1)?).then_some(())?;
                self.soldes = rang;
            }
        }
        Some(())
    }

    fn coherente(&self) -> bool {
        self.poses.checked_sub(self.soldes).is_some_and(|d| d <= 1)
            && self.poses >= self.fins
            && self.fins >= self.captures
            && self.captures >= self.relues
            && self.relues >= self.soldes
            && self.poses % 256 == u64::from(self.queue)
            && self.fins % 256 == u64::from(self.tete)
            && if self.fins == 0 {
                self.taille == 0
            } else {
                (60..=1514).contains(&self.taille)
            }
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Phase {
    Neuve,
    Active,
    Extraction,
    Retrait(BorneRetrait),
    Incident,
}

// Traces de réception des causes et de la file du consommateur. Les bits de
// cause ne disent pas combien de fois un même bit a été réaffirmé.
#[derive(Default)]
struct Observations {
    captures: [u64; 2],
    masque_capture: u64,
    w1c: u64,
    consommateur: u64,
    cause: u32,
    disponible: u64,
    attente: u64,
    spontanee: bool,
}

#[derive(Default)]
struct Fermeture {
    revoque: bool,
    masque: bool,
    arme: u64,
    ordres: usize,
    neutralise: bool,
    purges: usize,
    ferme: bool,
    solde: bool,
    range: bool,
}

pub(crate) struct Controle {
    origine: (C, u64, bool),
    // Attache du suivi TX à la création du contrôleur. Aucune opération
    // d'armement, purge ou remise au repos ne peut la recréer.
    debut_tx: Option<(u64, u64)>,
    // Consommation irréversible au premier dépôt TX effectivement exposé.
    jamais_tx: bool,
    files: [File; 2],
    #[cfg(oem_mixte_ram)]
    doubles: u64,
    phase: Cell<Phase>,
}

impl Controle {
    pub(crate) fn neuf(c: C, canal: u64, alx: bool) -> Self {
        Self {
            origine: (c, canal, alx),
            debut_tx: Some((c.incarnation, c.epoque)),
            jamais_tx: true,
            files: Default::default(),
            #[cfg(oem_mixte_ram)]
            doubles: 0,
            phase: Cell::new(Phase::Neuve),
        }
    }

    // Altérations bornées de l'observation du banc, sans nouveau droit.
    pub(crate) fn perdre_origine_tx(&mut self) {
        self.debut_tx = None;
    }
    pub(crate) fn decaler_identite(&mut self) {
        self.origine.0.incarnation ^= 1;
    }
    pub(crate) fn decaler_pose(&mut self, rx: bool) {
        let f = &mut self.files[usize::from(rx)];
        f.queue = f.queue.wrapping_add(1);
    }

    pub(crate) fn volumes(&self) -> [u64; 6] {
        let [a, b] = &self.files;
        [a.poses, a.fins, a.soldes, b.poses, b.fins, b.soldes]
    }
    pub(crate) fn recoltes(&self) -> [u64; 4] {
        let [a, b] = &self.files;
        [a.captures, a.relues, b.captures, b.relues]
    }

    fn exiger(&self, valide: bool) -> Option<()> {
        if !valide {
            self.phase.set(Phase::Incident);
        }
        (self.phase.get() != Phase::Incident).then_some(())
    }
    fn rattacher(&self, c: C, canal: u64, alx: bool) -> Option<()> {
        self.exiger(
            self.origine == (c, canal, alx)
                && self.debut_tx == Some((c.incarnation, c.epoque))
                && self.jamais_tx == (self.files[0].poses == 0)
                && self.files.iter().all(File::coherente),
        )
    }
    fn debut(&self) -> Option<()> {
        self.exiger(
            self.phase.get() == Phase::Neuve && self.files.iter().all(|f| f == &File::default()),
        )?;
        self.phase.set(Phase::Active);
        Some(())
    }
    fn bits(&self) -> [u32; 2] {
        if self.origine.2 {
            [0x8000, 0x10000]
        } else {
            [1, 0x80]
        }
    }

    fn noter(&mut self, rx: bool, evenement: Evenement) -> Option<()> {
        self.exiger(self.phase.get() == Phase::Active)?;
        let i = usize::from(rx);
        let bit = self.bits()[i];
        if !rx && matches!(evenement, Evenement::Pose) {
            self.jamais_tx = false;
        }
        let valide = self.files[i].enregistrer(evenement, bit).is_some();
        self.exiger(valide)
    }

    // Le journal n'est lu que pour comparaison. Aucun événement du
    // contrôleur ne peut être reconstruit à partir de ses compteurs.
    fn rapprocher(&self, b: Bilan) -> Option<()> {
        self.exiger(
            self.files
                .iter()
                .zip([b.tx, b.rx])
                .all(|(f, c)| (f.poses, f.relues, f.soldes) == (c.depots, c.termines, c.soldes)),
        )
    }

    fn captures(&self) -> Option<u64> {
        let [tx, rx] = &self.files;
        let n = tx.captures.checked_add(rx.captures)?;
        #[cfg(oem_mixte_ram)]
        let n = {
            (self.doubles <= tx.captures.min(rx.captures)).then_some(())?;
            n.checked_sub(self.doubles)?
        };
        Some(n)
    }

    fn verifier(&self, o: &Observations, s: &Suivi) -> Option<()> {
        let [tx, rx] = &self.files;
        let [a, b] = self.bits();
        let cause = u32::from(tx.fins > tx.captures) * a | u32::from(rx.fins > rx.captures) * b;
        let Some(n) = self.captures() else {
            return self.exiger(false);
        };
        self.exiger(
            o.cause == cause
                && o.captures == [tx.captures, rx.captures]
                && o.masque_capture == if n == 0 { 0 } else { u64::from(a | b) }
                && o.w1c == if self.origine.2 { n } else { 0 }
                && o.consommateur
                    == if self.origine.2 {
                        u64::from(tx.tete)
                    } else {
                        0
                    }
                && s.nombre() == n
                && !s.incident(),
        )
    }

    fn sans_tx(&self, o: &Observations) -> Option<()> {
        self.exiger(
            self.jamais_tx
                && self.debut_tx.is_some()
                && self.files[0] == File::default()
                && o.captures[0] == 0
                && o.consommateur == 0
                && o.cause & self.bits()[0] == 0,
        )
    }

    fn repos(&self, o: &Observations, s: &Suivi) -> Option<[u64; 6]> {
        self.verifier(o, s)?;
        self.exiger(
            self.files[1].soldes > 0
                && self
                    .files
                    .iter()
                    .all(|f| f.poses == f.soldes && f.coherente())
                && o.cause == 0
                && o.disponible == 0
                && o.attente == 0
                && !o.spontanee,
        )?;
        if self.files[0].poses == 0 {
            self.sans_tx(o)?;
        }
        Some(self.volumes())
    }

    // Deux passages Entree, avant extraction du Port puis dans terminer.
    // Les ordres sont précédés de leur borne, les deux purges en sont suivies.
    // Iec et DmaApres sont inaccessibles si une invalidation n'est pas confirmée.
    fn franchir(&self, e: BorneRetrait, f: &Fermeture, s: &Suivi) -> Option<()> {
        use BorneRetrait::*;
        let total = if self.origine.2 { 4 } else { 3 };
        let suite = match self.phase.replace(Phase::Incident) {
            Phase::Active if e == Entree => Phase::Extraction,
            Phase::Extraction if e == Entree => Phase::Retrait(Entree),
            Phase::Retrait(precedent) => {
                let attendu = match precedent {
                    Entree => Revocation,
                    Revocation => Masque,
                    Masque => Arret(0),
                    Arret(i) if i + 1 < total => Arret(i + 1),
                    Arret(_) => Repos,
                    Repos => Drainage,
                    Drainage => PurgeAvant,
                    PurgeAvant => Iec,
                    Iec => PurgeApres,
                    PurgeApres => DmaAvant,
                    DmaAvant => DmaApres,
                    DmaApres => Sources,
                    Sources => Prets,
                    Prets => AvantRetour,
                    AvantRetour => RetourPort,
                    RetourPort => Rendre,
                    Rendre => return None,
                };
                (attendu == e).then_some(())?;
                Phase::Retrait(e)
            }
            _ => return None,
        };
        let n = self.captures()?;
        let irq = match e {
            Entree | Revocation => s.ouvert() && s.nombre() == n,
            Prets | AvantRetour | RetourPort | Rendre => s.scelle_avec(n),
            _ => s.gele_avec(n),
        };
        let ordres = match e {
            Entree | Revocation | Masque => 0,
            Arret(i) => i,
            _ => total,
        };
        let purges = match e {
            Entree | Revocation | Masque | Arret(_) | Repos | Drainage => 0,
            PurgeAvant | Iec => 1,
            _ => 2,
        };
        (irq && f.ordres == ordres
            && f.purges == purges
            && f.revoque == (e != Entree)
            && f.masque == !matches!(e, Entree | Revocation)
            && f.arme == u64::from(matches!(e, Entree | Revocation | Masque))
            && f.neutralise == !matches!(e, Entree | Revocation | Masque | Arret(_) | Repos)
            && f.ferme == matches!(e, Sources | Prets | AvantRetour | RetourPort | Rendre)
            && f.solde == matches!(e, Prets | AvantRetour | RetourPort | Rendre)
            && f.range == (e == Rendre))
            .then_some(())?;
        self.phase.set(suite);
        Some(())
    }
}

#[cfg(not(test))]
impl Regie {
    fn controle_actif(&self) -> Option<&Controle> {
        self.fin_active
            .rattacher(self.etat.c, self.etat.canal, self.alx)?;
        Some(&self.fin_active)
    }

    fn brut_actif(&self) -> Observations {
        let o = &self.etat.observations;
        Observations {
            captures: o.captures.each_ref().map(|n| n.load(SeqCst)),
            masque_capture: o.masque_cause.load(SeqCst),
            w1c: o.w1c.load(SeqCst),
            consommateur: o.consommateur(),
            cause: self.cause.get(),
            disponible: o.disponible(),
            attente: o.sans_trame.load(SeqCst),
            spontanee: self.spontanee,
        }
    }

    pub(super) fn origine_active(&self) -> Option<()> {
        self.controle_actif()?.debut()
    }

    fn evenement_actif(&mut self, rx: bool, e: Evenement) -> Option<()> {
        self.controle_actif()?;
        self.fin_active.noter(rx, e)
    }
    pub(super) fn depot_actif(&mut self, rx: bool) -> Option<()> {
        self.evenement_actif(rx, Evenement::Pose)
    }
    pub(super) fn fin_carte(&mut self, rx: bool, rang: u64, index: u64, taille: u16, ancien: u32) -> Option<()> {
        // Aucun bit effacé ni réaffirmé pour faire apparaître une seconde fin.
        let brut = self.cause.get();
        (ancien & brut == ancien).then_some(())?;
        self.evenement_actif(
            rx,
            Evenement::Fin {
                rang,
                index,
                taille,
                cause: brut ^ ancien,
            },
        )
    }
    pub(super) fn capture_active(&mut self, rx: bool, rang: u64) -> Option<()> {
        self.evenement_actif(rx, Evenement::Capture(rang))
    }
    #[cfg(oem_mixte_ram)]
    pub(super) fn captures_liees(&mut self, tx: u64, rx: u64) -> Option<()> {
        self.capture_active(false, tx)?;
        self.capture_active(true, rx)?;
        self.fin_active.doubles = self.fin_active.doubles.checked_add(1)?;
        Some(())
    }
    pub(super) fn recolte_active(&mut self, rx: bool, rang: u64, solde: bool) -> Option<()> {
        self.evenement_actif(
            rx,
            if solde {
                Evenement::Solde(rang)
            } else {
                Evenement::Relecture(rang)
            },
        )
    }

    pub(super) fn sans_tx_actif(&self) -> Option<()> {
        self.controle_actif()?.sans_tx(&self.brut_actif())
    }

    pub(super) fn constat_actif(&self) -> Option<[u64; 6]> {
        self.controle_actif()?
            .repos(&self.brut_actif(), &self.suivi)
    }

    pub(super) fn concordance_active(&self, b: Bilan) -> Option<()> {
        self.constat_actif()?;
        self.fin_active.rapprocher(b)
    }

    pub(super) fn borne_active(&self, etape: BorneActive, b: Bilan) -> Option<()> {
        use BorneRetrait::{Rendre, RetourPort};
        let controle = self.controle_actif()?;
        controle.rapprocher(b)?;
        let o = self.brut_actif();
        // Contrôler le masque de la même fenêtre RAM, sans nouvelle lecture
        // destructive d'ICR. Après restitution locale seules restent les
        // observations épinglées. Ni le PHY ni le Port ne sont repris.
        if !matches!(etape, BorneActive::Fin(RetourPort | Rendre)) {
            let [tx, rx] = controle.bits();
            let attendu = if self.masque || etape == BorneActive::Droit {
                0
            } else {
                tx | rx
            };
            controle.exiger(self.fenetre.mot(if self.alx { 0x1604 } else { 0xd0 }) == attendu)?;
        }
        match etape {
            BorneActive::Droit | BorneActive::Suivi => {
                let attendu = if etape == BorneActive::Droit {
                    Phase::Neuve
                } else {
                    Phase::Active
                };
                controle.exiger(controle.phase.get() == attendu && self.suivi.ouvert())?;
                controle.verifier(&o, &self.suivi)
            }
            BorneActive::Fin(e) => {
                controle.repos(&o, &self.suivi)?;
                let f = Fermeture {
                    revoque: self.revoque,
                    masque: self.masque,
                    arme: self.etat.observations.arme.load(SeqCst),
                    ordres: self.ordres,
                    neutralise: self.neutralise,
                    purges: self.purges,
                    ferme: self.ferme,
                    solde: self.solde,
                    range: self.range,
                };
                controle.franchir(e, &f, &self.suivi)
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use BorneRetrait::*;
    use suivi_irq::files::{Action, Journal, Sens};

    #[cfg(oem_mixte_ram)]
    #[test]
    fn deux_fins_un_seul_traitement_retrait_ou_veto() {
        for alx in [false, true] {
            for anomalie in 0..4 {
                let mut cas = Cas::neuf(alx);
                cas.avancer(true, 1, 5);
                cas.avancer(false, 1, 2);
                cas.avancer(true, 2, 2);
                for (i, rang) in [(0, 1), (1, 2)] {
                    cas.controle.noter(i == 1, Evenement::Capture(rang)).unwrap();
                    cas.o.captures[i] += 1;
                }
                cas.o.cause = 0;
                cas.o.w1c += u64::from(alx);
                cas.irq.signaler(true);
                cas.controle.doubles = 1;
                for (rx, rang) in [(alx, 1 + u64::from(alx)), (!alx, 2 - u64::from(alx))] {
                    if anomalie == 1 && rx != alx { break; }
                    let sens = || if rx { Sens::Rx } else { Sens::Tx };
                    let j = (rang - 1) as u8;
                    cas.journal.noter(&cas.c, sens(), Action::Completer, rang, j).unwrap();
                    cas.controle.noter(rx, Evenement::Relecture(rang)).unwrap();
                    cas.journal.noter(&cas.c, sens(), Action::Solder, rang, j).unwrap();
                    cas.controle.noter(rx, Evenement::Solde(rang)).unwrap();
                }
                if anomalie == 2 { cas.irq.signaler(true); }
                if anomalie == 3 { cas.o.w1c += 1; }
                if anomalie == 0 {
                    assert_eq!(cas.rapprocher(), Some([1, 1, 1, 2, 2, 2]));
                    cas.retrait(None, |_, _| {}).unwrap();
                } else {
                    assert!(cas.rapprocher().is_none());
                }
            }
        }
    }

    struct Cas {
        c: C,
        controle: Controle,
        irq: Suivi,
        journal: Journal<C>,
        o: Observations,
    }
    impl Cas {
        fn neuf(alx: bool) -> Self {
            let c = C {
                boot: [5; 16],
                titulaire: 7,
                incarnation: 19,
                epoque: 27,
                unite: 4096,
                segment: 0,
                sid: 8,
                pci: if alx {
                    (0xe0a11969, 0x02000010)
                } else {
                    (0x15fc8086, 0x02000020)
                },
                did: 1,
                index: 6,
                vecteur: 97,
                service: [2, 3, 4, 5],
            };
            let controle = Controle::neuf(c, 9, alx);
            let irq = Suivi::neuf();
            assert!(irq.ouvrir_pour_prise());
            controle.debut().unwrap();
            Self {
                c,
                controle,
                irq,
                journal: Journal::neuf(c),
                o: Observations::default(),
            }
        }
        fn rapprocher(&self) -> Option<[u64; 6]> {
            self.controle
                .rattacher(self.c, 9, self.c.pci.0 == 0xe0a11969)?;
            self.controle.rapprocher(self.journal.comptes())?;
            self.controle.repos(&self.o, &self.irq)
        }

        // Les deux producteurs s'avancent par événements, jamais par
        // recopie du bilan terminal. Une étape inachevée garde sa dette.
        fn avancer(&mut self, rx: bool, rang: u64, etapes: usize) {
            let i = usize::from(rx);
            let sens = || if rx { Sens::Rx } else { Sens::Tx };
            let alx = self.c.pci.0 == 0xe0a11969;
            let index = (rang - 1) % 256;
            self.journal
                .noter(&self.c, sens(), Action::Deposer, rang, index as u8)
                .unwrap();
            self.controle.noter(rx, Evenement::Pose).unwrap();
            if etapes == 1 {
                return;
            }
            self.o.cause = match (alx, rx) {
                (false, false) => 1,
                (false, true) => 128,
                (true, false) => 32768,
                (true, true) => 65536,
            };
            if alx && !rx {
                self.o.consommateur = rang % 256;
            }
            self.controle
                .noter(
                    rx,
                    Evenement::Fin {
                        rang,
                        index,
                        taille: 1514,
                        cause: self.o.cause,
                    },
                )
                .unwrap();
            if etapes == 2 {
                return;
            }
            self.o.cause = 0;
            self.o.captures[i] += 1;
            self.o.masque_capture = if alx { 98304 } else { 129 };
            self.o.w1c += u64::from(alx);
            self.controle.noter(rx, Evenement::Capture(rang)).unwrap();
            self.irq.signaler(true);
            if etapes == 3 {
                return;
            }
            self.journal
                .noter(&self.c, sens(), Action::Completer, rang, index as u8)
                .unwrap();
            self.controle.noter(rx, Evenement::Relecture(rang)).unwrap();
            if etapes == 4 {
                return;
            }
            self.journal
                .noter(&self.c, sens(), Action::Solder, rang, index as u8)
                .unwrap();
            self.controle.noter(rx, Evenement::Solde(rang)).unwrap();
        }

        // La suite n'exécute ni terminaison matérielle ni geste de rendu.
        // On vérifie les obligations du témoin à chaque borne du terminateur.
        fn retrait(
            &self,
            omise: Option<BorneRetrait>,
            alterer: impl Fn(BorneRetrait, &mut Fermeture),
        ) -> Option<()> {
            let mut f = Fermeture {
                arme: 1,
                ..Default::default()
            };
            let ordres = if self.c.pci.0 == 0xe0a11969 { 4 } else { 3 };
            let etapes = [Entree, Entree, Revocation, Masque]
                .into_iter()
                .chain((0..ordres).map(Arret))
                .chain([
                    Repos,
                    Drainage,
                    PurgeAvant,
                    Iec,
                    PurgeApres,
                    DmaAvant,
                    DmaApres,
                    Sources,
                    Prets,
                    AvantRetour,
                    RetourPort,
                    Rendre,
                ]);
            for e in etapes {
                match e {
                    Revocation => f.revoque = true,
                    Masque => {
                        f.masque = true;
                        self.irq.geler().then_some(())?;
                    }
                    Arret(_) => f.arme = 0,
                    Drainage => f.neutralise = true,
                    PurgeAvant | PurgeApres => f.purges += 1,
                    Sources => f.ferme = true,
                    Prets => {
                        self.irq.sceller().then_some(())?;
                        f.solde = true;
                    }
                    Rendre => f.range = true,
                    _ => {}
                }
                alterer(e, &mut f);
                self.rapprocher()?;
                if Some(e) != omise {
                    self.controle.franchir(e, &f, &self.irq)?;
                }
                if matches!(e, Arret(_)) {
                    f.ordres += 1;
                }
            }
            (self.controle.phase.get() == Phase::Retrait(Rendre)).then_some(())
        }
    }

    #[test]
    fn rx_autonome_et_retours_independants() {
        for alx in [true, false] {
            for (tx, rx) in [(0, 1), (1, 2), (255, 256), (256, 257), (513, 514)] {
                let mut cas = Cas::neuf(alx);
                for n in 1..=rx {
                    cas.avancer(true, n, 5);
                    if n <= tx {
                        cas.avancer(false, n, 5);
                    }
                }
                assert_eq!(cas.rapprocher(), Some([tx, tx, tx, rx, rx, rx]));
                assert_eq!(cas.controle.recoltes(), [tx, tx, rx, rx]);
                cas.retrait(None, |_, _| {}).unwrap();
                assert!(
                    cas.controle
                        .franchir(Rendre, &Fermeture::default(), &cas.irq)
                        .is_none()
                );
            }
        }
    }

    #[test]
    fn le_premier_tx_interdit_definitivement_le_retrait_rx_seul() {
        for alx in [true, false] {
            let mut cas = Cas::neuf(alx);
            cas.avancer(true, 1, 5);
            cas.controle.sans_tx(&cas.o).unwrap();
            cas.avancer(false, 1, 5);
            cas.rapprocher().unwrap();
            // Même une remise artificielle à zéro des curseurs et compteurs
            // du contrôleur ne rétablit pas le témoin de non-soumission.
            cas.controle.files[0] = File::default();
            cas.o.captures[0] = 0;
            cas.o.consommateur = 0;
            assert!(cas.controle.sans_tx(&cas.o).is_none());
        }
    }

    #[test]
    fn irq_ou_perte_du_scellement_a_la_fin() {
        for alx in [true, false] {
            for borne in [
                Drainage, PurgeAvant, Iec, PurgeApres, DmaApres, RetourPort, Rendre,
            ] {
                let mut cas = Cas::neuf(alx);
                cas.avancer(true, 1, 5);
                assert!(
                    cas.retrait(None, |e, _| if e == borne {
                        cas.irq.signaler(true);
                    })
                    .is_none()
                );
            }
            let mut cas = Cas::neuf(alx);
            cas.avancer(true, 1, 5);
            assert!(
                cas.retrait(None, |e, _| if e == Rendre {
                    // Le compteur n'a pas changé, mais le mot est de nouveau gelé.
                    assert!(cas.irq.ouvrir() && cas.irq.geler());
                })
                .is_none()
            );
        }
    }

    #[test]
    fn attente_rx_entre_pose_et_dma() {
        let mut cas = Cas::neuf(true);
        cas.avancer(true, 1, 1);
        cas.o.attente = 1;
        cas.controle.verifier(&cas.o, &cas.irq).unwrap();
        cas.controle.rapprocher(cas.journal.comptes()).unwrap();
        assert_eq!(cas.controle.volumes(), [0, 0, 0, 1, 0, 0]);
        cas.avancer(false, 1, 5);
        assert_eq!(cas.controle.volumes(), [1, 1, 1, 1, 0, 0]);
        assert!(cas.rapprocher().is_none());
        // La suppression de l'attente n'est jamais un retour du prêt.
        cas.o.attente = 0;
        assert!(cas.rapprocher().is_none());
    }

    #[test]
    fn historique_manquant_meme_apres_solde() {
        for alx in [true, false] {
            for tx in [false, true] {
                for faute in 0..12 {
                    let mut cas = Cas::neuf(alx);
                    if tx {
                        cas.avancer(false, 1, 5);
                    }
                    cas.avancer(true, 1, 5);
                    match faute {
                        0 => cas.controle.perdre_origine_tx(),
                        1 => cas.controle.decaler_identite(),
                        2 => cas.controle.decaler_pose(tx),
                        3 => cas.o.cause = 128,
                        4 => cas.o.attente = 2,
                        5 => cas.o.spontanee = true,
                        6 => cas.o.disponible = 1,
                        7 => cas.o.consommateur += 1,
                        8 => cas.o.captures[0] += 1,
                        9 => cas.o.w1c += 1,
                        10 => cas.o.masque_capture ^= 1,
                        _ => cas.irq.signaler(true),
                    }
                    assert!(cas.rapprocher().is_none(), "faute {faute}");
                    if faute == 1 {
                        cas.controle.decaler_identite();
                        assert!(cas.rapprocher().is_none());
                    }
                }
            }
        }
    }
    #[test]
    fn pas_de_rendu_inactif_tx_seul_ou_sur_dette() {
        for alx in [true, false] {
            for rx in [true, false] {
                for etapes in 0..5 {
                    let mut cas = Cas::neuf(alx);
                    if !rx && etapes != 0 {
                        cas.avancer(true, 1, 5);
                    }
                    if etapes != 0 {
                        cas.avancer(rx, 1, etapes);
                    }
                    assert!(cas.rapprocher().is_none());
                }
            }
            let mut cas = Cas::neuf(alx);
            cas.avancer(false, 1, 5);
            assert!(cas.rapprocher().is_none());
        }
    }

    #[test]
    fn rang_sens_et_journal() {
        let mut cas = Cas::neuf(false);
        cas.avancer(true, 1, 5);
        let mut b = cas.journal.comptes();
        b.rx.soldes = 0;
        assert!(cas.controle.rapprocher(b).is_none());
        for evenement in [
            Evenement::Capture(1),
            Evenement::Solde(1),
            Evenement::Fin {
                rang: 2,
                index: 0,
                taille: 64,
                cause: 128,
            },
            Evenement::Fin {
                rang: 1,
                index: 1,
                taille: 64,
                cause: 128,
            },
            Evenement::Fin {
                rang: 1,
                index: 0,
                taille: 64,
                cause: 1,
            },
            Evenement::Fin {
                rang: 1,
                index: 0,
                taille: 1515,
                cause: 128,
            },
            Evenement::Pose,
        ] {
            let mut cas = Cas::neuf(false);
            cas.avancer(true, 1, 1);
            assert!(cas.controle.noter(true, evenement).is_none());
        }
        let mut file = File {
            poses: u64::MAX,
            soldes: u64::MAX,
            ..Default::default()
        };
        assert!(file.enregistrer(Evenement::Pose, 1).is_none());
    }

    #[test]
    fn etape_omise_ou_constat_incomplet() {
        for alx in [true, false] {
            for borne in [
                Entree,
                Revocation,
                Masque,
                Arret(1),
                Repos,
                Drainage,
                PurgeAvant,
                Iec,
                PurgeApres,
                DmaAvant,
                DmaApres,
                Sources,
                Prets,
                AvantRetour,
                RetourPort,
                Rendre,
            ] {
                let mut cas = Cas::neuf(alx);
                cas.avancer(true, 1, 5);
                assert!(cas.retrait(Some(borne), |_, _| {}).is_none(), "{borne:?}");
            }
            for faute in [
                Revocation, Masque, Repos, Drainage, PurgeApres, Sources, Prets, Rendre,
            ] {
                let mut cas = Cas::neuf(alx);
                cas.avancer(true, 1, 5);
                assert!(
                    cas.retrait(None, |e, f| if e == faute {
                        match e {
                            Revocation => f.revoque = false,
                            Masque => f.masque = false,
                            Repos => f.arme = 1,
                            Drainage => f.neutralise = false,
                            PurgeApres => f.purges = 1,
                            Sources => f.ferme = false,
                            Prets => f.solde = false,
                            Rendre => f.range = false,
                            _ => unreachable!(),
                        }
                    })
                    .is_none()
                );
            }
        }
    }
}
