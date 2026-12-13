// SPDX-License-Identifier: MIT
// Format exclusif au banc fermé Q35. Aucun pointeur de consommation, aucune
// autorité. Le repère de lancement est transmis séparément par Limine.
use sha2::{Digest, Sha256};

pub const BASE: u64 = 0x0610_0000;
pub const TAILLE: usize = 4096;
const PIECE: &[u8; 8] = b"NETAM002";
const TEMOIN: &[u8; 8] = b"NETOB002";
// V2 uniquement. L'ancien contrôle n'a jamais reçu ces projections.
// Chaque observation couvre 2 descripteurs de 40 octets, dans l'ordre des usages.
const PROJECTIONS: usize = 160;
const PAS: usize = 40;
const FIN: usize = PROJECTIONS + 2 * PAS;
const VERSION: u32 = 2;
const USAGES: [[u8; 4]; 2] = [*b"PIEC", *b"TEMO"];
const ADRESSES: [u64; 2] = [BASE, BASE + TAILLE as u64];

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Plage {
    pub debut: u64,
    pub octets: u64,
    pub genre: u32,
    pub attributs: u64,
}

impl Plage {
    fn fin(self) -> Option<u64> {
        self.debut.checked_add(self.octets)
    }

    fn couvre(self, adresse: u64) -> bool {
        // r-efi 6.0.0, src/system.rs : ACPI_MEMORY_NVS et exclusions
        // du producteur (MEMORY_RP, MEMORY_RO, MEMORY_RUNTIME).
        self.genre == 10
            && self.attributs & (0x2000 | 0x20000 | 1 << 63) == 0
            && self.debut % TAILLE as u64 == 0
            && self.octets % TAILLE as u64 == 0
            && self.debut <= adresse
            && self.fin().is_some_and(|fin| fin >= adresse + TAILLE as u64)
    }
}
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
            && b[25] <= 15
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
fn deposer(p: &mut [u8; TAILLE], type_page: &[u8; 8], d: &Demande, c: &Carte, plages: [Plage; 2]) {
    p.fill(0);
    p[..8].copy_from_slice(type_page);
    p[8..12].copy_from_slice(&VERSION.to_le_bytes());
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
    p[128..144].copy_from_slice(b"Q35-RELAIS-EFI02");
    for (i, v) in plages.iter().enumerate() {
        let j = PROJECTIONS + i * PAS;
        p[j..j + 4].copy_from_slice(&USAGES[i]);
        p[j + 4..j + 8].copy_from_slice(&v.genre.to_le_bytes());
        p[j + 8..j + 16].copy_from_slice(&ADRESSES[i].to_le_bytes());
        p[j + 16..j + 24].copy_from_slice(&v.debut.to_le_bytes());
        p[j + 24..j + 32].copy_from_slice(&v.octets.to_le_bytes());
        p[j + 32..j + 40].copy_from_slice(&v.attributs.to_le_bytes());
    }
    sceller(p);
}

