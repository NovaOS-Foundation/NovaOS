// SPDX-License-Identifier: MIT
// Banc exclusivement Q35 sans NIC. Ce fichier est inclus dans reservation
// par le seul profil ethernet-oem-ram. Aucune découverte ou écriture PCI.
// Une unité, un encours par sens et 256 cases. Seul le scénario de reprise
// admet deux baux successifs, après restitution prouvée du premier.
use super::super::super::{port_oem::retrait::ReposActif, suivi_irq::Suivi};
pub(crate) use super::{Geste as ActionRam, TRAME_MAX as MAX_OCTETS};
#[cfg(feature="ethernet-oem-novanet-ram")]
#[path = "../ethernet_pci/net2/station_oem.rs"]
mod station_oem;
#[cfg(feature="ethernet-oem-novanet-ram")]
#[path = "bords_novanet.rs"]
mod bords;
#[cfg(feature="ethernet-oem-novanet-ram")]
#[path = "pair_novanet.rs"]
mod pair_novanet;
#[cfg(feature="ethernet-oem-novanet-ram")]
pub(crate) use pair_novanet::Octets;
#[cfg(feature="ethernet-oem-novanet-ram")]
pub(crate) fn offre_novanet(f: &[u8]) -> bool {
    (60..=TRAME_MAX).contains(&f.len()) && lien::trame_oem(f, true) && station_oem::autorise(f, true)
}
#[cfg(not(feature="ethernet-oem-novanet-ram"))]
#[path = "../../user/ethernet/ipv4.rs"]
mod ipv4;
#[path = "lien_oem.rs"]
mod lien;
#[cfg(feature="ethernet-oem-observe-ram")]
#[path = "fin_activite.rs"]
mod fin_activite;

#[cfg(oem_observe_ram)]
#[derive(Clone, Copy)]
enum Defaut { Origine, PositionTx, Incarnation, PositionRx }
pub(crate) use lien::CommandeLien;
#[cfg(feature = "ethernet-oem-auto-ram")]
pub(crate) use lien::Stimulus;
use super::*;
use crate::hal;
use crate::sched::process::ipc::thread_probe::ethernet::Lancement;
use alloc::{sync::Arc, vec};
use core::cell::{RefCell, UnsafeCell};
use core::sync::atomic::{AtomicU64, Ordering::SeqCst};
use novaos_vtd_multi::{Adresse, Fonction, Inventaire};
type C = acquits::Cible;
const BAR: (u64, usize) = (0x80000000, 131072);
const TX: u64 = 0x100000;
const RX: u64 = 0x200000;
const fn titres(id: u32, cr: u32) -> [(u16, u32); 7] {
    [
        (0, id),
        (4, 0x80100402),
        (8, cr),
        (12, 0),
        (16, 0x80000000),
        (52, 128),
        (128, 0x30001),
    ]
}
const TGP: [(u16, u32); 7] = titres(0x15fc8086, 0x02000020);
const ALX: [(u16, u32); 7] = titres(0xe0a11969, 0x02000010);
fn bases(alx: bool) -> Bases {
    Bases {
        tx: 4096,
        rx: 8192,
        retour: alx.then_some(12288),
    }
}

// Une file privée, non sélectionnable sur une unité installée par le chemin
// matériel. Vérifier la file publiée elle-même, y compris les mots hauts,
// le DID, le SID, la destination du WAIT et les bornes, avant de l'avancer.
pub(in crate::hardware) struct FileRam {
    pub(super) origine: u64,
    perdre: bool,
    #[cfg(not(feature = "voisin-oem-q35"))]
    retour: Option<lien::Dialogue>,
    #[cfg(not(feature = "voisin-oem-q35"))]
    seconde: bool,
    #[cfg(not(feature = "voisin-oem-q35"))]
    ancien_wait: Option<u32>,
}
impl FileRam {
    pub(in crate::hardware) fn consommer(&self, u: &Unite) -> Result<()> {
        let r = u.registres;
        let q = u.service[3];
        let statut = u.service[4];
        let d = u.domaines.first().ok_or(Error::Denied)?;
        let (index, vecteur) = d.irq.ok_or(Error::Denied)?;
        let iec = (u64::try_from(index).map_err(|_| Error::Geometry)? << 32) | 0x14;
        let did = u64::from(d.did) << 16;
        let cc = u64::from(d.sid) << 32 | 0x31;
        // Deux séries de 208 octets contiguës sur la même page. Le WAIT
        // reste comparé au rang absolu de la file, y compris au second bail.
        #[cfg(not(feature = "voisin-oem-q35"))]
        let seconde = self.seconde;
        #[cfg(feature = "voisin-oem-q35")]
        let seconde = false;
        let phase = u.sequence.checked_sub(if seconde { 5 } else { 0 }).ok_or(Error::Denied)?;
        let (ordres, n, depart) = match phase {
            1 => ([cc, did | 0xe2], 2, 0),
            2 => ([iec, 0], 1, 48),
            3 => ([iec, 0], 1, 80),
            4 => ([cc | did, did | 0xe2], 2, 112),
            5 => ([cc | did, did | 0xe2], 2, 160),
            _ => return Err(Error::Denied),
        };
        let origine = depart + if seconde { 208 } else { 0 };
        let fin = origine + 16 * (n + 1);
        exige(
            self.origine == u.base
                && d.groupe.unit == u.base
                && d.alias == [8]
                && d.did == 1
                && d.sid == 8
                && index == 6
                && vecteur == VECTEUR
                && r.r64(0x90) == q.pa
                && r.r64(0x80) == origine as u64
                && r.r64(0x88) == fin as u64
                && fin == u.queue
                && fin <= PAGE
                && statut.mem.r32(0) == 0,
        )?;
        for (j, m) in ordres[..n].iter().enumerate() {
            let p = origine + j * 16;
            exige(q.mem.r64(p) == *m && q.mem.r64(p + 8) == 0)?;
        }
        let mot = q.mem.r64(fin - 16);
        let valeur = (mot >> 32) as u32;
        exige(mot as u32 == 0x65 && valeur == u.sequence && q.mem.r64(fin - 8) == statut.pa)?;
        let manque = self.perdre && valeur == 5;
        if !manque {
            // Injection limitée au dernier acquittement du second cycle.
            // Le mot mémorisé au retrait précédent ne doit pas satisfaire le nouveau WAIT.
            #[cfg(not(feature = "voisin-oem-q35"))]
            let valeur = if valeur == 10 { self.ancien_wait.unwrap_or(valeur) } else { valeur };
            statut.mem.w32(0, valeur);
        }
        r.w64(0x80, fin as u64);
        hal::log(format_args!(
            "OEM QI n={valeur} tete={origine} fin={fin} op={:x} suivant={:x} retour={}",
            ordres[0],
            ordres[1],
            statut.mem.r32(0)
        ));
        Ok(())
    }
}

// Les cadres de service du modèle restent épinglés pour ce seul démarrage.
// Aucune adresse de périphérique ne vient de la ligne de commande.
fn domaine(base: u64, rid: u16, pid: u64, alx: bool) -> Result<Domaine> {
    let stockage = rid == 24;
    let (id, classe_revision) = if stockage {
        (0x29228086, 0x01060100)
    } else if alx {
        (ALX[0].1, ALX[2].1)
    } else {
        (TGP[0].1, TGP[2].1)
    };
    let vue = epingler(48)?.mem;
    vue.w32(0, id);
    vue.w32(8, classe_revision);
    // MSE et INTxDisable du seul enfant de la remise de laboratoire.
    let commande = if cfg!(feature = "ethernet-oem-ferme-ram") && !stockage { 0x402 } else { 0 };
    #[cfg(feature = "ethernet-oem-ferme-ram")]
    if !stockage {
        for (off, mot) in if alx { ALX } else { TGP } {
            vue.w32(usize::from(off), mot);
        }
    }
    Ok(Domaine::nouveau(
        &Remise {
            vecteur: if stockage { 0x51 } else { VECTEUR },
            groupe: Group {
                unit: base,
                group: u32::from(rid),
            },
            rid,
            segment: 0,
            titulaire: pid,
            registres: vue,
            largeur: 48,
            x2apic: false,
            budget_cadres: 269,
        },
        if stockage { 3 } else { 1 },
        vec![rid],
        vec![Identite {
            rid,
            vue,
            id,
            classe_revision,
            commande,
        }],
    ))
}

fn installer(pid: u64, alx: bool, perdre: bool) -> Result<Token> {
    exige(UNITES.lock().is_empty() && pid != 0)?;
    let depart = crate::boot_id::current().ok_or(Error::Denied)?;
    let unite = epingler(48)?;
    #[cfg(not(feature = "ethernet-oem-ferme-ram"))]
    let base = unite.pa;
    // Adresse de la DRHD décrite par le bus synthétique PI/GCD. Aucune
    // conversion de cette adresse en pointeur. Le support est le cadre RAM.
    #[cfg(feature = "ethernet-oem-ferme-ram")]
    let base = 0xfed91000_u64;
    let r = unite.mem;
    let mut d = [0u8; 64];
    d[..4].copy_from_slice(b"DMAR");
    d[4] = 64;
    d[8] = 1;
    d[36] = 47;
    d[37] = 1;
    d[50] = 16;
    d[52] = 1;
    d[56..].copy_from_slice(&base.to_le_bytes());
    d[9] = 0u8.wrapping_sub(d.iter().copied().fold(0u8, u8::wrapping_add));
    let fs = [8, 24].map(|rid| {
        let adresse = Adresse { segment: 0, rid };
        Fonction {
            adresse,
            titulaire: Some(adresse),
            classe: if rid == 24 { 0x010601 } else { 0x020000 },
            pont: None,
        }
    });
    let perimetre = Inventaire::decouvrir_groupes(&[&d], &fs)
        .map_err(|_| Error::Denied)?
        .perimetre_froid(fs[0].adresse)
        .map_err(|_| Error::Denied)?;
    let service = [
        epingler(48)?,
        epingler(48)?,
        epingler(48)?,
        epingler(48)?,
        epingler(48)?,
    ];
    service[0].mem.w64(0, service[1].pa | 1);
    let profil = ProfilUnite {
        version: 0x10,
        cap: (47 << 16) | (3 << 54) | (1 << 10),
        ecap: 11,
    };
    r.w32(0, profil.version);
    r.w64(8, profil.cap);
    r.w64(16, profil.ecap);
    r.w32(0x1c, ACTIF);
    r.w64(0x20, service[0].pa);
    r.w64(0xb8, service[2].pa | 7);
    r.w64(0x90, service[3].pa);
    let mut u = Unite {
        segment: 0,
        base,
        registres: r,
        largeur: 48,
        x2apic: false,
        service,
        contextes: vec![(0, service[1])],
        domaines: vec![domaine(base, 8, pid, alx)?, domaine(base, 24, 24, false)?],
        boot: depart,
        queue: 0,
        sequence: 0,
        ligne: 0,
        disponible: Cell::new(true),
        profil,
        perimetre,
        laboratoire: Some(FileRam {
            origine: base,
            perdre,
            #[cfg(not(feature = "voisin-oem-q35"))]
            retour: None,
            #[cfg(not(feature = "voisin-oem-q35"))]
            seconde: false,
            #[cfg(not(feature = "voisin-oem-q35"))]
            ancien_wait: None,
        }),
    };
    construire_prive(&mut u, 1, 4, [(TX, 1)].into_iter())?;
    u.ecrire_contextes(1, true)?;
    let v = &mut u.domaines[1];
    v.pages[0].mem.w64(0, 0xabc123);
    v.irq = Some((5, 0x51));
    v.route = Some((0x51, 3));
    v.moteurs = true;
    v.quarantaine = false;
    service[2].mem.w64(80, (3 << 40) | (0x51 << 16) | 1);
    service[2].mem.w64(88, (1 << 18) | 24);
    u.verifier()?;
    let groupe = u.domaines[0].groupe;
    let mut slot = UNITES.lock();
    exige(slot.is_empty())?;
    slot.push(u);
    drop(slot);
    ouvrir(groupe, pid)
}

