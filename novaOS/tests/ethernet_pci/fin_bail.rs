// SPDX-License-Identifier: MIT
//! Banc RAM transversal. Aucune adresse matérielle, aucun producteur Live.
//! Les barrières de plateforme sont simulées, l'automate, les accès du Port,
//! la corroboration du profil et le compteur atomique sont ceux des composants.
use crate::port_oem::acquits as qi;
use crate::{
    port_oem::{retrait::*, transition_initiale, Ordre, Port},
    suivi_irq::Suivi as Irq,
};
use ethernet_pci::producteur::{prise::*, Bail, Preuve, Source, Variante};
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
    StatutAbsent,
    IntxPendant,
    GestionFermeture,
    GestionApresSceau,
    SwflagPerdu,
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
    RegelAvantRetour,
    RegelApresRetour,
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
    Heritage,
    PerimeAvant,
    Generation,
    Voisin,
    Alias,
    Double,
    RetourCompteur,
    Absent,
    Delai(usize),
    AutreUnite,
    AutreFile,
    AutreCommande,
    SansIotlb,
    AncienRecu,
    StatutEtranger,
    FauteFinale,
    Tete,
    Queue,
    FinSequence,
    SecondePurge,
    PretExterne,
    PretManquant,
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
type BilanFiles = crate::suivi_irq::files::Bilan;
type ConstatFiles = crate::suivi_irq::files::Constat<qi::Cible>;
struct Table {
    // Conserver aussi les identités des prêts accordés avant publication
    // de la sonnette et des emprunteurs hors file.
    prets: RefCell<Option<(Bail, Vec<u64>, Vec<u64>)>>,
    // Réservation externe, même si le pilote disparaît ou si une vérification
    // postérieure au calcul du solde échoue. Seul restituer consomme le titre.
    dettes: Cell<Option<BilanFiles>>,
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
            dettes: Cell::new(None),
            prets: RefCell::new(None),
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
    fn retenir(&self, b: Bail, f: &FileRx) {
        *self.prets.borrow_mut() = Some((
            b,
            f.ouverts.iter().copied().collect(),
            f.emprunteurs.iter().copied().collect(),
        ));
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
        if self.dettes.get().is_some() {
            let p = self.prets.borrow();
            let (cle, ouverts, autres) = p.as_ref().unwrap();
            assert!(*cle == b && autres.is_empty());
            let v = self.dettes.get().unwrap().rx;
            assert!(ouverts
                .iter()
                .copied()
                .eq((v.soldes..v.depots).map(|i| i + 1)));
        }
        self.prets.borrow_mut().take();
        self.dettes.set(None);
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
    emprunteurs: std::collections::BTreeSet<u64>,
    ouverts: std::collections::BTreeSet<u64>,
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
    let mut ouverts = std::collections::BTreeSet::new();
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
        assert!(ouverts.insert(d.serie));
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
            assert!(ouverts.remove(&d.serie));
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
        emprunteurs: if cas == Cas::PretExterne {
            assert!(ouverts.contains(&293));
            [293].into_iter().collect()
        } else {
            Default::default()
        },
        ouverts,
    }
}

