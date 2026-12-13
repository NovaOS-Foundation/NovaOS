// SPDX-License-Identifier: MIT
//! Bus fermé du seul contrôle invité. Le texte de mmio_passif est commun.
//! Chaque « page » est une clé du tableau ci-dessous. Elle ne sert jamais de
//! pointeur, ni d’adresse de cadre ou de table de pages de la machine.
#![allow(dead_code)]
#[cfg(not(all(
    target_arch = "x86_64",
    target_os = "none",
    feature = "ethernet-oem-ferme-ram"
)))]
compile_error!("projection réservée au contrôle fermé de laboratoire");

use crate::admission_a8::rapport::{
    Fonction, apertures::Ressources, decodeurs::Portee, natives::Registre, photo_decodeurs::Photo,
};
#[cfg(feature = "ethernet-oem-amont-ram")]
#[path = "gestion_enfant.rs"]
mod gestion;
#[cfg(feature = "ethernet-oem-amont-ram")]
pub(crate) use gestion::{acces, mot_lu};

use alloc::vec::Vec;
use core::cell::Cell;
use novaos_vtd_multi::CouvertureDeclaree;

#[path = "../../kernel/src/memory/mmio_passif.rs"]
pub(crate) mod mmio;
#[cfg(not(feature = "ethernet-oem-froid-ram"))]
use mmio::mac_passif::RemiseMac;
use mmio::mac_passif::{
    delegation::{Enfant, Epoque, Etat, Gel, Protection},
};

type R<T> = core::result::Result<T, &'static str>;
const BASE: u64 = 0x8000_0000;
const N: u64 = 0x20000;
const RACINE: (u64, u64) = (0x6a00_0000, 0x1a42_0000);
const UNITE: u64 = 0xfed9_1000;
const ECAM: u64 = 0xc000_0000;
const MCH: u64 = 0xfedc_0000;

const PAGE: u64 = 4096;
const PHYS_MASK: u64 = 0x000f_ffff_ffff_f000;
type Page = [u64; 512];
#[repr(align(4096))]
struct Alignee(Page);
static mut FENETRE: Alignee = Alignee([0; 512]);
const SCRATCH: *mut Page = (&raw mut FENETRE).cast();

enum Error {
    Missing,
    Verification,
}
enum Access {
    ReadOnly,
}
#[derive(PartialEq)]
enum EntryType {
    RESERVED,
}
struct Region {
    base: u64,
    length: u64,
    entry_type: EntryType,
}
struct Frames;
impl Frames {
    // Carte vide du bus isolé. Aucune consultation des régions de l'hôte.
    fn regions(&self) -> &[Region] {
        &[]
    }
}
mod paging {
    use super::*;
    pub(super) fn device_cache() -> Result<(), ()> {
        Ok(())
    }
    pub(super) fn leaf(p: u64, _: Access, _: ()) -> u64 {
        p
    }
    pub(super) fn publish() {}
    pub(super) fn invalidate(_: *mut Page) {}
    pub(super) fn matches(a: u64, b: u64) -> bool {
        a == b
    }
}