// Le seul lot construit est celui du voisin. Aucun appel de reserver
// pour le domaine réseau, qui est identifié par le Child déjà présent.
#[cfg(feature = "ethernet-oem-froid-ram")]
pub(crate) fn domaine_froid(pid: u64, alx: bool) -> Option<Token> {
    installer(pid, alx, false).ok()
}

#[cfg(all(feature = "ethernet-oem-ferme-ram", not(feature = "ethernet-oem-froid-ram")))]
pub(crate) mod ferme {
    include!(concat!(env!("CARGO_MANIFEST_DIR"), "/../tests/vtd_natif/registre_ferme.rs"));
}

// Les seuls observateurs partageables sont des compteurs de diagnostic.
// Ni titre, ni pointeur de trame, ni droit de décision ne sort de la régie.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum InjectionAlx {
    Aucune,
    MemeTx,
    AutreRx,
    #[cfg(oem_mixte_ram)]
    SansFin,
}

// Le calendrier appartient uniquement au générateur RAM. Aucune de ses
// données n'entre dans l'interprétation d'un descripteur ou le retrait.
#[cfg(oem_mixte_ram)]
#[derive(Clone, Copy)]
enum Calendrier { Separe, TxPuisRx, RxPuisTx, Tour }

#[cfg(oem_mixte_ram)]
impl Calendrier {
    fn differer(self, rang: u64) -> Option<bool> {
        match (self, rang) {
            (Self::TxPuisRx, 1) => Some(false),
            (Self::RxPuisTx, 1) | (Self::Tour, 256 | 257) => Some(true),
            _ => None,
        }
    }
}

// Chronologie du banc relue après la sortie de l'enfant ; le Port et le
// courtier n'en reçoivent aucun champ pour autoriser ou solder une opération.
#[derive(Default)]
struct TraceIntercale {
    avant: AtomicU64,
    ajout: AtomicU64,
    apres: AtomicU64,
    fins: [AtomicU64; 2],
    brut: AtomicU64,
    depot: AtomicU64,
    residu: AtomicU64,
    terminee: AtomicU64,
}
#[cfg_attr(not(feature="voisin-oem-q35"), derive(Default))]
pub(crate) struct Trace {
    #[cfg(feature="voisin-oem-q35")]
    pub(crate) veto: crate::hardware::relais::hybride::Veto,
    intercale: TraceIntercale,
    // Invitation à déposer RX, indépendante de la capture confirmée.
    #[cfg(oem_mixte_ram)]
    offre: AtomicU64,
    #[cfg(oem_mixte_ram)]
    conjointe: [AtomicU64; 2],
    comptes: [AtomicU64; 6],
    // Rang TX source en attente de livraison. Zéro en l'absence de réponse.
    // Ne certifie ni l'arrivée dans une case RX, ni le solde d'un sens.
    #[cfg(feature="ethernet-oem-novanet-ram")]
    disponible: AtomicU64,
    #[cfg(oem_autonome_ram)]
    sans_trame: AtomicU64,
    cause: AtomicU64,
    captures: [AtomicU64; 2],
    masque_cause: AtomicU64,
    w1c: AtomicU64,
    consommateur: AtomicU64,
    #[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
    consomme_tx: AtomicU64,
    arme: AtomicU64,
    prises: AtomicU64,
}
impl Trace {
    #[cfg(oem_mixte_ram)]
    pub(crate) fn offre(&self) -> u64 { self.offre.load(SeqCst) }
    #[cfg(oem_mixte_ram)]
    pub(crate) fn conjointe(&self) -> [u64; 2] {
        self.conjointe.each_ref().map(|n| n.load(SeqCst))
    }
    #[cfg(feature="ethernet-oem-novanet-ram")]
    pub(crate) fn disponible(&self) -> u64 { self.disponible.load(SeqCst) }
    #[cfg(oem_autonome_ram)]
    pub(crate) fn attend_rx(&self, rang: u64) -> bool {
        rang != 0 && self.sans_trame.load(SeqCst) == rang
    }
    pub(crate) fn comptes(&self) -> [u64; 6] {
        core::array::from_fn(|i| self.comptes[i].load(SeqCst))
    }
    pub(crate) fn cause(&self) -> u64 {
        self.cause.load(SeqCst)
    }
    pub(crate) fn prises(&self) -> u64 {
        self.prises.load(SeqCst)
    }
    pub(crate) fn rapporter_causes(&self, pid: u64) {
        let i = &self.intercale;
        if i.ajout.load(SeqCst) != 0 {
            hal::log(format_args!(
                "OEM intercale RAM pid={pid} rang_tx=1 brut={:x} avant={:x} ajout={:x} apres={:x} fins={:?} w1c={:x} residu={:x} terminee={}",
                i.brut.load(SeqCst), i.avant.load(SeqCst), i.ajout.load(SeqCst), i.apres.load(SeqCst),
                i.fins.each_ref().map(|n| n.load(SeqCst)), i.depot.load(SeqCst), i.residu.load(SeqCst),
                i.terminee.load(SeqCst)
            ));
        }
        let [tx, rx] = self.captures.each_ref().map(|n| n.load(SeqCst));
        let masque = self.masque_cause.load(SeqCst);
        let w1c = self.w1c.load(SeqCst);
        hal::log(format_args!(
            "OEM causes RAM pid={pid} tx={tx} rx={rx} masque={masque:x} w1c={w1c}"
        ));
    }
    pub(crate) fn consommateur(&self) -> u64 {
        self.consommateur.load(SeqCst)
    }
}
#[repr(align(4096))]
struct Fenetre(UnsafeCell<[u32; 33 * 1024]>);
impl Fenetre {
    fn neuve() -> Box<Self> {
        let mut p = Box::<Self>::new_uninit();
        // L'unique champ accepte la représentation nulle. Aucune copie sur pile.
        unsafe {
            p.as_mut_ptr().write_bytes(0, 1);
            p.assume_init()
        }
    }
    fn cfg(&self) -> usize {
        self.0.get().addr()
    }
    fn bar(&self) -> usize {
        self.cfg() + 4096
    }
    fn ecrire(&self, o: usize, v: u32) {
        assert!(o % 4 == 0 && o < 33 * 4096);
        unsafe { self.0.get().cast::<u32>().add(o / 4).write_volatile(v) }
    }
    fn lire(&self, o: usize) -> u32 {
        assert!(o % 4 == 0 && o < 33 * 4096);
        unsafe { self.0.get().cast::<u32>().add(o / 4).read_volatile() }
    }
    fn poser(&self, o: usize, v: u32) {
        self.ecrire(4096 + o, v)
    }
    fn mot(&self, o: usize) -> u32 {
        self.lire(4096 + o)
    }
}

