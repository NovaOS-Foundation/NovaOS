// SPDX-License-Identifier: MIT
// Format exclusif au banc fermé Q35. Aucun pointeur de consommation, aucune
// autorité. Le repère de lancement est transmis séparément par Limine.
use sha2::{Digest, Sha256};

pub const BASE: u64 = 0x0610_0000;
pub const TAILLE: usize = 4096;
const PIECE: &[u8; 8] = b"NETAM001";
const TEMOIN: &[u8; 8] = b"NETOB001";
const FIN: usize = 160;
const SCELLE: usize = FIN + 32;
const NOTIFICATION: usize = 152;

pub struct Demande {
    pub defi: [u8; 16],
    pub generation: u64,
    pub famille: u8,
    pub variante: u8,
}

impl Demande {
    pub fn lire(b: &[u8; 32]) -> Option<Self> {
        let defi: [u8; 16] = b[..16].try_into().ok()?;
        let generation = u64::from_le_bytes(b[16..24].try_into().ok()?);
        (defi != [0; 16]
            && generation != 0
            && matches!(b[24], 1 | 2)
            && b[25] <= 11
            && b[26..] == [0; 6])
            .then_some(Self {
                defi,
                generation,
                famille: b[24],
                variante: b[25],
            })
    }
}

#[cfg(any(test, target_os = "uefi"))]
pub struct Carte {
    pub cle: u64,
    pub taille: u64,
    pub pas: u64,
    pub version: u32,
    pub empreinte: [u8; 32],
}

#[cfg(any(test, target_os = "uefi"))]
fn sceller(p: &mut [u8; TAILLE]) {
    let somme = Sha256::digest(&p[..FIN]);
    p[FIN..SCELLE].copy_from_slice(&somme);
}

// Deux échantillons distincts après LoadImage et avant StartImage. Aucun
// des deux n'est la carte acceptée par ExitBootServices dans le chargeur.
#[cfg(any(test, target_os = "uefi"))]
fn deposer(p: &mut [u8; TAILLE], type_page: &[u8; 8], d: &Demande, c: &Carte) {
    p.fill(0);
    p[..8].copy_from_slice(type_page);
    p[8..12].copy_from_slice(&1u32.to_le_bytes());
    p[12..16].copy_from_slice(&(SCELLE as u32).to_le_bytes());
    p[16..32].copy_from_slice(&d.defi);
    p[32..40].copy_from_slice(&d.generation.to_le_bytes());
    p[40] = d.famille;
    p[41] = d.variante;
    p[48..56].copy_from_slice(&BASE.to_le_bytes());
    p[56..64].copy_from_slice(&(2 * TAILLE as u64).to_le_bytes());
    p[64..72].copy_from_slice(&c.cle.to_le_bytes());
    p[72..80].copy_from_slice(&c.taille.to_le_bytes());
    p[80..88].copy_from_slice(&c.pas.to_le_bytes());
    p[88..92].copy_from_slice(&c.version.to_le_bytes());
    p[96..128].copy_from_slice(&c.empreinte);
    p[128..144].copy_from_slice(b"Q35-RELAIS-EFI01");
    sceller(p);
}

#[cfg(any(test, target_os = "uefi"))]
pub fn emettre(p: &mut [u8; TAILLE], d: &Demande, c: &Carte) {
    deposer(p, PIECE, d, c);
    // Injections du seul producteur de test. L'import vérifie toujours
    // les mêmes conditions, indépendamment du verdict attendu.
    match d.variante {
        1 => {
            p.fill(0);
            return;
        }
        2 => p[12..16].copy_from_slice(&((SCELLE - 1) as u32).to_le_bytes()),
        // Variante 3 : le lanceur donne au PE le repère d’une autre entrée.
        4 => p[32] ^= 1,
        5 => p[96] ^= 1,
        6 => p[..8].copy_from_slice(b"AUTRE001"),
        _ => (),
    }
    sceller(p);
}

#[cfg(any(test, target_os = "uefi"))]
pub fn temoin(p: &mut [u8; TAILLE], d: &Demande, c: &Carte) {
    deposer(p, TEMOIN, d, c);
}

#[cfg(any(test, target_os = "uefi"))]
pub fn signaler(p: &mut [u8; TAILLE]) {
    if p[..8] != TEMOIN[..] || p[FIN..SCELLE] != Sha256::digest(&p[..FIN])[..] {
        p.fill(0);
        return;
    }
    if p[41] != 11 {
        p[NOTIFICATION] = p[NOTIFICATION].saturating_add(1);
        sceller(p);
    }
}

// Valeur détenue, sans Clone. Ne transporte aucune désignation d'un futur
// processus. Le chemin noyau est seul à pouvoir extraire l'import NVS.
pub struct Import {
    defi: [u8; 16],
    generation: u64,
    famille: u8,
    variante: u8,
    carte: [u8; 32],
}