#[derive(Default)]
struct Bus {
    mots: Vec<(u64, u64)>,
    presente: Option<u64>,
    lectures: [usize; 2],
}
impl Bus {
    fn mot(&mut self, p: u64, valeur: u64) -> R<()> {
        if p & 7 != 0 {
            return Err("mot de projection non aligne");
        }
        if let Some((_, v)) = self.mots.iter_mut().find(|(q, _)| *q == p) {
            *v = valeur;
        } else {
            self.mots.try_reserve(1).map_err(|_| "memoire bus RAM")?;
            self.mots.push((p, valeur));
        }
        Ok(())
    }
    fn verifier_sans_alias(&self, _: &Frames, _: u64) -> Result<(), Error> {
        self.presente
            .is_none()
            .then_some(())
            .ok_or(Error::Verification)
    }
    fn insert(&mut self, _: &mut Frames, va: *mut Page, p: u64) -> Result<(), Error> {
        if va != SCRATCH || p & 4095 != 0 || self.presente.is_some() {
            return Err(Error::Verification);
        }
        let connue = self.mots.iter().any(|(adresse, _)| adresse & !4095 == p);
        if !connue && !(ECAM..ECAM + (1 << 20)).contains(&p) {
            return Err(Error::Verification);
        }
        let indice = match p {
            BASE => Some(0),
            x if x == BASE + 0x5000 || x == BASE + 0x1000 => Some(1),
            _ => None,
        };
        if let Some(i) = indice {
            self.lectures[i] = self.lectures[i].checked_add(1).ok_or(Error::Verification)?;
        }
        // Sûreté: seule fenêtre statique du bus, protégée par heap::BUS
        // pendant pose, lectures et retrait. Les mots absents de l'ECAM
        // représentent une fonction absente. Aucun offset ne quitte la page.
        unsafe {
            va.write_bytes(if connue { 0 } else { 255 }, 1);
            for &(adresse, valeur) in &self.mots {
                if adresse & !4095 == p {
                    va.cast::<u64>()
                        .add(((adresse & 4095) / 8) as usize)
                        .write(valeur);
                }
            }
        }
        self.presente = Some(p);
        #[cfg(feature = "ethernet-oem-amont-ram")]
        if (BASE..BASE + N).contains(&p) {
            gestion::poser();
        }
        Ok(())
    }
    fn descriptor(&self, _: &Frames, va: *mut Page) -> Result<u64, Error> {
        if va != SCRATCH {
            return Err(Error::Verification);
        }
        self.presente.ok_or(Error::Missing)
    }
    fn remove(&mut self, _: &mut Frames, va: *mut Page) -> Result<u64, Error> {
        if va != SCRATCH {
            return Err(Error::Verification);
        }
        let p = self.presente.take().ok_or(Error::Missing)?;
        #[cfg(feature = "ethernet-oem-amont-ram")]
        if (BASE..BASE + N).contains(&p) {
            gestion::retirer();
        }
        Ok(p)
    }
}

pub(crate) mod heap {
    use super::*;
    use crate::sched::sync::Mutex;

    pub(super) struct Memoire {
        pub(super) frames: Frames,
        pub(super) space: Bus,
    }
    static BUS: Mutex<Option<Memoire>> = Mutex::new(None);

    pub(super) fn installer(bus: Bus) -> R<()> {
        let mut slot = BUS.lock();
        if slot.is_some() {
            return Err("bus de projection occupe");
        }
        *slot = Some(Memoire {
            frames: Frames,
            space: bus,
        });
        Ok(())
    }
    // Une seule installation dans le profil. Aucun accès aux tables
    // physiques et aucune reprise de ce mutex par un rappel sous UNITES.
    pub(super) fn with_pages<T>(
        f: impl FnOnce(&mut Memoire) -> Result<T, Error>,
    ) -> Result<T, Error> {
        f(BUS.lock().as_mut().ok_or(Error::Missing)?)
    }
    pub(super) fn verifier(alx: bool) -> R<()> {
        let slot = BUS.lock();
        let m = slot.as_ref().ok_or("projection absente")?;
        let lectures = if cfg!(feature = "ethernet-oem-froid-ram") {
            [0, 0]
        } else if alx {
            [0, 2]
        } else {
            [2, 2]
        };
        if m.space.presente.is_some() || m.space.lectures != lectures {
            return Err("lectures ou retrait MAC");
        }
        Ok(())
    }
}
fn fonction(devfn: u8, ident: u32, classe: u32) -> Fonction {
    Fonction {
        segment: 0,
        bus: 0,
        devfn,
        ident,
        classe,
        pont: None,
        pcie: None,
        config_eth: None,
    }
}