pub(crate) struct Lot {
    c: C,
    pages: Vec<(u64, u64, u8)>,
}
pub(crate) struct Temoin {
    c: C,
    canal: u64,
    observations: Arc<Trace>,
}
pub(crate) struct Regie {
    etat: Temoin,
    suivi: Suivi,
    fenetre: Box<Fenetre>,
    dialogue: Option<lien::Dialogue>,
    alx: bool,
    port: RefCell<Option<Port<'static, u64>>>,
    pris: Cell<bool>,
    range: bool,
    secours: Option<Port<'static, u64>>,
    neutralise: bool,
    plan: PlanAnneaux,
    depots: Cell<usize>,
    lectures: Cell<usize>,
    image: Cell<Option<[u32; 9]>>,
    etapes: Cell<usize>,
    isole: bool,
    // Vues sur les pages épinglées du même registre. Inaccessibles
    // dès la neutralisation. Les tuples portent IOVA et droit exact.
    vues: Vec<(u64, u8, Region)>,
    fins: [u64; 2],
    // Copie du dernier paquet arrivé au pair. Un RX ultérieur ne relit pas
    // un tampon TX dont le crédit a déjà été restitué.
    #[cfg(not(feature="ethernet-oem-novanet-ram"))]
    dernier_tx: Option<(u64, [u8; TRAME_MAX])>,
    #[cfg(feature="ethernet-oem-novanet-ram")]
    pair: Box<pair_novanet::Pair>,
    #[cfg(oem_autonome_ram)]
    avant: Box<[bords::Avant; 2]>,
    #[cfg(oem_autonome_ram)]
    spontanee: bool,
    #[cfg(not(oem_observe_ram))]
    longueurs: [u16; 2],
    #[cfg(oem_observe_ram)]
    fin_active: fin_activite::Controle,
    #[cfg(oem_observe_ram)]
    defaut: Option<Defaut>,
    #[cfg(oem_mixte_ram)]
    calendrier: Calendrier,
    #[cfg(oem_mixte_ram)]
    tx_differe: Option<(u64, u16)>,
    mode: u64,
    injection: InjectionAlx,
    cause: Cell<u32>,
    fin: Option<Constat<C>>,
    revoque: bool,
    masque: bool,
    ordres: usize,
    purges: usize,
    ferme: bool,
    solde: bool,
}
impl Regie {
    fn verifier(
        &self,
        cle: &u64,
        l: &Lot,
        canal: u64,
        c: C,
        dest: u32,
        m: &[Mapping],
    ) -> Option<(u64, usize)> {
        (!self.isole
            && *cle == self.etat.canal
            && canal == *cle
            && l.c == c
            && c == self.etat.c
            && dest == 1
            && m.len() == l.pages.len()
            && m.len() == self.vues.len()
            && crate::boot_id::current() == Some(c.boot))
        .then_some(())?;
        for (j, p) in m.iter().enumerate() {
            let t = p.traduction;
            (p.domaine.unite == c.unite
                && p.domaine.did == c.did
                && t.ram.octets == 4096
                && (t.iova, t.ram.debut, bits(t.droits)) == l.pages[j]
                && t.iova == self.vues[j].0
                && bits(t.droits) == self.vues[j].1)
                .then_some(())?;
        }
        Some(BAR)
    }
    fn vue(&self, k: &u64, l: &Lot, v: &VuePubliee<'_>) -> Option<()> {
        (self.verifier(k, l, v.canal, v.cible, v.destination, v.cartes)? == v.bar).then_some(())
    }
    fn intervalle(&self, t: &Temoin) -> Option<()> {
        (t.c == self.etat.c
            && t.canal == self.etat.canal
            && Arc::ptr_eq(&t.observations, &self.etat.observations)
            && !self.isole)
            .then_some(())
    }
    fn controle(&self, k: &u64) -> Option<()> {
        (!self.isole && self.etat.canal == *k).then_some(())
    }
    fn programme(&self) -> Option<()> {
        (self.pris.get()
            && self.depots.get() == 10
            && self.lectures.get() == if self.alx { 18 } else { 20 })
        .then_some(())?;
        if self.alx {
            (self.image.get()? == core::array::from_fn(|j| self.plan[j].2)).then_some(())?;
        }
        Some(())
    }
    #[cfg(not(oem_observe_ram))]
    fn soldes_attendus(&self) -> [u64; 6] {
        let [tx, rx] = self.fins;
        [tx, tx, tx, rx, rx, rx]
    }
    #[cfg(oem_observe_ram)]
    fn concordent(&self, b: Bilan) -> bool {
        self.concordance_active(b).is_some()
    }
    #[cfg(not(oem_observe_ram))]
    fn concordent(&self, b: Bilan) -> bool {
        #[cfg(feature="ethernet-oem-novanet-ram")]
        if self.pair.bilan() != (self.fins[0], self.fins[1], 0)
            || self.etat.observations.disponible() != 0 { return false; }
        self.fins.iter().all(|n| *n != 0)
            && [
                b.tx.depots,
                b.tx.termines,
                b.tx.soldes,
                b.rx.depots,
                b.rx.termines,
                b.rx.soldes,
            ] == self.soldes_attendus()
    }
    // Injection privée sur la source RAM avant l'entrée de retrait. La
    // décision ne reçoit ni le nom du cas ni l'altération demandée.
    #[cfg(oem_observe_ram)]
    fn stimuler_retrait(&mut self) {
        hal::log(format_args!("OBS controle inc={} files={:?} recoltes={:?}",
            self.etat.c.incarnation, self.fin_active.volumes(), self.fin_active.recoltes()));
        let Some(defaut) = self.defaut.take() else { return };
        let nature = match defaut {
            Defaut::Origine => { self.fin_active.perdre_origine_tx(); "origine" }
            Defaut::PositionTx => { self.fin_active.decaler_pose(false); "position-tx" }
            Defaut::PositionRx => { self.fin_active.decaler_pose(true); "position-rx" }
            Defaut::Incarnation => { self.fin_active.decaler_identite(); "incarnation" }
        };
        hal::log(format_args!("OBS injection={nature}"));
    }
    fn complet(&self) -> Option<Constat<C>> {
        let fin = self.fin?;
        let b = fin.pour(&self.etat.c)?;
        (self.cause.get() == 0
            && self.purges == 2
            && self.masque
            && self.revoque
            && self.etat.observations.arme.load(SeqCst) == 0
            && self.concordent(b))
        .then_some(fin)
    }
    fn traduire(&self, iova: u64, n: usize, droit: u8) -> Option<Region> {
        if self.neutralise
            || self.revoque
            || self.isole
            || n == 0
            || n > PAGE
            || self.etat.observations.arme.load(SeqCst) != 1
        {
            return None;
        }
        let (base, _, p) = self
            .vues
            .iter()
            .find(|(a, d, _)| *a == iova & !(PAGE as u64 - 1) && *d & droit == droit)?;
        let off = usize::try_from(iova.checked_sub(*base)?).ok()?;
        (off.checked_add(n)? <= PAGE).then_some(())?;
        p.sub(off, n).ok()
    }
}
impl sceau::Exclusif for Regie {}
impl Publication<u64> for Regie {
    fn verifier_publication(
        &self,
        k: &u64,
        l: &Lot,
        canal: u64,
        c: C,
        dest: u32,
        m: &[Mapping],
        phase: Phase,
    ) -> Option<(u64, usize)> {
        let i = self.etapes.get();
        ([Phase::Avant, Phase::Contextes, Phase::Route].get(i) == Some(&phase)).then_some(())?;
        let bar = self.verifier(k, l, canal, c, dest, m)?;
        self.etapes.set(i + 1);
        Some(bar)
    }
    fn verifier_retrait_non_arme(
        &self,
        _: &u64,
        _: &Lot,
        _: u64,
        _: C,
        _: u32,
        _: &[Mapping],
        _: (u64, usize),
        _: BorneRetrait,
    ) -> Option<()> {
        None
    }
}
impl Persistance<u64> for Regie {
    type Temoin = Temoin;
    fn verifier_intervalle(
        &self,
        k: &u64,
        l: &Lot,
        t: &Temoin,
        v: &VuePubliee<'_>,
        _: BorneDetention,
    ) -> Option<()> {
        self.intervalle(t)?;
        self.vue(k, l, v)
    }
}
impl ProgrammationAnneaux<u64> for Regie {
    fn bases(&self, c: C) -> Option<Bases> {
        (c == self.etat.c).then_some(bases(self.alx))
    }
    fn apres_depot(&self, c: C, m: anneaux::MotAnneau) -> Option<()> {
        let i = self.depots.get();
        (c == self.etat.c
            && !self.revoque
            && self.pris.get()
            && self.plan.get(i) == Some(&m)
            && m.1 == 32)
            .then_some(())?;
        (self.fenetre.mot(m.0.into()) == m.2).then_some(())?;
        if self.alx && i == 9 {
            (m == (0x1534, 32, 1) && self.image.get().is_none()).then_some(())?;
            self.image.set(Some(core::array::from_fn(|j| {
                self.fenetre.mot(self.plan[j].0.into())
            })));
            self.fenetre.poser(0x1534, 0);
        }
        self.depots.set(i + 1);
        Some(())
    }
    fn apres_lecture(&self, c: C, off: u16, valeur: u32) -> Option<()> {
        let i = self.lectures.get();
        let n = if self.alx { 9 } else { 10 };
        (c == self.etat.c && i < 2 * n && off == self.plan[i % n].0 && !self.revoque)
            .then_some(())?;
        self.lectures.set(i + 1);
        (valeur == self.fenetre.mot(off.into())).then_some(())
    }
    fn charge_alx(&self, c: C) -> Option<[u32; 9]> {
        (c == self.etat.c && self.alx && self.depots.get() == 10).then_some(())?;
        self.image.get()
    }
    fn verifier_programmation(
        &self,
        k: &u64,
        l: &Lot,
        v: &VuePubliee<'_>,
        p: &PlanAnneaux,
        _: BorneProgrammation,
    ) -> Option<()> {
        (*p == self.plan && self.etapes.get() == 3 && self.etat.observations.prises() == 0)
            .then_some(())?;
        self.vue(k, l, v)
    }
    fn verifier_prise(&self, k: &u64, l: &Lot, v: &VuePubliee<'_>) -> Option<()> {
        (!self.revoque
            && self.fenetre.lire(4) == 0x80100402
            && self.fenetre.lire(0) == v.cible.pci.0)
            .then_some(())?;
        self.vue(k, l, v)
    }
    fn avec_port(&self, action: impl FnOnce(&mut Port<'_, u64>) -> Option<()>) -> Option<()> {
        let mut emplacement = self.port.try_borrow_mut().ok()?;
        if self.pris.replace(true) || emplacement.is_some() {
            return None;
        }
        let (id, cr) = self.etat.c.pci;
        // RAM exclusivement détenue et alignée, liée à cette régie avant
        // publication. Aucun mapping MMIO et aucun titre de plateforme.
        *emplacement = Some(unsafe {
            Port::lier(
                self.etat.canal,
                self.fenetre.cfg(),
                self.fenetre.bar(),
                BAR.1,
                BAR.0,
                id,
                cr,
                if self.alx { &ALX } else { &TGP },
            )?
        });
        action(emplacement.as_mut()?)
    }
    fn page_active(&self, bus: u64, va: usize) -> Option<()> {
        let off = va.checked_sub(self.fenetre.bar())?;
        (bus == BAR.0.checked_add(off as u64)?
            && if self.alx {
                off == 4096
            } else {
                matches!(off, 8192 | 12288)
            })
        .then_some(())
    }
    fn observation_charge_disponible(&self, c: C) -> Option<()> {
        (self.alx && c == self.etat.c && !self.revoque).then_some(())
    }
}
impl ProgrammationPersistante<u64> for Regie {
    fn consulter_port(&self, f: impl FnOnce(&Port<'_, u64>) -> Option<()>) -> Option<()> {
        let p = self.port.try_borrow().ok()?;
        f(p.as_ref()?)
    }
}

// Contrôleur RAM à un encours par sens. Les pointeurs proviennent des registres
// effectivement consommés, les droits et longueurs des vues du registre.
impl Regie {
    fn adresse(&self, rx: bool) -> Option<u64> {
        if self.alx {
            let v = self.image.get()?;
            Some(if rx {
                (u64::from(v[3]) << 32) | u64::from(v[4])
            } else {
                (u64::from(v[0]) << 32) | u64::from(v[1])
            })
        } else {
            let o = if rx { 0x2800 } else { 0x3800 };
            Some(u64::from(self.fenetre.mot(o)) | (u64::from(self.fenetre.mot(o + 4)) << 32))
        }
    }
    // Une seule place chez le pair. Le numéro choisit la donnée de test,
    // jamais le résultat d'une opération du contrôleur ou du courtier.
    #[cfg(oem_autonome_ram)]
    fn produire(&mut self, numero: u64) -> Option<()> {
        (!self.spontanee && self.etat.observations.disponible() == 0).then_some(())?;
        self.pair.autonome(numero)?;
        self.spontanee = true;
        Some(())
    }