// Le chemin historique à deux SID reste le témoin. Le profil actif
// possède un SID unique et conserve le même bus jusqu'au verdict terminal.
trait Simulation: CanalAnneaux<qi::Cible> {
    fn proposer(
        &self,
        titre: Bail,
        cible: qi::Cible,
        envoyer: &mut dyn FnMut(qi::Cible, PlanAnneaux) -> bool,
    ) -> Option<()>;
    fn bilan_files(&self, c: qi::Cible, s: Solde) -> Option<ConstatFiles>;
    fn dettes(&self) -> Option<BilanFiles>;
    fn verifier(&self, c: qi::Cible) -> Option<()>;
    fn borne_stockage(&self, finale: bool) -> Option<()>;
    fn ouvrir(&self, t: &Table, c: qi::Cible) -> Option<()>;
    fn echanger(&self, cible: qi::Cible, t: &Table, file: &mut FileRx) -> Option<()>;
    fn sceller(&self) -> Option<[u64; 2]>;
    fn fermer(&self, t: &Table) -> Option<()>;
    fn vide(&self) -> bool;
    fn installation(&self) -> Option<(Option<u32>, bool)>;
    fn retirer_route(&self) -> Option<()>;
    fn retirer_dma(&self) -> Option<()>;
    fn repos(&self, t: &Table) -> Option<ReposActif>;
    fn effet(&self, t: &Table, drain: bool);
    fn isoler(&self, t: &Table);
}
struct Gestion<'a> {
    simulation: Option<&'a dyn Simulation>,
    file: FileRx,
    etape: usize,
    compteur: u32,
    irte_fermee: bool,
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
        if self.simulation.is_some() {
            return Some(self.t.cfg.lire(0xe4) as u16);
        }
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
    fn commande_statut(&self, b: Bail) -> Option<u32> {
        (self.b == b && self.cas != Cas::StatutAbsent).then(|| self.t.cfg.lire(4))
    }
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
// Transport synthétique. Le modèle écrit le résultat d'une commande à
// partir de son propre état. Le courtier consomme le même lecteur de WAIT
// et la même séquence de retrait que le chemin privilégié.
const SID: u16 = 0x38;
const ALIAS: [u16; 2] = [SID, 0x401];
struct Unite<'a, 'b>(&'a mut Gestion<'b>);
impl Gestion<'_> {
    fn identite(&self) -> qi::Cible {
        qi::Cible {
            boot: crate::support::bail().boot,
            titulaire: self.b.ids[1],
            incarnation: self.b.ids[3],
            epoque: self.b.ids[4],
            unite: 0x1000,
            segment: 0,
            sid: SID,
            pci: (self.t.cfg.lire(0), self.t.cfg.lire(8)),
            did: LOCAL.did,
            index: 5,
            vecteur: LOCAL.vecteur,
            service: [0x10000, 0x11007, 0x12000, 0x13000],
        }
    }
}
impl qi::File for Unite<'_, '_> {
    fn vue(&self) -> Option<qi::Vue<'_>> {
        let g = &self.0;
        let mut cible = g.identite();
        let mut alias = if g.simulation.is_some() {
            &ALIAS[..1]
        } else {
            &ALIAS[..]
        };
        let mut sequence = g.compteur;
        match g.cas {
            Cas::PerimeAvant => cible.incarnation -= 1,
            Cas::Generation if g.etape >= 1 => cible.epoque += 1,
            Cas::Voisin => cible.did = VOISIN.did,
            Cas::Alias if g.etape >= 2 => alias = &ALIAS[..1],
            Cas::Double => alias = &[SID, SID],
            Cas::RetourCompteur if g.etape == 5 && g.t.ferme.get() => sequence -= 1,
            Cas::Absent if g.etape >= 1 => return None,
            _ => (),
        }
        let (destination, present) = if let Some(sim) = g.simulation {
            let (d, v) = sim.installation()?;
            if d.is_some() == g.irte_fermee || v != g.t.dma.get() {
                return None;
            }
            (d, v)
        } else {
            ((!g.irte_fermee).then_some(0), g.t.dma.get())
        };
        Some(qi::Vue {
            cible,
            alias,
            destination,
            present,
            sequence,
        })
    }
    fn enlever_route(&mut self) -> Option<()> {
        let g = &mut self.0;
        assert!(g.t.purge.get() && !g.t.route.get() && g.t.draine.get());
        assert!(!g.irte_fermee);
        g.t.noter("retrait IRQ");
        if let Some(sim) = g.simulation {
            sim.retirer_route()?;
        }
        g.irte_fermee = true;
        Some(())
    }
    fn enlever_contextes(&mut self) -> Option<()> {
        let g = &mut self.0;
        assert_eq!(g.etape, if g.simulation.is_some() { 2 } else { 3 });
        if let Some(sim) = g.simulation {
            sim.retirer_dma()?;
        }
        assert!(g.t.dma.replace(false));
        Some(())
    }
    fn soumettre(&mut self, commandes: &[u64]) -> Option<qi::Recu> {
        let g = &mut self.0;
        let i = g.etape;
        assert!(g.irte_fermee && g.t.draine.get() && g.t.purge.get());
        if i > 0 {
            assert!(g.t.irq_invalidee.get());
            assert_eq!(
                g.t.journal
                    .borrow()
                    .iter()
                    .filter(|x| **x == "purge")
                    .count(),
                2
            );
            if i == 1 {
                g.t.noter("retrait DMA")
            }
        }
        // Oracle de la fixture pour DID 7, IRTE 5, SID 0038 et 0401.
        let unique = g.simulation.is_some();
        let dernier = if unique { 2 } else { 4 };
        let attendu: &[u64] = match i {
            1 | 2 if unique => &[0x38_0007_0031, 0x7_00e2],
            0 => &[0x5_0000_0014],
            1 | 3 => &[0x38_0007_0031],
            2 | 4 => &[0x401_0007_0031, 0x7_00e2],
            _ => panic!("commande après fin"),
        };
        assert_eq!(commandes, attendu);
        assert_eq!(g.t.dma.get(), i <= dernier / 2);
        g.compteur = g.compteur.checked_add(1)?;
        let mut source = (g.identite().unite, g.identite().service);
        let mut cmd = commandes.to_vec();
        let mut seq = g.compteur;
        if i == 2 {
            match g.cas {
                Cas::AutreUnite => source.0 += 4096,
                Cas::AutreFile => source.1[3] += 4096,
                Cas::AutreCommande => cmd[0] ^= 1 << 32,
                Cas::SansIotlb => {
                    cmd.pop();
                }
                Cas::AncienRecu => seq -= 1,
                _ => (),
            }
        }
        let fin = 32;
        let mut lecture = 0;
        let recu = qi::achever(
            source,
            &cmd,
            seq,
            fin,
            || {
                lecture += 1;
                let mut v = qi::Lecture {
                    faute: 0,
                    tete: fin,
                    queue: fin,
                    statut: seq,
                };
                // Le premier sondage nominal est en attente. Le succès exige
                // ensuite la valeur écrite et la relecture distincte.
                if lecture == 1 {
                    v.statut = 0;
                    v.tete = 0
                }
                match g.cas {
                    Cas::Delai(n) if i == n => v.statut = 0,
                    Cas::InvalidationIrq if i == 0 => v.statut = 0,
                    Cas::Traduction if i == 4 => v.statut = 0,
                    Cas::StatutEtranger if i == 1 && lecture == 1 => v.statut = seq - 1,
                    Cas::FauteFinale if i == 4 && lecture >= 3 => v.faute = 1,
                    Cas::Tete if i == 3 => v.tete = 16,
                    Cas::Queue if i == 2 => v.queue = 48,
                    _ => (),
                }
                v
            },
            |pret| (0..3).any(|_| pret()),
        )?;
        g.etape += 1;
        if i == 0 {
            g.t.irq_invalidee.set(true)
        }
        if i == dernier {
            let seq = if g.cas == Cas::Epuisement {
                u64::MAX - 1
            } else {
                g.t.seq.get()
            };
            g.t.seq.set(seq.checked_add(2)?);
            g.t.invalide.set(true);
        }
        Some(recu)
    }
}

