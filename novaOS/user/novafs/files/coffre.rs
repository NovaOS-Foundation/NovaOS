//! Contenu et noms chiffrés, au-dessus du moteur NovaFS.
//!
//! Un fichier chiffré est une suite de morceaux de 4096 octets : 24 de nonce tiré au
//! hasard, 16 de marque, puis 4056 de contenu, moins pour le dernier. Chaque morceau est
//! lié à son fichier, à son rang et au fait d'être le dernier : ni déplacé, ni échangé, ni
//! coupé sans que la lecture le refuse. Chaque fichier a sa propre clé.
//!
//! Un nom chiffré l'est toujours de la même façon dans un même dossier, sans quoi il ne
//! pourrait pas être retrouvé. Sa longueur est arrondie.
//!
//! Restent visibles sur la clé : l'arborescence, la taille des fichiers, leurs dates et
//! leurs droits. Une ancienne copie entière de la clé n'est pas reconnue comme telle.
use alloc::{string::String, vec, vec::Vec};
use novafs::{
    Device, Engine, Error, Result,
    crypto::{Entropy, Secret},
};

/// Contenu qui ne correspond pas à sa marque : altéré, ou d'un autre fichier.
pub const ALTERE: &str = "contenu chiffré altéré";
const DOMAINE: &[u8; 16] = b"NovaOS-fichiers1";
const BLOC: u64 = 4096;
const TETE: u64 = 40;
const CLAIR: u64 = BLOC - TETE;
/// Morceaux lus ou écrits d'un seul tenant, bornés par le moteur.
const LOT: u64 = 16;
/// Une écriture touche au plus un morceau avant et un après ce qu'elle couvre.
const PAS: usize = (LOT - 2) as usize * CLAIR as usize;
/// Un trou se remplit de zéros chiffrés : il est borné par la taille d'une clé.
const TROU_MAX: u64 = 64 << 20;

pub type Alea = fn(&mut [u8]) -> Result<()>;
struct Hasard(Alea);
impl Entropy for Hasard {
    fn fill(&mut self, b: &mut [u8]) -> Result<()> {
        (self.0)(b)
    }
}

/// Clé du contenu d'un objet, à partir de celle qui protège son dossier.
pub fn du_contenu(source: &Secret, objet: u64) -> Result<Secret> {
    let mut usage = *b"contenu.........";
    usage[8..].copy_from_slice(&objet.to_le_bytes());
    source.derive(DOMAINE, &usage)
}

/// Taille du contenu, d'après celle du fichier chiffré.
pub fn taille(physique: u64) -> Result<u64> {
    let morceaux = physique.div_ceil(BLOC);
    let dernier = physique - morceaux.saturating_sub(1) * BLOC;
    if morceaux != 0 && dernier <= TETE { Err(Error::Invalid(ALTERE)) } else { Ok(physique - morceaux * TETE) }
}

fn contexte(objet: u64, rang: u64, dernier: bool) -> [u8; 17] {
    let mut b = [0; 17];
    b[..8].copy_from_slice(&objet.to_le_bytes());
    b[8..16].copy_from_slice(&rang.to_le_bytes());
    b[16] = dernier.into();
    b
}

/// Morceaux `premier..=dernier` en clair, bout à bout. `total` : taille du contenu.
fn morceaux<D: Device>(fs: &mut Engine<D>, cle: &Secret, objet: u64, total: u64, premier: u64, dernier: u64, mut acces: bool) -> Result<Vec<u8>> {
    let fin = total.div_ceil(CLAIR);
    let mut clair = Vec::new();
    clair.try_reserve_exact(((dernier + 1 - premier) * CLAIR) as usize).map_err(|_| Error::NoMemory)?;
    for lot in (premier..=dernier).step_by(LOT as usize) {
        let n = (LOT.min(dernier + 1 - lot) * BLOC) as usize;
        // Une date d'accès suffit pour toute la lecture.
        let mut b = if core::mem::take(&mut acces) { fs.read_access_id(objet, lot * BLOC, n)? } else { fs.inspect_id(objet, lot * BLOC, n)? };
        let attendu = (total + fin * TETE).min((dernier + 1).min(lot + LOT) * BLOC) - lot * BLOC;
        if b.len() as u64 != attendu {
            return Err(Error::Invalid(ALTERE));
        }
        for (rang, m) in (lot..).zip(b.chunks_mut(BLOC as usize)) {
            let (tete, corps) = m.split_at_mut_checked(TETE as usize).ok_or(Error::Invalid(ALTERE))?;
            cle.open(tete[..24].try_into().unwrap(), tete[24..].try_into().unwrap(), &contexte(objet, rang, rang + 1 == fin), corps)
                .map_err(|_| Error::Invalid(ALTERE))?;
            clair.extend_from_slice(corps);
        }
    }
    Ok(clair)
}

