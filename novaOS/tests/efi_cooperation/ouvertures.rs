// SPDX-License-Identifier: MIT
//! Inventaires EFI bornés, sur demande OUV001 ou AGT001. Les numéros
//! désignent des handles du même relevé, jamais des adresses réutilisables.
use core::fmt;
pub const DEMANDE: &[u8; 6] = b"OUV001";
// Budget de transport commun aux quatre listes. Au-delà, état indisponible
// explicite sur le PE. Ne jamais présenter le préfixe comme un inventaire.
pub const MAX: usize = 64;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Ligne {
    pub agent: u32,
    pub controleur: u32,
    pub attributs: u32,
    pub compte: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Ouverts {
    pub etape: u64,
    pub statut: u64,
    pub images: [u32; 4],
    pub appareils: [u32; 4],
    // Pont, enfant avant les consultations, puis pont, enfant après.
    pub nombres: [u32; 4],
    pub lignes: [Ligne; MAX],
}

impl Default for Ouverts {
    fn default() -> Self {
        Self {
            etape: 0,
            statut: 0,
            images: [0; 4],
            appareils: [0; 4],
            nombres: [0; 4],
            lignes: [Ligne::default(); MAX],
        }
    }
}

impl Ouverts {
    fn bornes(&self) -> bool {
        let n = self
            .nombres
            .iter()
            .try_fold(0usize, |n, &x| n.checked_add(x as usize));
        matches!(n, Some(k) if k <= MAX && self.lignes[k..].iter().all(|l| *l == Ligne::default()))
    }

    pub fn tracer(&self, source: &str, generation: u64, mut ligne: impl FnMut(fmt::Arguments<'_>)) {
        if !self.bornes() {
            return;
        }
        let [a, b, c, d] = self.images;
        let [e, f, g, h] = self.appareils;
        let [i, j, k, l] = self.nombres;
        ligne(format_args!(
            "OUV {source} generation={generation} etape={} statut={} images={a},{b},{c},{d} appareils={e},{f},{g},{h} nombres={i},{j},{k},{l}",
            self.etape, self.statut
        ));
        let mut it = self.lignes.iter();
        for (liste, &n) in self.nombres.iter().enumerate() {
            for x in it.by_ref().take(n as usize) {
                ligne(format_args!(
                    "OUV {source} liste={liste} agent={} controleur={} attributs={} compte={}",
                    x.agent, x.controleur, x.attributs, x.compte
                ));
            }
        }
    }
}

use super::{Demande, SCELLE, TAILLE, dxe};
use sha2::{Digest, Sha256};

fn usage(d: &Demande) -> &'static [u8; 8] {
    if d.agents { b"NICOUV01" } else { b"OUVPCI01" }
}
const BASE: usize = SCELLE + dxe::TAILLE_DXE;
const ENTETE: usize = 72;
const MOTS: usize = ENTETE + 16;
const FIN: usize = MOTS + 3 * 4 * 4 + MAX * 16;
const LONGUEUR: usize = FIN + 32;
pub(super) const LIMITE: usize = BASE + LONGUEUR;
const _: () = assert!(LIMITE <= TAILLE);

impl Ouverts {
    #[cfg(any(test, target_os = "uefi"))]
    pub fn joindre(&self, p: &mut [u8; TAILLE], d: &Demande) -> bool {
        if !d.ouvertures
            || !self.bornes()
            || p[..8]
                != (if d.agents {
                    super::PIECE_AGENTS
                } else {
                    super::PIECE_OUV
                })[..]
            || p[BASE..].iter().any(|&v| v != 0)
            || dxe::lire(p, d).is_err()
        {
            return false;
        }
        let (avant, suite) = p.split_at_mut(BASE);
        let b = &mut suite[..LONGUEUR];
        b[..8].copy_from_slice(usage(d));
        b[8..12].copy_from_slice(&1u32.to_le_bytes());
        b[12..16].copy_from_slice(&(LONGUEUR as u32).to_le_bytes());
        b[16..24].copy_from_slice(&d.generation.to_le_bytes());
        b[24..40].copy_from_slice(&d.defi);
        // Empreinte du constat DXE incluant sa liaison au même relevé réseau.
        b[40..72].copy_from_slice(&avant[BASE - 32..]);
        b[72..80].copy_from_slice(&self.etape.to_le_bytes());
        b[80..88].copy_from_slice(&self.statut.to_le_bytes());
        let mots = self
            .images
            .into_iter()
            .chain(self.appareils)
            .chain(self.nombres)
            .chain(
                self.lignes
                    .iter()
                    .flat_map(|x| [x.agent, x.controleur, x.attributs, x.compte]),
            );
        for (c, m) in b[MOTS..FIN].chunks_exact_mut(4).zip(mots) {
            c.copy_from_slice(&m.to_le_bytes());
        }
        let empreinte = Sha256::digest(&b[..FIN]);
        b[FIN..].copy_from_slice(&empreinte);
        true
    }
}

// Appeler uniquement après contrôle de la page, du défi indépendant et du
// constat DXE. La vérification des relations appartient au seul consommateur.
pub(super) fn lire(p: &[u8; TAILLE], d: &Demande) -> Result<Ouverts, &'static str> {
    let b = &p[BASE..LIMITE];
    if !d.ouvertures
        || !d.dxe
        || b[..8] != usage(d)[..]
        || b[8..12] != 1u32.to_le_bytes()
        || b[12..16] != (LONGUEUR as u32).to_le_bytes()
        || b[FIN..] != Sha256::digest(&b[..FIN])[..]
    {
        return Err("temoin ouvertures");
    }
    if b[16..24] != d.generation.to_le_bytes()
        || b[24..40] != d.defi
        || b[40..72] != p[BASE - 32..BASE]
    {
        return Err("origine ouvertures");
    }
    // Géométrie fixe, sans calcul de pointeur à partir d'une longueur transmise.
    let mot = |i: usize| u32::from_le_bytes(b[MOTS + 4 * i..MOTS + 4 * i + 4].try_into().unwrap());
    let o = Ouverts {
        etape: u64::from_le_bytes(b[72..80].try_into().unwrap()),
        statut: u64::from_le_bytes(b[80..88].try_into().unwrap()),
        images: core::array::from_fn(mot),
        appareils: core::array::from_fn(|i| mot(4 + i)),
        nombres: core::array::from_fn(|i| mot(8 + i)),
        lignes: core::array::from_fn(|i| {
            let k = 12 + i * 4;
            Ligne {
                agent: mot(k),
                controleur: mot(k + 1),
                attributs: mot(k + 2),
                compte: mot(k + 3),
            }
        }),
    };
    o.bornes().then_some(o).ok_or("limite ouvertures")
}