impl Autorite<Bail> for Gestion<'_> {
    fn files(&self, b: &Bail, c: qi::Cible) -> Option<ConstatFiles> {
        let s = self.apres_revocation(*b)?;
        let v = self.simulation?.bilan_files(c, s)?;
        (self.t.dettes.get() == Some(v.pour(&c)?)).then_some(v)
    }
    type Lot = Titre;
    fn garde(&self, b: &Bail, t: &Titre, pci: (u32, u32), bar: (u64, usize)) -> Option<()> {
        if *b != t.b
            || t.lot != LOCAL
            || self.pci(*b)? != pci
            || bar != (t.lot.bar, b.taille as usize)
        {
            return None;
        }
        if let Some(s) = self.simulation {
            s.verifier(self.identite())?;
        }
        let n = self.t.bornes.get() + 1;
        self.t.bornes.set(n);
        (self.exclusive(*b) && self.cas != Cas::Borne(n)).then_some(())
    }
    fn revoquer(&mut self, b: &Bail) -> Option<()> {
        self.t.noter("CPU");
        if let Some(s) = self.simulation {
            s.borne_stockage(false)?;
            self.t.retenir(*b, &self.file);
            self.t.cpu.set(false);
            self.t.dettes.set(s.dettes());
            self.file.annonce = s.sceller();
            return Some(());
        }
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
        if i == 2 {
            if let Some(sim) = self.simulation {
                sim.effet(self.t, false)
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
    fn repos_actif(&self, b: &Bail) -> Option<ReposActif> {
        (*b == self.b).then_some(())?;
        self.simulation?.repos(self.t)
    }
    fn drainer(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("drainage");
        if self.cas == Cas::Transaction || self.simulation.is_some_and(|s| !s.vide()) {
            return None;
        }
        self.t.draine.set(true);
        if let Some(sim) = self.simulation {
            sim.effet(self.t, true)
        }
        Some(())
    }
    fn purger_irq(&mut self, _: &Bail) -> Option<()> {
        self.t.noter("purge");
        if self.cas == Cas::Purge || (self.cas == Cas::SecondePurge && self.t.irq_invalidee.get()) {
            return None;
        }
        if self.cas == Cas::RetourIrq {
            self.t.irq.signaler(true)
        }
        self.t.purge.set(true);
        Some(())
    }
    type Alias = Vec<u16>;
    fn alias(&self, _: &Bail, _: &Titre) -> Option<Self::Alias> {
        Some(if self.simulation.is_some() {
            vec![SID]
        } else if self.cas == Cas::Double {
            vec![SID, SID]
        } else {
            ALIAS.to_vec()
        })
    }
    fn cible(&self, b: &Bail, t: &Titre) -> Option<qi::Cible> {
        // Garde de l'ancien gestionnaire supposée sur RAM, jamais déduite du WAIT.
        (*b == self.b && t.b == *b && self.cas != Cas::Heritage).then(|| self.identite())
    }
    fn unite(&mut self) -> impl qi::File + '_ {
        Unite(self)
    }
    fn solder_prets(
        &mut self,
        b: &Bail,
        avant: &FinMasquee,
        _: &qi::Fin<Self::Alias>,
    ) -> Option<()> {
        self.t.noter("prêts");
        let s = self.apres_revocation(*b)?;
        if !self.t.ferme.get() || !avant.concorde(*b, self.t.seq.get(), s) {
            return None;
        }
        // Retirer la dernière dépendance seulement après exclusion, scellement
        // et invalidations. Les huit descripteurs sans trame ne sont pas des RX livrées.
        if self.cas == Cas::PretManquant {
            self.file.ouverts.remove(&293);
        }
        if !self
            .file
            .ouverts
            .iter()
            .copied()
            .eq((s.consomme..s.produit).map(|i| i + 1))
            || !self.file.emprunteurs.is_empty()
        {
            return None;
        }
        // Le solde est préparé. Pour le parcours actif garder les prêts
        // jusqu'au retour du titre, y compris si le dernier contrôle échoue.
        if self.simulation.is_none() {
            self.file.ouverts.clear();
        }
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
        // Même séquence annoncée, même masque, observation différente
        // entre les deux corroborations. Le registre de prêts reste réservé.
        if self.cas == Cas::IntxPendant {
            self.t.cfg.poser(4, self.t.cfg.lire(4) | (1 << 19))
        }
        if self.cas == Cas::GestionFermeture {
            self.t.bar.poser(0x5b54, 64)
        }
        if self.cas == Cas::SwflagPerdu {
            self.t.bar.poser(0xf00, self.t.bar.lire(0xf00) & !32)
        }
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
        if let Some(s) = self.simulation {
            s.borne_stockage(true)?;
        }
        let apres = self.t.journal.borrow().contains(&"scellé");
        self.t.noter(if apres { "rendu" } else { "scellé" });
        if self.cas == Cas::ApresSceau || (apres && self.cas == Cas::ApresRetour) {
            self.t.irq.signaler(true);
        }
        if matches!(
            (apres, self.cas),
            (false, Cas::RegelAvantRetour) | (true, Cas::RegelApresRetour)
        ) {
            // Rupture imposée par la régie de test, sans événement IRQ.
            // Le compteur concorde toujours, mais la phase a changé.
            let suivi = &self.t.irq;
            assert!(suivi.scelle_avec(1));
            assert!(suivi.ouvrir() && suivi.geler());
            assert!(suivi.gele_avec(1));
        }
        // Même variation après la dernière observation locale du Port.
        // La deuxième corroboration du profil doit encore la détecter.
        if !apres && self.cas == Cas::GestionApresSceau {
            assert!(self.t.irq.scelle_avec(1));
            self.t.bar.poser(0x5b54, 64);
        }
        if apres && self.cas == Cas::MutationFinale {
            self.t.seq.set(self.t.seq.get() + 2)
        }
        let solde = self.apres_revocation(*b)?;
        avant.concorde(*b, self.t.seq.get(), solde).then_some(())?;
        (self.t.ferme.get()
            && self.t.irq.nombre() == u64::from(self.simulation.is_none())
            && self.cas != Cas::Doute)
            .then_some(())
    }
    fn isoler(&mut self, b: &Bail) {
        self.t.noter("isolement");
        if let Some(s) = self.simulation {
            self.t.retenir(*b, &self.file);
            self.t.dettes.set(s.dettes());
            s.isoler(self.t);
        }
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
            simulation: None,
            t: &t,
            b,
            cas,
            file: charger(tgp, cas),
            etape: 0,
            compteur: if cas == Cas::FinSequence {
                u32::MAX - 2
            } else {
                10
            },
            irte_fermee: false,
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
        !matches!(
            cas,
            Cas::MauvaisLot
                | Cas::Heritage
                | Cas::Borne(1)
                | Cas::Double
                | Cas::Voisin
                | Cas::PerimeAvant
        )
    );
    let initial = t.page.lire(0);
    if cas == Cas::IncidentInitial {
        t.irq.bloquer()
    }
    let resultat = bail.retirer(&b);
    if matches!(cas, Cas::RegelAvantRetour | Cas::RegelApresRetour) {
        println!(
            "IRQ tgp={tgp} {cas:?} compte={} titre_rendu={} swflag={}",
            t.irq.nombre(),
            resultat.is_ok(),
            t.bar.lire(0xf00) & 32,
        );
        assert_eq!(t.irq.nombre(), 1);
    }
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
            "purge",
            "retrait DMA",
            "profil",
            "sources",
            "scellé",
            "profil",
            "prêts",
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
            | Cas::StatutAbsent
            | Cas::AnneauxVariables => assert_eq!(dernier, Some("profil")),
            Cas::GestionFermeture | Cas::GestionApresSceau => {
                let fin: &[&str] = if cas == Cas::GestionFermeture {
                    assert!(!journal.contains(&"scellé"));
                    &["profil", "sources", "isolement"]
                } else {
                    &["profil", "sources", "scellé", "profil", "isolement"]
                };
                assert!(journal.ends_with(fin), "{cas:?} {journal:?}");
                assert_eq!(t.bar.lire(0xf00), 0x12340020);
            }
            Cas::AvantSceau | Cas::IntxPendant | Cas::SwflagPerdu => {
                assert_eq!(dernier, Some("sources"), "{cas:?}")
            }
            Cas::Mutation | Cas::Doute | Cas::ApresSceau => assert_eq!(dernier, Some("scellé")),
            Cas::RegelAvantRetour => {
                assert!(!journal.contains(&"rendu"));
                if tgp {
                    assert_eq!(t.bar.lire(0xf00), 0x12340020);
                }
            }
            Cas::ApresRetour | Cas::MutationFinale | Cas::RegelApresRetour => {
                assert_eq!(dernier, Some("rendu"))
            }
            Cas::Heritage => assert_eq!(dernier, None),
            Cas::Double | Cas::Voisin | Cas::PerimeAvant => assert_eq!(dernier, None),
            Cas::Generation | Cas::Absent | Cas::Delai(0) => {
                assert_eq!(dernier, Some("retrait IRQ"))
            }
            Cas::SecondePurge => assert_eq!(dernier, Some("purge")),
            Cas::Delai(_)
            | Cas::AutreUnite
            | Cas::AutreFile
            | Cas::AutreCommande
            | Cas::SansIotlb
            | Cas::AncienRecu
            | Cas::StatutEtranger
            | Cas::FauteFinale
            | Cas::Tete
            | Cas::Queue
            | Cas::FinSequence
            | Cas::Alias => assert_eq!(dernier, Some("retrait DMA")),
            Cas::RetourCompteur => assert_eq!(dernier, Some("profil")),
            Cas::PretExterne | Cas::PretManquant => assert_eq!(dernier, Some("prêts")),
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
        if matches!(cas, Cas::ApresRetour | Cas::MutationFinale | Cas::RegelApresRetour) && tgp {
            assert_eq!(t.bar.lire(0xf00), 0x12340000)
        }
        if cas == Cas::Traduction {
            assert!(!t.dma.get() && !t.invalide.get())
        }
        if cas != Cas::Cmd {
            // La lecture du statut ne doit jamais effacer le bit injecté.
            let pendant = u32::from(cas == Cas::IntxPendant) << 19;
            assert_eq!(t.cfg.lire(4), 0x80100402 | pendant)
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
        Cas::StatutAbsent,
        Cas::IntxPendant,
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
        Cas::Heritage,
        Cas::PerimeAvant,
        Cas::Generation,
        Cas::Voisin,
        Cas::Alias,
        Cas::Double,
        Cas::RetourCompteur,
        Cas::Absent,
        Cas::Delai(0),
        Cas::Delai(1),
        Cas::Delai(2),
        Cas::Delai(3),
        Cas::Delai(4),
        Cas::AutreUnite,
        Cas::AutreFile,
        Cas::AutreCommande,
        Cas::SansIotlb,
        Cas::AncienRecu,
        Cas::StatutEtranger,
        Cas::FauteFinale,
        Cas::Tete,
        Cas::Queue,
        Cas::FinSequence,
        Cas::SecondePurge,
        Cas::PretExterne,
        Cas::PretManquant,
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
fn tgp_regel_avant_retour() {
    parcours(Variante::Tgp, Cas::RegelAvantRetour);
}
#[test]
fn tgp_regel_apres_retour() {
    parcours(Variante::Tgp, Cas::RegelApresRetour);
}
#[test]
fn alx_regel_avant_retour() {
    parcours(Variante::Alx, Cas::RegelAvantRetour);
}
#[test]
fn alx_regel_apres_retour() {
    parcours(Variante::Alx, Cas::RegelApresRetour);
}

#[test]
fn tgp_fin_de_bail() {
    commun(Variante::Tgp);
    for c in [
        Cas::Perte,
        Cas::Moteur,
        Cas::Gestion,
        Cas::GestionFermeture,
        Cas::GestionApresSceau,
        Cas::SwflagPerdu,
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

#[cfg(partage)]
#[path = "partage.rs"]
mod partage;
