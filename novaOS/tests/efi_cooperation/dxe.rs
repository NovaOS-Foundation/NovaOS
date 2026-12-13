// SPDX-License-Identifier: MIT
//! Témoin DXE du disque en v4/v5 ou de la fonction Ethernet en v6.
//! Deux domaines sans transfert de droit. Le transport vérifie la provenance
//! dans le banc et l'intégrité, le BSP examine séparément l'attribution.
use super::{Demande, FIN, SCELLE, TAILLE};
use core::fmt;
use sha2::{Digest, Sha256};
pub const DEMANDE: &[u8; 6] = b"DXE001";
fn usage(d: &Demande) -> &'static [u8; 8] {
    if d.agents { b"NICDX001" } else { b"VBLKDX01" }
}
const ENTETE: usize = 72;
const MOTS: usize = 19 + 4 * 7;
const FIN_DXE: usize = ENTETE + MOTS * 8;
pub(super) const TAILLE_DXE: usize = FIN_DXE + 32;
const _: () = assert!(SCELLE + TAILLE_DXE <= TAILLE);
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct ObservationDxe {
    pub etape: u64,
    pub statut: u64,
    pub segment: u64,
    pub bus: u64,
    pub devfn: u64,
    pub ident: u64,
    pub classe: u64,
    pub racine: u64,
    pub chemin: u64,
    pub bar0: u64,
    pub index: u64,
    pub registre: u64,
    pub brut: u64,
    pub hote: u64,
    pub octets: u64,
    pub traduction: u64,
    pub granularite: u64,
    pub attributs: u64,
    pub nombre: u64,
    pub gcd: [Gcd; 4],
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Gcd {
    pub base: u64,
    pub octets: u64,
    pub genre: u64,
    pub attributs: u64,
    pub capacites: u64,
    pub image: u64,
    pub appareil: u64,
}
impl ObservationDxe {
    // Une ligne par relevé, puis une par intersection, sans adresses de
    // handles, pointeurs de service, données disque ou repère de lancement.
    pub fn tracer(&self, source: &str, generation: u64, mut ligne: impl FnMut(fmt::Arguments<'_>)) {
        ligne(format_args!(
            "DXE {source} generation={generation} etape={} statut={} segment={} bus={} devfn={} ident={} classe={} racine={} chemin={} bar0={} index={} registre={} brut={} hote={} octets={} traduction={} granularite={} attributs={} nombre={}",
            self.etape,
            self.statut,
            self.segment,
            self.bus,
            self.devfn,
            self.ident,
            self.classe,
            self.racine,
            self.chemin,
            self.bar0,
            self.index,
            self.registre,
            self.brut,
            self.hote,
            self.octets,
            self.traduction,
            self.granularite,
            self.attributs,
            self.nombre
        ));
        for (i, g) in self.gcd.iter().enumerate() {
            if i as u64 >= self.nombre {
                break;
            }
            ligne(format_args!(
                "DXE {source} gcd={i} base={} octets={} genre={} attributs={} capacites={} image={} appareil={}",
                g.base, g.octets, g.genre, g.attributs, g.capacites, g.image, g.appareil
            ));
        }
    }

    #[cfg(any(test, target_os = "uefi"))]
    pub fn joindre(&self, p: &mut [u8; TAILLE], d: &Demande) -> bool {
        if !d.dxe
            || self.nombre > self.gcd.len() as u64
            || p[SCELLE..].iter().any(|&v| v != 0)
            || p[..8]
                != (if d.agents {
                    super::PIECE_AGENTS
                } else if d.ouvertures {
                    super::PIECE_OUV
                } else {
                    super::PIECE_DXE
                })[..]
        {
            return false;
        }
        let (reseau, suite) = p.split_at_mut(SCELLE);
        let b = &mut suite[..TAILLE_DXE];
        b[..8].copy_from_slice(usage(d));
        b[8..12].copy_from_slice(&1u32.to_le_bytes());
        b[12..16].copy_from_slice(&(TAILLE_DXE as u32).to_le_bytes());
        b[16..24].copy_from_slice(&d.generation.to_le_bytes());
        b[24..40].copy_from_slice(&d.defi);
        b[40..72].copy_from_slice(&reseau[FIN..SCELLE]);
        let mots = [
            self.etape,
            self.statut,
            self.segment,
            self.bus,
            self.devfn,
            self.ident,
            self.classe,
            self.racine,
            self.chemin,
            self.bar0,
            self.index,
            self.registre,
            self.brut,
            self.hote,
            self.octets,
            self.traduction,
            self.granularite,
            self.attributs,
            self.nombre,
        ]
        .into_iter()
        .chain(self.gcd.iter().flat_map(|g| {
            [
                g.base,
                g.octets,
                g.genre,
                g.attributs,
                g.capacites,
                g.image,
                g.appareil,
            ]
        }));
        for (dest, mot) in b[ENTETE..FIN_DXE].chunks_exact_mut(8).zip(mots) {
            dest.copy_from_slice(&mot.to_le_bytes());
        }
        let empreinte = Sha256::digest(&b[..FIN_DXE]);
        b[FIN_DXE..].copy_from_slice(&empreinte);
        true
    }
}

// Appel après vérification de l'édition, du signal de sortie, du réseau et des
// deux rôles NVS. Aucune adresse de l'enregistrement ne sert à lire la mémoire.
pub(super) fn lire(p: &[u8; TAILLE], d: &Demande) -> Result<ObservationDxe, &'static str> {
    let b = &p[SCELLE..SCELLE + TAILLE_DXE];
    if !d.dxe
        || b[..8] != usage(d)[..]
        || b[8..12] != 1u32.to_le_bytes()
        || b[12..16] != (TAILLE_DXE as u32).to_le_bytes()
        || b[FIN_DXE..] != Sha256::digest(&b[..FIN_DXE])[..]
    {
        return Err("temoin DXE");
    }
    if b[16..24] != d.generation.to_le_bytes() || b[24..40] != d.defi || b[40..72] != p[FIN..SCELLE]
    {
        return Err("origine DXE");
    }
    // Offsets déterminés par le format fixe, jamais par les valeurs entrantes.
    let mot =
        |i: usize| u64::from_le_bytes(b[ENTETE + 8 * i..ENTETE + 8 * i + 8].try_into().unwrap());
    let o = ObservationDxe {
        etape: mot(0),
        statut: mot(1),
        segment: mot(2),
        bus: mot(3),
        devfn: mot(4),
        ident: mot(5),
        classe: mot(6),
        racine: mot(7),
        chemin: mot(8),
        bar0: mot(9),
        index: mot(10),
        registre: mot(11),
        brut: mot(12),
        hote: mot(13),
        octets: mot(14),
        traduction: mot(15),
        granularite: mot(16),
        attributs: mot(17),
        nombre: mot(18),
        gcd: core::array::from_fn(|i| {
            let j = 19 + i * 7;
            Gcd {
                base: mot(j),
                octets: mot(j + 1),
                genre: mot(j + 2),
                attributs: mot(j + 3),
                capacites: mot(j + 4),
                image: mot(j + 5),
                appareil: mot(j + 6),
            }
        }),
    };
    if o.nombre > o.gcd.len() as u64
        || o.gcd[o.nombre as usize..]
            .iter()
            .any(|g| *g != Gcd::default())
    {
        return Err("capacite DXE");
    }
    Ok(o)
}