    #[cfg(oem_autonome_ram)]
    fn arriver(&mut self, b: Bilan) -> Option<()> {
        // Entrée du superviseur après blocage observé et relecture du lien.
        let rang = self.fins[1].checked_add(1)?;
        (self.mode == 10 && rang == 22 && self.etat.observations.attend_rx(rang)
            && b.rx.depots == rang && b.rx.termines == self.fins[1]
            && b.rx.soldes == self.fins[1] && self.cause.get() == 0).then_some(())?;
        self.produire(2)?;
        self.traiter(true)?;
        self.etat.observations.sans_trame.compare_exchange(rang, 0, SeqCst, SeqCst).ok()?;
        Some(())
    }

    #[cfg(oem_autonome_ram)]
    fn surveiller(&mut self, q: DemandeActive, b: Bilan, d: &Domaine) -> Option<()> {
        let i = usize::from(q.rx);
        let compte = if q.rx { b.rx } else { b.tx };
        if q.cible != self.etat.c || indice(q.rang) != Some(q.index)
            || compte.soldes.checked_add(1)? != q.rang {
            return Some(()); // Le journal refusera l'ancienne demande.
        }
        let (p, off, _) = tampon(d, self.alx, q.rx, q.index)?;
        match q.geste {
            Geste::Deposer { .. } if compte.depots == compte.soldes =>
                self.avant[i].prendre(q.rang, |s| p.bytes(off, s)),
            #[cfg(not(oem_observe_ram))]
            Geste::Observer | Geste::Solder if compte.depots == q.rang && self.fins[i] == q.rang =>
                self.avant[i].intact(q.rang, usize::from(self.longueurs[i]), |j| p.r8(off + j)).then_some(()),
            _ => Some(()),
        }
    }

    fn traiter(&mut self, rx: bool) -> Option<()> {
        let i = usize::from(rx);
        let avant = self.cause.get();
        #[cfg(not(oem_mixte_ram))]
        (avant == 0).then_some(())?;
        #[cfg(oem_mixte_ram)]
        {
            let offre = self.etat.observations.offre();
            if offre == 0 {
                (avant == 0 && self.tx_differe.is_none()).then_some(())?;
            } else {
                (rx && offre == self.etat.observations.disponible()
                    && if let Some((tx, _)) = self.tx_differe {
                        avant == 0 && tx == offre && self.fins[0].checked_add(1) == Some(tx)
                    } else {
                        avant == (if self.alx { 0x8000 } else { 1 }) && self.fins[0] == offre
                    }).then_some(())?;
            }
        }
        let rang = self.fins[i].checked_add(1)?;
        let index = self.fins[i] % 256;
        let pas = if rx && self.alx { 8 } else { 16 };
        let case = self.adresse(rx)?.checked_add(index * pas)?;
        let page = self.traduire(case, pas as usize, 1)?;
        let offset = index * 2048;
        let adresse = page.r64(if self.alx && !rx { 8 } else { 0 });
        #[cfg(not(feature="ethernet-oem-novanet-ram"))]
        let variable = self.mode >= 10;
        let n = if rx {
            #[cfg(feature="ethernet-oem-novanet-ram")]
            { self.pair.longueur() }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            { usize::from(self.longueurs[0]) }
        } else {
            usize::from(page.r16(if self.alx { 0 } else { 8 }))
        };
        (60..=TRAME_MAX).contains(&n).then_some(())?;
        #[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
        if self.mode == 30 && !rx && rang == 2 {
            // Le rang 2 est soumis. Le pair n'a même pas lu le tampon.
            (adresse == TX + offset && n == 157).then_some(())?;
            return self.etat.observations.sans_fin_tx(self.alx, page, false);
        }
        let tampon = self.traduire(adresse, n, if rx { 2 } else { 1 })?;
        let source_len = u16::try_from(n).ok()?;
        if rx {
            (adresse == RX + offset).then_some(())?;
            let mut retour = [0; TRAME_MAX];
            #[cfg(feature="ethernet-oem-novanet-ram")]
            {
                let (source, livres) = self.pair.livrer(rang, &mut retour[..n])?;
                #[cfg(oem_autonome_ram)]
                let origine = if core::mem::take(&mut self.spontanee) {
                    source == 0
                } else {
                    #[cfg(oem_mixte_ram)]
                    let consomme = self.tx_differe.map_or(self.fins[0], |(tx, _)| tx);
                    #[cfg(not(oem_mixte_ram))]
                    let consomme = self.fins[0];
                    source != 0 && source == consomme
                };
                #[cfg(not(oem_autonome_ram))]
                let origine = source == self.fins[0];
                (origine && livres == n && lien::trame_oem(&retour[..n], false)
                    && station_oem::autorise(&retour[..n], false)).then_some(())?;
                self.etat.observations.disponible.compare_exchange(source, 0, SeqCst, SeqCst).ok()?;
            }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            let (source, dernier) = self.dernier_tx.as_ref()?;
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            (*source == self.fins[0]).then_some(())?;
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            if variable {
                (*source == rang).then_some(())?;
                let demande = ipv4::decode_between(&dernier[..n], [2;6], [4;6], ipv4::LOCAL_IP, ipv4::PEER_IP)?;
                let reponse = ipv4::Message {kind: ipv4::Kind::Reply, ..demande};
                (ipv4::encode_between(&reponse, &mut retour, [4;6], [2;6], ipv4::PEER_IP, ipv4::LOCAL_IP)? == n).then_some(())?;
            } else {
                (n == 64).then_some(())?;
                retour[..n].copy_from_slice(&dernier[..n]);
                if *source != rang {
                    (source.checked_add(1)? == rang).then_some(())?;
                    retour[22..30].copy_from_slice(&rang.to_le_bytes());
                }
                retour[..12].rotate_left(6);
                retour[63] = 0x79;
            }
            tampon.put(0, &retour[..n]);
            // Contre-épreuve : la carte a transféré n octets mais décrit n+1.
            let annonce = if self.mode == 12 { source_len.checked_add(1)? } else { source_len };
            if self.alx {
                let image = self.image.get()?;
                let a = (u64::from(image[3]) << 32) | u64::from(image[7]);
                let rrd = self.traduire(a.checked_add(16 * index)?, 16, 2)?;
                (rrd.r64(0) == 0 && rrd.r64(8) == 0).then_some(())?;
                rrd.w32(0, (1 + 16 * index as u32) << 16);
                rrd.w32(12, 0x80000000 | (u32::from(annonce) + 4));
                #[cfg(feature="ethernet-oem-novanet-ram")]
                tracer_case(rrd, true, rang, index, n);
                self.cause.set(avant | 0x10000);
            } else {
                let d = self.traduire(case, 16, 2)?;
                d.w64(0, 0);
                d.w64(8, 3 | (u64::from(annonce) << 32));
                #[cfg(feature="ethernet-oem-novanet-ram")]
                tracer_case(d, true, rang, index, n);
                self.cause.set(avant | 128);
            }
        } else {
            (adresse == TX + offset).then_some(())?;
            let mut octets = [0; TRAME_MAX];
            tampon.bytes(0, &mut octets[..n]);
            #[cfg(feature="ethernet-oem-novanet-ram")]
            {
                (self.etat.observations.disponible() == 0
                    && page.r64(if self.alx { 0 } else { 8 }) ==
                        u64::from(source_len) | if self.alx { 1u64 << 63 } else { 11 << 24 }).then_some(())?;
                tracer_case(page, false, rang, index, n);
                let reponse = self.pair.soumettre(rang, &octets[..n])?;
                if reponse != 0 {
                    self.etat.observations.disponible.compare_exchange(0, rang, SeqCst, SeqCst).ok()?;
                }
            }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            if variable {
                let seq = u16::try_from(rang).ok()?;
                let utiles = match rang { 1 => 5, 2 => 115, _ => return None };
                let motif = core::array::from_fn::<_,115,_>(|j| (j as u8).wrapping_add(seq as u8));
                let demande = ipv4::Message { kind: ipv4::Kind::Request, id: 0x2511, seq, data: &motif[..utiles] };
                let mut attendu = [0; TRAME_MAX];
                let taille = ipv4::encode_between(&demande, &mut attendu, [2;6], [4;6], ipv4::LOCAL_IP, ipv4::PEER_IP)?;
                (taille == n && octets[..n] == attendu[..taille]).then_some(())?;
                hal::log(format_args!("OEM pair TX rang={rang} deposes={n} octets_exacts=true"));
            } else {
                (n == 64 && octets[..6] == [4;6] && octets[6..12] == [2;6]
                    && octets[12..14] == [0x88,0xb5]
                    && (rang == 1 && octets[14..22] == [0x35;8] || octets[14..22] == rang.to_le_bytes())
                    && octets[22..n] == [0x35;42]).then_some(())?;
            }
            #[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
            if matches!(self.mode, 31..=33) && rang == 2 {
                let t = &self.etat.observations;
                let somme = empreinte_tx(&octets[..n]);
                (n == 157 && somme != 0).then_some(())?;
                t.consomme_tx.compare_exchange(0, somme, SeqCst, SeqCst).ok()?;
                hal::log(format_args!("TX pair rang={rang} index={index} longueur={n} empreinte={somme:016x}"));
                if self.mode != 33 {
                    return t.sans_fin_tx(self.alx, page, true);
                }
            }
            #[cfg(oem_mixte_ram)]
            if self.etat.observations.disponible() == rang {
                if let Some(differer) = self.calendrier.differer(rang) {
                    self.etat.observations.offre.compare_exchange(0, rang, SeqCst, SeqCst).ok()?;
                    if differer {
                        // Le pair a reçu les octets. Aucun DD ni mouvement
                        // du consommateur TX avant le dépôt de la fin RX.
                        self.tx_differe.is_none().then_some(())?;
                        self.tx_differe = Some((rang, source_len));
                        return Some(());
                    }
                }
            }
            self.terminer_tx(page, case, rang, index, source_len)?;
            #[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
            if self.mode == 33 && rang == 2 {
                self.etat.observations.constater_tx(self.alx, page, "depot", true, true)?;
            }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            { self.dernier_tx = Some((rang, octets)); }
        }
        self.publier_fin(rx, rang, index, source_len, avant)?;
        #[cfg(oem_mixte_ram)]
        if rx {
            if let Some((tx, n)) = self.tx_differe {
                // Relire la case immobilisée. La même transaction, sans
                // deuxième appel au pair ni réécriture du descripteur offert.
                let j = u64::from(indice(tx)?);
                let a = self.adresse(false)?.checked_add(j * 16)?;
                let page = self.traduire(a, 16, 1)?;
                (page.r64(if self.alx { 8 } else { 0 }) == TX + j * 2048).then_some(())?;
                let precedent = self.cause.get();
                self.terminer_tx(page, a, tx, j, n)?;
                self.publier_fin(false, tx, j, n, precedent)?;
                self.tx_differe = None;
            }
            self.etat.observations.offre.store(0, SeqCst);
        }
        #[cfg(oem_observe_ram)]
        {
            let (tx, recues, attente) = self.pair.bilan();
            ([tx, recues] == self.fins
                && (attente != 0) == (self.etat.observations.disponible() != 0)).then_some(())?;
        }
        Some(())
    }

