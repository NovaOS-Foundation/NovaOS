// SPDX-License-Identifier: MIT
//! Unité en RAM privée. L'installateur reçoit le placement du bus.
//! Le lecteur noyau reçoit le contrat indépendant du bail. Le chemin de
//! données marche les pages installées à chaque transfert du modèle.
use super::*;
use std::collections::BTreeMap;
use std::rc::Rc;
#[allow(dead_code)]
#[path = "../../kernel/src/hardware/physical_dma/interruptions.rs"]
mod interruptions;
#[allow(dead_code)]
#[path = "../../kernel/src/hardware/physical_dma/tables.rs"]
mod tables;
use interruptions::{ModeDestination, Route, TableIrq};
use tables::{Contexte, Feuille, Registres};

const CAP: u64 = (47 << 16) | (1 << 10) | 2;
const PARC: u64 = 0x40_0000;
pub(super) const RESERVE: Plage = Plage {
    debut: PARC,
    octets: 0x200000,
};
type Bloc = Box<[u8; 4096]>;
fn lire(p: &Bloc, i: usize) -> u64 {
    u64::from_le_bytes(p[i * 8..i * 8 + 8].try_into().unwrap())
}
fn ecrire(p: &mut Bloc, i: usize, x: u64) {
    p[i * 8..i * 8 + 8].copy_from_slice(&x.to_le_bytes())
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Phase {
    Fermee,
    Armee,
    SansRoute,
    Retiree,
}
#[derive(Clone, PartialEq, Eq)]
struct Memoire {
    etat: Phase,
    cible: u16,
    stock: u16,
    racine: u64,
    irta: u64,
    gsts: u32,
    tables: BTreeMap<u64, Bloc>,
    retirees: BTreeMap<u64, Bloc>,
    ir: Bloc,
    prochain: u64,
    incidents: [u64; 4],
    agents: bool,
    exclusif: bool,
    version: u64,
}
impl Memoire {
    fn cadre(&mut self) -> u64 {
        let a = self.prochain;
        self.prochain = a.checked_add(4096).unwrap();
        assert!(self.prochain <= PARC + RESERVE.octets);
        a
    }
    fn contexte(&self, s: u16) -> Option<u64> {
        let r = lire(self.tables.get(&self.racine)?, usize::from(s >> 8) * 2);
        (r & 4095 == 1).then_some(r & !4095)
    }
    fn installer(&mut self, s: u16, did: u16, feuilles: &[Feuille]) {
        let ctx = self.contexte(s).unwrap_or_else(|| {
            let a = self.cadre();
            assert!(self.tables.insert(a, Box::new([0; 4096])).is_none());
            ecrire(
                self.tables.get_mut(&self.racine).unwrap(),
                usize::from(s >> 8) * 2,
                a | 1,
            );
            a
        });
        // Borne constructive, une racine et au plus trois descendants
        // par page. Limiter cette fixture au parc réellement réservé.
        let n =
            (1 + 3 * feuilles.len()).min(((PARC + RESERVE.octets - self.prochain) / 4096) as usize);
        let adresses: Vec<_> = (0..n).map(|i| self.prochain + 4096 * i as u64).collect();
        let mots = tables::construire_traductions(CAP, 48, 2, did, &adresses, feuilles).unwrap();
        for bloc in mots.chunks_exact(512) {
            let mut page = Box::new([0; 4096]);
            for (i, &m) in bloc.iter().enumerate() {
                ecrire(&mut page, i, m)
            }
            let a = self.cadre();
            assert!(self.tables.insert(a, page).is_none());
        }
        let p = self.tables.get_mut(&ctx).unwrap();
        let i = usize::from(s & 255) * 2;
        assert_eq!((lire(p, i), lire(p, i + 1)), (0, 0));
        ecrire(p, i, adresses[0] | 1);
        ecrire(p, i + 1, (u64::from(did) << 8) | 2);
    }
    fn router(&mut self, s: u16, index: usize, v: u8) {
        ecrire(&mut self.ir, 2 * index, (u64::from(v) << 16) | 1);
        ecrire(&mut self.ir, 2 * index + 1, 0x40000 | u64::from(s));
    }
    fn nouvelle(cible: u16, stock: u16) -> Self {
        assert_ne!(cible, stock);
        let mut m = Self {
            etat: Phase::Fermee,
            cible,
            stock,
            racine: SERVICE[0],
            irta: SERVICE[1],
            gsts: 0xc7000000,
            tables: BTreeMap::from([(SERVICE[0], Box::new([0; 4096]))]),
            retirees: BTreeMap::new(),
            ir: Box::new([0; 4096]),
            prochain: PARC,
            incidents: [0; 4],
            agents: true,
            exclusif: true,
            version: 1,
        };
        m.installer(stock, VOISIN.did, &[stockage()]);
        m.router(stock, 6, VOISIN.vecteur);
        m
    }
    fn marche(&self, s: u16, a: u64) -> Option<(u64, u8)> {
        if a >> 48 != 0 || self.gsts & 0xc0000000 != 0xc0000000 {
            return None;
        }
        let ctx = self.tables.get(&self.contexte(s)?)?;
        let i = usize::from(s & 255) * 2;
        let mut e = lire(ctx, i);
        if lire(ctx, i + 1) & 7 != 2 || e & 4095 != 1 {
            return None;
        }
        let mut droits = 3;
        for decalage in [39, 30, 21, 12] {
            e = lire(
                self.tables.get(&(e & !4095))?,
                ((a >> decalage) & 511) as usize,
            );
            if !(1..=3).contains(&(e & 4095)) {
                return None;
            }
            droits &= e as u8 & 3;
        }
        (droits != 0).then_some(((e & !4095) | (a & 4095), droits))
    }
    fn effacer_arbre(&mut self, a: u64, n: u8) -> Option<()> {
        let page = self.tables.remove(&a)?;
        if n > 1 {
            for i in 0..512 {
                let m = lire(&page, i);
                if m != 0 {
                    self.effacer_arbre(m & !4095, n - 1)?
                }
            }
        }
        assert!(self.retirees.insert(a, page).is_none());
        Some(())
    }
    fn effacer_contexte(&mut self) -> Option<()> {
        let s = self.cible;
        let ctx = self.contexte(s)?;
        let p = self.tables.get_mut(&ctx)?;
        let i = usize::from(s & 255) * 2;
        let a = lire(p, i) & !4095;
        ecrire(p, i, 0);
        ecrire(p, i + 1, 0);
        if p.iter().all(|&x| x == 0) {
            ecrire(
                self.tables.get_mut(&self.racine)?,
                usize::from(s >> 8) * 2,
                0,
            );
            let ancienne = self.tables.remove(&ctx)?;
            assert!(self.retirees.insert(ctx, ancienne).is_none());
        }
        // Les anciennes pages sont détachées de la racine et conservées. Le parc
        // demeure réservé sans recyclage, même en cas d'échec du WAIT.
        self.effacer_arbre(a, 4)
    }
}
fn stockage() -> Feuille {
    Feuille {
        did: VOISIN.did,
        iova: 0x31000,
        cadre: 0x31000,
        droits: 3,
    }
}
fn contrat(lot: &[Mapping]) -> Vec<Feuille> {
    lot.iter()
        .map(|m| {
            let t = m.traduction;
            Feuille {
                did: m.domaine.did,
                iova: t.iova,
                cadre: t.ram.debut,
                droits: match t.droits {
                    Droits::Lecture => 1,
                    Droits::Ecriture => 2,
                    Droits::LectureEcriture => 3,
                },
            }
        })
        .collect()
}
/// Le registre de propriété est distinct de la RAM. La suppression d'une
/// route précède le retrait du contexte. Les caches restent soumis aux WAIT.
struct Registre {
    cible: u16,
    stock: u16,
    lot: Vec<Feuille>,
    phase: Phase,
}
impl Registre {
    fn lire(&self, m: &Memoire) -> Option<()> {
        if m.etat != self.phase
            || m.cible != self.cible
            || m.stock != self.stock
            || m.racine != SERVICE[0]
            || m.irta != SERVICE[1]
            || m.gsts != 0xc7000000
            || !m.exclusif
            || !m.agents
            || m.incidents != [0; 4]
        {
            return None;
        }
        // Tous les cadres attribués restent comptabilisés, même lorsque
        // le WAIT ne revient jamais. Une page retirée ne peut être active.
        for a in (PARC..m.prochain).step_by(4096) {
            (m.tables.contains_key(&a) ^ m.retirees.contains_key(&a)).then_some(())?;
        }
        let mut ctx = vec![Contexte {
            rid: self.stock,
            did: VOISIN.did,
        }];
        let mut f = vec![stockage()];
        let mut routes = vec![Route {
            index: 6,
            rid: self.stock,
            destination: 0,
            vecteur: VOISIN.vecteur,
        }];
        if matches!(self.phase, Phase::Armee | Phase::SansRoute) {
            ctx.push(Contexte {
                rid: self.cible,
                did: LOCAL.did,
            });
            f.extend_from_slice(&self.lot)
        }
        if self.phase == Phase::Armee {
            routes.push(Route {
                index: 5,
                rid: self.cible,
                destination: 0,
                vecteur: LOCAL.vecteur,
            })
        }
        let pages: Vec<_> = m
            .tables
            .iter()
            .map(|(&cadre, copie)| tables::Table { cadre, copie })
            .collect();
        if pages
            .iter()
            .any(|t| t.cadre != SERVICE[0] && !(PARC..PARC + RESERVE.octets).contains(&t.cadre))
        {
            return None;
        }
        for c in &ctx {
            let p = m.tables.get(&m.contexte(c.rid)?)?;
            if lire(p, usize::from(c.rid & 255) * 2 + 1) & 7 != 2 {
                return None;
            }
        }
        tables::verifier(
            Registres {
                version: 0x10,
                cap: CAP,
                gsts: m.gsts,
                racine: m.racine,
                bits_physiques: 48,
            },
            &pages,
            &ctx,
            &f,
        )
        .ok()?;
        TableIrq {
            gsts: m.gsts,
            irta: m.irta,
            cadre: 0x11000,
            octets: m.ir.as_slice(),
            routes: &routes,
        }
        .verifier_mode(48, ModeDestination::Apic8)
        .then_some(())?;
        (m.marche(self.stock, 0x31000) == Some((0x31000, 3))).then_some(())
    }
}

/// Producteur distinct du lecteur de bail. Le temps est le rang des
/// acquisitions sous exclusion dans cette machine séquentielle. Les quatre
/// sources ont des compteurs de perte persistants. Toute mutation admissible
/// des tables est encadrée de deux lectures complètes. Aucun compteur de ce
/// banc ne peut rendre compte d'un écrivain extérieur au modèle.
pub(super) struct Poste {
    pub(super) gel: Cell<Option<p::cooperation::Portee>>,
    pub(super) retenue: Cell<bool>,
    mem: Rc<RefCell<Memoire>>,
    attendu: RefCell<Registre>,
    journal: RefCell<p::Chronique>,
    horloge: Cell<u64>,
    garde: [u8; 32],
    generation: u64,
    arret: Cell<bool>,
}
impl Poste {
    pub(super) fn nouveau(l: remise::Liaison, garde: [u8; 32], pages: &[Mapping]) -> Self {
        Self {
            gel: Cell::new(None),
            retenue: Cell::new(false),
            mem: Rc::new(RefCell::new(Memoire::nouvelle(SID, STOCK))),
            attendu: RefCell::new(Registre {
                cible: SID,
                stock: STOCK,
                lot: contrat(pages),
                phase: Phase::Fermee,
            }),
            journal: RefCell::new(p::Chronique::nouvelle(l, garde)),
            horloge: Cell::new(0),
            garde,
            generation: l.generation,
            arret: Cell::new(false),
        }
    }
    fn perdre(&self) {
        self.arret.set(true);
        self.journal.borrow_mut().perdre()
    }
    fn ajouter(&self, e: p::Evenement, carte: [u8; 32]) -> Option<()> {
        self.mesurer(e, carte).map(|_| ())
    }
    pub(super) fn heure(&self) -> u64 {
        self.horloge.get()
    }

    // Lecture du contexte et de l'IRTE du stockage sans avancer l'horloge.
    pub(super) fn voisin_actuel(&self) -> Option<(u16, u16, u8, u32)> {
        let m = self.mem.try_borrow().ok()?;
        let ctx = m.tables.get(&m.contexte(m.stock)?)?;
        let i = usize::from(m.stock & 255) * 2;
        (lire(ctx, i) & 1 == 1 && m.marche(m.stock, 0x31000) == Some((0x31000, 3))).then_some(())?;
        let lo = lire(&m.ir, 12);
        (lo & 1 == 1 && lire(&m.ir, 13) == (0x40000 | u64::from(m.stock))).then_some(())?;
        Some((
            m.stock,
            (lire(ctx, i + 1) >> 8) as u16,
            (lo >> 16) as u8,
            (lo >> 40) as u32,
        ))
    }
    pub(super) fn inspecter(&self) -> Option<()> {
        (!self.arret.get()).then_some(())?;
        self.attendu.borrow().lire(&self.mem.borrow())
    }
    pub(super) fn mesurer(&self, e: p::Evenement, carte: [u8; 32]) -> Option<[p::Mesure; 4]> {
        if self.arret.replace(true) {
            return None;
        }
        let m = self.mem.borrow();
        self.attendu.borrow().lire(&m)?;
        let debut = self.horloge.get();
        let fin = debut.checked_add(1)?;
        // Référence non cryptographique d'une acquisition locale, par
        // source, génération, version de l'installation et rang de fin.
        let mesures = std::array::from_fn(|i| {
            let mut piece = [0; 32];
            for (dst, x) in
                piece
                    .chunks_exact_mut(8)
                    .zip([self.generation, m.version, fin, i as u64 + 1])
            {
                dst.copy_from_slice(&x.to_le_bytes());
            }
            p::Mesure {
                debut,
                fin,
                generation: self.generation,
                incidents: m.incidents[i],
                piece,
            }
        });
        self.journal.borrow_mut().ajouter(e, carte, mesures)?;
        self.horloge.set(fin);
        self.arret.set(false);
        Some(mesures)
    }
    pub(super) fn demarrer(&self) -> Option<()> {
        use p::Evenement::*;
        self.ajouter(Initial { cle: 41 }, [1; 32])?;
        self.ajouter(
            CleRefusee {
                ancienne: 41,
                nouvelle: 9,
            },
            [3; 32],
        )?;
        self.ajouter(
            CleRefusee {
                ancienne: 9,
                nouvelle: 13,
            },
            [2; 32],
        )?;
        self.ajouter(Sortie { cle: 13 }, [2; 32])?;
        self.ajouter(Relais, [2; 32])?;
        self.borne()
    }
    fn borne(&self) -> Option<()> {
        self.ajouter(p::Evenement::Controle, [2; 32])
    }
    pub(super) fn correspond(
        &self,
        patrimoine: p::Patrimoine<'_>,
        b: p::Bail,
        lot: &[Mapping],
    ) -> bool {
        let lien = patrimoine.vue.lien;
        let observe = self
            .journal
            .borrow()
            .lire(self.horloge.get())
            .and_then(|v| v.last().map(|x| x.lien));
        if observe != Some(lien) {
            self.perdre();
            return false;
        }
        self.preparer(patrimoine, b, lot)
    }
    pub(super) fn preparer(
        &self,
        patrimoine: p::Patrimoine<'_>,
        b: p::Bail,
        lot: &[Mapping],
    ) -> bool {
        let r = self.attendu.borrow();
        let lien = patrimoine.vue.lien;
        let conforme = patrimoine.garde == self.garde
            && patrimoine.routes == [(STOCK, 6, VOISIN.vecteur)]
            && patrimoine.voisins
                == [traduction(
                    VOISIN.did,
                    0x31000,
                    0x31000,
                    Droits::LectureEcriture,
                )]
            && lien.cible == SID
            && lien.unite == UNITE
            && lien.segment == 0
            && lien.rtaddr == SERVICE[0]
            && lien.gsts == 0xc7000000
            && b.source == adresse(SID)
            && b.service == SERVICE
            && b.did == LOCAL.did
            && b.index == 5
            && b.vecteur == LOCAL.vecteur
            && b.epoque == self.generation
            && b.demarrage == lien.boot[..16]
            && lot.len() == r.lot.len()
            && lot
                .iter()
                .all(|m| m.domaine.unite == UNITE && m.traduction.ram.octets == 4096)
            && contrat(lot).iter().zip(&r.lot).all(|(a, b)| {
                (a.did, a.iova, a.cadre, a.droits) == (b.did, b.iova, b.cadre, b.droits)
            });
        if !conforme {
            self.perdre()
        }
        conforme
    }
    // Vérification indépendante du journal, y compris si celui-ci est scellé en échec.
    pub(super) fn temoin(&self) -> impl FnOnce(Option<usize>, bool) + '_ {
        let mut avant = self.mem.borrow().clone();
        move |incident, arret| {
            if let Some(i) = incident {
                // Deux mutations observées, y compris le rétablissement sous perte latente.
                avant.incidents[i] = 2;
            }
            assert!(avant == *self.mem.borrow());
            assert_eq!(self.arret.get(), arret);
        }
    }
    pub(super) fn rupture(&self, i: usize) {
        match i {
            0 => self.incident(Panne::Racine),
            1 => {
                let x = lire(&self.mem.borrow().ir, 13);
                self.mutation(1, |m| ecrire(&mut m.ir, 13, 0));
                self.mutation(1, |m| ecrire(&mut m.ir, 13, x));
            }
            2 => self.incident(Panne::Journal),
            3 => self.incident(Panne::Exclusion),
            _ => unreachable!(),
        }
    }
    pub(super) fn verifier_parc(&self) {
        let m = self.mem.borrow();
        assert_eq!(
            m.tables.len() - 1 + m.retirees.len(),
            ((m.prochain - PARC) / 4096) as usize
        );
        assert!(m.retirees.keys().all(|a| !m.tables.contains_key(a)));
        assert_eq!(m.etat == Phase::Retiree, !m.retirees.is_empty());
        assert_eq!(m.marche(m.stock, 0x31000), Some((0x31000, 3)));
    }
    // Résolution de la route du banc, indépendante de la lecture de cause.
    // Ne simule ni signal électrique ni entrée dans un gestionnaire CPU.
    pub(super) fn destination(&self, sid: u16, index: u16) -> Option<(u8, u8)> {
        self.borne()?;
        let m = self.mem.borrow();
        let i = usize::from(index) * 2;
        if i >= 512 || lire(&m.ir, i + 1) != (0x40000 | u64::from(sid)) {
            return None;
        }
        let v = lire(&m.ir, i);
        (v & 1 != 0).then_some(((v >> 40) as u8, (v >> 16) as u8))
    }
    pub(super) fn bilan(&self, direct: bool) {
        assert_eq!(self.vue(), Some((None, false)));
        assert_eq!(self.mem.borrow().etat, Phase::Retiree);
        let n = self.horloge.get();
        assert_eq!(self.journal.borrow().lire(n).unwrap().len() as u64, n);
        let j = self.journal.borrow();
        let v = j.lire(n).unwrap();
        use p::Passage::*;
        let reprises = if direct { 0 } else { 2 };
        let prefixe = if direct {
            vec![(PremierePage, 2), (SortieEfi, 2), (Recouvrement, 2)]
        } else {
            vec![
                (PremierePage, 1),
                (RepriseEfi, 3),
                (RepriseEfi, 2),
                (SortieEfi, 2),
                (Recouvrement, 2),
            ]
        };
        for (x, (phase, id)) in v[..prefixe.len()].iter().zip(&prefixe) {
            assert_eq!((x.phase, x.carte), (*phase, [*id; 32]));
        }
        assert!(v[prefixe.len()..].iter().all(|x| x.phase == Noyau));
        let mut versions = [0u64; 4];
        for (i, x) in v.iter().enumerate() {
            assert_eq!((x.debut, x.fin), (i as u64, i as u64 + 1));
            let version = u64::from_le_bytes(x.pieces[0][8..16].try_into().unwrap());
            assert!(version > 0 && version <= 4);
            let rang = version as usize - 1;
            assert!(versions[rang + 1..].iter().all(|&n| n == 0));
            versions[rang] += 1;
            for (source, piece) in x.pieces.iter().enumerate() {
                let mots: Vec<_> = piece
                    .chunks_exact(8)
                    .map(|b| u64::from_le_bytes(b.try_into().unwrap()))
                    .collect();
                assert_eq!(mots, [self.generation, version, x.fin, source as u64 + 1]);
            }
        }
        assert!(versions.iter().all(|&n| n > 0));
        println!(
            "remise intervalles={n} flux=4 reprises={reprises} voisin=preserve phases={versions:?} tables_retenues={}",
            self.mem.borrow().retirees.len()
        );
    }
    pub(super) fn fournir(&self, lire: impl FnOnce(&[p::Intervalle], u64)) {
        if self.borne().is_none() {
            self.perdre();
            return;
        }
        let n = self.horloge.get();
        if let Some(j) = self.journal.borrow().lire(n) {
            lire(j, n)
        }
    }
    fn changer(
        &self,
        avant: Phase,
        apres: Phase,
        f: impl FnOnce(&mut Memoire) -> Option<()>,
    ) -> Option<()> {
        self.borne()?;
        self.arret.set(true);
        {
            let mut m = self.mem.borrow_mut();
            if m.etat != avant {
                return None;
            }
            f(&mut m)?;
            m.version = m.version.checked_add(1)?;
            m.etat = apres;
            self.attendu.borrow_mut().phase = apres;
        }
        self.arret.set(false);
        self.borne()
    }
    pub(super) fn armer(&self, bus: &mut Bus) -> Option<()> {
        let f: Vec<_> = bus
            .placement()
            .map(|(iova, cadre, droits)| Feuille {
                did: LOCAL.did,
                iova,
                cadre,
                droits,
            })
            .collect();
        self.changer(Phase::Fermee, Phase::Armee, |m| {
            m.installer(SID, LOCAL.did, &f);
            m.router(SID, 5, LOCAL.vecteur);
            Some(())
        })?;
        let m = self.mem.clone();
        let r = bus.lier_traduction(Rc::new(move |a| m.borrow().marche(SID, a)));
        if r.is_none() {
            self.perdre()
        }
        r
    }
    pub(super) fn retirer_route(&self) -> Option<()> {
        self.changer(Phase::Armee, Phase::SansRoute, |m| {
            ecrire(&mut m.ir, 10, 0);
            ecrire(&mut m.ir, 11, 0);
            Some(())
        })
    }
    pub(super) fn retirer_dma(&self) -> Option<()> {
        self.changer(Phase::SansRoute, Phase::Retiree, Memoire::effacer_contexte)
    }
    pub(super) fn vue(&self) -> Option<(Option<u32>, bool)> {
        self.borne()?;
        let m = self.mem.borrow();
        let v = lire(&m.ir, 10);
        let d = (v & 1 != 0).then_some((v >> 40) as u32);
        Some((d, m.marche(SID, 0x1000).is_some()))
    }
    // Unique chemin des écritures asynchrones simulées. L'observateur
    // examine l'état APRÈS chaque écriture sous exclusion. L'injecteur
    // ne fournit aucun verdict au consommateur.
    fn mutation(&self, source: usize, f: impl FnOnce(&mut Memoire)) {
        let mut m = self.mem.borrow_mut();
        f(&mut m);
        if self.attendu.borrow().lire(&m).is_none() {
            m.incidents[source] = m.incidents[source].saturating_add(1)
        }
    }
    pub(super) fn incident(&self, panne: Panne) {
        match panne {
            Panne::Route => self.mutation(1, |m| {
                ecrire(
                    &mut m.ir,
                    10,
                    (1 << 40) | (u64::from(LOCAL.vecteur) << 16) | 1,
                )
            }),
            Panne::Voisin => self.mutation(1, |m| ecrire(&mut m.ir, 13, 0)),
            Panne::Feuille => self.mutation(0, |m| {
                let mut a = m.contexte(SID).unwrap();
                a = lire(&m.tables[&a], usize::from(SID & 255) * 2) & !4095;
                for _ in 0..3 {
                    a = lire(&m.tables[&a], 0) & !4095
                }
                let p = m.tables.get_mut(&a).unwrap();
                let v = lire(p, 1);
                ecrire(p, 1, v ^ 2);
            }),
            // Les capteurs du modèle comptent la rupture à sa source, même
            // si le dernier échantillon retrouve exactement l'état attendu.
            Panne::Journal => {
                self.mutation(2, |m| m.agents = false);
                self.mutation(2, |m| m.agents = true)
            }
            Panne::Exclusion => {
                self.mutation(3, |m| m.exclusif = false);
                self.mutation(3, |m| m.exclusif = true)
            }
            Panne::Racine => {
                self.mutation(0, |m| m.gsts &= !(1 << 31));
                self.mutation(0, |m| m.gsts |= 1 << 31)
            }
            Panne::Irte => {
                let v = lire(&self.mem.borrow().ir, 10);
                self.mutation(1, |m| ecrire(&mut m.ir, 10, 0));
                self.mutation(1, |m| ecrire(&mut m.ir, 10, v))
            }
            _ => unreachable!(),
        }
    }
}

