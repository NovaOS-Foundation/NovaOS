// SPDX-License-Identifier: MIT
//! Dialogue autorisé exclusivement à la régie ethernet-oem-ram.
//! Même calcul de famille que le port Ring 3, aucune commande MDIO.
use super::{
    Detention, Fenetre, Geste, Issue, Lot, Operation, Phase, Recu, Regie, Temoin, Unite, VuePubliee,
};
use core::cell::Cell;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/domaine.rs"]
mod domaine;
#[allow(dead_code)]
#[path = "../../user/killer-e2400/profil.rs"]
mod geometrie;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/phy.rs"]
mod phy;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/registres.rs"]
mod registres;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/selection.rs"]
mod selection;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/silicium.rs"]
mod silicium;
#[cfg(feature="ethernet-oem-novanet-ram")]
pub(super) use silicium::trame_oem;
#[allow(dead_code)]
#[path = "../ethernet_v1/wire.rs"]
mod wire;
use phy::Instantane;
use selection::Profil;
use silicium::Lien;

type Image = (u64, u32, [u32; 13]);
#[derive(Clone, Copy)]
pub(crate) enum CommandeLien<'a> {
    Observer(&'a Cell<Option<Image>>),
    Preparer {
        epoque: u64,
        mbits: u64,
        duplex: bool,
    },
    ApresCopie,
    #[cfg(not(feature = "voisin-oem-q35"))]
    Attente,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Etape {
    Initiale,
    Observee,
    Preparee,
    Consommee,
    #[cfg(not(feature = "voisin-oem-q35"))]
    Perdue,
}

// Uniquement les mots d'annonce du partenaire et le STATUS ou PSSR qu'il
// fait observer sur le modèle. Aucun mode calculé n'est transmis au courtier.
#[cfg(feature = "ethernet-oem-auto-ram")]
#[derive(Clone, Copy)]
struct MotsPair {
    annonce: u16,
    distant: u16,
    resolution: u32,
}

#[cfg(feature = "ethernet-oem-auto-ram")]
#[derive(Clone, Copy)]
pub(crate) struct Stimulus {
    initial: MotsPair,
    prochain: Option<MotsPair>,
    sans_coupure: bool,
    #[cfg(oem_observe_ram)]
    pub(super) defaut: Option<super::Defaut>,
    #[cfg(oem_mixte_ram)]
    pub(super) calendrier: super::Calendrier,
}

#[cfg(feature = "ethernet-oem-auto-ram")]
impl Stimulus {
    pub(crate) fn scenario(cas: &[u8], reprise: bool) -> Option<(bool, u64, Self)> {
        let (alx, nom) = match cas.strip_suffix(b"-alx") {
            Some(nom) => (true, nom),
            None => (false, cas.strip_suffix(b"-tgp")?),
        };
        let bas = MotsPair {
            annonce: 0x4041, distant: 0,
            resolution: if alx { 0x2800 } else { 0x03 },
        };
        let moyen = MotsPair {
            annonce: 0x4141, distant: 0,
            resolution: if alx { 0x6800 } else { 0x43 },
        };
        let haut = MotsPair {
            annonce: 0x4141, distant: 0x3800,
            resolution: if alx { 0xa800 } else { 0x83 },
        };
        #[cfg(oem_mixte_ram)]
        let (mode, initial, prochain, calendrier) = {
            use super::Calendrier::*;
            match nom {
                b"mix-due" => (25, moyen, None, Separe),
                b"mix-rx" | b"mix-separe" | b"mix-sans" => (10, haut, None, Separe),
                b"mix-intercale" if alx => (10, haut, None, Separe),
                b"mix-tt" | b"mix-tr" | b"mix-ferme" => (10, haut, None, TxPuisRx),
                b"mix-rt" | b"mix-rr" => (10, haut, None, RxPuisTx),
                b"mix-tour" => (10, haut, None, Tour),
                _ => return None,
            }
        };
        #[cfg(all(oem_observe_ram, not(oem_mixte_ram)))]
        let (mode, initial, prochain) = match nom {
            b"obs-due" => (25, moyen, None),
            b"obs-rx" | b"obs-court" | b"obs-mini" | b"obs-asym" | b"obs-long"
            | b"obs-absent" | b"obs-discordant" | b"obs-etranger" | b"obs-curseur" => (10, haut, None),
            _ => return None,
        };
        #[cfg(all(oem_autonome_ram, not(oem_observe_ram)))]
        let (mode, initial, prochain) = match nom {
            b"rx-long" => (10, haut, None),
            b"rx-coupe-tx" | b"rx-coupe-rx" => (24, haut, Some(moyen)),
            b"rx-due" => (25, moyen, None),
            _ => return None,
        };
        #[cfg(all(feature = "ethernet-oem-novanet-ram", not(oem_autonome_ram)))]
        let (mode, initial, prochain) = match nom {
            b"nova-dix" => (10, bas, None),
            b"nova-cent" => (10, moyen, None),
            b"nova-mille" => (10, haut, None),
            b"nova-reprise" => (24, haut, Some(moyen)),
            b"nova-due" => (25, moyen, None),
            _ => return None,
        };
        #[cfg(not(feature = "ethernet-oem-novanet-ram"))]
        let (mode, initial, prochain) = match nom {
            b"auto-dix" => (10, bas, None),
            b"auto-cent" => (10, moyen, None),
            b"auto-mille" => (10, haut, None),
            b"auto-descente" | b"auto-changement" => (24, haut, Some(moyen)),
            b"auto-remontee" => (24, moyen, Some(haut)),
            b"auto-breve" => (26, bas, None),
            b"auto-due" => (25, moyen, None),
            b"auto-vide" => (20, MotsPair { annonce: 0x4001, ..bas }, None),
            b"auto-perime" => (16, moyen, None),
            b"auto-relecture" => (17, moyen, None),
            b"auto-resolution" => (20, MotsPair { resolution: moyen.resolution, ..haut }, None),
            _ => return None,
        };
        if reprise && mode != 24 {
            return None;
        }
        let stimulus = Self {
            initial, prochain, sans_coupure: nom == b"auto-changement",
            #[cfg(oem_mixte_ram)]
            calendrier,
            #[cfg(oem_observe_ram)]
            defaut: match nom {
                b"obs-absent" => Some(super::Defaut::Origine),
                b"obs-discordant" => Some(super::Defaut::PositionTx),
                b"obs-etranger" => Some(super::Defaut::Incarnation),
                b"obs-curseur" => Some(super::Defaut::PositionRx),
                _ => None,
            },
        };
        Some((alx, if reprise { 27 } else { mode }, stimulus))
    }
}

// Les indications sont celles du pair cuivre représenté. La première lecture
// de BMSR consomme une coupure mémorisée. Les lectures suivantes observent
// l'état courant. Une transition incrémente l'époque même en cas de retour.
struct Source {
    id: u32,
    courant: u16,
    coupure: bool,
    gigabit: bool,
    annonce: u16,
    distant: u16,
    #[cfg(feature = "ethernet-oem-auto-ram")]
    prochain: Option<MotsPair>,
    #[cfg(feature = "ethernet-oem-auto-ram")]
    sans_coupure: bool,
    resolution: u32,
    epoque: u64,
    dernier_absent: bool,
}
impl Source {
    fn bmsr(&mut self) -> u32 {
        if core::mem::take(&mut self.coupure) {
            0
        } else {
            self.courant.into()
        }
    }
    fn transition(&mut self, valeur: u16) -> Option<()> {
        self.epoque = self.epoque.checked_add(1)?;
        self.courant = valeur;
        self.coupure = true;
        Some(())
    }
    #[cfg(feature = "ethernet-oem-auto-ram")]
    fn changer_annonces(&mut self) -> Option<()> {
        let signal = self.prochain.take()?;
        self.annonce = signal.annonce;
        self.distant = signal.distant;
        self.resolution = signal.resolution;
        if self.sans_coupure {
            self.epoque = self.epoque.checked_add(1)?;
        } else {
            self.transition(0x24)?;
        }
        Some(())
    }
    fn observer(&mut self, coupure_apres_resolution: bool) -> Option<Instantane> {
        // Les mots sont échantillonnés dans l'ordre. Relire l'identité et
        // BMSR après la résolution conserve une perte survenue entre-temps.
        let mut mots = [0; 13];
        mots[..10].copy_from_slice(&[
            self.id >> 16,
            self.id & 0xffff,
            self.bmsr(),
            self.bmsr(),
            0x1000,
            0x1e1,
            self.annonce.into(),
            if self.gigabit { 0x200 } else { 0 },
            self.distant.into(),
            self.resolution,
        ]);
        if coupure_apres_resolution {
            self.transition(0)?;
            self.transition(0x24)?;
        }
        mots[10] = self.id >> 16;
        mots[11] = self.id & 0xffff;
        mots[12] = if self.dernier_absent {
            u32::MAX
        } else {
            self.bmsr()
        };
        Some(Instantane(mots))
    }
}
pub(super) struct Dialogue {
    profil: Profil,
    source: Source,
    // La détention possède ce dialogue pour un seul reçu et une seule incarnation.
    original: Option<(u64, Instantane)>,
    etape: Etape,
}
impl Dialogue {
    #[cfg(feature = "ethernet-oem-auto-ram")]
    pub(super) fn automatique(alx: bool, s: Stimulus) -> Self {
        Self {
            profil: if alx { Profil::AlxB0 } else { Profil::I219Tgp },
            source: Source {
                id: if alx { 0x3456789b } else { 0x1234a5bc },
                courant: 0x24,
                coupure: false,
                gigabit: true,
                annonce: s.initial.annonce,
                distant: s.initial.distant,
                resolution: s.initial.resolution,
                prochain: s.prochain,
                sans_coupure: s.sans_coupure,
                epoque: 1,
                dernier_absent: false,
            },
            original: None,
            etape: Etape::Initiale,
        }
    }

    #[cfg(not(feature = "ethernet-oem-auto-ram"))]
    pub(super) fn neuf(alx: bool, mode: u64) -> Self {
        let resolution = match (alx, mode) {
            (true, 15 | 20) => 0x6800,
            (false, 15 | 20) => 0x43,
            (true, _) => 0xa800,
            (false, _) => 0x83,
        };
        Self {
            profil: if alx { Profil::AlxB0 } else { Profil::I219Tgp },
            source: Source {
                id: if alx { 0x3456789b } else { 0x1234a5bc },
                courant: 0x24,
                coupure: true,
                gigabit: mode != 15,
                annonce: 0x41e1,
                distant: 0x3800,
                resolution,
                epoque: 1,
                dernier_absent: mode == 14,
            },
            original: None,
            etape: Etape::Initiale,
        }
    }
    fn applicable(&self) -> Option<Lien> {
        let (epoque, image) = self.original?;
        (epoque == self.source.epoque
            && self.source.courant == 0x24
            && image.0[9] == self.source.resolution)
            .then_some(())?;
        #[cfg(feature = "ethernet-oem-auto-ram")]
        {
            image.automatique(self.profil, self.source.id)
        }
        #[cfg(not(feature = "ethernet-oem-auto-ram"))]
        {
            let lien = image.interpreter(self.profil, self.source.id)?;
            (lien == Lien::Actif { mbits: 1000, duplex: true }).then_some(lien)
        }
    }

    // L'accord du pilote ne remplace jamais l'instantané du courtier.
    // Les treize mots, dont le premier BMSR, sont relus dans le modèle.
    #[cfg(feature = "ethernet-oem-auto-ram")]
    fn revalider(&mut self) -> Option<Instantane> {
        let (epoque, initial) = self.original?;
        let image = self.source.observer(false)?;
        (epoque == self.source.epoque && image == initial).then_some(())?;
        image.automatique(self.profil, self.source.id)?;
        Some(image)
    }
    // Le scénario ne fournit que des stimuli au modèle. Le courtier
    // applique ensuite la même lecture aux deux familles et à tous les cas.
    #[cfg(not(feature = "voisin-oem-q35"))]
    fn injecter(&mut self, mode: u64, tx: Option<u64>, attente: bool) -> Option<()> {
        let rang_suivant = if cfg!(feature = "ethernet-oem-novanet-ram") {
            // Le stimulus intervient après les 26 TX du dialogue, indépendamment des RX.
            27
        } else if cfg!(feature = "ethernet-oem-auto-ram") { 3 } else { 2 };
        if attente && mode == 25 {
            self.source.transition(0)?;
        } else if tx == Some(rang_suivant) {
            match (mode, self.etape) {
                #[cfg(feature = "ethernet-oem-auto-ram")]
                (24, Etape::Consommee) if self.source.sans_coupure => {
                    self.source.changer_annonces()?;
                }
                (24 | 26, Etape::Consommee) => {
                    self.source.transition(0)?;
                    if mode == 26 {
                        self.source.transition(0x24)?;
                    }
                }
                (24, Etape::Perdue) if self.source.courant == 0 => {
                    #[cfg(feature = "ethernet-oem-auto-ram")]
                    self.source.changer_annonces()?;
                    #[cfg(not(feature = "ethernet-oem-auto-ram"))]
                    self.source.transition(0x24)?;
                }
                (28, Etape::Consommee) => self.source.dernier_absent = true,
                _ => return Some(()),
            }
        } else {
            return Some(());
        }
        crate::hal::log(format_args!(
            "LIEN stimulus cas={mode} epoque={} courant={:x} attente={attente}",
            self.source.epoque, self.source.courant
        ));
        Some(())
    }

    // Le premier BMSR lu après armement appartient à l'intervalle du bail.
    // Même si le second est déjà favorable, le bail reste fermé. L'époque
    // d'injection ne participe pas à cette décision.
    #[cfg(not(feature = "voisin-oem-q35"))]
    fn suivre(&mut self, incarnation: u64) -> Option<bool> {
        matches!(self.etape, Etape::Consommee | Etape::Perdue).then_some(())?;
        let image = self.source.observer(false)?;
        let m = &image.0;
        let premier = m[2];
        let courant = m[3];
        let fin = m[12];
        let initial = self.original?.1;
        #[cfg(feature = "ethernet-oem-auto-ram")]
        let (coherent, changement) = {
            let ancien = initial.automatique(self.profil, self.source.id)?;
            let observe = if premier == 0 {
                // La coupure mémorisée ferme déjà ce bail. N'utiliser les
                // autres lectures que pour attribuer la variation observée.
                image.apres_coupure(self.profil, self.source.id)
            } else {
                image.automatique(self.profil, self.source.id)
            };
            let changement = observe.is_some_and(|nouveau| nouveau != ancien);
            if changement && (premier == 0 || self.etape == Etape::Consommee)
                && let Some(Lien::Actif { mbits, .. }) = observe
            {
                crate::hal::log(format_args!(
                    "AUTO variation inc={incarnation} pair={:x} distant={:x} resolution={:x} mbits={mbits}",
                    m[6], m[8], m[9]
                ));
            }
            (matches!(observe, Some(Lien::Actif { mbits: 10 | 100 | 1000, duplex: true })), changement)
        };
        #[cfg(not(feature = "ethernet-oem-auto-ram"))]
        let (coherent, changement) = (
            image.interpreter(self.profil, self.source.id)
                == Some(Lien::Actif { mbits: 1000, duplex: true }),
            false,
        );
        let valide = m[..2] == initial.0[..2]
            && m[10..12] == initial.0[10..12]
            && (premier == 0 || premier == 0x24)
            && ((courant == 0 && fin == 0)
                || (courant == 0x24 && fin == 0x24 && coherent));
        if !valide || changement || premier == 0 || courant == 0 || self.etape == Etape::Perdue {
            crate::hal::log(format_args!(
                "LIEN suivi inc={incarnation} bmsr={premier:x}/{courant:x}/{fin:x} valide={valide} deja_ferme={}",
                self.etape == Etape::Perdue
            ));
        }
        valide.then_some(())?;
        // Un autre accord, même sain, n'autorise pas de reprogrammer
        // le MAC sur ce bail. Seul un retrait certain permet une succession.
        if changement || premier == 0 || courant == 0 {
            self.etape = Etape::Perdue;
        }
        Some(self.etape == Etape::Consommee)
    }

    #[cfg(not(feature = "voisin-oem-q35"))]
    pub(super) fn succession(self) -> Option<Self> {
        (self.etape == Etape::Perdue).then_some(Self {
            profil: self.profil,
            source: self.source,
            original: None,
            etape: Etape::Initiale,
        })
    }

    fn fermes(&self, f: &Fenetre) -> Option<()> {
        (f.lire(4) == 0x80100402
            && if self.profil == Profil::AlxB0 {
                f.mot(0x15a0) >> 31 == 0
                    && f.mot(0x1590) & 32 == 0
                    && f.mot(0x1480) & 3 == 0
                    && f.mot(0x1604) == 0
                    && f.mot(0x1410) & 15 == 0
            } else {
                f.mot(0xd0) == 0 && (f.mot(0x100) | f.mot(0x400)) & 2 == 0
            })
        .then_some(())
    }
    fn verifier_mac(&self, f: &Fenetre) -> Option<()> {
        let lien = self.applicable()?;
        self.fermes(f)?;
        for i in 0..3 {
            let Some(champ) = registres::preparation_mac(self.profil, lien, i).ok()? else {
                break;
            };
            (f.mot(usize::from(champ.offset)) & champ.masque == champ.bits).then_some(())?;
        }
        Some(())
    }
    pub(super) fn consomme(&self, f: &Fenetre) -> Option<()> {
        (self.etape == Etape::Consommee).then_some(())?;
        self.verifier_mac(f)
    }
}

impl Detention<u64, Regie> {
    pub(super) fn avec_lien(cle: u64, autorite: Regie, lot: Lot, temoin: Temoin) -> Self {
        Self {
            suite: Some(Self::operation_lien),
            ..Self::nouvelle(cle, autorite, lot, temoin)
        }
    }
    fn operation_lien(
        &mut self,
        recu: &Recu,
        u: &mut Unite,
        k: usize,
        op: Operation,
        borne: &mut dyn FnMut(Phase) -> bool,
    ) -> Option<Issue> {
        #[cfg(not(feature = "voisin-oem-q35"))]
        let attente = matches!(op, Operation::Lien(CommandeLien::Attente));
        #[cfg(not(feature = "voisin-oem-q35"))]
        if let Some(flux) = self.flux.as_ref()
            && (attente || matches!(op, Operation::Active(_)))
        {
            let (canal, bar, _) = self.origine?;
            let vue = VuePubliee {
                canal, bar, cible: recu.cible, destination: recu.destination, cartes: &recu.lot,
            };
            self.constater_avec_avis(&vue, self.programme?, flux.avis()?)?;
            let b = flux.journal.comptes();
            let r = &mut self.autorite;
            let d = r.dialogue.as_mut()?;
            borne(Phase::Reprise).then_some(())?;
            let tx = match op {
                Operation::Active(q) if !q.rx && matches!(q.geste, Geste::Deposer { .. }) => Some(q.rang),
                _ => None,
            };
            d.injecter(r.mode, tx, attente)?;
            let ouvert = d.suivre(recu.cible.incarnation)?;
            if !ouvert {
                // Une dette interdit le rendu, même si la carte a signalé sa fin.
                (b.tx.depots == b.tx.soldes && b.rx.depots == b.rx.soldes).then_some(())?;
                if !matches!(op, Operation::Active(q) if matches!(q.geste, Geste::Fermer)) {
                    return Some(Issue::Refus);
                }
            }
            if attente {
                #[cfg(oem_autonome_ram)]
                r.arriver(b)?;
                return Some(Issue::Maintenu);
            }
            #[cfg(oem_autonome_ram)]
            if let Operation::Active(q) = op {
                #[cfg(oem_observe_ram)]
                if matches!(q.geste, Geste::Fermer) {
                    r.stimuler_retrait();
                }
                r.surveiller(q, b, u.domaines.get(k)?)?;
            }
        }
        let Operation::Lien(cmd) = op else {
            // Le chemin générique ne peut pas consommer le droit de ce profil.
            if matches!(op,Operation::Active(q) if matches!(q.geste,Geste::Armer)) {
                return Some(Issue::Refus);
            }
            let issue = self.operation_active(recu, u, k, op, borne);
            #[cfg(not(feature = "voisin-oem-q35"))]
            if issue == Some(Issue::Rendu) && self.autorite.mode == 24 {
                // Transfert sans contrôle faillible après Rendre. Seule la
                // source du modèle survit. Le nouveau bail doit la resonder.
                if let Some(file) = &mut u.laboratoire {
                    file.retour = self.autorite.dialogue.take();
                }
            }
            return issue;
        };
        let Some(plan) = self.programme else {
            return Some(Issue::Refus);
        };
        if self.flux.is_some() {
            return Some(Issue::Refus);
        }
        let (canal, bar, _) = self.origine?;
        let vue = VuePubliee {
            canal,
            bar,
            cible: recu.cible,
            destination: recu.destination,
            cartes: &recu.lot,
        };
        self.constater(&vue, plan)?;
        let r = &mut self.autorite;
        r.programme()?;
        let f = &r.fenetre;
        let d = r.dialogue.as_mut()?;
        d.fermes(f)?;
        match cmd {
            #[cfg(not(feature = "voisin-oem-q35"))]
            CommandeLien::Attente => return Some(Issue::Refus),
            CommandeLien::Observer(sortie) => {
                if d.etape != Etape::Initiale {
                    return Some(Issue::Refus);
                }
                let debut = d.source.epoque;
                let image = d.source.observer(r.mode == 23)?;
                d.original = Some((debut, image));
                d.etape = Etape::Observee;
                sortie.set(Some((debut, d.source.id, image.0)));
                #[cfg(feature = "ethernet-oem-auto-ram")]
                crate::hal::log(format_args!(
                    "AUTO offre inc={} epoque={debut} id={:x} mots={:x?}",
                    recu.cible.incarnation, d.source.id, image.0
                ));
                crate::hal::log(format_args!(
                    "LIEN observe inc={} epoque={} bmsr={:x}/{:x}/{:x} resolution={:x}",
                    recu.cible.incarnation, debut, image.0[2], image.0[3], image.0[12], image.0[9]
                ));
            }
            CommandeLien::Preparer {
                epoque,
                mbits,
                duplex,
            } => {
                if d.etape != Etape::Observee {
                    return Some(Issue::Refus);
                }
                crate::hal::log(format_args!(
                    "LIEN proposition inc={} epoque={} source={} mbits={} duplex={}",
                    recu.cible.incarnation, epoque, d.source.epoque, mbits, duplex
                ));
                #[cfg(feature = "ethernet-oem-auto-ram")]
                d.revalider()?;
                let lien = d.applicable()?;
                (epoque == d.source.epoque && lien == Lien::Actif { mbits, duplex })
                    .then_some(())?;
                for i in 0..3 {
                    let Some(c) = registres::preparation_mac(d.profil, lien, i).ok()? else {
                        break;
                    };
                    let off = usize::from(c.offset);
                    borne(Phase::Reprise).then_some(())?;
                    d.fermes(f)?;
                    let avant = f.mot(off);
                    let valeur = (avant & !c.masque) | c.bits;
                    f.poser(off, valeur);
                    if r.mode == 17 && i == 0 {
                        f.poser(off, valeur ^ c.bits);
                    }
                    let relu = f.mot(off);
                    crate::hal::log(format_args!(
                        "LIEN mac offset={off:x} masque={:x} depot={valeur:x} relu={relu:x}",
                        c.masque
                    ));
                    (relu == valeur).then_some(())?;
                }
                d.verifier_mac(f)?;
                d.etape = Etape::Preparee;
            }
            CommandeLien::ApresCopie => {
                if d.etape != Etape::Preparee {
                    return Some(Issue::Refus);
                }
                if r.mode == 19 {
                    d.source.transition(0)?;
                    d.source.transition(0x24)?;
                } else if r.mode == 21 {
                    d.source.transition(0)?;
                }
                crate::hal::log(format_args!(
                    "LIEN decision inc={} epoque={} source={} bmsr={:x}",
                    recu.cible.incarnation, d.original?.0, d.source.epoque, d.source.courant
                ));
                // Ordre UNITES puis garde scheduler, après toute acquisition
                // susceptible de dormir. Même exclusion pour fermeture et effet RAM.
                let _decision = crate::sched::Guard::new();
                borne(Phase::Reprise).then_some(())?;
                #[cfg(feature = "ethernet-oem-auto-ram")]
                {
                    let relu = d.revalider()?;
                    crate::hal::log(format_args!(
                        "AUTO relecture inc={} epoque={} mots={:x?}",
                        recu.cible.incarnation, d.source.epoque, relu.0
                    ));
                }
                d.verifier_mac(f)?;
                d.etape = Etape::Consommee;
                let armement = recu.geste_ram(Geste::Armer, false, 0, 0);
                return self.operation_active(recu, u, k, Operation::Active(armement), borne);
            }
        }
        Some(Issue::Maintenu)
    }
}

impl Recu {
    pub(crate) fn lien_ram(
        &mut self,
        canal: u64,
        cmd: CommandeLien,
        borne: &mut dyn FnMut(Phase) -> bool,
    ) -> Issue {
        self.continuer(canal, Operation::Lien(cmd), borne)
    }
}
