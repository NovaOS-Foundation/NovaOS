// SPDX-License-Identifier: MIT
// Ce module appartient exclusivement au banc Darwin. Le contrôleur
// NovaDrivers consomme les cadres du registre, hors de l'appel du dépôt.
use super::super::super::{
    port_oem::retrait::ReposActif,
    suivi_irq::files::{Bilan, Constat},
};
use oracle_nic::{MemoireNic, Nic};
use reservation::{ActivitePersistante, BorneActive, DemandeActive, EtatCarte, Geste};
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64};

struct BusDuLot(Token);
impl BusDuLot {
    fn resoudre(&self, a: u64, n: usize, droit: u8) -> Option<(Region, usize)> {
        let slot = UNITES.lock();
        let u = &slot[0];
        let d = &u.domaines[0];
        let o = usize::try_from(a & 4095).ok()?;
        (n > 0
            && o.checked_add(n)? <= 4096
            && !d.quarantaine
            && d.token == Some(self.0)
            && d.did_present
            && d.route.is_some()
            && d.irq == Some((6, 0x56)))
        .then_some(())?;
        let i = d.feuilles.iter().position(|f| f.iova == a & !4095)?;
        let f = &d.feuilles[i];
        let p = d.pages.get(i)?;
        (f.did == d.did && f.cadre == p.pa && f.droits & droit == droit).then_some(())?;
        let mut table = d.arbre[0];
        for shift in [39, 30, 21] {
            let mot = table.mem.r64(((a >> shift) & 511) as usize * 8);
            (mot & u64::from(droit) == u64::from(droit)).then_some(())?;
            table = *d.arbre.iter().find(|t| t.pa == mot & !4095)?;
        }
        let feuille = table.mem.r64(((a >> 12) & 511) as usize * 8);
        (feuille & !4095 == p.pa && feuille & 3 == u64::from(f.droits)).then_some((p.mem, o))
    }
    fn lecture_cpu(&self, a: u64, n: usize) -> Vec<u8> {
        let (p, o) = self.resoudre(a, n, 0).unwrap();
        (0..n).map(|k| p.r8(o + k)).collect()
    }
}
impl MemoireNic for BusDuLot {
    fn dma(&self, a: u64, n: usize, d: u8) -> bool {
        matches!(d, 1 | 2) && self.resoudre(a, n, d).is_some()
    }
    fn copie(&self, a: u64, n: usize) -> Vec<u8> {
        assert!(self.dma(a, n, 1));
        self.lecture_cpu(a, n)
    }
    fn cpu(&mut self, a: u64, v: &[u8]) {
        let (p, o) = self.resoudre(a, v.len(), 2).unwrap();
        for (i, &x) in v.iter().enumerate() {
            let j = o + i;
            let decalage = 8 * (j % 8);
            let k = j & !7;
            p.w64(
                k,
                (p.r64(k) & !(255 << decalage)) | (u64::from(x) << decalage),
            );
        }
    }
}

