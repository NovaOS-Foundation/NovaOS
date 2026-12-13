// SPDX-License-Identifier: MIT
//! Relevé éphémère des usages du 82574L Q35. Aucun handle EFI exporté.
//! L'identité de transport lie ces lignes aux deux inventaires du même
//! contrôleur. Elle n'authentifie ni une image ni le détenteur d'une ressource.
use super::{Demande, TAILLE, ouvertures};
use core::fmt;
use sha2::{Digest, Sha256};

pub const DEMANDE: &[u8; 6] = b"AGT001";
pub const MAX_AGENTS: usize = 32;
const USAGE: &[u8; 8] = b"NICAGT01";
const BASE: usize = ouvertures::LIMITE;
const ENTETE: usize = 96;
const PAS: usize = 56;
const FIN: usize = ENTETE + MAX_AGENTS * PAS;
const TAILLE_AGENTS: usize = FIN + 32;
pub(super) const LIMITE: usize = BASE + TAILLE_AGENTS;
const _: () = assert!(LIMITE <= TAILLE);

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Agent {
    pub agent: u32,
    pub binding: u32,
    pub image: u32,
    pub parent: u32,
    pub version: u32,
    pub etape: u32,
    pub statut: u64,
    pub octets: u64,
    pub code: u32,
    pub direct: u32,
    pub statut_image: u64,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Agents {
    pub etape: u64,
    pub statut: u64,
    pub nombre: u32,
    pub lignes: [Agent; MAX_AGENTS],
}

impl Agents {
    fn borne(&self) -> Option<usize> {
        let n = usize::try_from(self.nombre).ok()?;
        self.lignes
            .get(n..)?
            .iter()
            .all(|l| *l == Agent::default())
            .then_some(n)
    }

    pub fn tracer(&self, source: &str, generation: u64, mut ligne: impl FnMut(fmt::Arguments<'_>)) {
        let Some(n) = self.borne() else { return };
        ligne(format_args!(
            "AGT {source} generation={generation} etape={} statut={} nombre={}",
            self.etape, self.statut, self.nombre
        ));
        for (i, l) in self.lignes[..n].iter().enumerate() {
            ligne(format_args!(
                "AGT {source} rang={i} agent={} binding={} image={} parent={} version={} etape={} statut={} octets={} code={} direct={} statut_image={}",
                l.agent,
                l.binding,
                l.image,
                l.parent,
                l.version,
                l.etape,
                l.statut,
                l.octets,
                l.code,
                l.direct,
                l.statut_image
            ));
        }
    }

    #[cfg(any(test, target_os = "uefi"))]
    pub fn joindre(&self, p: &mut [u8; TAILLE], d: &Demande) -> bool {
        let Some(n) = self.borne() else { return false };
        if !d.agents
            || p[..8] != super::PIECE_AGENTS[..]
            || p[BASE..].iter().any(|&v| v != 0)
            || ouvertures::lire(p, d).is_err()
        {
            return false;
        }
        let (avant, suite) = p.split_at_mut(BASE);
        let b = &mut suite[..TAILLE_AGENTS];
        b[..8].copy_from_slice(USAGE);
        b[8..12].copy_from_slice(&1u32.to_le_bytes());
        b[12..16].copy_from_slice(&(TAILLE_AGENTS as u32).to_le_bytes());
        b[16..24].copy_from_slice(&d.generation.to_le_bytes());
        b[24..40].copy_from_slice(&d.defi);
        b[40..72].copy_from_slice(&avant[BASE - 32..]);
        b[72..80].copy_from_slice(&self.etape.to_le_bytes());
        b[80..88].copy_from_slice(&self.statut.to_le_bytes());
        b[88..92].copy_from_slice(&self.nombre.to_le_bytes());
        b[92..96].copy_from_slice(&(PAS as u32).to_le_bytes());
        for (r, l) in b[ENTETE..FIN].chunks_exact_mut(PAS).zip(&self.lignes[..n]) {
            for (dest, v) in r[..24]
                .chunks_exact_mut(4)
                .zip([l.agent, l.binding, l.image, l.parent, l.version, l.etape])
            {
                dest.copy_from_slice(&v.to_le_bytes());
            }
            r[24..32].copy_from_slice(&l.statut.to_le_bytes());
            r[32..40].copy_from_slice(&l.octets.to_le_bytes());
            r[40..44].copy_from_slice(&l.code.to_le_bytes());
            r[44..48].copy_from_slice(&l.direct.to_le_bytes());
            r[48..56].copy_from_slice(&l.statut_image.to_le_bytes());
        }
        let somme = Sha256::digest(&b[..FIN]);
        b[FIN..].copy_from_slice(&somme);
        true
    }
}

// Toujours après les vérifications de lancement, de couverture, DXE et OUV.
// Les offsets ne dépendent d'aucune longueur issue de la page.
pub(super) fn lire(p: &[u8; TAILLE], d: &Demande) -> Result<Agents, &'static str> {
    let b = &p[BASE..LIMITE];
    if !d.agents
        || !d.ouvertures
        || !d.dxe
        || b[..8] != USAGE[..]
        || b[8..12] != 1u32.to_le_bytes()
        || b[12..16] != (TAILLE_AGENTS as u32).to_le_bytes()
        || b[92..96] != (PAS as u32).to_le_bytes()
        || b[FIN..] != Sha256::digest(&b[..FIN])[..]
    {
        return Err("temoin agents");
    }
    if b[16..24] != d.generation.to_le_bytes()
        || b[24..40] != d.defi
        || b[40..72] != p[BASE - 32..BASE]
    {
        return Err("origine agents");
    }
    let mut a = Agents {
        etape: u64::from_le_bytes(b[72..80].try_into().unwrap()),
        statut: u64::from_le_bytes(b[80..88].try_into().unwrap()),
        nombre: u32::from_le_bytes(b[88..92].try_into().unwrap()),
        ..Agents::default()
    };
    if a.nombre > MAX_AGENTS as u32 {
        return Err("limite agents");
    }
    for (r, l) in b[ENTETE..FIN].chunks_exact(PAS).zip(&mut a.lignes) {
        let mot = |i: usize| u32::from_le_bytes(r[i..i + 4].try_into().unwrap());
        let long = |i: usize| u64::from_le_bytes(r[i..i + 8].try_into().unwrap());
        *l = Agent {
            agent: mot(0),
            binding: mot(4),
            image: mot(8),
            parent: mot(12),
            version: mot(16),
            etape: mot(20),
            statut: long(24),
            octets: long(32),
            code: mot(40),
            direct: mot(44),
            statut_image: long(48),
        };
    }
    a.borne().ok_or("queue agents")?;
    Ok(a)
}