    fn terminer_tx(&self, page: Region, case: u64, rang: u64, index: u64, source_len: u16) -> Option<()> {
        let avant = self.cause.get();
        let _ = (rang, index, case);
        if self.alx {
            (page.r64(0) == u64::from(source_len) | (1u64 << 63)).then_some(())?;

            #[cfg(not(oem_observe_ram))]
            self.etat.observations.fin_tx_ram(true, rang, page);
            #[cfg(oem_observe_ram)]
            {
                // TPD effectivement consommé. Avancer la tête courante d'une
                // case, sans la recréer à partir d'un total de fins.
                let tete = &self.etat.observations.consommateur;
                let ancienne = u8::try_from(tete.load(SeqCst)).ok()?;
                (u64::from(ancienne) == index).then_some(())?;
                tete.compare_exchange(index, u64::from(ancienne.wrapping_add(1)), SeqCst, SeqCst).ok()?;
            }
            self.cause.set(avant | 0x8000);
        } else {
            (page.r64(8) == u64::from(source_len) | (11 << 24)).then_some(())?;
            #[cfg(not(oem_observe_ram))]
            self.etat.observations.fin_tx_ram(false, rang, self.traduire(case, 16, 2)?);
            #[cfg(oem_observe_ram)]
            self.traduire(case, 16, 2)?.w8(12, 1);
            self.cause.set(avant | 1);
        }
        Some(())
    }

    fn publier_fin(&mut self, rx: bool, rang: u64, index: u64, source_len: u16, avant: u32) -> Option<()> {
        let i = usize::from(rx);
        self.fenetre.poser(if self.alx { 0x1600 } else { 0xc0 }, self.cause.get());
        self.fins[i] = rang;
        #[cfg(not(oem_observe_ram))]
        { self.longueurs[i] = source_len; let _ = (index, avant); }
        #[cfg(oem_observe_ram)]
        self.fin_carte(rx, rang, index, source_len, avant)?;
        #[cfg(oem_mixte_ram)]
        if self.etat.observations.offre() != 0 {
            hal::log(format_args!("MIX fin rx={} rang={rang} avant={avant:08x} apres={:08x}",
                u8::from(rx), self.cause.get()));
        }
        self.etat
            .observations
            .cause
            .store(self.cause.get().into(), SeqCst);
        Some(())
    }
}
#[cfg(feature="ethernet-oem-novanet-ram")]
fn tracer_case(page: Region, rx: bool, rang: u64, index: u64, n: usize) {
    let mut brut = [0u8; 16];
    page.bytes(0, &mut brut);
    hal::log(format_args!("NOVA descripteur {}={rang} index={index} longueur={n} mot={}",
        if rx { "rx" } else { "tx" }, Octets(&brut)));
}
// Autorité distincte limitée à cette unité RAM et à la durée d'un avis.
// Le droit n'existe dans aucun produit ordinaire ou diagnostic physique.
struct DroitCauseRam<'a> {
    regie: &'a Regie,
    cle: &'a u64,
    lot: &'a Lot,
    temoin: &'a Temoin,
    vue: &'a VuePubliee<'a>,
    origine: OrigineCause,
}
impl super::super::super::port_oem::SceauCauses for DroitCauseRam<'_> {}
impl super::super::super::port_oem::InterceptionCauses for DroitCauseRam<'_> {
    fn verifier(&self, origine: OrigineCause, bus: u64, va: usize, delta: usize) -> Option<()> {
        let r = self.regie;
        r.intervalle(self.temoin)?;
        r.vue(self.cle, self.lot, self.vue)?;
        let (offset, ecart) = if r.alx { (0x1600, 4) } else { (0xc0, 0x10) };
        #[cfg(not(oem_observe_ram))]
        let rang = r.fins[usize::from(origine.rx)];
        #[cfg(oem_observe_ram)]
        let rang = r.etat.observations.captures[usize::from(origine.rx)].load(SeqCst).checked_add(1)?;
        #[cfg(oem_mixte_ram)]
        if let Some(rx) = origine.autre_rang {
            (!origine.rx && r.etat.observations.captures[1].load(SeqCst).checked_add(1) == Some(rx))
                .then_some(())?;
        }
        (origine == self.origine
            && origine.cible == r.etat.c
            && origine.destination == self.vue.destination
            && origine.rang == rang
            && !r.masque
            && !r.revoque
            && r.suivi.ouvert()
            && !r.suivi.incident()
            && self.temoin.observations.arme.load(SeqCst) == 1
            && bus == BAR.0.checked_add(offset as u64)?
            && va == r.fenetre.bar().checked_add(offset)?
            && delta == ecart
            && (!r.alx || r.fenetre.lire(4) & 0x400 != 0))
            .then_some(())
    }
    fn lecture_destructive(&self, brut: u32) {
        // La production a déjà conservé le mot ; le contrôleur RAM applique R/clr.
        let reste = self.regie.cause.get() & !brut;
        self.regie.cause.set(reste);
        self.regie.fenetre.poser(0xc0, reste);
    }
    fn ecriture_w1c(&self, _: u32, mot: u32) {
        let reste = self.regie.cause.get() & !mot;
        self.regie.cause.set(reste);
        self.regie.fenetre.poser(0x1600, reste);
    }
    fn reste(&self) -> Option<u32> {
        Some(self.regie.cause.get())
    }
}

