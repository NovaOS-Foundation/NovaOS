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
    fn mot(&mut self, b: &Bus, a: u64, attendu: &[u8]) -> Option<()> {
        (b.copie(a, attendu.len()) == attendu).then_some(())?;
        self.mots.insert(a, attendu.to_vec());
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
        self.journal.noter(&self.cible, Tx, Deposer, n, i)
    }
    pub(super) fn rx(&mut self, b: &Bus, n: u64, i: u8) -> Option<()> {
        let j = u64::from(i);
        let mut d = [0u8; 16];
        d[..8].copy_from_slice(&(0x200000 + 2048 * j).to_le_bytes());
        let pas = if self.intel() {
            16
        } else {
            self.mot(b, 0x3000 + 16 * j, &[0; 16])?;
            8
        };
        self.mot(b, 0x2000 + pas * j, &d[..pas as usize])?;
        (self.journal.place(&self.cible, Rx)? == n).then_some(())?;
        self.journal.noter(&self.cible, Rx, Deposer, n, i)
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
    pub(super) fn cause(&mut self, n: u64, mac: u32, notification: bool) -> Option<()> {
        let attendu = if self.intel() {
            0x81 | if n == 1 { 4 } else { 0 }
        } else {
            0x18000 | if n == 1 { 0x1000 } else { 0 }
        };
        (mac == attendu && self.causes.checked_add(1)? == n).then_some(())?;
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
        let (fins, tetes, queues) = nic.observer()?;
        let suivant = i.wrapping_add(1);
        (fins == [n, n]
            && tetes == [suivant; 2]
            && queues == [suivant, if self.intel() { i } else { suivant }]
            && self.causes == n
            && nic.cause == 0
            && u64::try_from(nic.acquits).ok()? == n)
            .then_some(())?;
        let off = 16 * u64::from(i);
        if self.intel() {
            let mut d = self.mots.get(&(0x1000 + off))?.clone();
            d[12] = 1;
            self.mot(b, 0x1000 + off, &d)?;
            let mut r = [0u8; 16];
            r[8] = 3;
            r[12..14].copy_from_slice(&1514u16.to_le_bytes());
            self.mot(b, 0x2000 + off, &r)?;
        } else {
            (nic.consommateur_alx() == u16::from(suivant)).then_some(())?;
            let mut r = [0u8; 16];
            r[2..4].copy_from_slice(&(u16::from(i) * 16 + 1).to_le_bytes());
            r[12..14].copy_from_slice(&1518u16.to_le_bytes());
            r[15] = 128;
            self.mot(b, 0x3000 + off, &r)?;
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
        if panne == Panne::DoubleFin && n == 257 {
            self.journal.noter(&self.cible, Tx, Completer, n, i)?;
        }
        Some(())
    }
    pub(super) fn solder(&mut self, b: &mut Bus, n: u64, i: u8) -> Option<()> {
        if !self.intel() {
            // Consommer le RRD avant une autre offre du même index. Ne jamais
            // effacer un retour inconnu pour obtenir une apparence de repos.
            let a = 0x3000 + 16 * u64::from(i);
            (self.mots.get(&a)? == &b.copie(a, 16)).then_some(())?;
            b.cpu(a, &[0; 16]);
            self.mot(b, a, &[0; 16])?;
        }
        self.journal.noter(&self.cible, Tx, Solder, n, i)?;
        self.journal.noter(&self.cible, Rx, Solder, n, i)?;
        self.livraison = self.livraison.checked_add(1)?;
        Some(())
    }
    pub(super) fn bilan(
        &mut self,
        k: qi::Cible,
        b: &Bus,
        nic: &Nic,
        s: Solde,
    ) -> Option<ConstatFiles> {
        self.lectures += 1;
        let (fins, tetes, queues) = nic.observer()?;
        let [tx, rx] = fins;
        let offres = s.produit;
        let queue_rx = if self.intel() {
            offres.checked_sub(1)?
        } else {
            offres
        };
        if k != self.cible
            || b.bme
            || b.en_vol != 0
            || nic.cause != 0
            || nic.intel != self.intel()
            || tetes != [tx as u8, rx as u8]
            || queues != [tx as u8, queue_rx as u8]
            || s.autres != 0
            || s.consomme != rx
            || offres != rx.checked_add(1)?
            || self.causes != tx
            || tx != rx
            || self.livraison != rx
            || self.pression != tx
            || self.sondages.checked_add(self.notifications)? != self.causes
            || self.notifications != u64::from(!self.intel())
            || u64::try_from(nic.acquits).ok()? != self.causes
            || self.mots.len() != if self.intel() { 512 } else { 768 }
            || !self.mots.iter().all(|(&a, d)| b.copie(a, d.len()) == *d)
        {
            return None;
        }
        self.journal.rapprocher(&k, tx, rx, offres)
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