/// Contenu d'un fichier, chiffré si `cle` est donnée. `acces` : note la date de lecture.
pub fn lire<D: Device>(fs: &mut Engine<D>, cle: Option<&Secret>, objet: u64, de: u64, n: usize, acces: bool) -> Result<Vec<u8>> {
    let Some(cle) = cle else {
        return if acces { fs.read_access_id(objet, de, n) } else { fs.inspect_id(objet, de, n) };
    };
    let total = taille(fs.stat_id(objet)?.size)?;
    let a = de.saturating_add(n as u64).min(total);
    if de >= a {
        return Ok(Vec::new());
    }
    let premier = de / CLAIR;
    let mut b = morceaux(fs, cle, objet, total, premier, (a - 1) / CLAIR, acces)?;
    b.truncate((a - premier * CLAIR) as usize);
    b.drain(..(de - premier * CLAIR) as usize);
    Ok(b)
}

/// Écrit à la suite ou par-dessus. En clair, tout est fait d'un coup. Chiffré, par pas
/// dont chacun laisse un fichier entier et lisible.
pub fn ecrire<D: Device>(fs: &mut Engine<D>, cle: Option<&Secret>, alea: Alea, objet: u64, de: u64, octets: &[u8]) -> Result<()> {
    let Some(cle) = cle else { return fs.prepare_write_id(objet, de, octets)?.commit() };
    let mut total = taille(fs.stat_id(objet)?.size)?;
    if octets.is_empty() {
        return Ok(());
    }
    if de.saturating_sub(total) > TROU_MAX || de.checked_add(octets.len() as u64).is_none_or(|fin| fin > i64::MAX as u64 / 2) {
        return Err(Error::Limit("trou dans un fichier chiffré"));
    }
    while total < de {
        let n = PAS.min((de - total) as usize);
        pas(fs, cle, alea, objet, total, total, &vec![0; n])?;
        total += n as u64;
    }
    let mut de = de;
    for part in octets.chunks(PAS) {
        pas(fs, cle, alea, objet, total, de, part)?;
        de += part.len() as u64;
        total = total.max(de);
    }
    Ok(())
}
fn pas<D: Device>(fs: &mut Engine<D>, cle: &Secret, alea: Alea, objet: u64, total: u64, de: u64, octets: &[u8]) -> Result<()> {
    let a = de + octets.len() as u64;
    let neuf = total.max(a);
    let mut premier = de / CLAIR;
    if neuf > total && total != 0 {
        // L'ancien dernier morceau ne l'est plus : il est refait.
        premier = premier.min((total - 1) / CLAIR);
    }
    let dernier = (a - 1) / CLAIR;
    let debut = premier * CLAIR;
    let mut clair = if debut < total { morceaux(fs, cle, objet, total, premier, dernier.min((total - 1) / CLAIR), false)? } else { Vec::new() };
    let besoin = (neuf.min((dernier + 1) * CLAIR) - debut) as usize;
    clair.resize(besoin, 0);
    clair[(de - debut) as usize..][..octets.len()].copy_from_slice(octets);
    let mut b = Vec::new();
    b.try_reserve_exact(besoin + (dernier + 1 - premier) as usize * TETE as usize).map_err(|_| Error::NoMemory)?;
    for (rang, part) in (premier..).zip(clair.chunks_mut(CLAIR as usize)) {
        let (nonce, marque) = cle.seal(&mut Hasard(alea), &contexte(objet, rang, rang == (neuf - 1) / CLAIR), part)?;
        b.extend_from_slice(&nonce);
        b.extend_from_slice(&marque);
        b.extend_from_slice(part);
    }
    fs.prepare_write_id(objet, premier * BLOC, &b)?.commit()
}