impl ActivitePersistante<'static, u64> for Regie {
    fn verifier_activite(
        &self,
        k: &u64,
        l: &Lot,
        t: &Temoin,
        v: &VuePubliee<'_>,
        plan: &PlanAnneaux,
        etape: BorneActive,
        b: Bilan,
    ) -> Option<()> {
        self.intervalle(t)?;
        self.vue(k, l, v)?;
        self.programme()?;
        (*plan == self.plan && self.fenetre.lire(4) == 0x80100402).then_some(())?;
        let o = &t.observations;
        for (a, x) in o.comptes.iter().zip([
            b.tx.depots,
            b.tx.termines,
            b.tx.soldes,
            b.rx.depots,
            b.rx.termines,
            b.rx.soldes,
        ]) {
            a.store(x, SeqCst);
        }
        #[cfg(oem_observe_ram)]
        self.borne_active(etape, b)?;
        use BorneRetrait::*;
        match etape {
            BorneActive::Droit => {
                (!self.revoque && o.prises() == 0 && o.arme.load(SeqCst) == 0).then_some(())
            }
            BorneActive::Suivi => {
                (!self.revoque && o.prises() == 1 && o.arme.load(SeqCst) == 1).then_some(())
            }
            BorneActive::Fin(e) => {
                (o.prises() == 1 && self.cause.get() == 0 && self.concordent(b)).then_some(())?;
                #[cfg(not(oem_observe_ram))]
                (o.comptes() == self.soldes_attendus()).then_some(())?;
                if matches!(
                    e,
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
                    (self.neutralise && o.arme.load(SeqCst) == 0).then_some(())?;
                }
                if matches!(e, Sources | Prets | AvantRetour | RetourPort | Rendre) {
                    self.complet()?;
                    self.ferme.then_some(())?;
                }
                if e == Rendre {
                    (self.range && self.solde).then_some(())?;
                    #[cfg(oem_observe_ram)]
                    hal::log(format_args!("OBS retrait inc={} tx={} rx={} purges={}",
                        self.etat.c.incarnation, b.tx.soldes, b.rx.soldes, self.purges));
                    #[cfg(feature="voisin-oem-q35")]
                    o.veto.autoriser_rendu().then_some(())?;
                }
                Some(())
            }
        }
    }
    fn armer_modele(&mut self, c: C) -> Option<()> {
        (c == self.etat.c && !self.revoque && self.suivi.ouvert()).then_some(())?;
        self.programme()?;
        self.dialogue.as_ref()?.consomme(&self.fenetre)?;
        #[cfg(oem_observe_ram)]
        self.origine_active()?;
        let o = &self.etat.observations;
        o.prises.compare_exchange(0, 1, SeqCst, SeqCst).ok()?;
        o.arme.store(1, SeqCst);
        let (imr, masque) = if self.alx {
            (0x1604, 0x18000)
        } else {
            (0xd0, 0x81)
        };
        self.fenetre.poser(imr, masque);
        if self.alx {
            self.fenetre.poser(0x1410, 1)
        } else {
            self.fenetre.ecrire(0xe4, 0x100)
        }
        #[cfg(oem_autonome_ram)]
        if self.mode != 25 {
            self.produire(1)?;
            if self.mode == 10 {
                self.pair.autonome(2).is_none().then_some(())?;
            }
        }
        Some(())
    }
    fn exposer_case(&mut self, c: C, rx: bool) -> Option<()> {
        (c == self.etat.c).then_some(())?;
        #[cfg(oem_observe_ram)]
        self.depot_actif(rx)?;
        #[cfg(oem_autonome_ram)]
        if rx && self.pair.longueur() == 0 {
            let rang = self.fins[1].checked_add(1)?;
            // Le calendrier du pair suit ses propres livraisons. Aucun
            // rang TX ni octet annoncé par le pilote ne fournit la trame.
            match (self.mode, rang) {
                (24, 22) => self.produire(2)?,
                (10, 23..=24) => self.produire(rang - 20)?,
                (10, 26..=28) => self.produire(rang - 21)?,
                _ => {
                    // Prêt en attente, sans écriture de DD ou de cause.
                    self.etat.observations.sans_trame.compare_exchange(0, rang, SeqCst, SeqCst).ok()?;
                    return Some(());
                }
            }
        }
        self.traiter(rx)
    }
    #[cfg(oem_observe_ram)]
    fn verifier_suffixe(&self, rx: bool, rang: u64, n: u16) -> Option<()> {
        let base = if rx { RX } else { TX };
        let decalage = u64::from(indice(rang)?).checked_mul(2048)?;
        let p = self.traduire(base.checked_add(decalage)?, 2048, if rx { 2 } else { 1 })?;
        self.avant[usize::from(rx)].intact(rang, usize::from(n), |j| p.r8(j)).then_some(())
    }
    #[cfg(oem_observe_ram)]
    fn noter_recolte(&mut self, cible: C, rx: bool, rang: u64, solde: bool) -> Option<()> {
        (cible == self.etat.c).then_some(())?;
        self.recolte_active(rx, rang, solde)
    }
    #[cfg(oem_observe_ram)]
    fn verifier_sans_tx(&self, cle: &u64, lot: &Lot, temoin: &Temoin,
        vue: &VuePubliee<'_>, plan: &PlanAnneaux, _: BorneRetrait) -> Option<()> {
        self.intervalle(temoin)?;
        self.vue(cle, lot, vue)?;
        (*plan == self.plan).then_some(())?;
        self.sans_tx_actif()
    }
    #[cfg(oem_observe_ram)]
    fn carte(&self) -> Option<EtatCarte> {
        (!self.isole).then_some(EtatCarte {
            cible: self.etat.c,
            causes: self.cause.get(),
            consommateur_tx_alx: if self.alx {
                Some(u16::try_from(self.etat.observations.consommateur()).ok()?)
            } else { None },
        })
    }
    #[cfg(not(oem_observe_ram))]
    fn carte(&self) -> Option<EtatCarte> {
        (!self.isole).then_some(EtatCarte {
            cible: self.etat.c,
            fins: self.fins,
            longueurs: self.longueurs,
            indices: self.fins.map(|x| x as u8),
            causes: self.cause.get(),
        })
    }
    fn acquitter_avis(
        &mut self,
        cle: &u64,
        lot: &Lot,
        temoin: &Temoin,
        vue: &VuePubliee<'_>,
        origine: OrigineCause,
        capture: &mut Option<CaptureCause>,
        ouvert: &mut dyn FnMut() -> bool,
    ) -> Option<()> {
        let droit = DroitCauseRam {
            regie: self,
            cle,
            lot,
            temoin,
            vue,
            origine,
        };
        let injection = match (self.injection, self.alx, origine.rx, origine.rang) {
            (InjectionAlx::MemeTx, true, false, 1) => Some(1 << 15),
            (InjectionAlx::AutreRx, true, false, 1) => Some(1 << 16),
            _ => None,
        };
        #[cfg(oem_mixte_ram)]
        if self.injection == InjectionAlx::SansFin && !origine.rx && origine.rang == 1 {
            // Le verrou du modèle ajoute une cause RX sans dépôt RX avant
            // la première lecture du Port. Aucune case n'est modifiée.
            self.cause.set(self.cause.get() | if self.alx { 0x10000 } else { 0x80 });
            self.fenetre.poser(if self.alx { 0x1600 } else { 0xc0 }, self.cause.get());
        }
        let intercale = &self.etat.observations.intercale;
        let mut borne = 0;
        let resultat = self.consulter_port(|p| {
            p.traiter_cause(cle, vue.bar, origine, &droit, capture, || {
                let autorise = ouvert();
                borne += 1;
                // Le troisième contrôle suit la capture et précède le W1C.
                // L'injection modifie seulement le verrou de causes du modèle.
                if let Some(bit) = injection.filter(|_| autorise && borne == 3) {
                    let avant = self.cause.get();
                    self.cause.set(avant | bit);
                    self.fenetre.poser(0x1600, self.cause.get());
                    intercale.avant.store(avant.into(), SeqCst);
                    intercale.ajout.store(bit.into(), SeqCst);
                    intercale.apres.store(self.fenetre.mot(0x1600).into(), SeqCst);
                    for (dst, fin) in intercale.fins.iter().zip(self.fins) {
                        dst.store(fin, SeqCst);
                    }
                }
                autorise
            })
        });
        #[cfg(oem_mixte_ram)]
        if let Some(mot) = capture.as_ref().filter(|m| m.origine == origine)
            && (origine.autre_rang.is_some() || !mot.terminee) {
            hal::log(format_args!("MIX capture tx={} rx={} brut={:08x} avant={:?} w1c={:?} residu={:?} ok={}",
                origine.rang_pour(false).unwrap_or(0), origine.rang_pour(true).unwrap_or(0),
                mot.brut, mot.avant_w1c, mot.w1c, mot.residu, u8::from(mot.terminee)));
        }
        if injection.is_some() {
            if let Some(mot) = capture.as_ref() {
                intercale.brut.store(mot.brut.into(), SeqCst);
                intercale.depot.store(mot.w1c.map(u64::from).unwrap_or(u64::MAX), SeqCst);
                intercale.residu.store(mot.residu.map(u64::from).unwrap_or(u64::MAX), SeqCst);
                intercale.terminee.store(u64::from(mot.terminee), SeqCst);
            }
        }
        resultat?;
        let mot = capture.as_ref()?;
        (mot.terminee && mot.residu == Some(0) && self.cause.get() == 0).then_some(())?;
        let o = &self.etat.observations;
        o.captures[usize::from(origine.rx)].fetch_add(1, SeqCst);
        o.masque_cause.store(mot.masque.into(), SeqCst);
        if mot.w1c.is_some() {
            o.w1c.fetch_add(1, SeqCst);
        }
        #[cfg(oem_mixte_ram)]
        {
            let rangs = if let Some(rx) = origine.autre_rang {
                (!origine.rx).then_some(())?;
                self.captures_liees(origine.rang, rx)?;
                self.etat.observations.captures[1].fetch_add(1, SeqCst);
                [origine.rang, rx]
            } else {
                self.capture_active(origine.rx, origine.rang)?;
                [0, 0]
            };
            for (dst, rang) in self.etat.observations.conjointe.iter().zip(rangs) {
                dst.store(rang, SeqCst);
            }
        }
        #[cfg(all(oem_observe_ram, not(oem_mixte_ram)))]
        self.capture_active(origine.rx, origine.rang)?;
        Some(())
    }
    fn prendre_actif(&mut self) -> Option<Port<'static, u64>> {
        self.port.get_mut().take()
    }
    fn immobiliser(&mut self, c: C, fin: Constat<C>) -> Option<()> {
        let b = fin.pour(&c)?;
        (c == self.etat.c
            && !self.suivi.ouvert()
            && self.masque
            && self.revoque
            && self.cause.get() == 0
            && self.concordent(b))
        .then_some(())?;
        self.etat
            .observations
            .arme
            .compare_exchange(1, 0, SeqCst, SeqCst)
            .ok()?;
        if self.alx {
            self.fenetre.poser(0x1410, 0)
        } else {
            self.fenetre.ecrire(0xe4, 0);
            self.fenetre.poser(0x20, 1 << 28)
        }
        self.fin = Some(fin);
        Some(())
    }
    fn ranger_actif(&mut self, p: Port<'static, u64>) -> Option<()> {
        // L'unique prise a été transférée au terminateur sous &mut self.
        if self.port.get_mut().is_some() {
            self.secours = Some(p);
            return None;
        }
        *self.port.get_mut() = Some(p);
        self.range = true;
        Some(())
    }
}
// Le terminateur reçoit la vraie FileRetrait sous UNITES. Aucun chemin
// auxiliaire ne peut fabriquer une vue ou un reçu de la file.
impl acquits::File for &mut Regie {
    fn vue(&self) -> Option<acquits::Vue<'_>> {
        None
    }
    fn enlever_route(&mut self) -> Option<()> {
        None
    }
    fn enlever_contextes(&mut self) -> Option<()> {
        None
    }
    fn soumettre(&mut self, _: &[u64]) -> Option<acquits::Recu> {
        None
    }
}
impl Autorite<u64> for Regie {
    type Lot = Lot;
    type Alias = [u16; 1];
    type Constat = [u64; 6];
    fn alias(&self, k: &u64, l: &Lot) -> Option<[u16; 1]> {
        Some([self.cible(k, l)?.sid])
    }
    fn garde(&self, k: &u64, l: &Lot, pci: (u32, u32), bar: (u64, usize)) -> Option<()> {
        (self.cible(k, l)?.pci == pci && bar == BAR).then_some(())
    }
    fn cible(&self, k: &u64, l: &Lot) -> Option<C> {
        self.controle(k)?;
        (l.c == self.etat.c).then_some(l.c)
    }
    fn irq(&self) -> &Suivi {
        &self.suivi
    }
    fn revoquer(&mut self, k: &u64) -> Option<()> {
        self.controle(k)?;
        (!self.revoque && self.port.get_mut().is_none()).then_some(())?;
        self.revoque = true;
        Some(())
    }
    fn masquer_irq(&mut self, k: &u64) -> Option<()> {
        self.controle(k)?;
        (self.revoque && self.cause.get() == 0).then_some(())?;
        self.fenetre.poser(if self.alx { 0x1604 } else { 0xd0 }, 0);
        self.masque = true;
        Some(())
    }
    fn apres_ordre(&mut self, k: &u64, i: usize) -> Option<()> {
        self.controle(k)?;
        (self.ordres == i && self.masque && !self.suivi.ouvert()).then_some(())?;
        if !self.alx && i == 0 {
            (self.fenetre.mot(0xd8) == u32::MAX).then_some(())?;
            self.fenetre.poser(0xd0, 0);
        }
        self.ordres += 1;
        Some(())
    }
    fn repos_actif(&self, k: &u64) -> Option<ReposActif> {
        self.controle(k)?;
        (self.fin.is_some()
            && self.cause.get() == 0
            && self.ordres == if self.alx { 4 } else { 3 })
        .then_some(())?;
        Some(if self.alx {
            ReposActif::Alx {
                mac: self.fenetre.mot(0x1410),
                mdio: self.fenetre.mot(0x1414),
            }
        } else {
            ReposActif::Tgp {
                anneaux: self.fenetre.lire(0xe4) as u16,
                mdic: self.fenetre.mot(0x20),
            }
        })
    }
    fn drainer(&mut self, k: &u64) -> Option<()> {
        self.repos_actif(k)?;
        #[cfg(oem_observe_ram)]
        {
            self.constat_actif()?;
            (self.etat.observations.arme.load(SeqCst) == 0 && self.cause.get() == 0).then_some(())?;
        }
        #[cfg(not(oem_observe_ram))]
        (self.etat.observations.comptes() == self.soldes_attendus()
            && self.etat.observations.arme.load(SeqCst) == 0
            && self.cause.get() == 0
            && self.fins.iter().all(|n| *n != 0))
        .then_some(())?;
        // Débrancher les pointeurs consommés du moteur RAM. La mémoire des
        // registres demeure disponible pour les relectures de prise.
        self.neutralise = true;
        Some(())
    }
    fn purger_irq(&mut self, k: &u64) -> Option<()> {
        self.controle(k)?;
        (self.neutralise && self.cause.get() == 0 && self.purges < 2).then_some(())?;
        self.purges += 1;
        Some(())
    }
    fn unite(&mut self) -> impl acquits::File + '_ {
        &mut *self
    }
    fn files(&self, k: &u64, c: C) -> Option<Constat<C>> {
        self.controle(k)?;
        (c == self.etat.c).then_some(())?;
        self.complet()
    }
    fn corroborer(&self, k: &u64) -> Option<Self::Constat> {
        self.controle(k)?;
        self.complet()?;
        #[cfg(oem_observe_ram)]
        { self.constat_actif() }
        #[cfg(not(oem_observe_ram))]
        { Some(self.etat.observations.comptes()) }
    }
    fn fermer_sources(&mut self, k: &u64) -> Option<()> {
        self.controle(k)?;
        self.complet()?;
        self.ferme = true;
        Some(())
    }
    fn solder_prets(
        &mut self,
        k: &u64,
        avant: &Self::Constat,
        _: &acquits::Fin<[u16; 1]>,
    ) -> Option<()> {
        (self.ferme && self.corroborer(k)? == *avant).then_some(())?;
        #[cfg(oem_observe_ram)]
        (*avant == self.constat_actif()?).then_some(())?;
        #[cfg(not(oem_observe_ram))]
        (*avant == self.soldes_attendus()).then_some(())?;
        self.solde = true;
        Some(())
    }
    fn confirme_scellement(&self, k: &u64, avant: &Self::Constat) -> Option<()> {
        (self.ferme
            && !self.suivi.ouvert()
            && !self.suivi.incident()
            && self.corroborer(k)? == *avant)
            .then_some(())
    }
    fn isoler(&mut self, _: &u64) {
        self.isole = true
    }
}

