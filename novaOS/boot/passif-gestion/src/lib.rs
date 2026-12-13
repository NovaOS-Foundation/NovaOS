// SPDX-License-Identifier: MIT
#![no_std]
extern crate alloc;
use alloc::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    format,
    string::String,
    vec,
    vec::Vec,
};
use r_efi::{
    efi,
    protocols::{block_io, disk_io, driver_binding, loaded_image, pci_io, simple_file_system},
};
use sha2::{Digest, Sha256};
pub mod dependances;
#[allow(dead_code)]
#[path = "../../../user/ethernet-pci/selection.rs"]
pub mod selection;
use selection::Profil;
pub type R<T> = Result<T, &'static str>;
pub type G = [u8; 16];
pub type H = usize;
pub const COMPLET: G = *r_efi::protocols::loaded_image_device_path::PROTOCOL_GUID.as_bytes();
pub const DP: G = *r_efi::protocols::device_path::PROTOCOL_GUID.as_bytes();
pub const PCI: G = *pci_io::PROTOCOL_GUID.as_bytes();
pub const DB: G = *driver_binding::PROTOCOL_GUID.as_bytes();
pub const LI: G = *loaded_image::PROTOCOL_GUID.as_bytes();
pub const ROOT: G = *efi::Guid::from_fields(
    0x2f707ebb,
    0x4a1a,
    0x11d4,
    0x9a,
    0x38,
    &[0, 0x90, 0x27, 0x3f, 0xc1, 0x4d],
)
.as_bytes();
pub const BLOCK: G = *block_io::PROTOCOL_GUID.as_bytes();
pub const DISK: G = *disk_io::PROTOCOL_GUID.as_bytes();
pub const FS: G = *simple_file_system::PROTOCOL_GUID.as_bytes();
pub fn check(v: bool, e: &'static str) -> R<()> {
    if v {
        Ok(())
    } else {
        Err(e)
    }
}
pub fn hex(x: &[u8]) -> String {
    x.iter().map(|b| format!("{b:02X}")).collect()
}
pub fn uuid(g: G) -> String {
    format!(
        "{}-{}-{}-{}-{}",
        hex(&[g[3], g[2], g[1], g[0]]),
        hex(&[g[5], g[4]]),
        hex(&[g[7], g[6]]),
        hex(&g[8..10]),
        hex(&g[10..])
    )
}
pub fn profil(rid: u16, a: [u32; 4], b: [u32; 4]) -> R<(&'static str, String)> {
    let (p, carte) = selection::relever_cuivre(a, b).ok_or("IDENTITE INCONNUE OU INSTABLE")?;
    let nom = match (rid, a[0], p) {
        (0xfe, 0x15fc8086, Profil::I219Tgp) => "D TECRA TGP 00:1F.6",
        (0x300, 0xe0a11969, Profil::AlxB0) => "M GE62 ALX 03:00.0",
        _ => return Err("PROFIL PCI HORS CIBLE"),
    };
    // inventaire.json, champ SUBSYS Windows (produit haut, fabricant bas).
    let attendu = if rid == 0xfe {
        (0x3100, 1)
    } else {
        (0x1462, 0x115a)
    };
    check(carte == Some(attendu), "SOUS-SYSTEME HORS CIBLE")?;
    Ok((nom, format!("{:04X}/{:04X}", attendu.0, attendu.1)))
}
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub struct Ligne {
    pub h: H,
    pub g: G,
    pub agent: H,
    pub ctrl: H,
    pub attr: u32,
    pub n: u32,
}
#[derive(Default, PartialEq, Eq)]
pub struct Base {
    pub proto: Set<(H, G)>,
    pub lignes: Set<Ligne>,
    pub handles: Set<H>,
}
#[derive(Clone, PartialEq, Eq)]
pub struct Binding {
    pub declare: H,
    pub image: H,
    pub version: u32,
    pub appels: [usize; 3],
}
#[derive(Clone, PartialEq, Eq)]
pub struct Image {
    pub parent: H,
    pub device: H,
    pub base: usize,
    pub taille: usize,
    pub chemin: Vec<u8>,
}
#[derive(Default, PartialEq, Eq)]
pub struct Vue {
    pub bindings: Map<H, Binding>,
    pub images: Map<H, Image>,
    pub boot: H,
    pub complets: Map<H, Vec<u8>>,
    pub origines: Map<H, Vec<u8>>,
}
pub const MAX_PAGES: usize = 10;
pub const LIGNES: usize = 16;
pub fn chemin(data: &[u8]) -> R<Vec<String>> {
    if data.is_empty() {
        return Ok(vec!["ORIGINE INCONNUE (CHEMIN ABSENT)".into()]);
    }
    check(data.len() <= 4096, "CHEMIN LONG")?;
    let mut s = data;
    let mut v = vec![];
    let mut nodes = 0;
    while s.len() >= 4 {
        nodes += 1;
        check(nodes <= 128, "TROP DE NOEUDS")?;
        let n = u16::from_le_bytes([s[2], s[3]]) as usize;
        check(n >= 4 && n <= s.len(), "TAILLE CHEMIN")?;
        match (s[0], s[1]) {
            (0x7f, 0xff) => {
                check(n == 4 && s.len() == 4, "FIN CHEMIN")?;
                v.push(format!("PATH SHA256 {}", hex(&Sha256::digest(data))));
                return Ok(v);
            }
            (0x7f, _) => return Err("CHEMIN MULTIPLE OU INCONNU"),
            (4, 6) | (4, 7) => {
                check(n == 20, "GUID FV")?;
                v.push(format!(
                    "{} {}",
                    if s[1] == 6 { "FICHIER FV" } else { "VOLUME FV" },
                    uuid(s[4..20].try_into().unwrap())
                ))
            }
            (4, 8) => {
                check(n == 24 && s[4..8] == [0; 4], "PLAGE RELATIVE")?;
                let debut = u64::from_le_bytes(s[8..16].try_into().unwrap());
                let fin = u64::from_le_bytes(s[16..24].try_into().unwrap());
                check(debut <= fin, "PLAGE INVERSEE")?;
                v.push(format!("PLAGE RELATIVE {debut:016X}..{fin:016X}"));
            }
            (4, 4) => v.push("CHEMIN FICHIER PRIVE".into()),
            _ => {}
        }
        s = &s[n..];
    }
    Err("CHEMIN INCOMPLET")
}
fn nom(g: G) -> String {
    match g {
        DP => "PATH".into(),
        PCI => "PCI".into(),
        DB => "BIND".into(),
        LI => "IMAGE".into(),
        ROOT => "ROOT".into(),
        BLOCK => "BLOC".into(),
        DISK => "DISQUE".into(),
        FS => "FS".into(),
        _ => uuid(g),
    }
}
fn descendants(b: &Base, depart: &Set<H>) -> Set<H> {
    let mut v = depart.clone();
    let mut enfants: Map<H, Vec<H>> = Map::new();
    for l in &b.lignes {
        if l.attr == 8 {
            enfants.entry(l.h).or_default().push(l.ctrl)
        }
    }
    let mut file: Vec<_> = v.iter().copied().collect();
    while let Some(h) = file.pop() {
        if let Some(xs) = enfants.get(&h) {
            for &x in xs {
                if v.insert(x) {
                    file.push(x)
                }
            }
        }
    }
    v
}
pub fn racines(b: &Base, c: H) -> Vec<Ligne> {
    b.lignes
        .iter()
        .copied()
        .filter(|l| l.g == ROOT && l.attr == 8 && l.ctrl == c)
        .collect()
}
pub fn gestion(b: &Base, c: H) -> Vec<Ligne> {
    b.lignes
        .iter()
        .copied()
        .filter(|l| l.h == c && l.g == PCI && l.attr & 16 != 0)
        .collect()
}
fn gestion_bus(b: &Base, rac: &[Ligne]) -> Vec<Ligne> {
    b.lignes
        .iter()
        .copied()
        .filter(|l| l.g == ROOT && l.attr & 16 != 0 && rac.iter().any(|r| r.h == l.h))
        .collect()
}
pub fn impliques(b: &Base, c: H, liens: &Map<H, Binding>) -> Set<H> {
    let zone = descendants(b, &Set::from([c]));
    let mut ids: Set<_> = gestion_bus(b, &racines(b, c))
        .iter()
        .map(|l| l.agent)
        .collect();
    for l in &b.lignes {
        if zone.contains(&l.h) || zone.contains(&l.ctrl) {
            ids.insert(l.agent);
        }
    }
    loop {
        let n = ids.len();
        for (&h, d) in liens {
            if ids.contains(&h) || ids.contains(&d.image) || ids.contains(&d.declare) {
                ids.extend([h, d.image, d.declare])
            }
        }
        if n == ids.len() {
            break;
        }
    }
    ids.remove(&0);
    ids
}
pub fn rapport(b: &Base, c: H, v: &Vue, pc: &str, carte: &str) -> R<Vec<String>> {
    check(b.proto.contains(&(c, PCI)), "NIC ABSENTE")?;
    let numeros: Map<_, _> = b
        .handles
        .iter()
        .enumerate()
        .map(|(i, &h)| (h, i + 1))
        .collect();
    let id = |h| {
        if h == 0 {
            "-".into()
        } else {
            numeros
                .get(&h)
                .map(|i| format!("{i}"))
                .unwrap_or_else(|| "?".into())
        }
    };
    let zone = descendants(b, &Set::from([c]));
    let rac = racines(b, c);
    let ges = gestion(b, c);
    let bus = gestion_bus(b, &rac);
    let fils: Vec<_> = b
        .lignes
        .iter()
        .filter(|l| l.h == c && l.g == PCI && l.attr == 8)
        .collect();
    let agents = impliques(b, c, &v.bindings);
    let mut pilotes = Set::new();
    for l in &ges {
        pilotes.insert(l.agent);
        if let Some(d) = v.bindings.get(&l.agent) {
            pilotes.insert(d.image);
        }
    }
    for (&h, d) in &v.bindings {
        if pilotes.contains(&d.image) {
            pilotes.insert(h);
        }
    }
    let mut motifs = Set::new();
    if bus.len() != 1
        || rac.len() != 1
        || bus[0].agent != rac[0].agent
        || bus[0].ctrl != bus[0].h
        || bus[0].n != 1
        || bus[0].attr != 16
    {
        motifs.insert("GESTION BUS");
    }
    if rac
        .iter()
        .chain(bus.iter())
        .any(|l| pilotes.contains(&l.agent))
    {
        motifs.insert("AGENT COMMUN AU BUS");
    }
    if b.lignes
        .iter()
        .any(|l| l.attr == 8 && l.ctrl == c && !rac.contains(l))
    {
        motifs.insert("PARENTE");
    }
    if rac.len() != 1 || rac[0].n != 1 {
        motifs.insert("RACINE");
    }
    if ges.len() != 1 || ges[0].ctrl != c || ges[0].attr != 16 || ges[0].n != 1 {
        motifs.insert("GESTION");
    }
    if fils.len() != 1
        || zone.len() != 2
        || fils[0].n != 1
        || ges.len() != 1
        || fils[0].agent != ges[0].agent
    {
        motifs.insert("ENFANT");
    }
    if rac.iter().any(|l| zone.contains(&l.h))
        || fils.iter().any(|l| {
            l.ctrl == c
                || l.ctrl == 0
                || b.lignes
                    .iter()
                    .filter(|x| x.attr == 8 && x.ctrl == l.ctrl)
                    .count()
                    != 1
        })
    {
        motifs.insert("PARENTE");
    }
    if !b.handles.contains(&v.boot) {
        motifs.insert("BOOT INCONNU");
    }
    let disques: Set<_> = b
        .proto
        .iter()
        .filter(|(_, g)| matches!(*g, BLOCK | DISK | FS))
        .map(|x| x.0)
        .collect();
    let mut out = vec![
        format!("PROFIL PCI {pc}  SS {carte}"),
        format!(
            "NIC {}  BOOT {}  HANDLES {}  OUVERTURES/LIGNES {}",
            id(c),
            id(v.boot),
            b.handles.len(),
            b.lignes.len()
        ),
        format!(
            "RACINES {}  GESTIONS {}  ENFANTS PCI {}",
            rac.len(),
            ges.len(),
            fils.len()
        ),
        "B=BINDING D=DECLARE I=IMAGE P=PARENT V=DEVICE R=RAPPELS".into(),
    ];
    for l in rac
        .iter()
        .chain(bus.iter())
        .chain(ges.iter())
        .chain(fils.iter().copied())
    {
        out.push(format!(
            "{} {} A{} C{} {:02X} N{}",
            nom(l.g),
            id(l.h),
            id(l.agent),
            id(l.ctrl),
            l.attr,
            l.n
        ));
    }
    // En cas de dépassement, montrer en premier les relations déterminantes.
    let mut secondaires = vec![];
    let mut principaux = pilotes.clone();
    for l in rac.iter().chain(bus.iter()).chain(fils.iter().copied()) {
        principaux.insert(l.agent);
        if let Some(d) = v.bindings.get(&l.agent) {
            principaux.insert(d.image);
        }
    }
    let mut images = Set::new();
    for h in agents {
        let out = if principaux.contains(&h) {
            &mut out
        } else {
            &mut secondaires
        };
        if !b.handles.contains(&h) {
            motifs.insert("HANDLE NON RESOLU");
        }

        if let Some(d) = v.bindings.get(&h) {
            let dedans = v.images.get(&d.image).is_some_and(|im| {
                im.base != 0
                    && im
                        .base
                        .checked_add(im.taille)
                        .is_some_and(|end| d.appels.iter().all(|x| (im.base..end).contains(x)))
            });
            out.push(format!(
                "B{} D{} I{} VER {:08X} R={}",
                id(h),
                id(d.declare),
                id(d.image),
                d.version,
                if dedans { "DANS IMAGE" } else { "INCONNU" }
            ));
            if !dedans || h != d.declare || !b.handles.contains(&d.image) {
                motifs.insert("BINDING");
            }
            if v.bindings.values().filter(|x| x.image == d.image).count() != 1 {
                motifs.insert("IMAGE PARTAGEE");
            }
            images.insert(d.image);
        }
        if v.images.contains_key(&h) {
            images.insert(h);
        }
    }
    for h in images {
        let out = if principaux.contains(&h) {
            &mut out
        } else {
            &mut secondaires
        };
        let Some(im) = v.images.get(&h) else {
            motifs.insert("IMAGE ABSENTE");
            continue;
        };
        out.push(format!(
            "I{} P{} V{} OCTETS {}",
            id(h),
            id(im.parent),
            id(im.device),
            im.taille
        ));
        if im.chemin.is_empty()
            || !b.handles.contains(&im.device)
            || im.parent != 0 && !b.handles.contains(&im.parent)
        {
            motifs.insert("ORIGINE INCOMPLETE");
        }
        out.extend(chemin(&im.chemin)?);
        if let Some(dp) = v.complets.get(&h) {
            out.push(format!("CHARGEMENT I{}", id(h)));
            out.extend(chemin(dp)?);
        } else {
            out.push("CHEMIN COMPLET NON PUBLIE".into());
        }
        if let Some(dp) = v.origines.get(&im.device) {
            out.push(format!("SOURCE V{}", id(im.device)));
            out.extend(chemin(dp)?);
        } else {
            motifs.insert("CHEMIN SOURCE ABSENT");
        }
    }
    for l in rac.iter().chain(bus.iter()).chain(ges.iter()) {
        if !v.bindings.contains_key(&l.agent) {
            motifs.insert("AGENT NON RESOLU");
        }
    }
    out.push("LIENS HOTE/A=AGENT/C=CONTROLEUR OU ENFANT ATTR HEX N=COMPTE".into());
    let mut storage = Set::new();
    for &h in &zone {
        storage.insert(h);
        if h != c {
            for (_, g) in b.proto.iter().filter(|x| x.0 == h) {
                out.push(format!("ENFANT H{} OFFRE {}", id(h), nom(*g)));
            }
        }
    }
    for h in &pilotes {
        if let Some(i) = v.images.get(h) {
            storage.insert(i.device);
        }
    }
    for l in &rac {
        let sous = descendants(b, &Set::from([l.h]));
        out.push(format!(
            "RACINE H{} AUTRES ENFANTS DIRECTS {}",
            id(l.h),
            b.lignes
                .iter()
                .filter(|x| x.h == l.h && x.g == ROOT && x.attr == 8 && x.ctrl != c)
                .count()
        ));
        out.push(format!(
            "RACINE H{} STOCKAGE DESSOUS {} BOOT DESSOUS {}",
            id(l.h),
            sous.intersection(&disques).count(),
            sous.contains(&v.boot) as u8
        ));
    }
    for l in &b.lignes {
        let local = zone.contains(&l.h) || zone.contains(&l.ctrl);
        let auxiliaire = pilotes.contains(&l.agent);
        if local && !v.bindings.contains_key(&l.agent) && !v.images.contains_key(&l.agent) {
            motifs.insert("AGENT SANS IMAGE NI BINDING");
        }
        if !local && !auxiliaire {
            continue;
        }
        if l.n == 0
            || !matches!(l.attr, 1 | 2 | 4 | 8 | 16 | 32 | 48)
            || !b.handles.contains(&l.agent)
            || l.ctrl != 0 && !b.handles.contains(&l.ctrl)
        {
            motifs.insert("LIEN INCONNU");
        }
        if !ges.contains(l) && !rac.contains(l) && !fils.contains(&l) {
            motifs.insert("AUTRES OUVERTURES");
        }
        if auxiliaire {
            storage.insert(l.h);
            if l.ctrl != 0 {
                storage.insert(l.ctrl);
            }
        }
        if rac.contains(l) || ges.contains(l) || fils.contains(&l) {
            continue;
        }
        out.push(format!(
            "{} A{} C{} {:02X} N{} {}",
            id(l.h),
            id(l.agent),
            id(l.ctrl),
            l.attr,
            l.n,
            nom(l.g)
        ));
    }
    // Examiner aussi les ascendants des dépendances (p.ex. partition).
    // Ne pas confondre un frère de la NIC avec son propre descendant.
    let mut perimetre = descendants(b, &storage);
    let mut parents: Map<H, Vec<H>> = Map::new();
    for l in &b.lignes {
        if l.attr == 8 {
            parents.entry(l.ctrl).or_default().push(l.h)
        }
    }
    let mut file: Vec<_> = perimetre.iter().copied().collect();
    while let Some(h) = file.pop() {
        if let Some(xs) = parents.get(&h) {
            for &x in xs {
                if perimetre.insert(x) {
                    file.push(x)
                }
            }
        }
    }
    let mut vus = 0;
    for &h in &perimetre {
        if disques.contains(&h) || h == v.boot {
            motifs.insert("STOCKAGE OU BOOT");
            vus += 1;
            out.push(format!(
                "DEPENDANCE H{} BLOC={} DISQUE={} FS={} BOOT={}",
                id(h),
                b.proto.contains(&(h, BLOCK)) as u8,
                b.proto.contains(&(h, DISK)) as u8,
                b.proto.contains(&(h, FS)) as u8,
                (h == v.boot) as u8
            ));
        }
    }
    out.push(format!("MARQUEURS STOCKAGE/BOOT {} (PORTEE LOCALE)", vus));
    if !secondaires.is_empty() {
        out.push("AUTRES AGENTS ET IMAGES".into());
        out.extend(secondaires);
    }
    if motifs.is_empty() {
        out.push("FORME SIMPLE OBSERVEE / REVUE REQUISE".into())
    } else {
        for m in motifs {
            out.push(format!("RESERVE {m}"))
        }
    }
    out.push("ORIGINE BINAIRE NON AUTHENTIFIEE / AUCUN DROIT".into());
    check(
        out.iter().all(|s| s.is_ascii() && s.len() <= 78),
        "LIGNE LONGUE",
    )?;
    Ok(out)
}
pub fn stable<T: PartialEq>(a: &T, b: &T) -> R<()> {
    check(a == b, "RELEVES DIFFERENTS")
}

pub fn ouverture_propre(xs: &[Ligne], moi: H) -> R<()> {
    let mut propres = xs.iter().filter(|x| x.agent == moi && x.ctrl == 0);
    check(
        propres.next().is_some_and(|x| x.attr == 2 && x.n == 1) && propres.next().is_none(),
        "GET AMBIGU / FERMETURE REFUSEE",
    )
}
pub fn borner(xs: &mut Vec<String>) -> bool {
    if xs.len() <= MAX_PAGES * LIGNES {
        return false;
    }
    xs.truncate(MAX_PAGES * LIGNES - 1);
    xs.push("STOP TRONQUE / INEXPLOITABLE".into());
    true
}
#[cfg(test)]
mod tests;

#[cfg(feature = "complement")]
pub mod complement;