#[derive(Default)]
struct Observateur {
    vol: std::sync::OnceLock<Vol>,
    sceller_avant_immobilisation: bool,
    sceller_pendant_immobilisation: bool,
    mots: [AtomicU32; 10],
    droits: AtomicBool,
    arme: AtomicBool,
    prises: AtomicUsize,
    offres: [AtomicUsize; 2],
    fins: [AtomicU64; 2],
    indices: [AtomicUsize; 2],
    avis: AtomicU32,
    acquittes: AtomicUsize,
    reste: AtomicU32,
    manque: AtomicBool,
    purges: AtomicUsize,
    comptes: [AtomicU64; 6],
    fermes: AtomicUsize,
    lien: AtomicBool,
    avant_decision: AtomicBool,
    defaut_armement: AtomicBool,
}
impl Observateur {
    fn relever(&self, b: Bilan) {
        for (i, v) in [
            b.tx.depots,
            b.tx.termines,
            b.tx.soldes,
            b.rx.depots,
            b.rx.termines,
            b.rx.soldes,
        ]
        .into_iter()
        .enumerate()
        {
            self.comptes[i].store(v, SeqCst);
        }
    }
    fn soldes(&self) -> [u64; 6] {
        core::array::from_fn(|i| self.comptes[i].load(SeqCst))
    }
    fn cause(&self) -> u32 {
        self.avis.load(SeqCst) | self.reste.load(SeqCst)
    }
    fn prendre(&self, nic: &mut Nic, alx: bool) -> u32 {
        let (fins, indices, publications) = nic.files_observees().unwrap();
        for i in 0..2 {
            assert_eq!(
                publications[i].0,
                self.offres[i].load(SeqCst) as u64 + u64::from(!alx)
            );
            self.fins[i].store(fins[i], SeqCst);
            let n = self.offres[i].load(SeqCst);
            let queue = if i == 1 && !alx && n != 0 { n - 1 } else { n };
            assert_eq!(
                publications[i].1,
                if n == 0 && alx {
                    None
                } else {
                    Some((queue % 256) as u32)
                }
            );
            self.indices[i].store(indices[i].into(), SeqCst);
        }
        // Lecture ICR destructive TGP et W1C ALX dans l'oracle NovaDrivers.
        let cause = nic.icr();
        if alx {
            nic.ecrire(0x1600, 32, cause)
        }
        self.reste.store(nic.cause, SeqCst);
        assert_eq!(self.avis.swap(cause, SeqCst), 0);
        cause
    }
}
struct ActifRam {
    observation: Arc<Observateur>,
    fin: Option<Constat<acquits::Cible>>,
}
impl Regie {
    fn activite(&self) -> Option<&Observateur> {
        Some(&self.reseau.as_ref()?.observation)
    }
    fn constat_actif(&self, c: acquits::Cible) -> Option<Constat<acquits::Cible>> {
        let o = self.activite()?;
        let fin = self.reseau.as_ref()?.fin?;
        let b = fin.pour(&c)?;
        (c == self.transport().cible
            && !o.arme.load(SeqCst)
            && o.cause() == 0
            && o.purges.load(SeqCst) == 2
            && !o.manque.load(SeqCst)
            && !self.transport().pointeurs.get())
        .then_some(())?;
        for (i, x) in [b.tx, b.rx].iter().enumerate() {
            (x.soldes == x.depots
                && x.termines == o.fins[i].load(SeqCst)
                && x.depots == o.offres[i].load(SeqCst) as u64
                && x.soldes % 256 == o.indices[i].load(SeqCst) as u64)
                .then_some(())?;
        }
        Some(fin)
    }
    fn repos_modele(&self) -> Option<ReposActif> {
        let o = self.activite()?;
        let t = self.transport();
        (!o.arme.load(SeqCst)
            && o.cause() == 0
            && t.cfg.lire(4) == 0x80100402
            && t.ordres.get() == if t.alx { 4 } else { 3 })
        .then_some(())?;
        Some(if t.alx {
            ReposActif::Alx {
                mac: t.bar.lire(0x1410),
                mdio: t.bar.lire(0x1414),
            }
        } else {
            ReposActif::Tgp {
                anneaux: t.cfg.lire(0xe4) as u16,
                mdic: t.bar.lire(0x20),
            }
        })
    }
}
impl ActivitePersistante<'static, u64> for Regie {
    fn verifier_activite(
        &self,
        cle: &u64,
        lot: &Lot,
        temoin: &Intervalle,
        v: &VuePubliee<'_>,
        plan: &PlanAnneaux,
        etape: BorneActive,
        b: Bilan,
    ) -> Option<()> {
        let o = self.activite()?;
        let t = self.transport();
        let h = &t.sonde.as_ref()?.historique;
        for (memoire, adresse) in h.positions.iter().zip([
            std::ptr::from_ref(self).addr(),
            std::ptr::from_ref(lot).addr(),
            std::ptr::from_ref(temoin).addr(),
            lot.pages.as_ptr().addr(),
            v.cartes.as_ptr().addr(),
        ]) {
            assert_eq!(memoire.load(SeqCst), adresse);
        }
        assert_eq!(bilan(), self.initial);
        assert!(Arc::ptr_eq(h, &temoin.historique));
        o.relever(b);
        (o.droits.load(SeqCst)
            && h.couvert.load(SeqCst)
            && h.ruptures.load(SeqCst) == temoin.origine
            && *plan == t.attendu()
            && self.verifier_lot(cle, lot, v.canal, v.cible, v.destination, v.cartes)? == v.bar
            && t.cible == v.cible
            && t.cfg.lire(4) == 0x80100402
            && t.emprunts.get() == 1
            && t.ecrits.get() == 10
            && t.lus.get() == if t.alx { 18 } else { 20 })
        .then_some(())?;
        for (i, m) in plan.iter().enumerate() {
            (o.mots[i].load(SeqCst) == m.2).then_some(())?;
        }
        if t.alx {
            (t.image.get()? == core::array::from_fn(|i| plan[i].2)).then_some(())?;
        }
        match etape {
            BorneActive::Droit => {
                (o.prises.load(SeqCst) == 0 && !o.arme.load(SeqCst)).then_some(())
            }
            BorneActive::Suivi => {
                (o.prises.load(SeqCst) == 1 && o.arme.load(SeqCst) && t.pointeurs.get())
                    .then_some(())
            }
            BorneActive::Fin(borne) => {
                if borne == Masque && o.sceller_avant_immobilisation {
                    assert!(self.suivi.sceller());
                }
                (o.prises.load(SeqCst) == 1 && !o.manque.load(SeqCst) && o.cause() == 0)
                    .then_some(())?;
                if matches!(
                    borne,
                    Drainage
                        | PurgeAvant
                        | Iec
                        | PurgeApres
                        | DmaAvant
                        | DmaApres
                        | Sources
                        | Prets
                        | AvantRetour
                        | RetourPort
                        | Rendre
                ) {
                    (!t.pointeurs.get() && !o.arme.load(SeqCst)).then_some(())?;
                }
                if matches!(borne, Sources | Prets | AvantRetour | RetourPort | Rendre) {
                    (!t.source.get()).then_some(())?;
                    self.constat_actif(v.cible)?;
                }
                if borne == Rendre {
                    assert_eq!(h.ranges.load(SeqCst), 1);
                    assert_eq!(self.ordre.get(), 11);
                    assert_eq!(o.fermes.load(SeqCst), 1);
                    h.scelles.fetch_add(1, SeqCst);
                    if o.avant_decision.load(SeqCst) {
                        ipc::fermer_a_la_decision();
                    }
                }
                Some(())
            }
        }
    }
    fn armer_modele(&mut self, c: acquits::Cible) -> Option<()> {
        let o = self.activite()?;
        (c == self.transport().cible
            && o.droits.load(SeqCst)
            && o.prises.fetch_add(1, SeqCst) == 0)
            .then_some(())?;
        o.arme.store(true, SeqCst);
        // Le double marque son traitement en cours, sans activer de moteur PCI.
        let t = self.transport();
        if t.alx {
            t.bar.poser(0x1410, 1)
        } else {
            t.cfg.poser(0xe4, 0x100)
        }
        (!o.defaut_armement.load(SeqCst)).then_some(())
    }
    fn exposer_case(&mut self, c: acquits::Cible, rx: bool) -> Option<()> {
        let o = self.activite()?;
        (c == self.transport().cible && o.arme.load(SeqCst)).then_some(())?;
        let i = usize::from(rx);
        let fin = usize::try_from(o.fins[i].load(SeqCst)).ok()?;
        o.offres[i]
            .compare_exchange(fin, fin.checked_add(1)?, SeqCst, SeqCst)
            .ok()?;
        Some(())
    }
    fn carte(&self) -> Option<EtatCarte> {
        let o = self.activite()?;
        (!o.manque.load(SeqCst)).then_some(())?;
        Some(EtatCarte {
            cible: self.transport().cible,
            fins: core::array::from_fn(|i| o.fins[i].load(SeqCst)),
            longueurs: core::array::from_fn(|i| if o.fins[i].load(SeqCst) == 0 { 0 } else { 64 }),
            indices: [
                u8::try_from(o.indices[0].load(SeqCst)).ok()?,
                u8::try_from(o.indices[1].load(SeqCst)).ok()?,
            ],
            causes: o.cause(),
        })
    }
    fn acquitter_avis(
        &mut self,
        _: &u64,
        _: &Self::Lot,
        _: &Self::Temoin,
        _: &reservation::VuePubliee<'_>,
        origine: super::super::super::port_oem::OrigineCause,
        _: &mut Option<super::super::super::port_oem::CaptureCause>,
        ouvert: &mut dyn FnMut() -> bool,
    ) -> Option<()> {
        ouvert().then_some(())?;
        let c = origine.cible;
        let cause = match (self.transport().alx, origine.rx) {
            (false, false) => 1,
            (false, true) => 128,
            (true, false) => 0x8000,
            (true, true) => 0x10000,
        };
        let o = self.activite()?;
        (c == self.transport().cible && o.reste.load(SeqCst) == 0).then_some(())?;
        o.avis.compare_exchange(cause, 0, SeqCst, SeqCst).ok()?;
        o.acquittes.fetch_add(1, SeqCst);
        Some(())
    }
    fn prendre_actif(&mut self) -> Option<Port<'static, u64>> {
        self.extraire_exclusif()
    }
    fn immobiliser(&mut self, c: acquits::Cible, fin: Constat<acquits::Cible>) -> Option<()> {
        let o = self.activite()?;
        let t = self.transport();
        (t.cible == c
            && !self.suivi.ouvert()
            && self.ordre.get() == 2
            && o.cause() == 0
            && o.arme.swap(false, SeqCst)
            && o.fermes.fetch_add(1, SeqCst) == 0)
            .then_some(())?;
        let b = fin.pour(&c)?;
        for (i, x) in [b.tx, b.rx].iter().enumerate() {
            (o.offres[i].load(SeqCst) as u64 == x.soldes
                && o.fins[i].load(SeqCst) == x.soldes
                && x.soldes > 0)
                .then_some(())?;
        }
        if t.alx {
            t.bar.poser(0x1410, 0);
            if !o.lien.load(SeqCst) {
                t.bar.poser(0x1414, 1 << 27)
            }
        } else {
            t.cfg.poser(0xe4, 0);
            t.bar.poser(
                0x20,
                if o.lien.load(SeqCst) {
                    1 << 28
                } else {
                    1 << 29
                },
            );
        }
        if o.sceller_pendant_immobilisation {
            assert!(self.suivi.sceller());
        }
        self.reseau.as_mut()?.fin = Some(fin);
        Some(())
    }
    fn ranger_actif(&mut self, p: Port<'static, u64>) -> Option<()> {
        self.ranger_exclusif(p)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum ActCas {
    Vol(CanalAncien, LivraisonAncienne),
    Tours(Serie),
    TxPuisRx,
    RxPuisTx,
    DecisionPuisMort,
    FermetureAvantDecision,
    ScelleAvantImmobilisation,
    ScellePendantImmobilisation,
    AvantArmement,
    Rupture,
    ActivationIncertaine,
    FermetureEnCours,
    Revocation,
    MortEncours,
    MortAvecCause,
    RefusSansAvis,
    ObservationAbsente,
    MauvaisRang,
    AdresseTx,
    LargeurRx,
    AvisSansFin,
    TxDu,
    RxDu,
    RetourAltere,
    HorsCase,
    TamponAltere,
    DernierePage,
    CauseTardive,
    PerteAutorite,
    Purge,
    PerteRangement,
    Pointeurs,
    ReposIncertain,
    Attente(u32),
    Relecture(u32),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Serie {
    PremierRetour,
    DeuxRetours,
    Asymetrique,
    AncienneFin,
    FinPrematuree,
    Occupee,
    Absente,
    Rupture,
    Perte,
    Cause,
    SansWait,
}
impl Serie {
    fn rendu(self) -> bool {
        matches!(
            self,
            Self::PremierRetour | Self::DeuxRetours | Self::Asymetrique
        )
    }
    fn attendus(self) -> [u64; 6] {
        match self {
            Self::PremierRetour => [257; 6],
            Self::DeuxRetours => [513; 6],
            Self::Asymetrique => [257, 257, 257, 3, 3, 3],
            Self::Occupee | Self::Rupture => [1, 1, 1, 256, 256, 256],
            Self::Cause | Self::SansWait => [1, 1, 1, 257, 257, 257],
            _ => [1, 1, 1, 257, 256, 256],
        }
    }
}

fn motif(rang: u64, rx: bool) -> [u8; 64] {
    let mut m = [0; 64];
    m[..6].fill(if rx { 2 } else { 4 });
    m[6..12].fill(if rx { 4 } else { 2 });
    m[12..14].copy_from_slice(&[0x88, 0xb5]);
    m[14] = if rx { 0xa5 } else { 0x5a };
    for (i, p) in m[15..].iter_mut().enumerate() {
        *p = rang.to_le_bytes()[i % 8] ^ i as u8 ^ if rx { 0x55 } else { 0xaa };
    }
    m
}

// Les offres passent par le port et le dépôt, les fins par la carte
// NovaDrivers sur les mêmes cadres. Les fautes sont imposées en série.
fn echanger(
    serie: Serie,
    alx: bool,
    c: acquits::Cible,
    mut pilote: ethernet_pci::port::Port,
    bail: ethernet_v1::Binding,
    nic: &mut Nic,
    bus: &mut BusDuLot,
    o: &Observateur,
    h: &SondePlan,
    cadres: impl Fn() -> Vec<u64>,
    debut: &[u64],
) -> Issue {
    use Geste::*;
    use Serie::*;
    use ethernet_pci::selection::Profil;
    let profil = if alx { Profil::AlxB0 } else { Profil::I219Tgp };
    let mut compte = [0u64; 6];
    let mut sommes = [0xcbf29ce484222325u64; 2];
    let mut rangs = [0u64; 2];
    let fin = if serie == DeuxRetours { 513 } else { 257 };
    let fermeture = DemandeActive {
        cible: c,
        rx: false,
        rang: 0,
        index: 0,
        geste: Fermer,
    };
    for n in 1..=fin {
        let tx = serie.rendu() || n == 1;
        let rx = serie != Asymetrique || matches!(n, 1 | 256 | 257);
        let mut demandes = [None; 2];
        for i in 0..2 {
            if ![tx, rx][i] {
                continue;
            }
            let reception = i == 1;
            let k = 3 * i;
            let rang = rangs[i].checked_add(1).unwrap();
            let index = ((rang - 1) % 256) as u8;
            let mut charge = [0; 64];
            let d = if reception {
                pilote.preter_rx(bail).unwrap()
            } else {
                pilote
                    .emettre(bail, 0, &motif(rang, false), &mut charge)
                    .unwrap()
            };
            assert_eq!((d.index, d.serie), (index, rang));
            let pas = if alx && reception { 8 } else { 16 };
            assert_eq!(d.longueur, pas);
            let q = DemandeActive {
                cible: c,
                rx: reception,
                rang,
                index,
                geste: Deposer {
                    descripteur: d.octets,
                    largeur: d.longueur,
                    charge: if reception { &[] } else { &charge },
                },
            };
            if rang == 257 {
                match serie {
                    Occupee => {
                        // Un ancien RRD réapparu ou un writeback TGP altéré.
                        bus.cpu(if alx { 0x300f } else { 0x2008 }, &[0x80]);
                        return ipc::agir(q);
                    }
                    Rupture => {
                        h.historique.couvert.store(false, SeqCst);
                        h.historique.ruptures.fetch_add(1, SeqCst);
                        h.historique.couvert.store(true, SeqCst);
                        return ipc::agir(q);
                    }
                    _ => (),
                }
            }
            if matches!(rang, 1 | 257 | 513) {
                for (r, j) in [(0, 0), (u64::MAX, 254), (rang, 1)] {
                    assert_eq!(
                        ipc::agir(DemandeActive {
                            rang: r,
                            index: j,
                            ..q
                        }),
                        Issue::Refus
                    );
                }
            }
            assert_eq!(ipc::agir(q), Issue::Maintenu);
            compte[k] += 1;
            assert_eq!(o.soldes(), compte);
            let a = (if reception { 8192 } else { 4096 }) + u64::from(pas) * u64::from(index);
            assert_eq!(
                bus.lecture_cpu(a, usize::from(pas)),
                &d.octets[..usize::from(pas)]
            );
            if alx && reception {
                assert_eq!(bus.lecture_cpu(0x3000 + 16 * u64::from(index), 16), [0; 16]);
            }
            if matches!(rang,255..=257|511..=513) {
                assert_eq!(ipc::agir(q), Issue::Refus);
                assert_eq!(
                    ipc::agir(DemandeActive {
                        rang: rang + 1,
                        index: index.wrapping_add(1),
                        ..q
                    }),
                    Issue::Refus
                );
                if rang > 256 {
                    for geste in [Avis, Observer, Solder] {
                        assert_eq!(
                            ipc::agir(DemandeActive {
                                rang: rang - 256,
                                geste,
                                ..q
                            }),
                            Issue::Refus
                        );
                    }
                }
                assert_eq!(o.soldes(), compte);
            }
            let w = ethernet_pci::registres::producteur(profil, !reception, d.index);
            nic.ecrire(w.offset, w.bits, w.valeur);
            // La charge a été consommée au dépôt. Les étapes suivantes
            // conservent uniquement l'identité de cette opération.
            demandes[i] = Some(DemandeActive { cible: c, rx: reception, rang, index, geste: Avis });
        }
        if n == 257 && serie == FinPrematuree {
            // Le retour du rang 1 réapparaît sans progression de la carte.
            let mut mot = [0; 16];
            if alx {
                mot[2] = 1;
                mot[12] = 68;
                mot[15] = 128;
            } else {
                mot[8] = 3;
                mot[12] = 64;
            }
            bus.cpu(if alx { 0x3000 } else { 0x2000 }, &mot);
            let q = demandes[1].unwrap();
            return ipc::agir(DemandeActive {
                geste: Observer,
                ..q
            });
        }
        if n == 257 && serie == Perte {
            ipc::perte_processus();
            return ipc::agir(fermeture);
        }
        let premier = (n % 2) as usize;
        for i in [premier, 1 - premier] {
            let Some(q) = demandes[i] else { continue };
            let k = 3 * i;
            let rang = q.rang;
            let index = q.index;
            let p = |geste| ipc::agir(DemandeActive { geste, ..q });
            let m = motif(rang, q.rx);
            let addr = (if q.rx { RX } else { TX }) + 2048 * u64::from(index);
            if q.rx {
                nic.injecter(bus, &m);
            } else {
                assert_eq!(nic.transmettre(bus), m);
            }
            let cause = o.prendre(nic, alx);
            if n == 257 {
                if serie == Absente {
                    o.manque.store(true, SeqCst);
                    return p(Avis);
                }
                if serie == AncienneFin {
                    // Même indice et même forme de retour, ancienne fin absolue.
                    assert_eq!(o.indices[1].load(SeqCst), 1);
                    o.fins[1].store(1, SeqCst);
                    return p(Avis);
                }
            }
            assert_eq!(p(Avis), Issue::Maintenu);
            assert_eq!(o.soldes(), compte);
            let irq = pilote.irq(bail, cause).unwrap();
            assert_eq!((irq.rx, irq.tx), (q.rx, !q.rx));
            if rang > 256 && index == 0 {
                for geste in [Avis, Observer, Solder] {
                    assert_eq!(
                        ipc::agir(DemandeActive {
                            rang: rang - 256,
                            geste,
                            ..q
                        }),
                        Issue::Refus
                    );
                }
                assert_eq!(p(Avis), Issue::Refus);
                assert_eq!(o.soldes(), compte);
            }
            assert_eq!(p(Observer), Issue::Maintenu);
            compte[k + 1] += 1;
            let octets = bus.lecture_cpu(addr, 64);
            assert_eq!(octets, m);
            if q.rx {
                let fin = bus
                    .lecture_cpu((if alx { 12288 } else { 8192 }) + 16 * u64::from(index), 16)
                    .try_into()
                    .unwrap();
                assert_eq!(
                    pilote.recevoir(bail, index, rang, &fin, &octets).unwrap(),
                    ethernet_pci::silicium::Rx::Trame(64)
                );
            } else if alx {
                assert_eq!(
                    pilote.cons_alx(bail, nic.consommateur_alx(), rang).unwrap(),
                    1
                );
            } else {
                let fin = bus
                    .lecture_cpu(4096 + 16 * u64::from(index), 16)
                    .try_into()
                    .unwrap();
                assert_eq!(pilote.dd_intel(bail, index, rang, &fin).unwrap(), 1);
            }
            if index == 0 {
                assert_eq!(p(Observer), Issue::Refus);
                assert_eq!(o.soldes(), compte);
            }
            assert_eq!(p(Solder), Issue::Maintenu);
            compte[k + 2] += 1;
            if index == 0 {
                assert_eq!(p(Solder), Issue::Refus);
            }
            assert_eq!(o.soldes(), compte);
            if alx && q.rx {
                assert_eq!(bus.lecture_cpu(0x3000 + 16 * u64::from(index), 16), [0; 16]);
            }
            rangs[i] = rang;
            for x in octets {
                sommes[i] = (sommes[i] ^ u64::from(x)).wrapping_mul(0x100000001b3);
            }
            if matches!(rang,255..=257|511..=513) {
                assert_eq!(cadres(), debut);
                println!(
                    "OEM borne alx={alx} serie={serie:?} rx={} rang={rang} index={index} tampon={addr} fin={} prochain={} journal={compte:?} cumul={:016x}",
                    q.rx,
                    o.fins[i].load(SeqCst),
                    o.indices[i].load(SeqCst),
                    sommes[i]
                );
            }
        }
    }
    assert_eq!(pilote.sceller_rx(bail), Some([rangs[1]; 2]));
    assert_eq!(o.soldes(), serie.attendus());
    if serie == Cause {
        o.reste.store(if alx { 0x10000 } else { 128 }, SeqCst);
    }
    ipc::agir(fermeture)
}

fn exercer_actif(alx: bool, cas: ActCas) {
    use ActCas as F;
    use Geste::*;
    use ethernet_pci::selection::Profil;
    let panne = match cas {
        F::Tours(Serie::SansWait) => Panne::Attente(5),
        F::Attente(i) => Panne::Attente(i),
        F::Relecture(i) => Panne::Relire(i),
        _ => Panne::Aucune,
    };
    let (token, lot) = preparer(alx, panne);
    let initial = bilan();
    let n = if alx { 264 } else { 263 };
    let c = lot.cible;
    let (mut pilote, bail) = ouvrir_pilote(alx, &lot);
    let h = Arc::new(SondePlan {
        cas: CasPlan::Nominal,
        historique: Arc::default(),
        adresse: 0.into(),
        prises: 0.into(),
        controles: 0.into(),
        ecrits: 0.into(),
        lus: 0.into(),
    });
    let mut t = Transport::neuf(c, alx, Faute::Aucune);
    let attendu = t.attendu();
    t.sonde = Some(h.clone());
    let suivi = &h.historique;
    suivi.couvert.store(true, SeqCst);
    let preuve = Intervalle {
        origine: 0,
        historique: suivi.clone(),
        veto: None,
    };
    let o = Arc::new(Observateur {
        sceller_avant_immobilisation: cas == F::ScelleAvantImmobilisation,
        sceller_pendant_immobilisation: cas == F::ScellePendantImmobilisation,
        ..Observateur::default()
    });
    o.droits.store(true, SeqCst);
    let mut r = regie(None);
    r.ecart = match cas {
        // Contre-épreuve séparée du fournisseur qui a omis une
        // lecture en vol au drainage, puis contredit sa première mesure.
        F::Vol(CanalAncien::Lecture, LivraisonAncienne::Apres) => Ecart::Contradiction,
        F::Pointeurs => Ecart::Pointeurs,
        F::PerteRangement => Ecart::PerteAuRetour,
        F::Purge => Ecart::Manque(4),
        _ => Ecart::Aucun,
    };
    r.ram = Some(t);
    r.reseau = Some(ActifRam {
        observation: o.clone(),
        fin: None,
    });
    let objet = Detention::avec_activite(71, r, lot, preuve);
    assert_eq!(ipc::installer(Box::new(objet)), Issue::Publie);
    let cadres = || {
        let slot = UNITES.lock();
        voisin(&slot[0]);
        let d = &slot[0].domaines[0];
        assert!(!d.moteurs && !d.emprunt);
        assert_eq!(d.token, Some(token));
        assert_eq!(d.irq, Some((6, 0x56)));
        assert_eq!(d.destination_privee, Some(1));
        d.pages
            .iter()
            .chain(&d.arbre)
            .map(|p| p.pa)
            .collect::<Vec<_>>()
    };
    let debut = cadres();
    assert_eq!(debut.len(), n);
    let demande = |rx, geste| DemandeActive {
        cible: c,
        rx,
        rang: u64::from(!matches!(geste, Armer | Fermer)),
        index: 0,
        geste,
    };
    let agir = |rx, geste| ipc::agir(demande(rx, geste));
    assert_eq!(agir(false, Armer), Issue::Refus);
    pilote
        .soumettre_anneaux(bail, |mots| {
            let p = mots.map(|m| (m.offset, m.bits, m.valeur));
            assert_eq!(p, attendu);
            ipc::programmer_detenu(reservation::Proposition(c, p)) == Issue::Programme
        })
        .unwrap();
    assert_eq!(cadres(), debut);
    assert_eq!(ipc::retirer_detenu(), Issue::Refus);
    let mut nic = Nic::nouveau(!alx);
    for (i, (off, bits, _)) in attendu.iter().copied().enumerate() {
        nic.ecrire(off, bits, o.mots[i].load(SeqCst));
    }
    assert!(nic.bases_valides());
    let profil = if alx { Profil::AlxB0 } else { Profil::I219Tgp };
    let mut bus = BusDuLot(token);
    let mut trame = [0x35; 64];
    trame[..6].fill(4);
    trame[6..12].fill(2);
    trame[12..14].copy_from_slice(&[0x88, 0xb5]);
    let mut retour = trame;
    retour[..6].fill(2);
    retour[6..12].fill(4);
    retour[63] = 0x79;
    let mut partiel = [0; 6];
    let issue = (|| {
        ipc::refuser_actif_etranger(demande(false, Armer));
        if cas == F::AvantArmement {
            ipc::fermeture();
            return agir(false, Armer);
        }
        if cas == F::ActivationIncertaine {
            o.defaut_armement.store(true, SeqCst);
            return agir(false, Armer);
        }
        assert_eq!(agir(false, Armer), Issue::Maintenu);
        assert_eq!(agir(false, Armer), Issue::Refus);
        assert_eq!(
            ipc::programmer_detenu(reservation::Proposition(c, attendu)),
            Issue::Refus
        );
        assert_eq!(ipc::retirer_detenu(), Issue::Refus);
        pilote
            .lien(bail, [0x24; 2], if alx { 0xa800 } else { 0x83 })
            .unwrap();
        o.lien.store(true, SeqCst);
        if let F::Tours(serie) = cas {
            return echanger(
                serie, alx, c, pilote, bail, &mut nic, &mut bus, &o, &h, cadres, &debut,
            );
        }
        let mut charge = [0; 64];
        let tx = pilote.emettre(bail, 0, &trame, &mut charge).unwrap();
        let rx = pilote.preter_rx(bail).unwrap();
        assert_eq!(charge, trame);
        for (reception, d) in [(false, tx), (true, rx)] {
            let mut mot = d.octets;
            let mut longueur = d.longueur;
            if !reception && cas == F::AdresseTx {
                mot[if alx { 8 } else { 0 }] ^= 8;
            }
            if reception && cas == F::LargeurRx {
                longueur = if alx { 16 } else { 8 };
            }
            let q = DemandeActive {
                cible: c,
                rx: reception,
                rang: d.serie,
                index: d.index,
                geste: Deposer {
                    descripteur: mot,
                    largeur: longueur,
                    charge: if reception { &[] } else { &charge },
                },
            };
            if !reception {
                assert_eq!(ipc::agir(DemandeActive { rang: 2, ..q }), Issue::Refus);
                assert_eq!(ipc::agir(DemandeActive { index: 1, ..q }), Issue::Refus);
                if cas == F::Rupture {
                    suivi.couvert.store(false, SeqCst);
                    suivi.ruptures.fetch_add(1, SeqCst);
                    suivi.couvert.store(true, SeqCst);
                    return ipc::agir(q);
                }
                if cas == F::FermetureEnCours {
                    ipc::conflit(true);
                    return ipc::agir(q);
                }
            } else if cas == F::Revocation {
                ipc::revoquer();
                return ipc::agir(q);
            }
            if mot != d.octets || longueur != d.longueur {
                return ipc::agir(q);
            }
            assert_eq!(ipc::agir(q), Issue::Maintenu);
            assert_eq!(ipc::agir(q), Issue::Refus);
            let w = ethernet_pci::registres::producteur(profil, !reception, d.index);
            nic.ecrire(w.offset, w.bits, w.valeur);
        }
        assert_eq!(o.soldes(), [1, 0, 0, 1, 0, 0]);
        assert_eq!(cadres(), debut);
        assert_eq!(agir(false, Solder), Issue::Refus);
        assert_eq!(agir(true, Observer), Issue::Refus);
        match cas {
            F::MortEncours => {
                ipc::perte_processus();
                return agir(false, Observer);
            }
            F::AvisSansFin => {
                o.avis.store(if alx { 0x8000 } else { 1 }, SeqCst);
                return agir(false, Avis);
            }
            F::DernierePage => {
                UNITES.lock()[0].domaines[0]
                    .arbre
                    .last()
                    .unwrap()
                    .mem
                    .w64(4088, 1);
                return agir(false, Avis);
            }
            F::HorsCase => {
                UNITES.lock()[0].domaines[0].pages[1].mem.w64(4088, 1);
                return agir(false, Avis);
            }
            _ => (),
        }
        let premier = matches!(
            cas,
            F::RxPuisTx | F::TxDu | F::RetourAltere | F::TamponAltere
        );
        for (i, sens) in [premier, !premier].into_iter().enumerate() {
            if sens {
                nic.injecter(&mut bus, &retour);
            } else {
                assert_eq!(nic.transmettre(&mut bus), trame);
            }
            let cause = o.prendre(&mut nic, alx);
            if i == 0 {
                if let F::Vol(canal, borne) = cas {
                    assert!(!sens);
                    assert_eq!(o.soldes(), [1,0,0,1,0,0]);
                    assert!(o.vol.set(Vol::engager(&bus, c, canal, borne, cause, trame)).is_ok());
                    // Veto indépendant si le chemin atteignait la décision de rendu.
                    o.avant_decision.store(true, SeqCst);
                }
                match cas {
                    F::MortAvecCause => {
                        ipc::perte_processus();
                        return agir(sens, Avis);
                    }
                    F::ObservationAbsente => {
                        o.manque.store(true, SeqCst);
                        return agir(sens, Avis);
                    }
                    F::MauvaisRang => {
                        o.fins[0].store(2, SeqCst);
                        return agir(sens, Avis);
                    }
                    F::RefusSansAvis => {
                        assert_eq!(agir(sens, Observer), Issue::Refus);
                        return agir(false, Fermer);
                    }
                    _ => (),
                }
            }
            let avant = o.soldes();
            let mut vieille = demande(sens, Avis);
            vieille.cible.incarnation += 1;
            assert_eq!(ipc::agir(vieille), Issue::Refus);
            assert_eq!(agir(sens, Avis), Issue::Maintenu);
            assert_eq!(agir(sens, Avis), Issue::Refus);
            assert_eq!(o.soldes(), avant);
            let irq = pilote.irq(bail, cause).unwrap();
            assert_eq!((irq.rx, irq.tx), (sens, !sens));
            if cas == F::RetourAltere {
                // Altération d'une case après avis, avant la récolte.
                bus.cpu(if alx { 12288 } else { 8192 }, &[0x41]);
                return agir(sens, Observer);
            }
            assert_eq!(agir(sens, Observer), Issue::Maintenu);
            let mut observe = avant;
            observe[if sens { 4 } else { 1 }] = 1;
            assert_eq!(o.soldes(), observe);
            if sens {
                let fin = bus
                    .lecture_cpu(if alx { 12288 } else { 8192 }, 16)
                    .try_into()
                    .unwrap();
                let recu = bus.lecture_cpu(RX, 64);
                assert_eq!(recu, retour);
                assert_eq!(
                    pilote.recevoir(bail, 0, 1, &fin, &recu).unwrap(),
                    ethernet_pci::silicium::Rx::Trame(64)
                );
            } else {
                let fin = bus.lecture_cpu(4096, 16).try_into().unwrap();
                let rendu = if alx {
                    pilote.cons_alx(bail, nic.consommateur_alx(), 1)
                } else {
                    pilote.dd_intel(bail, 0, 1, &fin)
                };
                assert_eq!(rendu.unwrap(), 1);
            }
            if cas == F::TamponAltere {
                bus.cpu(RX + 63, &[0x99]);
                return agir(sens, Solder);
            }
            assert_eq!(agir(sens, Solder), Issue::Maintenu);
            assert_eq!(agir(sens, Solder), Issue::Refus);
            if i == 0 {
                partiel = o.soldes();
                if matches!(cas, F::TxDu | F::RxDu) {
                    return agir(false, Fermer);
                }
                assert_eq!(
                    partiel,
                    if sens {
                        [1, 0, 0, 1, 1, 1]
                    } else {
                        [1, 1, 1, 1, 0, 0]
                    }
                );
            }
            assert_eq!(bilan(), initial);
            assert_eq!(cadres(), debut);
        }
        assert_eq!(pilote.sceller_rx(bail), Some([1, 1]));
        assert_eq!(o.soldes(), [1; 6]);
        match cas {
            F::DecisionPuisMort => ipc::mort_apres_decision(),
            F::FermetureAvantDecision => o.avant_decision.store(true, SeqCst),
            F::CauseTardive => o.reste.store(if alx { 0x8000 } else { 1 }, SeqCst),
            F::PerteAutorite => o.droits.store(false, SeqCst),
            F::ReposIncertain => {
                o.lien.store(false, SeqCst);
                // Le témoin MDIO occupé est injecté au passage au repos.
            }
            _ => ipc::conflit(false),
        }
        agir(false, Fermer)
    })();
    let ok = matches!(cas, F::TxPuisRx | F::RxPuisTx | F::DecisionPuisMort)
        || matches!(cas,F::Tours(s) if s.rendu());
    assert_eq!(o.prises.load(SeqCst), usize::from(cas != F::AvantArmement));
    assert_eq!(suivi.extraits.load(SeqCst), suivi.ranges.load(SeqCst));
    let comptes = match cas {
        F::Tours(s) => s.attendus(),
        F::AvantArmement
        | F::ActivationIncertaine
        | F::FermetureEnCours
        | F::Rupture
        | F::AdresseTx => [0; 6],
        F::Revocation | F::LargeurRx => [1, 0, 0, 0, 0, 0],
        F::MortEncours
        | F::MortAvecCause
        | F::AvisSansFin
        | F::DernierePage
        | F::HorsCase
        | F::ObservationAbsente
        | F::MauvaisRang
        | F::RefusSansAvis
        | F::RetourAltere => [1, 0, 0, 1, 0, 0],
        F::TamponAltere => [1, 0, 0, 1, 1, 0],
        F::TxDu => [1, 0, 0, 1, 1, 1],
        F::RxDu => [1, 1, 1, 1, 0, 0],
        _ => [1; 6],
    };
    assert_eq!(o.soldes(), comptes, "{cas:?}");
    let acquittes = o.acquittes.load(SeqCst);
    assert_eq!(
        acquittes,
        if cas == F::RetourAltere {
            1
        } else {
            (comptes[1] + comptes[4]) as usize
        }
    );
    assert_eq!(suivi.extraits.load(SeqCst), suivi.ranges.load(SeqCst));
    let fins = core::array::from_fn::<_, 2, _>(|i| o.fins[i].load(SeqCst));
    let indices = core::array::from_fn::<_, 2, _>(|i| o.indices[i].load(SeqCst));
    assert_eq!(o.offres[0].load(SeqCst) as u64, comptes[0]);
    assert_eq!(o.offres[1].load(SeqCst) as u64, comptes[3]);
    let rendu = if ok { n } else { 0 };
    let solde = bilan();
    let coups = depots();
    let qi: Vec<_> = coups.iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
    if ok {
        assert_eq!(issue, Issue::Rendu, "{cas:?} alx={alx} qi={qi:?}");
        assert_eq!(qi, [48, 80, 112, 160, 208]);
        assert_eq!(o.prises.load(SeqCst), 1);
        assert_eq!(o.purges.load(SeqCst), 2);
        assert_eq!(suivi.extraits.load(SeqCst), 1);
        assert_eq!(suivi.ranges.load(SeqCst), 1);
        ipc::vide();
        if cas == F::DecisionPuisMort {
            ipc::mort_confirmee();
        }
        let slot = UNITES.lock();
        let u = &slot[0];
        voisin(u);
        let d = &u.domaines[0];
        assert!(d.token.is_none() && d.pages.is_empty() && d.arbre.is_empty());
        assert!(
            !d.quarantaine
                && !d.did_present
                && d.route.is_none()
                && d.irq.is_none()
                && d.destination_privee.is_none()
        );
        assert_eq!((u.queue, u.sequence), (208, 5));
        u.verifier().unwrap();
    } else {
        assert_eq!(cadres(), debut);
        if matches!(
            cas,
            F::Tours(Serie::Perte)
                | F::AvantArmement
                | F::Revocation
                | F::MortEncours
                | F::MortAvecCause
        ) {
            assert_eq!(issue, Issue::Refus);
        } else {
            assert!(
                matches!(issue, Issue::Conserve(_)),
                "{cas:?} {issue:?} {qi:?}"
            );
        }
        if matches!(cas, F::ScelleAvantImmobilisation | F::ScellePendantImmobilisation) {
            assert_eq!(issue, Issue::Conserve(Phase::Retrait(Masque)));
            assert_eq!(o.fermes.load(SeqCst), usize::from(cas == F::ScellePendantImmobilisation));
            assert_eq!(o.purges.load(SeqCst), 0);
            assert_eq!(qi, [48, 80]);
        }
        if let Some(vol) = o.vol.get() {
            vol.verifier(&o, &qi);
            // Seul le témoin de lecture terminée avant scellement atteint
            // le veto de sécurité qui retient aussi les témoins sains.
            let etape = match (vol.moment, &vol.envoi) {
                (LivraisonAncienne::Avant, Envoi::Lecture { .. }) => Rendre,
                (LivraisonAncienne::Apres, _) => Sources,
                _ => Repos,
            };
            assert_eq!(issue, Issue::Conserve(Phase::Retrait(etape)));
            assert_eq!(suivi.scelles.load(SeqCst), usize::from(etape == Rendre));
            ipc::refuser_actif_etranger(demande(false, Armer));
        }
        if cas == F::FermetureAvantDecision {
            assert_eq!(qi, [48, 80, 112, 160, 208]);
            assert_eq!(suivi.ranges.load(SeqCst), 1);
        }
        if let F::Attente(i) | F::Relecture(i) = cas {
            assert_eq!(qi.len(), i as usize);
        }
        o.droits.store(true, SeqCst);
        o.manque.store(false, SeqCst);
        ipc::conserve(n - 5);
        ipc::ancienne_annulation();
        assert!(ouvrir(NIC, 8).is_err());
    }
    assert_eq!(solde, (initial.0 - rendu, initial.1 + rendu));
    assert_eq!(agir(false, Fermer), Issue::Refus);
    assert_eq!(agir(false, Armer), Issue::Refus);
    assert_eq!(ipc::retirer_detenu(), Issue::Refus);
    assert_eq!(ipc::reprendre(), Issue::Refus);
    assert!(retirer_ferme(token).is_err());
    assert_eq!(depots(), coups);
    assert_eq!(bilan(), solde);
    let prefixe = if matches!(cas, F::Tours(_)) {
        "tours"
    } else {
        "actif"
    };
    println!(
        "OEM {prefixe} alx={alx} cas={cas:?} issue={issue:?} armements={} partiel={partiel:?} journal={:?} avis={acquittes} fins={fins:?} indices={indices:?} incarnation={} did={} index={} pages={n} prises={} ranges={} purges={} qi={qi:?} rendu={rendu} reserve={} voisin=ok double=refus",
        o.prises.load(SeqCst),
        o.soldes(),
        c.incarnation,
        c.did,
        c.index,
        suivi.extraits.load(SeqCst),
        suivi.ranges.load(SeqCst),
        o.purges.load(SeqCst),
        n - rendu
    );
}
#[test]
fn refus_suivi_irq_scelle_avant_immobilisation() {
    for alx in [false, true] {
        std::thread::spawn(move || exercer_actif(alx, ActCas::ScelleAvantImmobilisation))
            .join()
            .unwrap();
    }
}

#[test]
fn refus_suivi_irq_scelle_pendant_immobilisation() {
    for alx in [false, true] {
        std::thread::spawn(move || exercer_actif(alx, ActCas::ScellePendantImmobilisation))
            .join()
            .unwrap();
    }
}

#[test]
fn retrait_actif_persistant() {
    use ActCas as F;
    for alx in [false, true] {
        for cas in [
            F::TxPuisRx,
            F::RxPuisTx,
            F::DecisionPuisMort,
            F::FermetureAvantDecision,
            F::AvantArmement,
            F::Rupture,
            F::ActivationIncertaine,
            F::FermetureEnCours,
            F::Revocation,
            F::MortEncours,
            F::MortAvecCause,
            F::RefusSansAvis,
            F::ObservationAbsente,
            F::MauvaisRang,
            F::AdresseTx,
            F::LargeurRx,
            F::AvisSansFin,
            F::TxDu,
            F::RxDu,
            F::RetourAltere,
            F::HorsCase,
            F::TamponAltere,
            F::DernierePage,
            F::CauseTardive,
            F::PerteAutorite,
            F::Purge,
            F::PerteRangement,
            F::Pointeurs,
            F::ReposIncertain,
            F::Attente(3),
            F::Attente(4),
            F::Attente(5),
            F::Relecture(3),
            F::Relecture(4),
            F::Relecture(5),
            F::Tours(Serie::PremierRetour),
            F::Tours(Serie::DeuxRetours),
            F::Tours(Serie::Asymetrique),
            F::Tours(Serie::AncienneFin),
            F::Tours(Serie::FinPrematuree),
            F::Tours(Serie::Occupee),
            F::Tours(Serie::Absente),
            F::Tours(Serie::Rupture),
            F::Tours(Serie::Perte),
            F::Tours(Serie::Cause),
            F::Tours(Serie::SansWait),
        ] {
            std::thread::spawn(move || exercer_actif(alx, cas))
                .join()
                .unwrap();
        }
    }
}