// Topologie synthétique commune au banc hôte remise_mac_tests. Seuls les
// registres de l'unité d'essai proviennent du registre UNITES du démarrage.
fn installer(
    alx: bool,
    h: Fonction,
    spi: Fonction,
    mac: Fonction,
    registres: [u64; 8],
) -> R<CouvertureDeclaree> {
    let cfg = ECAM + (8 << 12);
    let spi_cfg = ECAM + (253 << 12);
    let mut b = Bus::default();
    for (p, v) in [
        (ECAM, h.ident.into()),
        (ECAM + 8, h.classe.into()),
        (ECAM + 0x40, 0xfeda1001),
        (ECAM + 0x48, MCH + 1),
        (ECAM + 0x60, ECAM + 1),
        (ECAM + 0x68, 0xfeda0001),
        (ECAM + 0xe0, 0xf2006410 << 32),
        (ECAM + 0xb8, 0x60000001 << 32),
        (MCH + 0x7000, 0),
        (spi_cfg, u64::from(spi.ident) | (0x402 << 32)),
        (spi_cfg + 8, spi.classe.into()),
        (spi_cfg + 16, 0xfe010000),
        (cfg, u64::from(mac.ident) | (0x100402 << 32)),
        (cfg + 8, mac.classe.into()),
        (cfg + 16, BASE),
        (cfg + 48, 0xc8 << 32),
        (cfg + 0xc8, 0xc823d001),
        (cfg + 0xd0, 0x800005),
    ] {
        b.mot(p, v)?;
    }
    if alx {
        b.mot(BASE + 0x1000, 0)?;
    } else {
        b.mot(BASE, 0)?;
        b.mot(BASE + 0x5f00, 4096 << 32)?;
    }
    let mut unites = Vec::new();
    unites
        .try_reserve_exact(4)
        .map_err(|_| "memoire couverture")?;
    unites.extend([0xfed90000, UNITE, 0xfed84000, 0xfed85000]);
    for (&p, off) in unites.iter().zip([0x5400, 0x5410, 0x7888, 0x7890]) {
        b.mot(MCH + off, p | 1)?;
        if p != UNITE {
            b.mot(p, 0x10)?;
            b.mot(p + 8, 0x1234)?;
            b.mot(p + 16, 10)?;
            b.mot(p + 32, 0xdead0000)?;
        }
    }
    for (off, v) in [0, 8, 16, 24, 32, 48, 0x90, 0xb8]
        .into_iter()
        .zip(registres)
    {
        b.mot(UNITE + off, v)?;
    }
    heap::installer(b)?;
    Ok(CouvertureDeclaree {
        unites,
        affectations: Vec::new(),
        sources_irq: Vec::new(),
        reservations: Vec::new(),
    })
}