// La seconde admission exige le bilan terminal de l'unité d'origine.
// Le superviseur fournit le prédécesseur uniquement après join et purge IPC.
#[cfg(not(feature = "voisin-oem-q35"))]
fn libre_apres_rendu(u: &Unite, ancien: u64, id: [u64; 4], alx: bool) -> Option<()> {
    u.verifier().ok()?;
    let d = u.domaines.first()?;
    let file = u.laboratoire.as_ref()?;
    let boot = crate::boot_id::current()?;
    let famille = if alx { ALX } else { TGP };
    (file.origine == u.base && !file.seconde && !file.perdre && file.retour.is_some()
        && u.boot == boot && boot[..8] == id[2].to_le_bytes() && boot[8..] == id[3].to_le_bytes()
        && u.disponible.get() && u.sequence == 5 && u.queue == 208
        && u.registres.r64(0x80) == 208 && u.registres.r64(0x88) == 208
        && u.service[4].mem.r32(0) == 5
        && d.titulaire == ancien && d.incarnation == id[0] && d.epoque == id[1]
        && d.identites.len() == 1 && d.identites[0].id == famille[0].1
        && d.identites[0].classe_revision == famille[2].1 && d.identites[0].correspond(true)
        && d.sid == 8 && d.alias == [8] && d.did == 1
        && !d.quarantaine && !d.emprunt && !d.moteurs && !d.did_present
        && d.route.is_none() && d.irq.is_none() && d.destination_privee.is_none()
        && d.token.is_none() && d.pages.is_empty() && d.arbre.is_empty()
        && d.feuilles.is_empty() && d.traductions_attendues.is_empty()).then_some(())
}

#[cfg(not(feature = "voisin-oem-q35"))]
pub(crate) fn reprise_interdite(pid: u64, id: [u64; 4], alx: bool) -> bool {
    UNITES.lock().first().is_none_or(|u| libre_apres_rendu(u, pid, id, alx).is_none())
}

#[cfg(not(feature = "voisin-oem-q35"))]
fn reattribuer(l: &Lancement, ancien: u64, id: [u64; 4]) -> Option<(Token, lien::Dialogue)> {
    let (pid, _, alx, perdre) = l.donnees();
    (pid != 0 && pid != ancien && !perdre && matches!(l.mode(), 27 | 29)).then_some(())?;
    let mut slot = UNITES.lock();
    let [u] = slot.as_mut_slice() else { return None };
    libre_apres_rendu(u, ancien, id, alx)?;
    let d = &mut u.domaines[0];
    let incarnation = d.incarnation.checked_add(1)?;
    let epoque = d.epoque.checked_add(1)?;
    let groupe = d.groupe;
    let file = u.laboratoire.as_mut()?;
    let dialogue = file.retour.take()?.succession()?;
    // L'ancien PID ne peut plus ouvrir ce domaine. Le superviseur détient
    // seul le nouveau Child et n'a encore délivré aucun accès au pilote.
    file.seconde = true;
    if l.mode() == 29 {
        file.ancien_wait = Some(u.service[4].mem.r32(0));
    }
    d.titulaire = pid;
    d.incarnation = incarnation;
    drop(slot);
    let token = ouvrir(groupe, pid).ok()?;
    (token.incarnation == incarnation && token.epoch == epoque).then_some((token, dialogue))
}

// Seul le superviseur de thread_probe peut construire Lancement.
pub(crate) struct Preparation {
    pub(crate) recu: Recu,
    pub(crate) objet: Box<Detention<u64, Regie>>,
    pub(crate) trace: Arc<Trace>,
    pub(crate) identite: [u64; 4],
}
pub(crate) fn preparer(l: &Lancement) -> Option<Preparation> {
    let (pid, canal, alx, perdre) = l.donnees();
    #[cfg(not(feature = "voisin-oem-q35"))]
    let (token, dialogue) = match l.precedent() {
        Some((ancien, id)) => reattribuer(l, ancien, id)?,
        None => {
            #[cfg(feature = "ethernet-oem-auto-ram")]
            let dialogue = lien::Dialogue::automatique(alx, l.stimulus());
            #[cfg(not(feature = "ethernet-oem-auto-ram"))]
            let dialogue = lien::Dialogue::neuf(alx, l.mode());
            (installer(pid, alx, perdre).ok()?, dialogue)
        }
    };
    #[cfg(feature = "voisin-oem-q35")]
    let (token, dialogue) = (installer(pid, alx, perdre).ok()?, lien::Dialogue::neuf(alx, l.mode()));
    let fenetre = Fenetre::neuve();
    for (o, v) in if alx { ALX } else { TGP } {
        fenetre.ecrire(o.into(), v);
    }
    if !alx {
        fenetre.poser(0x5f04, 4096);
    }
    let plan = anneaux::prescription(
        if alx {
            anneaux::Mac::Alx
        } else {
            anneaux::Mac::Tgp
        },
        bases(alx),
    )?;
    #[cfg(not(feature="voisin-oem-q35"))]
    let trace = Arc::new(Trace::default());
    let mut vues = Vec::new();
    let mut pages = Vec::new();
    vues.try_reserve_exact(259).ok()?;
    pages.try_reserve_exact(259).ok()?;
    // Aucun maître matériel n'atteint cette racine en RAM. La réservation
    // reste limitée à ces cadres et à ce démarrage explicitement isolé.
    let recu = unsafe { reserver(token, bases(alx), TX, RX, 1) }.ok()?;
    let c = recu.cible;
    #[cfg(feature="voisin-oem-q35")]
    let trace = Arc::new(Trace {
        veto: crate::hardware::relais::hybride::Veto::neuf([
            u64::from_le_bytes(c.boot[..8].try_into().ok()?), u64::from_le_bytes(c.boot[8..].try_into().ok()?),
            c.titulaire, canal, c.incarnation, c.epoque, c.unite, u64::from(c.did),
            u64::from(c.sid), u64::from(c.segment), u64::from(c.index), u64::from(c.vecteur),
            c.pci.0.into(), c.pci.1.into(), BAR.0, recu.destination.into(),
        ]),
        intercale: Default::default(), comptes: Default::default(), cause: Default::default(),
        captures: Default::default(), masque_cause: Default::default(), w1c: Default::default(),
        consommateur: Default::default(), arme: Default::default(), prises: Default::default(),
    });
    {
        let slot = UNITES.lock();
        let u = &slot[0];
        let d = &u.domaines[0];
        #[cfg(feature="voisin-oem-q35")]
        {
            // Les IOVA sont locales à leurs unités. Comparer les cadres CPU des deux domaines,
            // leurs tables et l'unité RAM aux réservations physiques de la remise de ce banc.
            let distinct = |pa: u64| pa % 4096 == 0 &&
                !(0x06000000..0x06040000).contains(&pa) && pa != 0xfed90000;
            let separes = distinct(u.base) && u.service.iter().all(|f| distinct(f.pa))
                && u.domaines.iter().all(|d| d.pages.iter().chain(&d.arbre).all(|f| distinct(f.pa)));
            if !separes || c.titulaire!=pid || c.segment!=0 || c.sid!=8 || c.unite==0xfed90000
                || c.did==3 || c.index==3 || c.vecteur==227 {return None}
        }
        assert!(
            u.laboratoire.is_some() && d.token == Some(token) && d.pages.len() == recu.lot.len()
        );
        for (p, f) in d.pages.iter().zip(&d.feuilles) {
            assert_eq!(p.pa, f.cadre);
            #[cfg(feature="ethernet-oem-novanet-ram")]
            if bords::page_donnees(f.iova, [TX, RX]) {
                p.mem.put(0, &bords::SLOT);
                p.mem.put(bords::TAILLE, &bords::SLOT);
            }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            if l.mode() >= 10 && matches!(f.iova, TX | RX) {
                for (j, n) in [60, 157].into_iter().enumerate() {
                    let debut = j * 2048;
                    p.mem.w8(debut + n, 0xd7);
                    p.mem.w8(debut + 2047, 0xae);
                }
            }
            vues.push((f.iova, f.droits, p.mem));
            pages.push((f.iova, p.pa, f.droits));
        }
        hal::log(format_args!(
            "OEM reserve pid={} canal={canal} unite={:x} incarnation={} epoque={} did={} index={} pages={} tables={} premier={:x} dernier={:x}",
            pid,
            c.unite,
            c.incarnation,
            c.epoque,
            c.did,
            c.index,
            d.pages.len(),
            d.arbre.len(),
            d.pages[0].pa,
            d.pages.last().unwrap().pa
        ));
    }
    let temoin = || Temoin {
        c,
        canal,
        observations: trace.clone(),
    };
    let regie = Regie {
        etat: temoin(),
        suivi: Suivi::neuf(),
        fenetre,
        dialogue: Some(dialogue),
        alx,
        port: RefCell::new(None),
        pris: Cell::new(false),
        range: false,
        secours: None,
        plan,
        depots: Cell::new(0),
        lectures: Cell::new(0),
        image: Cell::new(None),
        etapes: Cell::new(0),
        isole: false,
        vues,
        fins: [0; 2],
        #[cfg(not(feature="ethernet-oem-novanet-ram"))]
        dernier_tx: None,
        #[cfg(feature="ethernet-oem-novanet-ram")]
        pair: Box::new(pair_novanet::Pair::neuf()),
        #[cfg(oem_autonome_ram)]
        avant: Box::new([bords::Avant::VIDE, bords::Avant::VIDE]),
        #[cfg(oem_autonome_ram)]
        spontanee: false,
        #[cfg(not(oem_observe_ram))]
        longueurs: [0; 2],
        #[cfg(oem_observe_ram)]
        fin_active: fin_activite::Controle::neuf(c, canal, alx),
        #[cfg(oem_observe_ram)]
        defaut: l.stimulus().defaut,
        #[cfg(oem_mixte_ram)]
        calendrier: l.stimulus().calendrier,
        #[cfg(oem_mixte_ram)]
        tx_differe: None,
        mode: l.mode(),
        injection: l.injection(),
        cause: Cell::new(0),
        fin: None,
        revoque: false,
        masque: false,
        ordres: 0,
        purges: 0,
        ferme: false,
        solde: false,
        neutralise: false,
    };
    let objet = Box::new(Detention::avec_lien(
        canal,
        regie,
        Lot { c, pages },
        temoin(),
    ));
    let identite = [
        c.incarnation,
        c.epoque,
        u64::from_le_bytes(c.boot[..8].try_into().ok()?),
        u64::from_le_bytes(c.boot[8..].try_into().ok()?),
    ];
    Some(Preparation {
        recu,
        objet,
        trace,
        identite,
    })
}

