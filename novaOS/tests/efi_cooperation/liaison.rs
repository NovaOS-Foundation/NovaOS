// SPDX-License-Identifier: MIT
// Format exclusif au banc fermé Q35. Aucun pointeur de consommation, aucune
// autorité. Le repère de lancement est transmis séparément par Limine.
use sha2::{Digest, Sha256};

#[path = "agents.rs"]
pub mod agents;
const PIECE_AGENTS: &[u8; 8] = b"NETAM006";
const TEMOIN_AGENTS: &[u8; 8] = b"NETOB006";
#[path = "dxe.rs"]
pub mod dxe;
#[path = "ouvertures.rs"]
pub mod ouvertures;
const PIECE_OUV: &[u8; 8] = b"NETAM005";
const TEMOIN_OUV: &[u8; 8] = b"NETOB005";
const PIECE_DXE: &[u8; 8] = b"NETAM004";
const TEMOIN_DXE: &[u8; 8] = b"NETOB004";

pub const BASE: u64 = 0x0610_0000;
pub const TAILLE: usize = 4096;
const PIECE: &[u8; 8] = b"NETAM003";
const TEMOIN: &[u8; 8] = b"NETOB003";
// Partie réseau v3, identique dans les conteneurs v4 et v5 avec constat DXE. Les éditions antérieures ne désignaient pas d’enfant.
// Chaque observation couvre 2 descripteurs de 40 octets, dans l'ordre des usages.
const PROJECTIONS: usize = 160;
const PAS: usize = 40;
const ENFANT: usize = PROJECTIONS + 2 * PAS;
const FIN: usize = ENFANT + 184;
const VERSION: u32 = 3;
const DERNIERE: u8 = 38;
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

// Cette désignation décrit le bus de laboratoire. L'époque du titre PI
// est distincte de la génération du lancement et de la clé GetMemoryMap.
// L'enregistrement ne transporte ni identité BSP ni titre utilisable.
#[derive(Debug, PartialEq, Eq)]
pub struct EnfantEfi {
    pub producteur: [u8; 32],
    pub usage: [u8; 8],
    pub defi: [u8; 16],
    pub generation: u64,
    pub epoque: u64,
    pub racine: (u64, u64),
    pub adresse: (u16, u8, u8),
    pub ident: u32,
    pub classe: u32,
    pub bar: (u64, u64),
    pub plages: [TitreEfi; 2],
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TitreEfi {
    pub debut: u64,
    pub octets: u64,
    pub attributs: u64,
    pub detenteur: u64,
}

#[cfg(any(test, target_os = "uefi"))]
fn inscrire(p: &mut [u8; TAILLE], e: &EnfantEfi) {
    let v = &mut p[ENFANT..FIN];
    v[..32].copy_from_slice(&e.producteur);
    v[32..40].copy_from_slice(&e.usage);
    v[40..56].copy_from_slice(&e.defi);
    for (i, n) in [
        e.generation,
        e.epoque,
        e.racine.0,
        e.racine.1,
        e.bar.0,
        e.bar.1,
    ]
    .into_iter()
    .enumerate()
    {
        let j = 56 + i * 8;
        v[j..j + 8].copy_from_slice(&n.to_le_bytes());
    }
    v[104..106].copy_from_slice(&e.adresse.0.to_le_bytes());
    v[106] = e.adresse.1;
    v[107] = e.adresse.2;
    v[108..112].copy_from_slice(&e.ident.to_le_bytes());
    v[112..116].copy_from_slice(&e.classe.to_le_bytes());
    // 116..120 réservés. Deux segments dans cette édition du banc.
    for (i, t) in e.plages.iter().enumerate() {
        for (k, n) in [t.debut, t.octets, t.attributs, t.detenteur]
            .into_iter()
            .enumerate()
        {
            let j = 120 + 32 * i + 8 * k;
            v[j..j + 8].copy_from_slice(&n.to_le_bytes());
        }
    }
}

fn enfant(p: &[u8; TAILLE], d: &Demande) -> Result<EnfantEfi, &'static str> {
    let v = &p[ENFANT..FIN];
    if v.iter().all(|&b| b == 0) {
        return Err("absent-enfant");
    }
    if v[32..40] != *b"ENFANT01" || v[116..120] != [0; 4] {
        return Err("usage-enfant");
    }
    if v[40..56] != d.defi {
        return Err("demarrage");
    }
    let lire = |i| entier(p, ENFANT + i);
    if lire(56) != d.generation {
        return Err("generation-enfant");
    }
    let bar = (lire(88), lire(96));
    let fin = |(b, n): (u64, u64)| {
        let z = b.checked_add(n).ok_or("etendue")?;
        if n == 0
            || (b | n) % TAILLE as u64 != 0
            || z > 1 << 48
            || (b < BASE + 2 * TAILLE as u64 && z > BASE)
        {
            return Err("etendue");
        }
        Ok(z)
    };
    let limite = fin(bar)?;
    let segment = |j| TitreEfi {
        debut: lire(j),
        octets: lire(j + 8),
        attributs: lire(j + 16),
        detenteur: lire(j + 24),
    };
    let plages = [segment(120), segment(152)];
    // Ordre canonique, sans compter deux fois une page adjacente. La taille
    // annoncée ne commande ni allocation ni boucle proportionnelle au BAR.
    let mut suivant = bar.0;
    for t in plages {
        let z = fin((t.debut, t.octets))?;
        if t.debut < suivant || z > limite {
            return Err("recouvrement");
        }
        if t.debut != suivant {
            return Err("trou");
        }
        suivant = z;
    }
    if suivant != limite {
        return Err("trou");
    }
    let racine = (lire(72), lire(80));
    if racine.0 > bar.0 || fin(racine)? < limite {
        return Err("parent");
    }
    Ok(EnfantEfi {
        producteur: v[..32].try_into().unwrap(),
        usage: v[32..40].try_into().unwrap(),
        defi: v[40..56].try_into().unwrap(),
        generation: lire(56),
        epoque: lire(64),
        racine,
        bar,
        adresse: (
            u16::from_le_bytes(v[104..106].try_into().unwrap()),
            v[106],
            v[107],
        ),
        ident: u32::from_le_bytes(v[108..112].try_into().unwrap()),
        classe: u32::from_le_bytes(v[112..116].try_into().unwrap()),
        plages,
    })
}