impl Import {
    pub fn correspond(&self, d: &Demande) -> bool {
        self.defi == d.defi
            && self.generation == d.generation
            && self.famille == d.famille
            && self.variante == d.variante
            && self.carte != [0; 32]
    }
}

fn entier(p: &[u8; TAILLE], i: usize) -> u64 {
    u64::from_le_bytes(p[i..i + 8].try_into().unwrap())
}

pub fn verifier(d: &Demande, p: &[u8; TAILLE], t: &[u8; TAILLE]) -> Result<Import, &'static str> {
    if p.iter().all(|&b| b == 0) {
        return Err("sans");
    }
    if p[..8] != PIECE[..] || t[..8] != TEMOIN[..] {
        return Err("usage");
    }
    for page in [p, t] {
        if page[8..12] != 1u32.to_le_bytes()
            || page[12..16] != (SCELLE as u32).to_le_bytes()
            || page[42..48] != [0; 6]
            || page[92..96] != [0; 4]
            || page[144..152] != [0; 8]
            || page[153..160] != [0; 7]
            || page[SCELLE..].iter().any(|&b| b != 0)
            || page[FIN..SCELLE] != Sha256::digest(&page[..FIN])[..]
        {
            return Err("incomplete");
        }
        if page[16..32] != d.defi || d.defi == [0; 16] {
            return Err("autre");
        }
        if entier(page, 32) != d.generation || d.generation == 0 {
            return Err("generation");
        }
        if page[40] != d.famille
            || !matches!(d.famille, 1 | 2)
            || page[41] != d.variante
            || d.variante > 11
            || &page[128..144] != b"Q35-RELAIS-EFI01"
            || entier(page, 48) != BASE
            || entier(page, 56) != 2 * TAILLE as u64
        {
            return Err("usage");
        }
    }
    let (taille, pas) = (entier(p, 72), entier(p, 80));
    if p[64..128] != t[64..128]
        || taille == 0
        || taille > 512 * 1024
        || pas < 40
        || pas > 256
        || pas % 8 != 0
        || taille % pas != 0
        || p[88..92] != 1u32.to_le_bytes()
        || p[96..128] == [0; 32]
    {
        return Err("carte");
    }
    if p[NOTIFICATION] != 0 || t[NOTIFICATION] != 1 {
        return Err("signal");
    }
    Ok(Import {
        defi: p[16..32].try_into().unwrap(),
        generation: entier(p, 32),
        famille: p[40],
        variante: p[41],
        carte: p[96..128].try_into().unwrap(),
    })
}

// L'émetteur et la décision sont exercés côte à côte sur hôte seulement.
#[cfg(test)]
mod tests_liaison {
    use super::*;
    fn entree() -> Demande {
        Demande {
            defi: [34; 16],
            generation: 200,
            famille: 1,
            variante: 0,
        }
    }
    fn carte() -> Carte {
        Carte {
            cle: 5,
            taille: 96,
            pas: 48,
            version: 1,
            empreinte: [3; 32],
        }
    }
    fn pages(d: &Demande) -> ([u8; TAILLE], [u8; TAILLE]) {
        let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
        emettre(&mut p, d, &carte());
        temoin(&mut t, d, &carte());
        signaler(&mut t);
        (p, t)
    }
    #[test]
    fn repere_externe_et_duree() {
        let mut d = entree();
        let (p, mut t) = pages(&d);
        let i = verifier(&d, &p, &t).unwrap();
        assert!(i.correspond(&d));
        d.defi[9] ^= 1;
        assert!(!i.correspond(&d));
        assert_eq!(verifier(&d, &p, &t).err(), Some("autre"));
        d.defi[9] ^= 1;
        signaler(&mut t);
        assert_eq!(verifier(&d, &p, &t).err(), Some("signal"));
        for _ in 0..256 {
            signaler(&mut t);
        }
        assert!(verifier(&d, &p, &t).is_err());
    }
    #[test]
    fn temoins_et_format() {
        let d = entree();
        let (p, t) = pages(&d);
        assert!(verifier(&d, &t, &p).is_err());
        for i in [
            0, 8, 12, 16, 32, 40, 41, 42, 48, 56, 64, 72, 80, 88, 92, 96, 128, 144, 152, 154, 160,
            192, 4095,
        ] {
            let mut a = p;
            a[i] ^= 1;
            assert!(verifier(&d, &a, &t).is_err());
            if i < FIN {
                sceller(&mut a);
                assert!(verifier(&d, &a, &t).is_err());
            }
        }
        for (taille, pas) in [
            (0, 40),
            (96, 0),
            (96, 8),
            (80, 48),
            (528, 264),
            (u64::MAX, 48),
            (524328, 48),
        ] {
            let mut c = carte();
            c.pas = pas;
            c.taille = taille;
            let (mut p, mut t) = pages(&d);
            emettre(&mut p, &d, &c);
            temoin(&mut t, &d, &c);
            signaler(&mut t);
            assert_eq!(verifier(&d, &p, &t).err(), Some("carte"));
        }
    }
}
