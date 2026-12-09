// SPDX-License-Identifier: MIT
//! Banc RAM transversal. Aucune adresse matérielle, aucun producteur Live.
//! Les barrières de plateforme sont simulées, l'automate, les accès du Port,
//! la corroboration du profil et le compteur atomique sont ceux des composants.
use crate::{
    port_oem::{Ordre, Port, retrait::*, transition_initiale},
    suivi_irq::Suivi as Irq,
};
use ethernet_pci::producteur::{Bail, Preuve, Source, Variante, prise::*};
use std::cell::{Cell, RefCell, UnsafeCell};

#[repr(align(4096))]
struct Page<const N: usize>(UnsafeCell<[u32; N]>);
impl<const N: usize> Page<N> {
    fn adresse(&self) -> usize {
        self.0.get() as usize
    }
    fn lire(&self, o: usize) -> u32 {
        assert!(o % 4 == 0 && o / 4 < N);
        unsafe { self.0.get().cast::<u32>().add(o / 4).read_volatile() }
    }
    fn poser(&self, o: usize, v: u32) {
        assert!(o % 4 == 0 && o / 4 < N);
        unsafe { self.0.get().cast::<u32>().add(o / 4).write_volatile(v) }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Cas {
    Bon,
    Revoquer,
    Masque,
    Cmd,
    Perte,
    Moteur,
    Gestion,
    Imc,
    File,
    Occupe(u32),
    Horloge,
    Maitre,
    Transaction,
    Purge,
    InvalidationIrq,
    IncidentInitial,
    Traduction,
    RetourIrq,
    AvantSceau,
    ApresSceau,
    ApresRetour,
    Pret,
    AncienPilote,
    TxOuvert,
    Autre,
    Compteur,
    Phy,
    Doute,
    Epuisement,
    Borne(usize),
    MauvaisLot,
    AnneauxAbsents,
    VidangeRequise,
    AnneauxVariables,
    Mutation,
    MutationFinale,
    Abandon,
}

// Autorité persistante distincte du bail. Des ressources indisponibles restent
// occupées même si le descripteur disparaît. La seconde ligne est le voisin.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Lot {
    did: u16,
    vecteur: u8,
    bar: u64,
    pages: [u64; 3],
}
const LOCAL: Lot = Lot {
    did: 7,
    vecteur: 70,
    bar: 0x8000,
    pages: [41, 42, 45],
};
const VOISIN: Lot = Lot {
    did: 8,
    vecteur: 71,
    bar: 0x20000,
    pages: [49, 50, 53],
};
struct Titre {
    b: Bail,
    lot: Lot,
}
struct Table {
    lignes: Cell<[Option<Lot>; 2]>,
    page: Page<1024>,
    temoin: Page<1024>,
    cpu: Cell<bool>,
    dma: Cell<bool>,
    route: Cell<bool>,
    purge: Cell<bool>,
    draine: Cell<bool>,
    irq_invalidee: Cell<bool>,
    invalide: Cell<bool>,
    ferme: Cell<bool>,
    isole: Cell<bool>,
    irq: Irq,
    bornes: Cell<usize>,
    journal: RefCell<Vec<&'static str>>,
    cfg: Page<1024>,
    bar: Page<8192>,
    seq: Cell<u64>,
    lectures: Cell<u16>,
}
impl Table {
    fn neuve() -> Self {
        Self {
            lignes: Cell::new([Some(LOCAL), Some(VOISIN)]),
            page: Page(UnsafeCell::new([0; 1024])),
            temoin: Page(UnsafeCell::new([0x195a; 1024])),
            cpu: Cell::new(true),
            dma: Cell::new(true),
            route: Cell::new(true),
            purge: Cell::new(false),
            draine: Cell::new(false),
            irq_invalidee: Cell::new(false),
            invalide: Cell::new(false),
            ferme: Cell::new(false),
            isole: Cell::new(false),
            irq: Irq::neuf(),
            bornes: Cell::new(0),
            journal: RefCell::new(Vec::new()),
            cfg: Page(UnsafeCell::new([0; 1024])),
            bar: Page(UnsafeCell::new([0; 8192])),
            seq: Cell::new(6),
            lectures: Cell::new(0),
        }
    }
    fn noter(&self, s: &'static str) {
        self.journal.borrow_mut().push(s);
    }
    // Tentative du gestionnaire de réserver un nouveau lot. Les deux
    // fenêtres BAR du banc ont la même taille et sont alignées sur celle-ci.
    fn disponible(&self, demande: Lot) -> bool {
        self.lignes.get().into_iter().flatten().all(|l| {
            l.did != demande.did
                && l.vecteur != demande.vecteur
                && l.bar != demande.bar
                && demande.pages.iter().all(|p| !l.pages.contains(p))
        })
    }
    fn restituer(&self, t: Titre, b: Bail) {
        assert!(t.b == b && t.lot == LOCAL && self.reserve());
        self.lignes.set([None, Some(VOISIN)])
    }
    fn reserve(&self) -> bool {
        self.lignes.get() == [Some(LOCAL), Some(VOISIN)]
    }
}
// La source du gestionnaire compte les dépôts et retours acceptés.
// Elle ne lit jamais les curseurs privés du pilote. Le modèle de silicium
// sert à préparer la file, sans prétendre relier son bus aux barrières RAM.
struct FileRx {
    pilote: Option<ethernet_pci::port::Port>,
    annonce: Option<[u64; 2]>,
    depots: u64,
    retours: u64,
}

fn charger(tgp: bool, cas: Cas) -> FileRx {
    use crate::{modele, support::*};
    use ethernet_pci::{registres, selection::Profil, silicium::Rx};
    let profil = if tgp { Profil::I219Tgp } else { Profil::AlxB0 };
    let mut bus = modele::Bus::nouveau(tgp);
    let mut nic = modele::Nic::nouveau(tgp);
    let mut pilote = port_neuf(profil);
    for i in 0..10 {
        let w = pilote.configuration_anneaux(bail(), i).unwrap().unwrap();
        nic.ecrire(w.offset, w.bits, w.valeur);
    }
    assert!(pilote.configuration_anneaux(bail(), 10).unwrap().is_none());
    assert!(nic.bases_valides());
    bus.bme = true;
    pilote
        .lien(bail(), [0, 0x24], if tgp { 0x83 } else { 0xa800 })
        .unwrap();
    let mut depots = 0u64;
    let mut retours = 0u64;
    // Un tour complet, puis huit prêts encore ouverts à la fermeture.
    for i in 0..296u16 {
        let d = pilote.preter_rx(bail()).unwrap();
        assert_eq!((d.index, d.serie), (depots as u8, depots + 1));
        let stride = if tgp { 16u64 } else { 8 };
        assert_eq!(u64::from(d.longueur), stride);
        bus.cpu(
            0x2000 + stride * u64::from(d.index),
            &d.octets[..stride as usize],
        );
        let w = registres::producteur(profil, false, d.index);
        nic.ecrire(w.offset, w.bits, w.valeur);
        depots += 1;
        if i < 288 {
            let paquet = trame(false, 60, i);
            let statut = nic.injecter(&mut bus, &paquet);
            let lu = bus.copie(0x20_0000 + 2048 * u64::from(d.index), paquet.len());
            assert_eq!(lu, paquet);
            assert_eq!(
                pilote.recevoir(bail(), d.index, d.serie, &statut, &lu),
                Ok(Rx::Trame(lu.len()))
            );
            retours += 1;
        }
    }
    if cas == Cas::TxOuvert {
        pilote
            .emettre(bail(), 0, &trame(true, 60, 1), &mut [0; 1514])
            .unwrap();
    }
    assert_eq!((retours, depots), (288, 296));
    FileRx {
        pilote: Some(pilote),
        annonce: None,
        depots,
        retours,
    }
}

struct Gestion<'a> {
    file: FileRx,
    t: &'a Table,
    b: Bail,
    cas: Cas,
}
impl Source for Gestion<'_> {
    fn courant(&self) -> Option<Bail> {
        (!self.t.isole.get()).then_some(self.b)
    }
    fn sequence(&self, b: Bail) -> Option<u64> {
        (b == self.b).then(|| self.t.seq.get())
    }
    fn constate(&self, b: Bail, p: Preuve) -> bool {
        b == self.b
            && match p {
                Preuve::Mac | Preuve::Phy => true, // hypothèse du modèle
                Preuve::Domaine => self.t.reserve(),
                Preuve::IrqMasquee => !self.t.route.get() && !self.t.irq.incident(),
                Preuve::Drainage => self.t.draine.get(),
                Preuve::Purge => self.t.purge.get(),
                Preuve::Invalidations => self.t.invalide.get() && !self.t.dma.get(),
                Preuve::Pages | Preuve::MsiRemappe => false, // aucune admission
            }
    }
    fn commande(&self) -> Option<u16> {
        Some(self.t.cfg.lire(4) as u16)
    }
    fn registre(&self, o: u32) -> Option<u32> {
        Some(self.t.bar.lire(o as usize))
    }
    fn identite_phy(&self) -> Option<u32> {
        Some(self.b.phy ^ u32::from(self.cas == Cas::Phy))
    }
    fn anneaux_pch(&self) -> Option<u16> {
        assert!(self.b.profil == Variante::Tgp);
        self.t.lectures.set(self.t.lectures.get() + 1);
        match self.cas {
            Cas::AnneauxAbsents => None,
            Cas::VidangeRequise => Some(0x100),
            Cas::AnneauxVariables => Some(self.t.lectures.get()),
            _ => Some(0),
        }
    }
    fn transition(&self, _: Bail) -> Option<[u32; 2]> {
        None
    }
}
impl Garde for Gestion<'_> {
    fn pci(&self, _: Bail) -> Option<(u32, u32)> {
        Some((self.t.cfg.lire(0), self.t.cfg.lire(8)))
    }
    fn exclusive(&self, b: Bail) -> bool {
        self.courant() == Some(b) && self.t.reserve()
    }
    fn commuter(&mut self, _: Bail, _: u64, _: u32, _: u32) -> bool {
        panic!("écriture du lecteur")
    }
    fn apres_revocation(&self, b: Bail) -> Option<Solde> {
        if !self.exclusive(b) || self.t.cpu.get() || !self.t.invalide.get() {
            return None;
        }
        if self.cas == Cas::Compteur {
            self.t.seq.set(self.t.seq.get() + 2)
        }
        Some(Solde {
            consomme: self.file.retours,
            produit: self.file.depots,
            autres: u64::from(self.cas == Cas::Autre),
        })
    }
    fn isoler(&mut self, _: Bail) {
        self.t.isole.set(true)
    }
}
impl Autorite<Bail> for Gestion<'_> {
    type Lot = Titre;
    fn garde(&self, b: &Bail, t: &Titre, pci: (u32, u32), bar: (u64, usize)) -> Option<()> {
        if *b != t.b
            || t.lot != LOCAL
            || self.pci(*b)? != pci
            || bar != (t.lot.bar, b.taille as usize)
        {
            return None;
        }
        let n = self.t.bornes.get() + 1;
        self.t.bornes.set(n);
        (self.exclusive(*b) && self.cas != Cas::Borne(n)).then_some(())
    }
    fn revoquer(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("CPU");
        let mut cle = crate::support::bail();
        if self.cas == Cas::AncienPilote {
            cle.incarnation -= 1;
        }
        let annonce = self.file.pilote.take()?.sceller_rx(cle);
        assert_eq!(
            annonce.is_none(),
            matches!(self.cas, Cas::AncienPilote | Cas::TxOuvert)
        );
        self.file.annonce = annonce;
        self.t.cpu.set(false);
        (self.cas != Cas::Revoquer).then_some(())
    }
    fn irq(&self) -> &Irq {
        &self.t.irq
    }
    fn masquer_irq(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("masque");
        self.t.route.set(false);
        (self.cas != Cas::Masque).then_some(())
    }
    fn apres_ordre(&mut self, _: &Bail, i: usize) -> Option<()> {
        self.t.noter("ordre");
        let m = &self.t.bar;
        assert_eq!(self.t.cfg.lire(4) & 0x407, 0x402);
        if i == 0 {
            if self.b.profil == Variante::Tgp {
                assert_eq!(m.lire(0xd8), u32::MAX);
                if self.cas != Cas::Imc {
                    m.poser(0xd0, 0)
                }
            }
            if self.cas == Cas::Cmd {
                self.t.cfg.poser(4, 0x80100002)
            }
            if self.cas == Cas::Perte {
                m.poser(0xf00, 0)
            }
            if self.cas == Cas::Gestion {
                m.poser(0x5820, 1)
            }
        }
        if i == 2 && self.cas == Cas::Moteur {
            m.poser(0x400, 2)
        }
        if i == 3 && self.cas == Cas::File {
            m.poser(0x1590, 32)
        }
        if let Cas::Occupe(bit) = self.cas {
            if i == 3 {
                m.poser(0x1410, bit)
            }
        }
        if i == 2 && self.cas == Cas::Horloge {
            m.poser(0x5f04, 0)
        }
        if i == 2 && self.cas == Cas::Maitre {
            m.poser(8, 0x80000)
        }
        Some(())
    }
    fn drainer(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("drainage");
        if self.cas == Cas::Transaction {
            return None;
        }
        self.t.draine.set(true);
        Some(())
    }
    fn purger_irq(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("purge");
        if self.cas == Cas::Purge {
            return None;
        }
        if self.cas == Cas::RetourIrq {
            self.t.irq.signaler(true)
        }
        self.t.purge.set(true);
        Some(())
    }
    fn invalider_irq(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("retrait IRQ");
        assert!(!self.t.route.get() && self.t.purge.get());
        if self.cas == Cas::InvalidationIrq {
            return None;
        }
        self.t.irq_invalidee.set(true);
        Some(())
    }
    fn invalider_dma(&mut self, _: &Bail) -> Option<()> {
        assert!(self.t.irq_invalidee.get() && self.t.draine.get());
        self.t.noter("retrait DMA");
        self.t.dma.set(false);
        if self.cas == Cas::Traduction {
            return None;
        } // retrait demandé, achèvement inconnu
        let seq = if self.cas == Cas::Epuisement {
            u64::MAX - 1
        } else {
            self.t.seq.get()
        };
        self.t.seq.set(seq.checked_add(2)?);
        self.t.invalide.set(true);
        Some(())
    }
    type Constat = FinMasquee;
    fn corroborer(&self, b: &Bail) -> Option<FinMasquee> {
        self.t.noter("profil");
        let mut rx = self.file.annonce?;
        if self.cas == Cas::Pret {
            // Mêmes indices modulo 256, même nombre de prêts, mauvais tour.
            rx = rx.map(|v| v - 256);
        }
        confirmer_fin_masquee(self, *b, self.t.seq.get(), rx)
    }
    fn fermer_sources(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("sources");
        if self.cas == Cas::AvantSceau {
            self.t.irq.signaler(true)
        }
        if self.cas == Cas::Mutation {
            self.t.seq.set(self.t.seq.get() + 2)
        }
        self.t.ferme.set(true);
        Some(())
    }
    fn confirme_scellement(&self, b: &Bail, avant: &FinMasquee) -> Option<()> {
        let apres = self.t.journal.borrow().contains(&"scellé");
        self.t.noter(if apres { "rendu" } else { "scellé" });
        if self.cas == Cas::ApresSceau || (apres && self.cas == Cas::ApresRetour) {
            self.t.irq.signaler(true);
        }
        if apres && self.cas == Cas::MutationFinale {
            self.t.seq.set(self.t.seq.get() + 2)
        }
        let solde = self.apres_revocation(*b)?;
        avant.concorde(*b, self.t.seq.get(), solde).then_some(())?;
        (self.t.ferme.get() && self.t.irq.nombre() == 1 && self.cas != Cas::Doute).then_some(())
    }
    fn isoler(&mut self, b: &Bail) {
        self.t.noter("isolement");
        Garde::isoler(self, *b)
    }
}

