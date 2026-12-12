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
        mbits: u16,
        duplex: bool,
    },
    ApresCopie,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Etape {
    Initiale,
    Observee,
    Preparee,
    Consommee,
}

// Les indications sont celles du pair cuivre représenté. La première lecture
// de BMSR consomme une coupure mémorisée. Les lectures suivantes observent
// l'état courant. Une transition incrémente l'époque même en cas de retour.
struct Source {
    id: u32,
    courant: u16,
    coupure: bool,
    gigabit: bool,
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
            0x41e1,
            if self.gigabit { 0x200 } else { 0 },
            0x3800,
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
        let lien = image.interpreter(self.profil, self.source.id)?;
        (lien
            == Lien::Actif {
                mbits: 1000,
                duplex: true,
            })
        .then_some(lien)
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
        let Operation::Lien(cmd) = op else {
            // Le chemin générique ne peut pas consommer le droit de ce profil.
            if matches!(op,Operation::Active(q) if matches!(q.geste,Geste::Armer)) {
                return Some(Issue::Refus);
            }
            return self.operation_active(recu, u, k, op, borne);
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
        let d = &mut r.dialogue;
        d.fermes(f)?;
        match cmd {
            CommandeLien::Observer(sortie) => {
                if d.etape != Etape::Initiale {
                    return Some(Issue::Refus);
                }
                let debut = d.source.epoque;
                let image = d.source.observer(r.mode == 23)?;
                d.original = Some((debut, image));
                d.etape = Etape::Observee;
                sortie.set(Some((debut, d.source.id, image.0)));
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