impl Recu {
    pub(crate) fn plan_ram(&self, mots: PlanAnneaux) -> Proposition {
        Proposition(self.cible, mots)
    }
    pub(crate) fn geste_ram<'a>(&self, geste: Geste<'a>, rx: bool, rang: u64, index: u8) -> DemandeActive<'a> {
        DemandeActive {
            cible: self.cible,
            geste,
            rx,
            rang,
            index,
        }
    }
    // Après la récolte vérifiée par Flux. Copie CPU privée et bornée, sans
    // emprunt de table ni de mémoire utilisateur pendant l'accès à UNITES.
    pub(crate) fn lire_ram(&self, rx: bool, w: &mut [u8; 128], sortie: &mut [u8]) -> Option<()> {
        let mut slot = UNITES.lock();
        let u = slot.first_mut()?;
        u.laboratoire.as_ref()?;
        let d = u.domaines.first()?;
        (identite_etat(
            u,
            0,
            self.token,
            self.cible.index.try_into().ok()?,
            Some(self.destination),
        )
        .ok()?
            == self.cible)
            .then_some(())?;
        verifier_pages(u.base, d, self).ok()?;
        let alx = self.cible.pci.0 == ALX[0].1;
        let page = if !rx {
            0
        } else if alx {
            2
        } else {
            1
        };
        let index = w[2];
        d.pages
            .get(page)?
            .mem
            .bytes(usize::from(index) * 16, &mut w[32..48]);
        let (p, off, _) = tampon(d, alx, rx, index)?;
        let rang = u64::from_le_bytes(w[24..32].try_into().ok()?);
        let trame = self.detention.as_ref()?.recolte(rx, rang)?;
        let n = trame.deposee;
        let n16 = u16::try_from(n).ok()?;
        let (_, _, iova) = tampon(d, alx, rx, index)?;
        let attendu = if rx { retour_rx(alx, index, n16) } else {
            let mut mot = description(alx, false, iova, n16);
            if !alx { mot[12] = 1; }
            mot
        };
        (w[32..48] == attendu && trame.conforme(p, off)).then_some(())?;
        if sortie.is_empty() {
            (n == 64).then_some(())?;
            w[48..112].copy_from_slice(trame.donnees());
        } else {
            let dst = sortie.get_mut(..n)?;
            #[cfg(feature="ethernet-oem-novanet-ram")]
            {
                // Dans le profil autonome, surveiller compare en plus chaque
                // octet du suffixe au prélèvement antérieur sur la même case.
                let debut = if cfg!(oem_autonome_ram) && rang > 256 { TRAME_MAX } else { n };
                bords::queue(debut, |i| p.r8(off + i)).then_some(())?;
            }
            #[cfg(not(feature="ethernet-oem-novanet-ram"))]
            (p.r8(off + n) == 0xd7 && p.r8(off + 2047) == 0xae).then_some(())?;
            dst.copy_from_slice(trame.donnees());
            w[4..6].copy_from_slice(&u16::try_from(trame.utile).ok()?.to_le_bytes());
            w[6..8].copy_from_slice(&n16.to_le_bytes());
            hal::log(format_args!("OEM plage rang={rang} rx={rx} utile={} observes={n} bords=intacts", trame.utile));
        }
        Some(())
    }
}

// Le producteur RAM publie la fin par famille. Pour ALX le TPD
// reste en lecture seule. La progression se lit dans le consommateur.
impl Trace {
    #[cfg(not(oem_observe_ram))]
    fn fin_tx_ram(&self, alx: bool, rang: u64, case: Region) {
        if alx {
            self.consommateur.store(rang % 256, SeqCst);
        } else {
            case.w8(12, 1);
        }
    }
}

#[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
fn empreinte_tx(donnees: &[u8]) -> u64 {
    donnees.iter().fold(0xcbf29ce484222325u64, |v, x|
        (v ^ u64::from(*x)).wrapping_mul(0x100000001b3))
}

#[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
impl Trace {
    fn sans_fin_tx(&self, alx: bool, case: Region, lu: bool) -> Option<()> {
        self.constater_tx(alx, case, "depot", lu, false)
    }

    fn constater_tx(&self, alx: bool, case: Region, phase: &str, lu: bool, fini: bool) -> Option<()> {
        let mut brut = [0;16];
        case.bytes(0, &mut brut);
        let mut attendu = description(alx, false, TX + 2048, 157);
        let cons = self.consommateur();
        if fini && !alx { attendu[12] = 1; }
        let trace = self.consomme_tx.load(SeqCst);
        (brut == attendu && (trace != 0) == lu
            && cons == if alx { 1 + u64::from(fini) } else { 0 }).then_some(())?;
        let mot = if alx { "CONS" } else { "DD" };
        let valeur = if alx { cons } else { u64::from(brut[12]) };
        hal::log(format_args!("TX case phase={phase} rang=2 index=1 marque={mot} valeur={valeur} pair={trace:016x}"));
        Some(())
    }
}

// Après join et constat du dépôt Conserve. Aucun emprunt de Core, aucune
// relance du bail. Le seul effet tardif est le retour de la commande TX
// déjà consommée. Il ne lance ni traitement d'IRQ ni récolte logicielle.
#[cfg(not(any(feature="voisin-oem-q35", feature="ethernet-oem-auto-ram")))]
pub(crate) fn apres_collecte_tx(l: &Lancement, id: [u64; 4], t: &Trace) -> Option<()> {
    let (pid, _, alx, perdre) = l.donnees();
    let mode = l.mode();
    let slot = UNITES.lock();
    let u = slot.first()?;
    let d = u.domaines.first()?;
    let boot = crate::boot_id::current()?;
    let origine = u.laboratoire.as_ref()?;
    let famille = if alx { ALX } else { TGP };
    (matches!(mode, 30..=33) && !perdre && origine.origine == u.base
        && u.boot == boot && boot[..8] == id[2].to_le_bytes() && boot[8..] == id[3].to_le_bytes()
        && d.titulaire == pid && d.incarnation == id[0] && d.epoque == id[1]
        && d.token?.owner == pid && d.token?.demarrage == boot
        && d.token?.incarnation == id[0] && d.token?.epoch == id[1]
        && d.identites.len() == 1 && d.identites[0].id == famille[0].1
        && d.did == 1 && d.sid == 8 && d.alias == [8] && d.did_present
        && d.irq == Some((6, VECTEUR)) && u.sequence == 2).then_some(())?;
    let feuille = d.feuilles.first()?;
    let anneau = d.pages.first()?;
    (feuille.cadre == anneau.pa && feuille.iova == 4096
        && feuille.droits == if alx { 1 } else { 3 }).then_some(())?;
    let case = anneau.mem.sub(16, 16).ok()?;
    let (tampon, off, adresse) = tampon(d, alx, false, 1)?;
    (adresse == TX + 2048 && off == 2048 && tampon.r8(off + 157) == 0xd7
        && tampon.r8(off + 2047) == 0xae).then_some(())?;
    if mode != 30 {
        let mut octets = [0;157];
        tampon.bytes(off, &mut octets);
        (empreinte_tx(&octets) == t.consomme_tx.load(SeqCst)).then_some(())?;
    }
    t.constater_tx(alx, case, "apres_collecte", mode != 30, mode == 33)?;
    if mode == 32 {
        t.fin_tx_ram(alx, 2, case);
    }
    t.constater_tx(alx, case, "final", mode != 30, mode >= 32)
}

pub(crate) fn bilan(l: &Lancement, rendu: bool) -> Option<()> {
    let (pid, _, alx, perdre) = l.donnees();
    let slot = UNITES.lock();
    let u = slot.first()?;
    let d = u.domaines.first()?;
    let v = u.domaines.get(1)?;
    let voisin = v.pages[0].mem.r64(0) == 0xabc123
        && v.did_present
        && v.moteurs
        && v.route == Some((0x51, 3))
        && !v.quarantaine
        && u.service[1].mem.r64(24 * 16) == v.arbre[0].pa | 1
        && u.service[1].mem.r64(24 * 16 + 8) == (3 << 8) | 2
        && u.service[2].mem.r64(80) == (3 << 40) | (0x51 << 16) | 1
        && u.service[2].mem.r64(88) == (1 << 18) | 24;
    (voisin && d.titulaire == pid && u.laboratoire.is_some()).then_some(())?;
    if rendu {
        (d.token.is_none()
            && d.pages.is_empty()
            && d.arbre.is_empty()
            && d.irq.is_none()
            && d.route.is_none()
            && !d.did_present
            && !d.quarantaine
            && u.sequence == if l.mode() == 27 { 10 } else { 5 }
            && u.disponible.get())
        .then_some(())?;
    } else {
        (d.token.is_some()
            && d.pages.len() == 258 + usize::from(alx)
            && d.arbre.len() == 5
            && d.irq == Some((6, VECTEUR))
            && (l.mode() != 29 || (!u.disponible.get() && u.sequence == 10))
            && (!perdre || (!u.disponible.get() && u.sequence == 5)))
            .then_some(())?;
    }
    hal::log(format_args!(
        "OEM bilan pid={pid} unite={:x} pages={} tables={} index={:?} contexte={} route={} seq={} voisin={voisin} rendu={rendu}",
        u.base,
        d.pages.len(),
        d.arbre.len(),
        d.irq,
        d.did_present,
        d.route.is_some(),
        u.sequence
    ));
    let g = d.groupe;
    drop(slot);
    if !rendu {
        ouvrir(g, pid).err()?;
        hal::log(format_args!("OEM readmission refusee pid={pid}"));
    }
    Some(())
}