fn parcours(profil: Variante, cas: Cas) -> usize {
    let t = Table::neuve();
    let tgp = profil == Variante::Tgp;
    let (id, cr) = if tgp {
        (0x15fc8086, 0x02000020)
    } else {
        (0xe0a11969, 0x02000010)
    };
    let titres = [
        (0, id),
        (4, 0x80100402),
        (8, cr),
        (12, 0),
        (16, 0x8000),
        (52, 128),
        (128, 0x30001),
    ];
    for (o, v) in titres {
        t.cfg.poser(o as usize, v)
    }
    t.bar.poser(0x5f04, 4096);
    t.bar.poser(0xf00, 0x12340000);
    let cle = crate::support::bail();
    let b = Bail {
        boot: [
            u64::from_le_bytes(cle.boot[..8].try_into().unwrap()),
            u64::from_le_bytes(cle.boot[8..].try_into().unwrap()),
        ],
        ids: [cle.port, cle.owner, cle.channel, cle.incarnation, cle.epoch],
        profil,
        phy: 0x12345001,
        taille: 32768,
    };
    // ECAM et BAR sont des pages de RAM alignées, sous exclusion sur ce fil.
    // Les accès volatils portent sur UnsafeCell. Aucune adresse matérielle.
    let mut p = unsafe {
        Port::lier(
            b,
            t.cfg.adresse(),
            t.bar.adresse(),
            32768,
            LOCAL.bar,
            id,
            cr,
            &titres,
        )
    }
    .unwrap();
    let (transition, n) = transition_initiale(&p).unwrap();
    p.appliquer(&b, Ordre::Prendre, Some(transition)).unwrap();
    assert_eq!(n, if tgp { 3 } else { 4 });
    // Simuler le début du retrait, BME déjà fermé. Les bits hors masque
    // doivent survivre aux ordres du port.
    if tgp {
        t.bar.poser(0xd0, 1);
        t.bar.poser(0x100, 6);
        t.bar.poser(0x400, 6);
    } else {
        t.bar.poser(0x1604, 1);
        t.bar.poser(0x15a0, 0x80000004);
        t.bar.poser(0x1590, 36);
        t.bar.poser(0x1480, 7);
    }
    assert!(t.irq.ouvrir());
    t.irq.signaler(true);
    let mut bail = Retenue::lier(
        p,
        Gestion {
            t: &t,
            b,
            cas,
            file: charger(tgp, cas),
        },
        Titre {
            b,
            lot: if cas == Cas::MauvaisLot {
                VOISIN
            } else {
                LOCAL
            },
        },
    );
    if cas == Cas::Abandon {
        drop(bail);
        assert!(t.isole.get() && t.reserve() && t.irq.incident());
        return 0;
    }
    let mut vieux = b;
    vieux.ids[3] -= 1;
    // Utilisation CPU témoin sous l'exclusion du banc. Le veto du courtier
    // est nécessaire même lorsque le retrait des anciennes délégations échoue.
    let ecrire = |r: &mut Retenue<'_, Bail, Gestion<'_>>, cle: &Bail, x: u32| {
        if r.interdit(cle) || !t.cpu.get() || !t.reserve() {
            return false;
        }
        t.page.poser(0, x);
        true
    };
    assert!(!ecrire(&mut bail, &vieux, 9));
    assert!(matches!(bail.retirer(&vieux), Err(Refus::Perime)));
    assert!(t.cpu.get() && t.reserve() && t.journal.borrow().is_empty());
    assert_eq!(
        ecrire(&mut bail, &b, 7),
        !matches!(cas, Cas::MauvaisLot | Cas::Borne(1))
    );
    let initial = t.page.lire(0);
    if cas == Cas::IncidentInitial {
        t.irq.bloquer()
    }
    let resultat = bail.retirer(&b);
    assert!(bail.interdit(&b) && !ecrire(&mut bail, &b, 11));
    assert_eq!(t.page.lire(0), initial);
    assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));

    let bornes = t.bornes.get();
    let journal = t.journal.borrow().clone();
    assert!(t.reserve());
    if cas == Cas::Bon {
        let rendu = resultat.unwrap_or_else(|e| panic!("{e:?}"));
        assert!(rendu.b == b && !bail.en_quarantaine());
        assert!(!t.cpu.get() && !t.dma.get() && !t.route.get() && !t.irq.incident());
        assert!(t.purge.get() && t.draine.get() && t.invalide.get() && t.ferme.get());
        assert_eq!(t.cfg.lire(4), 0x80100402);
        assert_eq!(t.bar.lire(0xf00), 0x12340000);
        for &o in if tgp {
            &[0x100, 0x400][..]
        } else {
            &[0x15a0, 0x1590, 0x1480][..]
        } {
            assert_eq!(t.bar.lire(o), 4);
        }
        let mut attendu = vec!["CPU", "masque"];
        attendu.extend(std::iter::repeat_n("ordre", n));
        attendu.extend([
            "drainage",
            "purge",
            "retrait IRQ",
            "retrait DMA",
            "profil",
            "sources",
            "scellé",
            "profil",
            "rendu",
        ]);
        assert_eq!(journal, attendu);
        // Le gestionnaire seul remet le lot dans la réserve, une seule fois.
        t.restituer(rendu, b);
        assert!(matches!(bail.retirer(&b), Err(Refus::DejaRendu)));
    } else {
        assert!(matches!(resultat, Err(Refus::Quarantaine)), "{cas:?}");
        assert!(bail.en_quarantaine() && t.isole.get() && t.irq.incident());
        assert_eq!(journal.last(), Some(&"isolement"));
        if cas == Cas::IncidentInitial {
            assert_eq!(journal, ["isolement"])
        }
        if cas == Cas::InvalidationIrq {
            assert!(t.dma.get() && !t.irq_invalidee.get())
        }
        // Ne pas confondre interdiction logicielle et révocation CPU achevée.
        assert!(!t.cpu.get() || t.isole.get());
        assert!(matches!(bail.retirer(&b), Err(Refus::Quarantaine)));
        assert!(t.reserve());
        let dernier = journal.iter().rev().nth(1).copied();
        match cas {
            Cas::Revoquer => assert_eq!(dernier, Some("CPU")),
            Cas::Masque => assert_eq!(dernier, Some("masque")),
            Cas::Transaction => assert_eq!(dernier, Some("drainage")),
            Cas::Purge | Cas::RetourIrq => assert_eq!(dernier, Some("purge")),
            Cas::InvalidationIrq => assert_eq!(dernier, Some("retrait IRQ")),
            Cas::Traduction | Cas::Epuisement => assert_eq!(dernier, Some("retrait DMA")),
            Cas::Pret
            | Cas::AncienPilote
            | Cas::TxOuvert
            | Cas::Autre
            | Cas::Compteur
            | Cas::Phy
            | Cas::AnneauxAbsents
            | Cas::VidangeRequise
            | Cas::AnneauxVariables => assert_eq!(dernier, Some("profil")),
            Cas::AvantSceau => assert_eq!(dernier, Some("sources")),
            Cas::Mutation | Cas::Doute | Cas::ApresSceau => assert_eq!(dernier, Some("scellé")),
            Cas::ApresRetour | Cas::MutationFinale => assert_eq!(dernier, Some("rendu")),
            Cas::IncidentInitial | Cas::MauvaisLot => assert_eq!(dernier, None),
            Cas::Cmd
            | Cas::Perte
            | Cas::Moteur
            | Cas::Gestion
            | Cas::Imc
            | Cas::File
            | Cas::Occupe(_)
            | Cas::Horloge
            | Cas::Maitre => assert_eq!(dernier, Some("ordre")),
            Cas::Borne(_) => (),
            Cas::Bon | Cas::Abandon => unreachable!(),
        }
        if matches!(cas, Cas::ApresRetour | Cas::MutationFinale) && tgp {
            assert_eq!(t.bar.lire(0xf00), 0x12340000)
        }
        if cas == Cas::Traduction {
            assert!(!t.dma.get() && !t.invalide.get())
        }
        if cas != Cas::Cmd {
            assert_eq!(t.cfg.lire(4), 0x80100402)
        }
    }
    assert_eq!(*t.journal.borrow(), journal);
    assert_eq!(bornes, t.bornes.get());
    drop(bail);
    assert_eq!(t.lignes.get()[1], Some(VOISIN));
    assert_eq!(t.reserve(), cas != Cas::Bon);
    let libre = Lot {
        did: 9,
        vecteur: 72,
        bar: 0x30000,
        pages: [61, 62, 63],
    };
    assert!(t.disponible(libre) && !t.disponible(VOISIN));
    for part in [
        Lot {
            did: LOCAL.did,
            ..libre
        },
        Lot {
            vecteur: LOCAL.vecteur,
            ..libre
        },
        Lot {
            bar: LOCAL.bar,
            ..libre
        },
    ]
    .into_iter()
    .chain(LOCAL.pages.map(|p| Lot {
        pages: [61, p, 63],
        ..libre
    })) {
        assert_eq!(t.disponible(part), cas == Cas::Bon);
    }
    bornes
}