pub struct Demande {
    pub defi: [u8; 16],
    pub generation: u64,
    pub famille: u8,
    pub variante: u8,
    pub dxe: bool,
    pub ouvertures: bool,
    pub agents: bool,
}

impl Demande {
    pub fn lire(b: &[u8; 32]) -> Option<Self> {
        let defi: [u8; 16] = b[..16].try_into().ok()?;
        let generation = u64::from_le_bytes(b[16..24].try_into().ok()?);
        (defi != [0; 16]
            && generation != 0
            && matches!(b[24], 1 | 2)
            && b[25] <= DERNIERE
            && (b[26..] == [0; 6]
                || b[26..] == dxe::DEMANDE[..]
                || b[26..] == ouvertures::DEMANDE[..]
                || (b[25] == 0 && b[26..] == agents::DEMANDE[..])))
            .then_some(Self {
                defi,
                generation,
                famille: b[24],
                variante: b[25],
                dxe: b[26..] != [0; 6],
                ouvertures: b[26..] == ouvertures::DEMANDE[..] || b[26..] == agents::DEMANDE[..],
                agents: b[26..] == agents::DEMANDE[..],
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
fn deposer(
    p: &mut [u8; TAILLE],
    type_page: &[u8; 8],
    d: &Demande,
    c: &Carte,
    plages: [Plage; 2],
    enfant: Option<&EnfantEfi>,
) {
    p.fill(0);
    p[..8].copy_from_slice(type_page);
    p[8..12].copy_from_slice(
        &if d.agents {
            6u32
        } else if d.ouvertures {
            5u32
        } else if d.dxe {
            4u32
        } else {
            VERSION
        }
        .to_le_bytes(),
    );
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
    p[128..144].copy_from_slice(b"Q35-RELAIS-EFI03");
    for (i, v) in plages.iter().enumerate() {
        let j = PROJECTIONS + i * PAS;
        p[j..j + 4].copy_from_slice(&USAGES[i]);
        p[j + 4..j + 8].copy_from_slice(&v.genre.to_le_bytes());
        p[j + 8..j + 16].copy_from_slice(&ADRESSES[i].to_le_bytes());
        p[j + 16..j + 24].copy_from_slice(&v.debut.to_le_bytes());
        p[j + 24..j + 32].copy_from_slice(&v.octets.to_le_bytes());
        p[j + 32..j + 40].copy_from_slice(&v.attributs.to_le_bytes());
    }
    if let Some(e) = enfant {
        inscrire(p, e);
    }
    sceller(p);
}

#[cfg(any(test, target_os = "uefi"))]
pub fn emettre_projete(
    p: &mut [u8; TAILLE],
    d: &Demande,
    c: &Carte,
    plages: [Plage; 2],
    enfant: Option<&EnfantEfi>,
) {
    deposer(
        p,
        if d.agents {
            PIECE_AGENTS
        } else if d.ouvertures {
            PIECE_OUV
        } else if d.dxe {
            PIECE_DXE
        } else {
            PIECE
        },
        d,
        c,
        plages,
        enfant,
    );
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
pub fn temoin_projete(
    p: &mut [u8; TAILLE],
    d: &Demande,
    c: &Carte,
    plages: [Plage; 2],
    enfant: Option<&EnfantEfi>,
) {
    deposer(
        p,
        if d.agents {
            TEMOIN_AGENTS
        } else if d.ouvertures {
            TEMOIN_OUV
        } else if d.dxe {
            TEMOIN_DXE
        } else {
            TEMOIN
        },
        d,
        c,
        plages,
        enfant,
    );
}

#[cfg(any(test, target_os = "uefi"))]
pub fn signaler(p: &mut [u8; TAILLE]) {
    if (p[..8] != TEMOIN[..]
        && p[..8] != TEMOIN_DXE[..]
        && p[..8] != TEMOIN_OUV[..]
        && p[..8] != TEMOIN_AGENTS[..])
        || p[FIN..SCELLE] != Sha256::digest(&p[..FIN])[..]
    {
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
    piece: PieceLiee,
    inventaire: Option<agents::Agents>,
    usages: Option<ouvertures::Ouverts>,
    observation: Option<dxe::ObservationDxe>,
}

// Les observations volumineuses restent au BSP. Seule la pièce réseau
// consommable poursuit sa vie sur la pile du superviseur, sans copie du titre.
pub struct PieceLiee {
    edition_dxe: bool,
    edition_ouvertures: bool,
    edition_agents: bool,
    enfant: EnfantEfi,
    defi: [u8; 16],
    generation: u64,
    famille: u8,
    variante: u8,
    carte: [u8; 32],
    plages: [Plage; 2],
}

impl Import {
    pub fn retirer_agents(&mut self) -> Option<agents::Agents> {
        self.inventaire.take()
    }

    pub fn retirer_ouvertures(&mut self) -> Option<ouvertures::Ouverts> {
        self.usages.take()
    }

    pub fn retirer_dxe(&mut self) -> Option<dxe::ObservationDxe> {
        self.observation.take()
    }

    pub fn plages(&self) -> [Plage; 2] {
        self.piece.plages
    }

    #[cfg(test)]
    pub fn enfant(&self) -> &EnfantEfi {
        self.piece.enfant()
    }

    #[cfg(test)]
    pub fn correspond(&self, d: &Demande) -> bool {
        self.piece.correspond(d)
    }

    pub fn retenir(self) -> Result<PieceLiee, &'static str> {
        if self.piece.edition_agents || self.inventaire.is_some() {
            return Err("controle-efi");
        }
        if self.usages.is_some() || self.observation.is_some() {
            return Err("observation non retiree");
        }
        Ok(self.piece)
    }
}

impl PieceLiee {
    pub fn enfant(&self) -> &EnfantEfi {
        &self.enfant
    }

    pub fn correspond(&self, d: &Demande) -> bool {
        self.edition_agents == d.agents
            && self.edition_dxe == d.dxe
            && self.edition_ouvertures == d.ouvertures
            && self.defi == d.defi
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
    // La sélection provient de la demande indépendante. Aucun repli v3.
    let (piece, temoin, version, fin) = if d.agents {
        if !d.dxe || !d.ouvertures || d.variante != 0 {
            return Err("usage");
        }
        (PIECE_AGENTS, TEMOIN_AGENTS, 6u32, agents::LIMITE)
    } else if d.ouvertures {
        (PIECE_OUV, TEMOIN_OUV, 5u32, ouvertures::LIMITE)
    } else if d.dxe {
        (PIECE_DXE, TEMOIN_DXE, 4u32, SCELLE + dxe::TAILLE_DXE)
    } else {
        (PIECE, TEMOIN, VERSION, SCELLE)
    };
    if p[..8] != piece[..] || t[..8] != temoin[..] {
        return Err("usage");
    }
    for (page, fin_page) in [(p, fin), (t, SCELLE)] {
        if page[8..12] != version.to_le_bytes()
            || page[12..16] != (SCELLE as u32).to_le_bytes()
            || page[42..48] != [0; 6]
            || page[92..96] != [0; 4]
            || page[144..152] != [0; 8]
            || page[153..160] != [0; 7]
            || page[fin_page..].iter().any(|&b| b != 0)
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
            || d.variante > DERNIERE
            || &page[128..144] != b"Q35-RELAIS-EFI03"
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
        observation: if d.dxe { Some(dxe::lire(p, d)?) } else { None },
        usages: if d.ouvertures {
            Some(ouvertures::lire(p, d)?)
        } else {
            None
        },
        inventaire: if d.agents {
            Some(agents::lire(p, d)?)
        } else {
            None
        },
        piece: PieceLiee {
            edition_dxe: d.dxe,
            edition_ouvertures: d.ouvertures,
            edition_agents: d.agents,
            enfant: enfant(p, d)?,
            plages,
            defi: p[16..32].try_into().unwrap(),
            generation: entier(p, 32),
            famille: p[40],
            variante: p[41],
            carte: p[96..128].try_into().unwrap(),
        },
    })
}

// Fixtures des sondes hôtes qui ne projettent pas un producteur EFI.
// Ces raccourcis sont absents des deux exécutables du banc.
#[cfg(test)]
fn exemple_enfant(d: &Demande) -> EnfantEfi {
    let alx = d.famille == 2;
    let titre = |debut, octets| TitreEfi {
        debut,
        octets,
        attributs: 1,
        detenteur: 4097,
    };
    EnfantEfi {
        producteur: [3; 32],
        usage: *b"ENFANT01",
        defi: d.defi,
        generation: d.generation,
        epoque: 1,
        racine: (0x6a00_0000, 0x1a42_0000),
        adresse: (0, 0, 8),
        ident: if alx { 0xe0a1_1969 } else { 0x15fc_8086 },
        classe: if alx { 0x0200_0010 } else { 0x0200_0020 },
        bar: (0x8000_0000, 0x20000),
        plages: [titre(0x8000_0000, 0x1f000), titre(0x8001_f000, 0x1000)],
    }
}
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
    emettre_projete(p, d, c, exemple(), Some(&exemple_enfant(d)));
}
#[cfg(test)]
pub fn temoin(p: &mut [u8; TAILLE], d: &Demande, c: &Carte) {
    temoin_projete(p, d, c, exemple(), Some(&exemple_enfant(d)));
}

// L'émetteur et la décision sont exercés côte à côte sur hôte seulement.
#[cfg(test)]
mod tests_liaison {
    use super::*;
    fn entree() -> Demande {
        Demande {
            defi: [34; 16],
            generation: 200,
            dxe: false,
            ouvertures: false,
            agents: false,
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
    fn edition_agents_ordonnee_et_liee_au_meme_inventaire() {
        let mut b = [0; 32];
        b[0] = 4;
        b[16] = 1;
        b[24] = 2;
        b[26..].copy_from_slice(agents::DEMANDE);
        let d = Demande::lire(&b).unwrap();
        assert!(d.agents && d.ouvertures && d.dxe);
        b[25] = 1;
        assert!(Demande::lire(&b).is_none());
        let dx = dxe::ObservationDxe {
            ident: 0x10d38086,
            ..Default::default()
        };
        let mut o = ouvertures::Ouverts::default();
        let mut a = agents::Agents {
            etape: 100,
            nombre: 32,
            ..Default::default()
        };
        a.lignes[31] = agents::Agent {
            agent: 9,
            binding: 9,
            image: 11,
            parent: 8,
            version: 3,
            etape: 100,
            statut: u64::MAX,
            octets: u64::MAX - 2,
            code: 7,
            direct: 0,
            statut_image: 0,
        };
        let (mut p, t) = pages(&d);
        assert!(dx.joindre(&mut p, &d));
        assert!(!a.joindre(&mut p, &d));
        assert!(o.joindre(&mut p, &d));
        assert!(verifier(&d, &p, &t).is_err());
        assert!(a.joindre(&mut p, &d));
        assert!(!a.joindre(&mut p, &d));
        let mut r = verifier(&d, &p, &t).unwrap();
        assert!(r.correspond(&d));
        assert_eq!(r.retirer_agents(), Some(a));
        assert_eq!(r.retirer_agents(), None);
        let base = ouvertures::LIMITE;
        for i in [
            base,
            base + 8,
            base + 12,
            base + 16,
            base + 24,
            base + 40,
            base + 72,
            base + 88,
            base + 92,
            base + 96,
            agents::LIMITE - 1,
            agents::LIMITE,
        ] {
            let mut x = p;
            x[i] ^= 1;
            assert!(verifier(&d, &x, &t).is_err());
        }
        let (mut x, u) = pages(&d);
        assert!(dx.joindre(&mut x, &d));
        o.nombres[0] = 1;
        assert!(o.joindre(&mut x, &d));
        a.nombre = 33;
        assert!(!a.joindre(&mut x, &d));
        a.nombre = 31;
        assert!(!a.joindre(&mut x, &d));
        x[base..].copy_from_slice(&p[base..]);
        assert_eq!(verifier(&d, &x, &u).err(), Some("origine agents"));
        for autre in [
            Demande { defi: [8; 16], ..d },
            Demande { generation: 2, ..d },
        ] {
            let (mut y, v) = pages(&autre);
            assert!(dx.joindre(&mut y, &autre));
            assert!(ouvertures::Ouverts::default().joindre(&mut y, &autre));
            y[base..].copy_from_slice(&p[base..]);
            assert_eq!(verifier(&autre, &y, &v).err(), Some("origine agents"));
        }
        let ancien = Demande { agents: false, ..d };
        assert!(!r.correspond(&ancien));
        r.retirer_dxe();
        r.retirer_ouvertures();
        assert_eq!(r.retenir().err(), Some("controle-efi"));
        assert_eq!(verifier(&ancien, &p, &t).err(), Some("usage"));
        let (mut y, v) = pages(&ancien);
        assert!(dx.joindre(&mut y, &ancien));
        assert!(o.joindre(&mut y, &ancien));
        assert_eq!(verifier(&d, &y, &v).err(), Some("usage"));
        assert!(!agents::Agents::default().joindre(&mut y, &ancien));
    }

    #[test]
    fn ouverts_edition_liaison_et_retrait_unique() {
        let mut b = [0u8; 32];
        b[0] = 1;
        b[16] = 1;
        b[24] = 2;
        b[26..].copy_from_slice(ouvertures::DEMANDE);
        let d = Demande::lire(&b).unwrap();
        assert!(d.dxe && d.ouvertures);
        b[31] ^= 1;
        assert!(Demande::lire(&b).is_none());
        let mut dx = dxe::ObservationDxe {
            etape: 100,
            ident: 0x10011af4,
            ..Default::default()
        };
        let mut o = ouvertures::Ouverts {
            etape: 100,
            nombres: [1, 0, 1, 0],
            images: [7, 0, 0, 0],
            ..Default::default()
        };
        o.lignes[0] = ouvertures::Ligne {
            agent: 4,
            controleur: 2,
            attributs: 8,
            compte: 1,
        };
        o.lignes[1] = o.lignes[0];
        let (mut p, t) = pages(&d);
        assert!(!o.joindre(&mut p, &d));
        assert!(dx.joindre(&mut p, &d));
        assert!(verifier(&d, &p, &t).is_err());
        assert!(o.joindre(&mut p, &d));
        assert!(!o.joindre(&mut p, &d));
        let mut r = verifier(&d, &p, &t).unwrap();
        assert!(r.correspond(&d));
        assert_eq!(r.retirer_dxe(), Some(dx));
        let lu = r.retirer_ouvertures().unwrap();
        assert_eq!(lu, o);
        assert_eq!(r.retirer_ouvertures(), None);
        let mut tr = std::vec::Vec::new();
        lu.tracer("bsp", 1, |v| tr.push(std::format!("{v}")));
        assert_eq!(tr.len(), 3);
        assert_eq!(
            tr[2],
            "OUV bsp liste=2 agent=4 controleur=2 attributs=8 compte=1"
        );
        let base = SCELLE + dxe::TAILLE_DXE;
        for i in [
            base,
            base + 8,
            base + 12,
            base + 16,
            base + 24,
            base + 40,
            base + 72,
            base + 120,
            base + 136,
            ouvertures::LIMITE - 1,
            ouvertures::LIMITE,
        ] {
            let mut x = p;
            x[i] ^= 1;
            assert!(verifier(&d, &x, &t).is_err());
        }
        let (mut x, u) = pages(&d);
        dx.devfn = 1;
        assert!(dx.joindre(&mut x, &d));
        x[base..].copy_from_slice(&p[base..]);
        assert_eq!(verifier(&d, &x, &u).err(), Some("origine ouvertures"));
        for autre in [
            Demande { defi: [9; 16], ..d },
            Demande { generation: 2, ..d },
        ] {
            let (mut x, u) = pages(&autre);
            assert!(dx.joindre(&mut x, &autre));
            x[base..].copy_from_slice(&p[base..]);
            assert_eq!(verifier(&autre, &x, &u).err(), Some("origine ouvertures"));
        }
        let v4 = Demande {
            ouvertures: false,
            ..d
        };
        assert!(!r.correspond(&v4));
        let piece = r.retenir().unwrap();
        assert!(piece.correspond(&d));
        assert!(!piece.correspond(&v4));
        assert_eq!(
            verifier(&d, &p, &t).unwrap().retenir().err(),
            Some("observation non retiree")
        );
        assert!(verifier(&v4, &p, &t).is_err());
        let (mut x, u) = pages(&v4);
        assert!(dx.joindre(&mut x, &v4));
        assert!(!o.joindre(&mut x, &v4));
        assert!(verifier(&d, &x, &u).is_err());
        x[base..].copy_from_slice(&p[base..]);
        assert!(verifier(&v4, &x, &u).is_err());
    }

    #[test]
    fn ouverts_borne_globale_et_queue() {
        let d = Demande {
            dxe: true,
            ouvertures: true,
            ..entree()
        };
        let (mut p, t) = pages(&d);
        assert!(dxe::ObservationDxe::default().joindre(&mut p, &d));
        let mut o = ouvertures::Ouverts::default();
        o.lignes[63].compte = 1;
        for n in [[0; 4], [0, 0, 0, 63], [64, 0, 0, 1], [u32::MAX; 4]] {
            o.nombres = n;
            assert!(!o.joindre(&mut p, &d));
        }
        o.nombres = [16; 4];
        assert!(o.joindre(&mut p, &d));
        assert_eq!(verifier(&d, &p, &t).unwrap().retirer_ouvertures(), Some(o));
        let base = SCELLE + dxe::TAILLE_DXE;
        let fin = ouvertures::LIMITE - 32;
        for n in [15u32, 17, u32::MAX] {
            let mut x = p;
            x[base + 120..base + 124].copy_from_slice(&n.to_le_bytes());
            let h = Sha256::digest(&x[base..fin]);
            x[fin..fin + 32].copy_from_slice(&h);
            assert_eq!(verifier(&d, &x, &t).err(), Some("limite ouvertures"));
        }
    }

    #[test]
    fn dxe_accord_explicite_et_retrait_unique() {
        let mut demande = [0u8; 32];
        demande[0] = 1;
        demande[16] = 1;
        demande[24] = 2;
        demande[26..].copy_from_slice(dxe::DEMANDE);
        let d = Demande::lire(&demande).unwrap();
        assert!(d.dxe);
        demande[31] ^= 1;
        assert!(Demande::lire(&demande).is_none());
        let o = dxe::ObservationDxe {
            etape: 100,
            ident: 0x10011af4,
            nombre: 1,
            gcd: [
                dxe::Gcd {
                    base: 0x1000,
                    octets: 0x1000,
                    genre: 3,
                    attributs: 1,
                    capacites: u64::MAX,
                    image: 3,
                    appareil: 2,
                },
                dxe::Gcd::default(),
                dxe::Gcd::default(),
                dxe::Gcd::default(),
            ],
            ..Default::default()
        };
        let (mut p, t) = pages(&d);
        assert!(verifier(&d, &p, &t).is_err());
        assert!(o.joindre(&mut p, &d));
        assert!(!o.joindre(&mut p, &d));
        let mut recu = verifier(&d, &p, &t).unwrap();
        let lu = recu.retirer_dxe().unwrap();
        assert_eq!(lu, o);
        let mut lignes = Vec::new();
        lu.tracer("bsp", d.generation, |v| lignes.push(v.to_string()));
        assert_eq!(lignes.len(), 2);
        assert!(lignes[0].starts_with("DXE bsp generation=1 etape=100 statut=0 "));
        assert_eq!(
            lignes[1],
            "DXE bsp gcd=0 base=4096 octets=4096 genre=3 attributs=1 capacites=18446744073709551615 image=3 appareil=2"
        );
        assert_eq!(recu.retirer_dxe(), None);
        assert!(recu.correspond(&d));
        let ancien = Demande { dxe: false, ..d };
        let (mut a, b) = pages(&ancien);
        assert!(!o.joindre(&mut a, &ancien));
        assert!(verifier(&ancien, &p, &t).is_err());
        assert!(verifier(&d, &a, &b).is_err());
        assert!(verifier(&d, &p, &b).is_err());
        assert!(verifier(&ancien, &a, &b).unwrap().retirer_dxe().is_none());
        a[SCELLE..].copy_from_slice(&p[SCELLE..]);
        assert!(verifier(&ancien, &a, &b).is_err());
        for i in [
            0,
            8,
            12,
            16,
            24,
            40,
            72,
            dxe::TAILLE_DXE - 1,
            dxe::TAILLE_DXE,
            TAILLE - SCELLE - 1,
        ] {
            let mut x = p;
            x[SCELLE + i] ^= 1;
            assert!(verifier(&d, &x, &t).is_err());
        }
    }

    #[test]
    fn dxe_non_transferable_entre_demarrages_et_usages() {
        let mut d = entree();
        d.dxe = true;
        let (mut p, _) = pages(&d);
        let mut o = dxe::ObservationDxe {
            etape: 18,
            statut: u64::MAX,
            ..Default::default()
        };
        assert!(o.joindre(&mut p, &d));
        for etranger in [
            Demande {
                generation: d.generation + 1,
                ..d
            },
            Demande { defi: [7; 16], ..d },
            Demande { famille: 2, ..d },
        ] {
            let (mut x, t) = pages(&etranger);
            x[SCELLE..].copy_from_slice(&p[SCELLE..]);
            assert_eq!(verifier(&etranger, &x, &t).err(), Some("origine DXE"));
        }
        let (mut x, mut y) = pages(&d);
        y[SCELLE..].copy_from_slice(&p[SCELLE..]);
        assert!(verifier(&d, &p, &y).is_err());
        o.nombre = u64::MAX;
        assert!(!o.joindre(&mut x, &d));
        let (_, t) = pages(&d);
        o.nombre = 0;
        o.gcd[3].appareil = 1;
        assert!(o.joindre(&mut x, &d));
        assert_eq!(verifier(&d, &x, &t).err(), Some("capacite DXE"));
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
        emettre_projete(&mut p, &d, &carte(), plages, Some(&exemple_enfant(&d)));
        temoin_projete(&mut t, &d, &carte(), plages, Some(&exemple_enfant(&d)));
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

    fn examiner(d: &Demande, e: Option<&EnfantEfi>) -> Result<Import, &'static str> {
        let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
        emettre_projete(&mut p, d, &carte(), exemple(), e);
        temoin_projete(&mut t, d, &carte(), exemple(), e);
        signaler(&mut t);
        verifier(d, &p, &t)
    }

    #[test]
    fn edition_precedente_et_octets_reserves() {
        let d = entree();
        let (mut p, mut t) = pages(&d);
        for page in [&mut p, &mut t] {
            page[7] = b'2';
            page[8..12].copy_from_slice(&2u32.to_le_bytes());
            page[12..16].copy_from_slice(&272u32.to_le_bytes());
            page[143] = b'2';
            page[240..].fill(0);
            let ancien = Sha256::digest(&page[..240]);
            page[240..272].copy_from_slice(&ancien);
        }
        assert_eq!(verifier(&d, &p, &t).err(), Some("usage"));
        let (mut p, mut t) = pages(&d);
        for page in [&mut p, &mut t] {
            page[ENFANT + 119] = 1;
            sceller(page);
        }
        assert_eq!(verifier(&d, &p, &t).err(), Some("usage-enfant"));
    }

    #[test]
    fn periodes_usages_et_champs_entiers() {
        let mut d = entree();
        for f in [1, 2] {
            d.famille = f;
            let mut e = exemple_enfant(&d);
            assert_eq!(examiner(&d, None).err(), Some("absent-enfant"));
            e.plages[1].attributs |= 1 << 62;
            e.plages[1].detenteur |= 1 << 60;
            e.adresse.0 = 0x100;
            // Une projection bien formée préserve même les valeurs qui
            // seront ensuite rejetées par le détenteur indépendant.
            assert_eq!(examiner(&d, Some(&e)).unwrap().enfant(), &e);
            e.defi[15] ^= 1;
            assert_eq!(examiner(&d, Some(&e)).err(), Some("demarrage"));
            e.defi = d.defi;
            e.generation += 1;
            assert_eq!(examiner(&d, Some(&e)).err(), Some("generation-enfant"));
            e.generation = d.generation;
            e.usage[7] = b'2';
            assert_eq!(examiner(&d, Some(&e)).err(), Some("usage-enfant"));
        }
    }

    #[test]
    fn bar_et_transport_distincts_couverture_exacte() {
        let d = entree();
        for k in 0..10 {
            let mut e = exemple_enfant(&d);
            let attendu = match k {
                0 => {
                    e.plages[0].octets -= 4096;
                    "trou"
                }
                1 => {
                    e.plages[0].octets += 4096;
                    "recouvrement"
                }
                2 => {
                    e.bar.0 = BASE;
                    "etendue"
                }
                3 => {
                    e.racine.0 = BASE;
                    "etendue"
                }
                4 => {
                    e.plages[1].octets = 0;
                    "etendue"
                }
                5 => {
                    e.plages[0].debut += 1;
                    "etendue"
                }
                6 => {
                    e.racine.1 = 4096;
                    "parent"
                }
                7 => {
                    e.bar.0 = u64::MAX - 4095;
                    "etendue"
                }
                8 => {
                    e.bar.0 = 1 << 48;
                    "etendue"
                }
                _ => {
                    e.plages[1].octets = 8192;
                    "recouvrement"
                }
            };
            assert_eq!(examiner(&d, Some(&e)).err(), Some(attendu));
        }
    }
}