// Comparaison des affectations déclarées. Aucune déduction de titularité.
// Le sous-ensemble à deux SID ci-dessous est artificiel et sans admission.
#[test]
fn populations_discontinues_et_tables_sur_adresses_observees() {
    populations(None)
}

#[test]
#[ignore = "Entrée privée sous contrôle de relire_dmar_prive.py"]
fn declarations_privees() {
    use std::io::Read;
    let mut lecteur = std::io::stdin().lock();
    let mut table = || {
        let mut taille = [0u8; 4];
        lecteur.read_exact(&mut taille).unwrap();
        let n = u32::from_le_bytes(taille) as usize;
        assert!((48..=16384).contains(&n));
        let mut octets = vec![0; n];
        lecteur.read_exact(&mut octets).unwrap();
        octets
    };
    let tables = [table(), table()];
    assert_eq!(lecteur.read(&mut [0]).unwrap(), 0);
    populations(Some(&tables))
}

fn populations(prive: Option<&[Vec<u8>; 2]>) {
    let source = include_str!("population_partage.txt");
    for (nom, n, nb, eth, id, stock, amont) in [
        ("ALX", 16, 2, 0x0300, 0xe0a11969u32, 0x00b8, 0x00e3),
        ("TGP", 21, 4, 0x00fe, 0x15fc8086u32, 0x5800, 0x00e8),
    ] {
        let mut unites = BTreeMap::new();
        let mut fs = BTreeMap::new();
        let mut ponts = vec![];
        let mut base = None;
        for l in source
            .lines()
            .skip_while(|l| *l != nom)
            .skip(1)
            .take_while(|l| l.contains(' '))
        {
            let w: Vec<_> = l.split_whitespace().collect();
            if w[0] == "DRHD" {
                let b = u64::from_str_radix(w[1], 16).unwrap();
                assert!(unites.insert(b, 0usize).is_none());
                base = Some(b);
                continue;
            }
            assert_eq!(w.len(), 5);
            let sid = u16::from_str_radix(w[0], 16).unwrap();
            let ident = u32::from_str_radix(w[1], 16).unwrap();
            let classe = u32::from_str_radix(w[2], 16).unwrap();
            assert!(matches!(w[3], "0" | "1"));
            let b = base.unwrap();
            *unites.get_mut(&b).unwrap() += 1;
            assert!(fs.insert(sid, (b, ident, classe, w[3] == "1")).is_none());
            assert_eq!(w[4] != "-", classe >> 16 == 0x0604);
            if w[4] != "-" {
                let v = u32::from_str_radix(w[4], 16).unwrap();
                let (p, a, z) = ((v & 255) as u16, ((v >> 8) & 255) as u16, (v >> 16) as u16);
                assert!(p == sid >> 8 && p == 0 && p < a && a <= z);
                assert!(ponts.iter().all(|&(_, i, j)| z < i || a > j));
                ponts.push((sid, a, z));
            }
        }
        assert_eq!((fs.len(), unites.len()), (n, nb));
        // Deux provenances distinctes. Comparer les affectations déclarées
        // aux observations R05, sans déduire une identité de démarrage.
        let dmar: &[u8] = if nom == "ALX" {
            include_bytes!("../fixtures/hardware/msi-ge62-6qc/ACPI/DMAR.bin")
        } else {
            include_bytes!("../fixtures/hardware/dynabook-tecra-a50-j/ACPI/DMAR.bin")
        };
        let fonctions: Vec<_> = fs
            .iter()
            .map(|(&sid, &(_, _, classe, _))| Fonction {
                adresse: adresse(sid),
                titulaire: None,
                classe: classe >> 8,
                pont: ponts
                    .iter()
                    .find(|p| p.0 == sid)
                    .map(|p| (p.1 as u8, p.2 as u8)),
            })
            .collect();
        let bases: Vec<_> = unites.keys().copied().collect();
        let attendues: Vec<_> = fs.values().map(|v| v.0).collect();
        let comparer = |table: &[u8]| {
            let mut d = vtd::decrire(table, &fonctions).unwrap();
            d.unites.sort_unstable();
            assert_eq!(d.unites.len(), bases.len());
            assert_eq!(d.affectations.len(), attendues.len());
            // La partition doit être identique même pour la fixture dont
            // toutes les adresses de remappeurs sont volontairement fictives.
            for (i, u) in d.affectations.iter().enumerate() {
                assert!(d.unites.contains(u));
                for (j, v) in d.affectations.iter().enumerate() {
                    assert_eq!(u == v, attendues[i] == attendues[j]);
                }
            }
            assert_eq!(
                Inventaire::decouvrir_groupes(&[table], &fonctions).err(),
                Some(vtd::Refus::Alias)
            );
            d.unites == bases && d.affectations == attendues
        };
        assert!(!comparer(dmar), "fixture synthétique confondue avec R05");
        if let Some(tables) = prive {
            assert!(comparer(&tables[usize::from(nom == "TGP")]));
            println!("DMAR privee conforme {nom} fonctions={n} unites={nb}");
        }
        let mut doublon = fonctions.clone();
        doublon.push(fonctions[0]);
        assert!(vtd::decrire(dmar, &doublon).is_err());
        assert_eq!(unites[&0xfed91000], if nom == "ALX" { 15 } else { 18 });
        assert!(unites.values().all(|&c| c > 0));
        assert!(fs[&eth].0 == 0xfed91000 && fs[&eth].1 == id && fs[&eth].3);
        assert!(fs[&stock].0 == fs[&eth].0 && fs[&stock].2 >> 24 == 1 && fs[&stock].3);
        for &s in fs.keys().filter(|&&s| s >= 256) {
            let parents: Vec<_> = ponts
                .iter()
                .filter(|&&(_, i, j)| (i..=j).contains(&(s >> 8)))
                .collect();
            assert_eq!(parents.len(), 1);
            if s == eth || s == stock {
                assert_eq!(parents[0].0, amont)
            }
        }
        if nom == "ALX" {
            assert_eq!(fs[&0x100].1, 0x139b10de)
        } else {
            assert!(!fs.keys().any(|s| (0x100..0x5700).contains(s)))
        }
        let mut m = Memoire::nouvelle(eth, stock);
        let mut reg = Registre {
            cible: eth,
            stock,
            lot: vec![Feuille {
                did: LOCAL.did,
                iova: 4096,
                cadre: 0x10000000,
                droits: 1,
            }],
            phase: Phase::Fermee,
        };
        reg.lire(&m).unwrap();
        m.installer(eth, LOCAL.did, &reg.lot);
        m.router(eth, 5, LOCAL.vecteur);
        m.etat = Phase::Armee;
        reg.phase = m.etat;
        reg.lire(&m).unwrap();
        assert_eq!(m.marche(eth, 4099), Some((0x10000003, 1)));
        for &sid in fs.keys().filter(|&&s| s != eth) {
            assert_eq!(m.marche(sid, 4096), None)
        }
        let a = m.contexte(eth).unwrap();
        let i = 2 * usize::from(eth & 255) + 1;
        let v = lire(&m.tables[&a], i);
        ecrire(m.tables.get_mut(&a).unwrap(), i, v ^ 256);
        assert!(reg.lire(&m).is_none());
        ecrire(m.tables.get_mut(&a).unwrap(), i, v);
        m.router(stock, 5, LOCAL.vecteur);
        assert!(reg.lire(&m).is_none());
        m.router(eth, 5, LOCAL.vecteur);
        m.router(eth, 7, LOCAL.vecteur);
        assert!(reg.lire(&m).is_none());
        for i in [14, 15, 10, 11] {
            ecrire(&mut m.ir, i, 0)
        }
        m.etat = Phase::SansRoute;
        reg.phase = m.etat;
        reg.lire(&m).unwrap();
        m.effacer_contexte().unwrap();
        m.etat = Phase::Retiree;
        reg.phase = m.etat;
        reg.lire(&m).unwrap();
        assert_eq!(m.marche(eth, 4096), None);
        ecrire(&mut m.ir, 13, 0);
        assert!(reg.lire(&m).is_none());
        println!("R05 {nom} fonctions={n} unites={nb} adresses_seules=oui");
    }
}
#[test]
fn rupture_transitoire_pendant_chaque_reprise() {
    use p::Evenement::*;
    let l = remise::Liaison {
        boot: [1; 32],
        carte_finale: [0; 32],
        generation: 3,
        titulaire: [3; 32],
        segment: 0,
        unite: UNITE,
        cible: SID,
        rtaddr: SERVICE[0],
        gsts: 0xc7000000,
        perimetre: [4; 32],
    };
    let etapes = [
        (Initial { cle: 41 }, 1),
        (
            CleRefusee {
                ancienne: 41,
                nouvelle: 9,
            },
            3,
        ),
        (
            CleRefusee {
                ancienne: 9,
                nouvelle: 13,
            },
            2,
        ),
        (Sortie { cle: 13 }, 2),
        (Relais, 2),
        (Controle, 2),
    ];
    for n in 1..etapes.len() {
        for incident in [
            Panne::Racine,
            Panne::Journal,
            Panne::Exclusion,
            Panne::Voisin,
        ] {
            let poste = Poste::nouveau(l, [7; 32], &[]);
            for &(e, c) in &etapes[..n] {
                poste.ajouter(e, [c; 32]).unwrap()
            }
            if incident == Panne::Voisin {
                let v = lire(&poste.mem.borrow().ir, 13);
                poste.mutation(1, |m| ecrire(&mut m.ir, 13, 0));
                poste.mutation(1, |m| ecrire(&mut m.ir, 13, v));
            } else {
                poste.incident(incident)
            }
            // Après réparation les quatre états sont à nouveau conformes.
            // Seul le compteur persistant doit empêcher le raccord.
            {
                let mut m = poste.mem.borrow().clone();
                let compte = core::mem::take(&mut m.incidents);
                assert!(compte.iter().any(|&v| v > 0));
                poste.attendu.borrow().lire(&m).unwrap();
            }
            let (e, c) = etapes[n];
            assert!(poste.ajouter(e, [c; 32]).is_none());
            poste.fournir(|_, _| panic!("reprise après perte"));
        }
    }
}