#[cfg(any(test, target_os = "uefi"))]
pub fn emettre_projete(p: &mut [u8; TAILLE], d: &Demande, c: &Carte, plages: [Plage; 2]) {
    deposer(p, PIECE, d, c, plages);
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
pub fn temoin_projete(p: &mut [u8; TAILLE], d: &Demande, c: &Carte, plages: [Plage; 2]) {
    deposer(p, TEMOIN, d, c, plages);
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
    plages: [Plage; 2],
}

impl Import {
    pub fn plages(&self) -> [Plage; 2] {
        self.plages
    }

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

fn plage(p: &[u8; TAILLE], i: usize) -> Result<Plage, &'static str> {
    let j = PROJECTIONS + i * PAS;
    if p[j..j + 4] != USAGES[i] || entier(p, j + 8) != ADRESSES[i] {
        return Err("usage");
    }
    let v = Plage {
        genre: u32::from_le_bytes(p[j + 4..j + 8].try_into().unwrap()),
        debut: entier(p, j + 16),
        octets: entier(p, j + 24),
        attributs: entier(p, j + 32),
    };
    v.couvre(ADRESSES[i]).then_some(v).ok_or("carte")
}

pub fn verifier(d: &Demande, p: &[u8; TAILLE], t: &[u8; TAILLE]) -> Result<Import, &'static str> {
    if p.iter().all(|&b| b == 0) {
        return Err("sans");
    }
    if p[..8] != PIECE[..] || t[..8] != TEMOIN[..] {
        return Err("usage");
    }
    for page in [p, t] {
        if page[8..12] != VERSION.to_le_bytes()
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
            || d.variante > 15
            || &page[128..144] != b"Q35-RELAIS-EFI02"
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
    // Les deux observations AVANT le relais restent concordantes entre elles.
    // À la réception de la carte Limine, seules les couvertures ciblées,
    // les types et les attributs seront rapprochés.
    if p[PROJECTIONS..FIN] != t[PROJECTIONS..FIN] {
        return Err("carte");
    }
    let plages = [plage(p, 0)?, plage(p, 1)?];
    // Un même descripteur peut recouvrir les deux pages. Deux descriptions
    // différentes de la même adresse rendraient la provenance ambiguë.
    if plages[0] != plages[1]
        && (plages[0].fin() != Some(ADRESSES[1])
            || plages[1].debut != ADRESSES[1]
            || taille / pas < 2)
    {
        return Err("carte");
    }
    Ok(Import {
        plages,
        defi: p[16..32].try_into().unwrap(),
        generation: entier(p, 32),
        famille: p[40],
        variante: p[41],
        carte: p[96..128].try_into().unwrap(),
    })
}

// Fixtures des sondes hôtes qui ne projettent pas un producteur EFI.
// Ces raccourcis sont absents des deux exécutables du banc.
#[cfg(test)]
fn exemple() -> [Plage; 2] {
    [Plage {
        debut: BASE,
        octets: 8192,
        genre: 10,
        attributs: 15,
    }; 2]
}
#[cfg(test)]
pub fn emettre(p: &mut [u8; TAILLE], d: &Demande, c: &Carte) {
    emettre_projete(p, d, c, exemple());
}
#[cfg(test)]
pub fn temoin(p: &mut [u8; TAILLE], d: &Demande, c: &Carte) {
    temoin_projete(p, d, c, exemple());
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

    fn lecture(plages: [Plage; 2]) -> Result<Import, &'static str> {
        let d = entree();
        let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
        emettre_projete(&mut p, &d, &carte(), plages);
        temoin_projete(&mut t, &d, &carte(), plages);
        signaler(&mut t);
        verifier(&d, &p, &t)
    }

    #[test]
    fn projections_distinctes_ou_communes() {
        let mut v = exemple();
        v[0].debut -= 4096;
        v[0].octets += 4096;
        v[1] = v[0];
        assert_eq!(lecture(v).unwrap().plages(), v);
        v[1].debut = BASE + 4096;
        v[1].octets = 4096;
        assert_eq!(lecture(v).err(), Some("carte"));
        v[0].octets = 8192;
        v[1].attributs = 0x4000 | 1 << 60;
        assert_eq!(lecture(v).unwrap().plages(), v);
        for i in [0, 1] {
            for attribut in [0x2000, 0x20000, 1 << 63] {
                let mut m = v;
                m[i].attributs |= attribut;
                assert_eq!(lecture(m).err(), Some("carte"));
            }
            for cas in 0..5 {
                let mut m = v;
                match cas {
                    0 => m[i].genre = 9,
                    1 => m[i].debut += 1,
                    2 => m[i].octets -= 1,
                    3 => m[i].octets = 0,
                    _ => m[i].octets = u64::MAX - 4095,
                }
                assert_eq!(lecture(m).err(), Some("carte"));
            }
        }
        v.swap(0, 1);
        assert!(lecture(v).is_err());
    }

    #[test]
    fn aucun_repli_v1_et_controle_de_chaque_usage() {
        let d = entree();
        let (p, t) = pages(&d);
        for i in [160, 168, 200, 208] {
            let (mut a, mut b) = (p, t);
            for page in [&mut a, &mut b] {
                page[i] ^= 1;
                sceller(page);
            }
            assert_eq!(verifier(&d, &a, &b).err(), Some("usage"));
        }
        for i in PROJECTIONS..FIN {
            let mut a = p;
            a[i] ^= 1;
            sceller(&mut a);
            assert_eq!(verifier(&d, &a, &t).err(), Some("carte"));
        }
        let (mut a, mut b) = (p, t);
        for page in [&mut a, &mut b] {
            page[8..12].copy_from_slice(&1u32.to_le_bytes());
            sceller(page);
        }
        assert_eq!(verifier(&d, &a, &b).err(), Some("incomplete"));
        for page in [&mut a, &mut b] {
            page[7] = b'1';
            page[12..16].copy_from_slice(&192u32.to_le_bytes());
            page[143] = b'1';
            page[160..].fill(0);
            let ancien = Sha256::digest(&page[..160]);
            page[160..192].copy_from_slice(&ancien);
        }
        assert_eq!(verifier(&d, &a, &b).err(), Some("usage"));
    }
}