/// Blocs à réserver pour une écriture qui viendra plus tard.
pub fn cout<D: Device>(fs: &mut Engine<D>, chiffre: bool, objet: u64, de: u64, octets: &[u8]) -> Result<u64> {
    let mut mesurer = |de: u64, b: &[u8]| -> Result<u64> {
        let plan = fs.prepare_write_id(objet, de, b)?;
        let n = plan.accounting().transaction_reserved;
        plan.cancel();
        Ok(n)
    };
    if !chiffre || octets.is_empty() {
        return mesurer(de, octets);
    }
    // Le contenu n'y change rien. Au-delà d'un pas, l'écriture se fera en plusieurs.
    let n = ((octets.len() as u64).div_ceil(CLAIR) + 2).min(LOT) * BLOC;
    let un = mesurer(de / CLAIR * BLOC, &vec![0; n as usize])?;
    Ok(un * octets.len().div_ceil(PAS) as u64)
}

// --- Noms ---------------------------------------------------------------------------

/// Un nom du moteur a 255 octets au plus : 16 de marque et 175 de texte, en base 64.
const TEXTE_MAX: usize = 175;
pub const NOM_MAX: usize = TEXTE_MAX - 1;
const SIGNES: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

fn marque(cle: &Secret, dossier: u64, texte: &[u8]) -> Result<[u8; 24]> {
    let m = cle.derive(DOMAINE, b"noms, marque")?.mac(&[&dossier.to_le_bytes(), texte]);
    let mut nonce = [0; 24];
    nonce[..16].copy_from_slice(&m[..16]);
    Ok(nonce)
}
/// Flot de chiffrement seul, le même dans les deux sens : la marque ci-dessus tient lieu
/// de nonce, et c'est elle qui authentifie le nom.
fn flot(cle: &Secret, nonce: [u8; 24], texte: &mut [u8]) -> Result<()> {
    struct Donne([u8; 24]);
    impl Entropy for Donne {
        fn fill(&mut self, b: &mut [u8]) -> Result<()> {
            b.copy_from_slice(&self.0);
            Ok(())
        }
    }
    cle.derive(DOMAINE, b"noms, flot")?.seal(&mut Donne(nonce), &[], texte).map(|_| ())
}
fn en_texte(b: &[u8]) -> String {
    let mut t = String::with_capacity(b.len().div_ceil(3) * 4);
    for g in b.chunks(3) {
        let v = u32::from(g[0]) << 16 | u32::from(*g.get(1).unwrap_or(&0)) << 8 | u32::from(*g.get(2).unwrap_or(&0));
        for i in 0..=g.len() {
            t.push(SIGNES[(v >> (18 - 6 * i) & 63) as usize] as char);
        }
    }
    t
}
fn en_octets(t: &str) -> Option<Vec<u8>> {
    let mut b = Vec::with_capacity(t.len() * 3 / 4);
    for g in t.as_bytes().chunks(4) {
        let mut v = 0;
        for (i, o) in g.iter().enumerate() {
            v |= (SIGNES.iter().position(|s| s == o)? as u32) << (18 - 6 * i);
        }
        b.extend_from_slice(&v.to_be_bytes()[1..].get(..g.len().checked_sub(1).filter(|n| *n != 0)?)?);
    }
    // Une seule écriture par nom : les bits de reste sont nuls.
    (en_texte(&b) == t).then_some(b)
}

/// Nom gardé sur la clé pour `nom`, dans ce dossier.
pub fn cacher(cle: &Secret, dossier: u64, nom: &str) -> Result<String> {
    if nom.is_empty() || nom.len() > NOM_MAX {
        return Err(Error::Limit("nom trop long pour un dossier chiffré"));
    }
    let mut texte = vec![0; (nom.len() + 1).next_multiple_of(16).min(TEXTE_MAX)];
    texte[0] = nom.len() as u8;
    texte[1..=nom.len()].copy_from_slice(nom.as_bytes());
    let nonce = marque(cle, dossier, &texte)?;
    flot(cle, nonce, &mut texte)?;
    let mut b = nonce[..16].to_vec();
    b.extend_from_slice(&texte);
    Ok(en_texte(&b))
}
pub fn montrer(cle: &Secret, dossier: u64, brut: &str) -> Result<String> {
    let faux = || Error::Invalid(ALTERE);
    let mut b = en_octets(brut).filter(|b| b.len() > 16).ok_or_else(faux)?;
    let mut texte = b.split_off(16);
    let mut nonce = [0; 24];
    nonce[..16].copy_from_slice(&b);
    flot(cle, nonce, &mut texte)?;
    if marque(cle, dossier, &texte)? != nonce {
        return Err(faux());
    }
    let nom = texte.get(1..1 + usize::from(texte[0])).ok_or_else(faux)?;
    core::str::from_utf8(nom).map(String::from).map_err(|_| faux())
}
