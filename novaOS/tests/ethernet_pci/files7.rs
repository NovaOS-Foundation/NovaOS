// SPDX-License-Identifier: MIT
//! Producteur RAM du gestionnaire. Rien ici ne fournit une garde Live.
use super::*;
use crate::suivi_irq::files::{Action::*, Bilan, Journal, Sens::*};
use std::collections::BTreeMap;

pub(super) struct Observation {
    cible: qi::Cible,
    journal: Journal<qi::Cible>,
    // Dernière valeur attendue de chaque emplacement, écrite uniquement
    // lors d'une transition validée. Les mêmes indices reviennent à chaque tour.
    mots: BTreeMap<u64, Vec<u8>>,
    // Dernier dépôt par case logique, distinct des octets (un RRD consommé
    // et un RRD vierge peuvent être identiques). Les deux tables RX ALX
    // appartiennent à la même offre dans cette géométrie.
    depots: [[u64; 256]; 2],
    origine: bool,
    rang: u64,
    causes: u64,
    sondages: u64,
    notifications: u64,
    livraison: u64,
    pub(super) lectures: usize,
    pub(super) anciens: usize,
    pression: u64,
}
impl Observation {
    pub(super) fn neuve(cible: qi::Cible) -> Self {
        Self {
            cible,
            journal: Journal::neuf(cible),
            mots: BTreeMap::new(),
            depots: [[0; 256]; 2],
            origine: false,
            rang: 0,
            causes: 0,
            sondages: 0,
            notifications: 0,
            livraison: 0,
            lectures: 0,
            anciens: 0,
            pression: 0,
        }
    }
    fn intel(&self) -> bool {
        self.cible.pci.0 == 0x15fc8086
    }
    // Aucune inférence à partir du silence. Origine exclusive avant BME,
    // pages vérifiées, sonnettes de configuration distinguées des dépôts.
    pub(super) fn initialiser(&mut self, b: &Bus, nic: &Nic) -> Option<()> {
        if self.origine
            || !self.mots.is_empty()
            || b.bme
            || b.en_vol != 0
            || b.rang_anneaux()? != 0
            || !nic.bases_valides()
            || nic.cause != 0
            || nic.acquits != 0
        {
            return None;
        }
        self.curseurs(nic, 0, 0, 0)?;
        for (base, pas) in [
            (0x1000, 16usize),
            (0x2000, if self.intel() { 16 } else { 8 }),
            (0x3000, 16),
        ] {
            if base == 0x3000 && self.intel() {
                continue;
            }
            for i in 0..256u64 {
                let a = base + i * pas as u64;
                let v = b.copie(a, pas);
                if v != vec![0; pas] || self.mots.insert(a, v).is_some() {
                    return None;
                }
            }
        }
        self.origine = true;
        Some(())
    }
    fn curseurs(&self, nic: &Nic, tx: u64, rx: u64, offres: u64) -> Option<()> {
        let intel = self.intel();
        let publication = |n: u64, dernier: bool| -> Option<(u64, Option<u32>)> {
            let compteur = n.checked_add(u64::from(intel))?;
            let index = if dernier && n != 0 { n - 1 } else { n };
            Some((compteur, (compteur != 0).then_some(u32::from(index as u8))))
        };
        (nic.intel == intel
            && nic.files_observees()?
                == (
                    [tx, rx],
                    [tx as u8, rx as u8],
                    [publication(tx, false)?, publication(offres, intel)?],
                ))
            .then_some(())
    }
    // Vérifier chaque mutation, y compris si une écriture parasite a ensuite
    // été effacée. Une lacune dans le journal borné est terminale.
    fn mutation(&mut self, b: &Bus, a: u64, v: &[u8]) -> Option<()> {
        let n = self.rang.checked_add(1)?;
        (self.origine && b.mutation(n)? == (a, v) && b.rang_anneaux()? == n).then_some(())?;
        self.rang = n;
        Some(())
    }
    fn mot(&mut self, b: &Bus, a: u64, attendu: &[u8]) -> Option<()> {
        self.mutation(b, a, attendu)?;
        (b.copie(a, attendu.len()) == attendu).then_some(())?;
        self.mots.get_mut(&a)?.copy_from_slice(attendu);
        Some(())
    }
    pub(super) fn emis(&mut self, b: &Bus, i: u8) -> Option<()> {
        if self.intel() {
            let a = 0x1000 + 16 * u64::from(i);
            self.mutation(b, a + 12, &[1])?;
            let d = self.mots.get_mut(&a)?;
            d[12] = 1;
            (b.copie(a, 16) == *d).then_some(())?;
        }
        Some(())
    }
    pub(super) fn tx(&mut self, b: &Bus, n: u64, i: u8) -> Option<()> {
        let j = u64::from(i);
        let mut d = [0u8; 16];
        let a = (0x100000 + 2048 * j).to_le_bytes();
        let taille = 1514u16.to_le_bytes();
        if self.intel() {
            d[..8].copy_from_slice(&a);
            d[8..10].copy_from_slice(&taille);
            d[11] = 11
        } else {
            d[..2].copy_from_slice(&taille);
            d[7] = 128;
            d[8..].copy_from_slice(&a)
        }
        self.mot(b, 0x1000 + 16 * j, &d)?;
        (self.journal.place(&self.cible, Tx)? == n).then_some(())?;
        self.journal.noter(&self.cible, Tx, Deposer, n, i)?;
        self.depots[0][usize::from(i)] = n;
        Some(())
    }
    pub(super) fn rx(&mut self, b: &Bus, n: u64, i: u8) -> Option<()> {
        let j = u64::from(i);
        let mut d = [0u8; 16];
        d[..8].copy_from_slice(&(0x200000 + 2048 * j).to_le_bytes());
        let pas = if self.intel() {
            16
        } else {
            let a = 0x3000 + 16 * j;
            (self.mots.get(&a)? == &[0; 16] && b.copie(a, 16) == [0; 16]).then_some(())?;
            8
        };
        self.mot(b, 0x2000 + pas * j, &d[..pas as usize])?;
        (self.journal.place(&self.cible, Rx)? == n).then_some(())?;
        self.journal.noter(&self.cible, Rx, Deposer, n, i)?;
        self.depots[1][usize::from(i)] = n;
        Some(())
    }
    pub(super) fn plein(&mut self) -> Option<()> {
        let avant = self.journal.comptes();
        (self.journal.place(&self.cible, Tx).is_none()
            && self.journal.place(&self.cible, Rx).is_none()
            && self.journal.comptes() == avant)
            .then_some(())?;
        self.pression = self.pression.checked_add(1)?;
        Some(())
    }
    pub(super) fn cause(
        &mut self,
        n: u64,
        mac: u32,
        notification: bool,
        tx: bool,
        rx: bool,
    ) -> Option<()> {
        let (t, r, l) = if self.intel() {
            (1, 0x80, 4)
        } else {
            (0x8000, 0x10000, 0x1000)
        };
        let attendu =
            (if tx { t } else { 0 }) | (if rx { r } else { 0 }) | (if n == 1 { l } else { 0 });
        ((tx || rx)
            && mac == attendu
            && notification == (!self.intel() && n == 1)
            && self.causes.checked_add(1)? == n)
            .then_some(())?;
        self.causes = n;
        if notification {
            self.notifications = self.notifications.checked_add(1)?
        } else {
            self.sondages = self.sondages.checked_add(1)?
        }
        Some(())
    }
    // Les deux compteurs absolus viennent des écritures de la NIC RAM.
    // Les bits DD, le RRD et le consommateur seuls ne donnent pas le tour.
    pub(super) fn constater(
        &mut self,
        b: &Bus,
        nic: &Nic,
        n: u64,
        i: u8,
        panne: Panne,
        ancien: Option<qi::Cible>,
    ) -> Option<()> {
        let v = self.etat();
        let tx = v.tx.depots != v.tx.soldes;
        let rx = v.rx.depots != v.rx.soldes;
        self.curseurs(nic, v.tx.depots, v.rx.depots, v.rx.depots)?;
        (self.causes == n && nic.cause == 0 && u64::try_from(nic.acquits).ok()? == n)
            .then_some(())?;
        let off = 16 * u64::from(i);
        if rx {
            if self.intel() {
                let mut r = [0u8; 16];
                r[8] = 3;
                r[12..14].copy_from_slice(&1514u16.to_le_bytes());
                self.mot(b, 0x2000 + off, &r)?;
            } else {
                let mut r = [0u8; 16];
                r[2..4].copy_from_slice(&(u16::from(i) * 16 + 1).to_le_bytes());
                r[12..14].copy_from_slice(&1518u16.to_le_bytes());
                r[15] = 128;
                self.mot(b, 0x3000 + off, &r)?;
            }
        }
        if panne == Panne::AncienneFin {
            let k = ancien?;
            let avant = self.etat();
            assert!(k.incarnation != self.cible.incarnation && k.epoque != self.cible.epoque);
            assert!(self.journal.noter(&k, Tx, Completer, n, i).is_none());
            self.anciens += 1;
            assert_eq!(avant, self.etat());
            // La seule fin présentée est périmée. Rien ne solde le nouveau dépôt.
            return None;
        }
        if n == 257 {
            if let Some(k) = ancien {
                let v = self.journal.comptes();
                (k.incarnation != self.cible.incarnation
                    && k.epoque != self.cible.epoque
                    && self.journal.noter(&k, Tx, Completer, n, i).is_none()
                    && self.journal.noter(&k, Rx, Completer, n, i).is_none()
                    && self.journal.comptes() == v)
                    .then_some(())?;
                self.anciens += 2;
            }
        }
        if tx {
            self.journal.noter(
                &self.cible,
                Tx,
                Completer,
                if panne == Panne::TourTx && n == 257 {
                    1
                } else {
                    n
                },
                i,
            )?;
        }
        if rx {
            self.journal.noter(
                &self.cible,
                Rx,
                Completer,
                if panne == Panne::TourRx && n == 257 {
                    1
                } else {
                    n
                },
                i,
            )?;
        }
        if panne == Panne::DoubleFin && n == 257 {
            self.journal.noter(&self.cible, Tx, Completer, n, i)?;
        }
        Some(())
    }
    pub(super) fn solder(&mut self, b: &mut Bus, n: u64, i: u8) -> Option<()> {
        let v = self.etat();
        if v.tx.termines != v.tx.soldes {
            self.journal.noter(&self.cible, Tx, Solder, n, i)?;
        }
        if v.rx.termines == v.rx.soldes {
            return Some(());
        }
        if !self.intel() {
            // Consommer le RRD avant une autre offre du même index. Ne jamais
            // effacer un retour inconnu pour obtenir une apparence de repos.
            let a = 0x3000 + 16 * u64::from(i);
            (self.mots.get(&a)? == &b.copie(a, 16)).then_some(())?;
            b.cpu(a, &[0; 16]);
            self.mot(b, a, &[0; 16])?;
        }
        self.journal.noter(&self.cible, Rx, Solder, n, i)?;
        self.livraison = self.livraison.checked_add(1)?;
        Some(())
    }
    // Chaque solde est un préfixe contigu. Recalculer le dernier tour
    // admissible de chaque case sans enrouler le rang absolu.
    fn inventaire(&self) -> Option<[usize; 4]> {
        let v = self.etat();
        let mut etats = [0; 4]; // vierges, engagées, terminées non soldées, soldées
        for (rangs, compte) in self.depots.iter().zip([v.tx, v.rx]) {
            if compte.soldes > compte.termines || compte.termines > compte.depots {
                return None;
            }
            for (i, &n) in rangs.iter().enumerate() {
                let premier = i as u64 + 1;
                let attendu = if premier > compte.depots {
                    0
                } else {
                    compte.depots - (compte.depots - premier) % 256
                };
                if n != attendu {
                    return None;
                }
                let etat = if n == 0 {
                    0
                } else if n > compte.termines {
                    1
                } else if n > compte.soldes {
                    2
                } else {
                    3
                };
                etats[etat] += 1;
            }
        }
        Some(etats)
    }
    pub(super) fn bilan(
        &mut self,
        k: qi::Cible,
        b: &Bus,
        nic: &Nic,
        s: Solde,
    ) -> Option<ConstatFiles> {
        self.lectures += 1;
        let (fins, _, _) = nic.files_observees()?;
        let [tx, rx] = fins;
        let offres = s.produit;
        self.curseurs(nic, tx, rx, offres)?;
        if k != self.cible
            || b.bme
            || b.en_vol != 0
            || nic.cause != 0
            || nic.intel != self.intel()
            || !self.origine
            || b.rang_anneaux()? != self.rang
            || s.autres != 0
            || s.consomme != rx
            // Le banc sérialise chaque sens, avec un préfixe de paires
            // puis éventuellement une fin unidirectionnelle.
            || self.causes != tx.max(rx)
            || self.livraison != rx
            || self.pression != tx.min(rx)
            || self.sondages.checked_add(self.notifications)? != self.causes
            || self.notifications != u64::from(!self.intel() && self.causes != 0)
            || u64::try_from(nic.acquits).ok()? != self.causes
            || self.mots.len() != if self.intel() { 512 } else { 768 }
            || !self.mots.iter().all(|(&a, d)| b.copie(a, d.len()) == *d)
        {
            return None;
        }
        let constat = self.journal.rapprocher(&k, tx, rx, offres)?;
        let [vierges, engagees, terminees, soldees] = self.inventaire()?;
        if terminees != 0 || engagees as u64 != offres.checked_sub(rx)? {
            return None;
        }
        println!(
            "COUPE {} {} {} {} {} {} {} {} {} {} {}",
            self.lectures,
            vierges,
            engagees,
            terminees,
            soldees,
            tx,
            rx,
            offres,
            self.rang,
            self.causes,
            self.notifications
        );
        Some(constat)
    }
    // Contre-épreuve sur l'inventaire du producteur, RAM inchangée.
    pub(super) fn omettre_case(&mut self) {
        assert!(self.mots.remove(&0x1ff0).is_some());
    }
    pub(super) fn couverture(&self) -> (bool, usize, u64, u64, u64) {
        (
            self.origine,
            self.mots.len(),
            self.rang,
            self.causes,
            self.notifications,
        )
    }
    pub(super) fn etat(&self) -> Bilan {
        self.journal.comptes()
    }
    pub(super) fn ligne(&self, phase: &str, nic: &Nic) {
        let v = self.etat();
        println!(
            "FILES7 phase={phase} inc={} e={} tx={},{},{} rx={},{},{} nic={:?} cause={} acquits={} notifications={} sondages={} livrees={} pression={} lectures={} anciens={}",
            self.cible.incarnation,
            self.cible.epoque,
            v.tx.depots,
            v.tx.termines,
            v.tx.soldes,
            v.rx.depots,
            v.rx.termines,
            v.rx.soldes,
            nic.observer(),
            nic.cause,
            nic.acquits,
            self.notifications,
            self.sondages,
            self.livraison,
            self.pression,
            self.lectures,
            self.anciens
        );
    }
}