fn commun(p: Variante) {
    let n = parcours(p, Cas::Bon);
    for i in 1..=n {
        assert_eq!(parcours(p, Cas::Borne(i)), i);
    }
    let communs = [
        Cas::Revoquer,
        Cas::Masque,
        Cas::Cmd,
        Cas::Transaction,
        Cas::Purge,
        Cas::InvalidationIrq,
        Cas::IncidentInitial,
        Cas::Traduction,
        Cas::RetourIrq,
        Cas::AvantSceau,
        Cas::ApresSceau,
        Cas::ApresRetour,
        Cas::Pret,
        Cas::AncienPilote,
        Cas::TxOuvert,
        Cas::Autre,
        Cas::Compteur,
        Cas::Phy,
        Cas::Doute,
        Cas::Epuisement,
        Cas::Mutation,
        Cas::MutationFinale,
        Cas::MauvaisLot,
    ];
    for c in communs {
        parcours(p, c);
    }
    parcours(p, Cas::Abandon);
    println!(
        "bornes contrôlées {n} (usage compris), refus communs {} et abandon",
        communs.len()
    );
}
#[test]
fn tgp_fin_de_bail() {
    commun(Variante::Tgp);
    for c in [
        Cas::Perte,
        Cas::Moteur,
        Cas::Gestion,
        Cas::Imc,
        Cas::AnneauxAbsents,
        Cas::Horloge,
        Cas::Maitre,
        Cas::VidangeRequise,
        Cas::AnneauxVariables,
    ] {
        parcours(Variante::Tgp, c);
    }
}
#[test]
fn alx_fin_de_bail() {
    commun(Variante::Alx);
    for c in [
        Cas::File,
        Cas::Occupe(1),
        Cas::Occupe(2),
        Cas::Occupe(4),
        Cas::Occupe(8),
    ] {
        parcours(Variante::Alx, c);
    }
}