// La carte de sortie du gestionnaire est construite séparément de la
// désignation de provenance, et recoupée octet par octet par confronter.
#[inline(never)]
pub(crate) fn avec_unite<T>(
    alx: bool,
    registres: [u64; 8],
    boot: [u8; 32],
    expirer: bool,
    #[cfg(all(feature = "ethernet-oem-amont-ram", not(feature = "ethernet-oem-froid-ram")))] lien: &crate::amont::Lien,
    #[cfg(feature = "ethernet-oem-froid-ram")] lien: &crate::hardware::physical_dma::remise_froide::Periode,
    #[cfg(feature = "ethernet-oem-amont-ram")] continu: &dyn Fn() -> bool,
    #[cfg(feature = "ethernet-oem-amont-ram")] usages: (Option<u64>, bool, bool),
    preparer: impl FnOnce(&Etat<'_>) -> R<T>,
    #[cfg(not(feature = "ethernet-oem-froid-ram"))] action: impl FnOnce(T, &RemiseMac<'_>) -> R<()>,
    #[cfg(feature = "ethernet-oem-froid-ram")] action: impl FnOnce(T, &mmio::mac_passif::TitreFroid<'_>) -> R<()>,
) -> R<()> {
    let h = fonction(0, 0x9a148086, 0x06000001);
    let spi = fonction(253, 0xa0a48086, 0x0c800020);
    let mac = if alx {
        fonction(8, 0xe0a1_1969, 0x0200_0010)
    } else {
        fonction(8, 0x15fc_8086, 0x0200_0020)
    };
    let fs = [h, spi, mac];
    let enfant = Enfant {
        racine: RACINE,
        bar: (BASE, N),
        adresse: (0, 0, 8),
        ident: mac.ident,
        classe: mac.classe,
    };

    let unites = installer(alx, h, spi, mac, registres)?;
    let mut origines = [0; 96];
    let mut pci = [0; 48];
    for (i, (base, n, champs)) in [
        (0xfe010000, PAGE, [0, 0, 0, 253, 5, 6, 16, 0]),
        (RACINE.0, RACINE.1, [0, 0, 0, 0, 0, 4, 0, 0]),
        (BASE, N, [0, 0, 0, 8, 1, 1, 16, 0]),
    ]
    .into_iter()
    .enumerate()
    {
        let o = i * 32;
        let p = i * 16;
        origines[o..o + 8].copy_from_slice(&base.to_le_bytes());
        origines[o + 8..o + 16].copy_from_slice(&base.to_le_bytes());
        origines[o + 16..o + 24].copy_from_slice(&n.to_le_bytes());
        origines[o + 24..o + 32].copy_from_slice(&champs);
        pci[p..p + 8].copy_from_slice(&base.to_le_bytes());
        pci[p + 8..p + 16].copy_from_slice(&n.to_le_bytes());
    }
    let mut fixes = [0; 24];
    fixes[..8].copy_from_slice(&0xfe010000u64.to_le_bytes());
    fixes[8..12].copy_from_slice(&0xfe010000u32.to_le_bytes());
    fixes[12..14].copy_from_slice(&0x402u16.to_le_bytes());
    fixes[17] = 253;
    let registre = Registre::lire(&origines, &pci, &fixes, &fs)?;

    let faits = [RACINE.0, RACINE.1, 0xc300000000026001, 1, 3 | (4097 << 32)].map(u64::to_le_bytes);
    let faits = faits.as_flattened();
    let ressources = Ressources {
        faits_pi: Some(faits),
        pci: &pci,
        fixes: &pci[..16],
        plateforme: &[],
        interdits: &faits[..16],
        pi_complet: true,
        ecam_reserve: false,
        pont: Some((ECAM + 1, MCH + 1)),
    };
    let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes);
    let carte = carte.as_flattened();
    let mcfg = [crate::hardware::acpi::Ecam {
        base: ECAM,
        segment: 0,
        first_bus: 0,
        last_bus: 88,
    }];
    let traces = mmio::Traces::default();
    let o = mmio::Observation {
        traces: &traces,
        carte,
        pas: 40,
        unites: &unites,
        ecam: &mcfg,
        ressources: Some(ressources),
        exclusions: &[],
        pairs: None,
        natif: Some(registre),
        fonctions: &fs,
    };
    let h = o.pont(&fs)?;
    let inventaire = o.recenser(&h)?;
    let mut photo = Photo::default();
    let d = o.relever_decodeurs(&h, &mut photo)?;
    let mut releve = [(UNITE, Err("lecture DRHD manquante"))];
    o.lot_drhd(Some(&h), Ok(d), &mut releve, |p| {
        (p == UNITE)
            .then_some(Portee::Defaut)
            .ok_or("portee inconnue")
    });
    releve[0].1?;

    let epoque = Epoque {
        boot,
        // Contre-épreuve sur l'état indépendant du gestionnaire uniquement.
        generation: if cfg!(feature = "ethernet-oem-froid-ram") && expirer { 2 } else { 1 },
        cle_efi: 40,
        producteur: [3; 32],
    };
    let etat = Etat {
        epoque,
        carte,
        pas: 40,
        enfant,
        #[cfg(not(feature = "ethernet-oem-amont-ram"))]
        concurrents: &[],
        #[cfg(feature = "ethernet-oem-amont-ram")]
        concurrents: if lien.variante() == 20 {
            &[(BASE + N - PAGE, PAGE)]
        } else {
            &[]
        },
    };
    #[cfg(feature = "ethernet-oem-amont-ram")]
    let mesures = gestion::Mesures::default();
    let resultat = (|| {
        let pret = preparer(&etat)?;
        #[cfg(feature = "ethernet-oem-amont-ram")]
        let garde = {
            let route = registre.route_ethernet(enfant.adresse, &[], enfant.bar.0)?;
            gestion::rapprocher(
                lien.enfant(),
                lien.generation(),
                &etat,
                ressources,
                route,
                &mesures,
            )?;
            let mut garde = gestion::Garde::ouvrir(&etat, route, usages, continu);
            garde.perturber(lien.variante());
            garde
        };
        let perime = Cell::new(false);
        let courant = || {
            if perime.get() {
                Err("titre perime")
            } else {
                #[cfg(feature = "ethernet-oem-amont-ram")]
                {
                    garde.courant()
                }
                #[cfg(not(feature = "ethernet-oem-amont-ram"))]
                {
                    Ok(epoque)
                }
            }
        };
        // Les cinq protections ne concernent que le graphe fermé en RAM, sans
        // écrivain concurrent, après le relais du gestionnaire synthétique.
        let protection = |condition, cible| {
            if cible != enfant {
                return Err("autre cible de gel");
            }
            #[cfg(feature = "ethernet-oem-amont-ram")]
            {
                courant()?;
                garde.proteger(condition, cible)
            }
            #[cfg(not(feature = "ethernet-oem-amont-ram"))]
            match condition {
                Protection::SortieServices
                | Protection::FinProducteurBoot
                | Protection::AgentsPersistantsExclus
                | Protection::MemoireContinue
                | Protection::RouteEtCacheExclusifs => courant(),
            }
        };
        let donner = |titre| {
            #[cfg(feature = "ethernet-oem-amont-ram")]
            garde.avant_transfert(&titre, &mesures)?;
            // Sûreté: la simulation possède l'unique fenêtre RAM et le
            // graphe isolé pendant ce prêt. Aucune mémoire PCI n'est accessible.
            let gel = unsafe { Gel::reprendre(titre, &courant, &protection) };
            #[cfg(feature = "ethernet-oem-amont-ram")]
            mesures.transfert.set(true);
            if expirer {
                perime.set(true);
            }
            Ok(gel)
        };
        #[cfg(not(feature = "ethernet-oem-froid-ram"))]
        let resultat = o.avec_remise_mac(
            &h,
            Ok(d),
            &photo,
            inventaire.fonctions == fs.len(),
            &mut Vec::new(),
            (etat, &[UNITE; 3], &releve),
            donner,
            |mac| {
                heap::verifier(alx)?;
                mac.verifier_carte(carte, 40)?;
                action(pret, mac)
            },
        );
        #[cfg(feature = "ethernet-oem-froid-ram")]
        let resultat = o.avec_titre_froid(
            &h,
            d,
            &photo,
            inventaire.fonctions == fs.len(),
            etat,
            &[UNITE; 3],
            &releve,
            donner,
            |titre| {
                heap::verifier(alx)?;
                action(pret, titre)
            },
        );
        resultat?;
        heap::verifier(alx)
    })();
    #[cfg(feature = "ethernet-oem-amont-ram")]
    {
        let (poses, lectures) = acces();
        crate::hal::log(format_args!(
            "ENFANT gestion pages={} protections={} transferts={} poses={poses} lectures={lectures} retraits={} motif={}",
            mesures.pages.get(),
            mesures.protections.get(),
            u8::from(mesures.transfert.get()),
            gestion::retraits(),
            resultat.as_ref().err().copied().unwrap_or("ok")
        ));
    }
    resultat
}
