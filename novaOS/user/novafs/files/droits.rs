//! Droits de chaque compte sur les fichiers de la clé, gardés dans le volume même.
//!
//! Le noyau atteste qui est servi. Un catalogue caché associe à un objet son propriétaire,
//! son groupe et un mode de style Unix ; un objet sans entrée suit le dossier qui le
//! contient. NovaFS ne réutilise jamais un numéro d'objet : une entrée ne peut pas passer
//! à un autre. Un catalogue absent d'un volume qui a déjà servi, ou incohérent, ferme tout.
//!
//! Chaque changement est une seule écriture atomique d'une entrée. Une création suit cet
//! ordre : l'objet vide, puis son entrée ; une modification de place, l'inverse. Une
//! coupure entre les deux ne donne donc accès à aucun contenu.
//!
//! Le catalogue dit aussi comment chaque objet est gardé : en clair, chiffré avec la clé du
//! compte, ou surprotégé. Pour un objet chiffré, les droits ne suffisent plus : il faut en
//! être le propriétaire et que sa clé soit ouverte.
use super::coffre::{self, Alea};
use alloc::{collections::BTreeMap, format, string::String, vec::Vec};
use novafs::{Device, Engine, Error, Kind, Result, Stat, View, crypto::Secret};

const NOM: &str = "\x1fNovaOS-droits";
const MAGIE: &[u8; 8] = b"NVDROIT1";
const ENTREE: usize = 128;
const ENTREES_MAX: usize = 8192;
/// Au-delà, le journal cron d'un compte devient « <compte>.1 », à la place du précédent.
const JOURNAL_CRON: u64 = 64 * 1024;
/// Lecture d'un seul tenant, bornée par le moteur.
const LOT: usize = 64 * 1024;

pub const LIRE: u8 = 4;
pub const ECRIRE: u8 = 2;
/// Traverser un dossier. Sans effet sur un fichier.
pub const PASSER: u8 = 1;
/// Dans un dossier partagé, seul le propriétaire d'un objet peut le retirer.
pub const COLLANT: u16 = 0o1000;
const MODE_MAX: u16 = 0o1777;

pub const COMMUN: &str = "commun";
pub const DOSSIERS: &str = "home";

/// Droits qu'une ouverture demande sur le fichier lui-même.
pub fn pour_fichier(ouverture: u8) -> u8 {
    use crate::protocol as w;
    (if ouverture & w::READABLE != 0 { LIRE } else { 0 }) | if ouverture & w::WRITABLE != 0 { ECRIRE } else { 0 }
}

pub fn cache(nom: &str) -> bool {
    nom == NOM
}

pub type Id = [u8; 16];
/// Propriétaire de la racine et de ce que NovaOS y prépare. Aucun compte ne l'a.
pub const SYSTEME: Id = [0; 16];

/// Compte ou groupe. Le nom n'est là que pour l'affichage.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Personne {
    pub id: Id,
    pub nom: [u8; 32],
}
impl Personne {
    const SYSTEME: Self = {
        let mut nom = [0; 32];
        // Une majuscule : aucun compte ne peut porter ce nom.
        (nom[0], nom[1], nom[2], nom[3], nom[4], nom[5]) = (b'N', b'o', b'v', b'a', b'O', b'S');
        Self { id: SYSTEME, nom }
    };
    pub fn neuve(id: Id, nom: &[u8]) -> Option<Self> {
        let mut b = [0; 32];
        b.get_mut(..nom.len())?.copy_from_slice(nom);
        let p = Self { id, nom: b };
        p.saine().then_some(p)
    }
    /// Mêmes noms que ceux du registre des comptes.
    fn saine(&self) -> bool {
        if self.id == SYSTEME {
            return *self == Self::SYSTEME;
        }
        let n = self.nom.iter().position(|&o| o == 0).unwrap_or(32);
        n != 0
            && self.nom[..n].iter().all(|o| matches!(o, b'a'..=b'z' | b'0'..=b'9' | b'-'))
            && self.nom[n..].iter().all(|&o| o == 0)
    }
}

/// Qui la session sert, tel que le noyau l'atteste.
pub struct Identite {
    pub moi: Personne,
    pub administrateur: bool,
    pub groupes: Vec<Personne>,
}
impl Identite {
    /// Forme décrite par `fil::IDENTITE` du service des comptes.
    pub fn lire(mot: impl Fn(usize) -> u64) -> Option<Self> {
        let tete = mot(0).to_le_bytes();
        let n = usize::from(tete[1]);
        if tete[0] > 1 || tete[2..] != [0; 6] || n > 64 {
            return None;
        }
        let personne = |k: usize| {
            let mut b = [0; 48];
            b.chunks_exact_mut(8).enumerate().for_each(|(i, m)| m.copy_from_slice(&mot(1 + 6 * k + i).to_le_bytes()));
            let p = Personne { id: b[..16].try_into().unwrap(), nom: b[16..].try_into().unwrap() };
            (p.id != SYSTEME && p.saine()).then_some(p)
        };
        Some(Self { moi: personne(0)?, administrateur: tete[0] == 1, groupes: (1..=n).map(personne).collect::<Option<_>>()? })
    }
}

/// Donnée surprotégée que son propriétaire n'a pas encore ouverte dans cette session.
pub const FERME: &str = "surprotégé et fermé";
/// Chiffré avec un coffre que son propriétaire a abandonné.
pub const PERDU: &str = "clés abandonnées";
/// Le déplacement ou la copie mettrait côte à côte deux protections différentes.
pub const MELANGE: &str = "protections différentes";

/// Ce qui protège le contenu d'un objet, et les noms si c'est un dossier.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Garde {
    Clair,
    /// Clé du compte, ouverte pour toute la session.
    Compte { coffre: u32 },
    /// Clé de cette racine seulement, redemandée à chaque session. `copie` : la seule
    /// qui puisse perdre sa surprotection.
    Surprotege { coffre: u32, racine: u64, copie: bool },
}
impl Garde {
    pub fn surprotege(&self) -> bool {
        matches!(self, Self::Surprotege { .. })
    }
    /// Vrai aussi si `self` n'est pas surprotégé : il ne demande alors rien de plus.
    pub fn meme_racine(&self, arbre: &Self) -> bool {
        match (self, arbre) {
            (Self::Surprotege { racine: a, .. }, Self::Surprotege { racine: b, .. }) => a == b,
            (Self::Surprotege { .. }, _) => false,
            _ => true,
        }
    }
}

/// Clés du compte servi.
pub struct Cles {
    pub coffre: u32,
    /// Le compte veut son dossier personnel chiffré.
    pub chiffre: bool,
    /// Absente pour une tâche planifiée dont le propriétaire n'est pas connecté.
    fichiers: Option<Secret>,
    ouvertes: Vec<(u64, Secret)>,
    /// La demande en cours a le droit de s'en servir. Sinon elles n'existent pas pour elle.
    pub admises: bool,
    /// Pour les fichiers temporaires : elle disparaît avec la session.
    ephemere: Secret,
    pub alea: Alea,
}
impl Cles {
    pub fn neuves(fichiers: [u8; 32], coffre: u32, chiffre: bool, alea: Alea) -> Result<Self> {
        let mut e = [0; 32];
        alea(&mut e)?;
        Ok(Self { coffre, chiffre, fichiers: Some(Secret::from_bytes(fichiers)), ouvertes: Vec::new(), admises: true, ephemere: Secret::from_bytes(e), alea })
    }
    /// Pour une tâche planifiée : aucune donnée surprotégée ne s'ouvrira.
    pub fn sans(alea: Alea) -> Result<Self> {
        let mut e = [0; 32];
        alea(&mut e)?;
        Ok(Self { coffre: 0, chiffre: false, fichiers: None, ouvertes: Vec::new(), admises: false, ephemere: Secret::from_bytes(e), alea })
    }
    pub fn absentes(&self) -> bool {
        self.fichiers.is_none()
    }
    /// Passe la clé des fichiers d'un compte de sa session à sa tâche, ou l'inverse.
    pub fn echanger(&mut self, autre: &mut Self) {
        core::mem::swap(&mut self.fichiers, &mut autre.fichiers);
        core::mem::swap(&mut self.coffre, &mut autre.coffre);
    }
    /// `None` : en clair.
    fn de(&self, g: &Garde) -> Result<Option<&Secret>> {
        match *g {
            Garde::Clair => Ok(None),
            Garde::Compte { coffre } if coffre == self.coffre && self.fichiers.is_some() => Ok(self.fichiers.as_ref()),
            Garde::Surprotege { coffre, racine, .. } if coffre == self.coffre => {
                self.ouvertes.iter().filter(|_| self.admises).find(|(r, _)| *r == racine).map(|(_, c)| Some(c)).ok_or(Error::Invalid(FERME))
            }
            _ => Err(Error::ReadOnly),
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Acces {
    pub proprietaire: Personne,
    pub groupe: Personne,
    pub mode: u16,
    pub garde: Garde,
    /// Objet en train de prendre la place d'un autre, voir `protection.rs`.
    pub transit: bool,
}

fn crc(b: &[u8]) -> u32 {
    !b.iter().fold(!0u32, |c, &o| (0..8).fold(c ^ u32::from(o), |c, _| c >> 1 ^ 0xedb8_8320 & 0u32.wrapping_sub(c & 1)))
}

impl Acces {
    const SYSTEME: Self = Self { proprietaire: Personne::SYSTEME, groupe: Personne::SYSTEME, mode: 0, garde: Garde::Clair, transit: false };
    fn coder(&self, objet: u64) -> [u8; ENTREE] {
        let mut b = [0; ENTREE];
        b[..8].copy_from_slice(&objet.to_le_bytes());
        b[8..10].copy_from_slice(&self.mode.to_le_bytes());
        let (genre, coffre, racine) = match self.garde {
            Garde::Clair => (0, 0, 0),
            Garde::Compte { coffre } => (1, coffre, 0),
            Garde::Surprotege { coffre, racine, copie } => (2 | u8::from(copie) << 4, coffre, racine),
        };
        b[10] = genre | u8::from(self.transit) << 5;
        b[112..120].copy_from_slice(&racine.to_le_bytes());
        b[120..124].copy_from_slice(&coffre.to_le_bytes());
        for (o, p) in [(16, &self.proprietaire), (64, &self.groupe)] {
            b[o..o + 16].copy_from_slice(&p.id);
            b[o + 16..o + 48].copy_from_slice(&p.nom);
        }
        let c = crc(&b[..124]);
        b[124..].copy_from_slice(&c.to_le_bytes());
        b
    }
    fn decoder(b: &[u8; ENTREE]) -> Option<(u64, Self)> {
        let personne = |o: usize| Personne { id: b[o..o + 16].try_into().unwrap(), nom: b[o + 16..o + 48].try_into().unwrap() };
        let objet = u64::from_le_bytes(b[..8].try_into().unwrap());
        let coffre = u32::from_le_bytes(b[120..124].try_into().unwrap());
        let garde = match b[10] & 15 {
            0 => Garde::Clair,
            1 => Garde::Compte { coffre },
            _ => Garde::Surprotege { coffre, racine: u64::from_le_bytes(b[112..120].try_into().unwrap()), copie: b[10] & 16 != 0 },
        };
        let a = Self { proprietaire: personne(16), groupe: personne(64), mode: u16::from_le_bytes([b[8], b[9]]), garde, transit: b[10] & 32 != 0 };
        (objet != 0 && a.mode <= MODE_MAX && a.proprietaire.saine() && a.groupe.saine() && a.coder(objet) == *b).then_some((objet, a))
    }
}

/// Objet d'une entrée effacée : aucun objet n'a ce numéro.
const PERSONNE: u64 = u64::MAX;

struct Entree {
    rang: usize,
    acces: Acces,
}

pub struct Droits {
    qui: Identite,
    pub cles: Cles,
    catalogue: BTreeMap<u64, Entree>,
    /// Rangs d'objets disparus, à réemployer.
    libres: Vec<usize>,
    /// Rangs écrits pour un objet qui n'est jamais né. Son numéro sera celui du prochain objet
    /// créé, peut-être par un autre compte : rien ne naît avant qu'ils soient effacés.
    promis: Vec<usize>,
    objet: u64,
    /// Entrées du fichier, en-tête comprise.
    longueur: usize,
}

fn entete<D: Device>(fs: &Engine<D>) -> [u8; ENTREE] {
    let mut b = [0; ENTREE];
    b[..8].copy_from_slice(MAGIE);
    b[8..24].copy_from_slice(&fs.ids().fs);
    b[24..40].copy_from_slice(&fs.ids().lv);
    let c = crc(&b[..124]);
    b[124..].copy_from_slice(&c.to_le_bytes());
    b
}
/// Travail d'ouverture remis à la prochaine fois si le volume est plein : la session s'ouvre
/// quand même, elle peut lire et retirer.
fn si_place(fait: Result<()>) -> Result<()> {
    match fait {
        Err(Error::NoSpace) => Ok(()),
        fait => fait,
    }
}
fn dossier_vide<D: Device>(fs: &Engine<D>, id: u64) -> Result<bool> {
    Ok(fs.inspect_dir(id, None, 1)?.is_empty())
}
/// Le volume n'a encore rien reçu d'un utilisateur : seuls des noms cachés y sont.
fn neuf<D: Device>(fs: &Engine<D>) -> Result<bool> {
    let mut apres: Option<String> = None;
    loop {
        match fs.inspect_dir(fs.root_id(), apres.as_deref(), 1)?.pop() {
            None => return Ok(true),
            Some(n) if n.bytes().next().is_some_and(|o| o < 32) => apres = Some(n),
            Some(_) => return Ok(false),
        }
    }
}
fn present<D: Device>(fs: &Engine<D>, base: u64, nom: &str) -> Result<Option<Stat>> {
    match fs.lookup_at(base, nom) {
        Ok(st) => Ok(Some(st)),
        Err(Error::NotFound) => Ok(None),
        Err(e) => Err(e),
    }
}

/// Droits d'une autre personne que celle de la session, sur le même catalogue.
pub struct Autre {
    pub qui: Identite,
    pub cles: Cles,
}

impl Droits {
    /// Sert `autre` à la place, jusqu'au prochain échange.
    pub fn echanger(&mut self, autre: &mut Autre) {
        core::mem::swap(&mut self.qui, &mut autre.qui);
        core::mem::swap(&mut self.cles, &mut autre.cles);
    }
    /// Dossier personnel du compte servi, tel qu'il est : ni créé, ni converti.
    pub fn dossier<D: Device>(&self, fs: &Engine<D>) -> Result<u64> {
        let dossiers = fs.lookup_at(fs.root_id(), DOSSIERS)?;
        let nom = self.qui.moi.nom.split(|&o| o == 0).next().unwrap();
        let st = fs.lookup_at(dossiers.id, core::str::from_utf8(nom).map_err(|_| Error::ReadOnly)?)?;
        if st.kind != Kind::Directory || !self.moi(&self.acces(fs, &st)?.0) {
            return Err(Error::ReadOnly);
        }
        Ok(st.id)
    }
    /// Ajoute à `/var/log/cron/<compte>`, que seul `qui` peut lire. Écrit par NovaOS, en
    /// clair : son propriétaire n'est pas forcément connecté.
    pub fn journal_cron<D: Device>(&mut self, fs: &mut Engine<D>, qui: Personne, texte: &[u8]) -> Result<()> {
        let mut dossier = fs.root_id();
        for nom in ["var", "log", "cron"] {
            let st = match present(fs, dossier, nom)? {
                Some(st) => st,
                None => {
                    let st = self.naitre(fs, dossier, nom, Kind::Directory)?;
                    self.inscrire(fs, st.id, Acces { mode: 0o755, ..Acces::SYSTEME })?;
                    st
                }
            };
            // Un compte ne peut pas avoir mis le sien à cette place.
            if st.kind != Kind::Directory || self.acces(fs, &st)?.0.proprietaire.id != SYSTEME {
                return Err(Error::ReadOnly);
            }
            dossier = st.id;
        }
        let nom = core::str::from_utf8(qui.nom.split(|&o| o == 0).next().unwrap()).map_err(|_| Error::ReadOnly)?;
        let ancien = format!("{nom}.1");
        let retirer = |d: &mut Self, fs: &mut Engine<D>, nom: &str| -> Result<()> {
            if let Some(st) = present(fs, dossier, nom)? {
                fs.unlink_at(dossier, nom, st.kind)?;
                oublier(Some(d), st.id);
            }
            Ok(())
        };
        let mut ici = present(fs, dossier, nom)?;
        if let Some(st) = &ici {
            if !self.catalogue.get(&st.id).is_some_and(|e| e.acces.proprietaire == qui) {
                // Reste d'un compte supprimé qui portait le même nom, ou création coupée.
                retirer(self, fs, nom)?;
                retirer(self, fs, &ancien)?;
                ici = None;
            } else if st.size >= JOURNAL_CRON {
                retirer(self, fs, &ancien)?;
                fs.rename_at(dossier, nom, dossier, &ancien)?;
                ici = None;
            }
        }
        let st = match ici {
            Some(st) => st,
            None => {
                let st = self.naitre(fs, dossier, nom, Kind::File)?;
                self.inscrire(fs, st.id, Acces { proprietaire: qui, groupe: qui, mode: 0o600, ..Acces::SYSTEME })?;
                st
            }
        };
        fs.prepare_write_id(st.id, st.size, texte)?.commit()?;
        Ok(())
    }

    /// Ouvre le catalogue d'un volume monté, ou le crée sur un volume qui n'a jamais servi.
    /// Prépare aussi `/home` et `/commun`.
    pub fn ouvrir<D: Device>(fs: &mut Engine<D>, qui: Identite, cles: Cles) -> Result<Self> {
        let st = match present(fs, fs.root_id(), NOM)? {
            Some(st) if st.kind != Kind::File => return Err(Error::Corrupt("catalogue des droits")),
            Some(st) if st.size != 0 => st,
            trouve => {
                // Vide : la première écriture n'a pas eu lieu.
                if !neuf(fs)? {
                    return Err(Error::Corrupt("volume sans catalogue des droits"));
                }
                let st = match trouve {
                    Some(st) => st,
                    None => fs.create_at(fs.root_id(), NOM, Kind::File)?,
                };
                let racine = Acces { mode: 0o755, ..Acces::SYSTEME };
                let mut b = entete(fs).to_vec();
                b.extend_from_slice(&racine.coder(fs.root_id()));
                fs.prepare_write_id(st.id, 0, &b)?.commit()?;
                fs.stat_id(st.id)?
            }
        };
        let mut d = Self::charger(fs, st, qui, cles)?;
        si_place(d.tenir(fs))?;
        for (nom, mode) in [(DOSSIERS, None), (COMMUN, Some(MODE_MAX))] {
            let st = match present(fs, fs.root_id(), nom)? {
                Some(st) => st,
                None => d.naitre(fs, fs.root_id(), nom, Kind::Directory)?,
            };
            if let Some(mode) = mode
                && st.kind == Kind::Directory
                && !d.catalogue.contains_key(&st.id)
                && dossier_vide(fs, st.id)?
            {
                d.inscrire(fs, st.id, Acces { mode, ..Acces::SYSTEME })?;
            }
        }
        si_place(d.reprendre(fs))?;
        Ok(d)
    }

    fn charger<D: Device>(fs: &Engine<D>, st: Stat, qui: Identite, cles: Cles) -> Result<Self> {
        let faux = || Error::Corrupt("catalogue des droits");
        let taille = usize::try_from(st.size).map_err(|_| faux())?;
        let longueur = taille / ENTREE;
        if taille % ENTREE != 0 || !(2..=ENTREES_MAX).contains(&longueur) {
            return Err(faux());
        }
        let mut d = Self { qui, cles, catalogue: BTreeMap::new(), libres: Vec::new(), promis: Vec::new(), objet: st.id, longueur };
        for lot in (0..taille).step_by(LOT) {
            let n = LOT.min(taille - lot);
            let b = fs.inspect_id(st.id, lot as u64, n)?;
            if b.len() != n {
                return Err(faux());
            }
            for (k, e) in b.chunks_exact(ENTREE).enumerate() {
                let (rang, e): (_, &[u8; ENTREE]) = (lot / ENTREE + k, e.try_into().unwrap());
                if rang == 0 {
                    if *e != entete(fs) {
                        return Err(faux());
                    }
                    continue;
                }
                let (objet, acces) = Acces::decoder(e).ok_or_else(faux)?;
                match fs.stat_id(objet) {
                    // Coupure entre l'entrée et son objet : voir `promis`.
                    Err(Error::NotFound) if objet != PERSONNE && objet >= fs.manifest().next_oid => d.promis.push(rang),
                    // Retiré depuis : la place sert à la prochaine entrée.
                    Err(Error::NotFound) => d.libres.push(rang),
                    Err(e) => return Err(e),
                    Ok(_) => {
                        if d.catalogue.insert(objet, Entree { rang, acces }).is_some() {
                            return Err(faux());
                        }
                    }
                }
            }
        }
        if d.catalogue.contains_key(&fs.root_id()) { Ok(d) } else { Err(faux()) }
    }

    /// Dossier du compte servi, créé à sa première session. Un dossier du même nom qui
    /// appartient à un autre compte, même supprimé, n'est jamais repris. Un dossier gardé
    /// autrement que le compte ne le veut non plus : il date d'un coffre abandonné.
    pub fn chez_soi<D: Device>(&mut self, fs: &mut Engine<D>) -> Result<u64> {
        let moi = self.qui.moi;
        let n = moi.nom.iter().position(|&o| o == 0).unwrap_or(32);
        let nom = core::str::from_utf8(&moi.nom[..n]).map_err(|_| Error::Invalid("nom de compte"))?;
        let parent = fs.lookup_at(fs.root_id(), DOSSIERS)?.id;
        let suffixe = u128::from_be_bytes(moi.id);
        let coffre = self.cles.coffre;
        let garde = if self.cles.chiffre { Garde::Compte { coffre } } else { Garde::Clair };
        for nom in [
            String::from(nom), format!("{nom}-{:08x}", suffixe >> 96), format!("{nom}-{coffre:08x}"), format!("{nom}-{suffixe:032x}-{coffre:08x}"),
        ] {
            let st = match present(fs, parent, &nom)? {
                Some(st) if st.kind != Kind::Directory => continue,
                Some(st) if self.catalogue.get(&st.id).is_some_and(|e| e.acces.proprietaire.id == moi.id && e.acces.garde == garde) => return Ok(st.id),
                // Coupure entre le dossier et son entrée : il est encore vide et sans maître.
                Some(st) if !self.catalogue.contains_key(&st.id) && dossier_vide(fs, st.id)? => st,
                Some(_) => continue,
                None => self.naitre(fs, parent, &nom, Kind::Directory)?,
            };
            let groupe = self.qui.groupes.first().copied().unwrap_or(moi);
            self.inscrire(fs, st.id, Acces { proprietaire: moi, groupe, mode: 0o700, garde, transit: false })?;
            return Ok(st.id);
        }
        Err(Error::Exists)
    }

    pub(super) fn inscrire<D: Device>(&mut self, fs: &mut Engine<D>, objet: u64, acces: Acces) -> Result<()> {
        let (rang, neuve) = match self.catalogue.get(&objet) {
            Some(e) if e.acces == acces => return Ok(()),
            Some(e) => (e.rang, false),
            None => (self.libres.last().copied().unwrap_or(self.longueur), true),
        };
        if rang >= ENTREES_MAX {
            return Err(Error::Limit("catalogue des droits plein"));
        }
        fs.prepare_write_id(self.objet, (rang * ENTREE) as u64, &acces.coder(objet))?.commit()?;
        if neuve && self.libres.pop().is_none() {
            self.longueur += 1;
        }
        self.catalogue.insert(objet, Entree { rang, acces });
        Ok(())
    }

    /// Efface les entrées d'objets jamais nés.
    fn tenir<D: Device>(&mut self, fs: &mut Engine<D>) -> Result<()> {
        while let Some(&rang) = self.promis.last() {
            fs.prepare_write_id(self.objet, (rang * ENTREE) as u64, &Acces::SYSTEME.coder(PERSONNE))?.commit()?;
            self.promis.pop();
            self.libres.push(rang);
        }
        Ok(())
    }
    /// Crée un objet. Son numéro n'a servi à aucune entrée.
    pub(super) fn naitre<D: Device>(&mut self, fs: &mut Engine<D>, dossier: u64, nom: &str, kind: Kind) -> Result<Stat> {
        self.tenir(fs)?;
        fs.create_at(dossier, nom, kind)
    }
    /// Crée un objet dont l'entrée précède la naissance. En cas de refus, elle ne reste pas
    /// pour l'objet suivant.
    pub(super) fn naitre_inscrit<D: Device>(&mut self, fs: &mut Engine<D>, dossier: u64, nom: impl Fn(u64) -> String, kind: Kind, acces: Acces) -> Result<u64> {
        self.tenir(fs)?;
        let objet = fs.manifest().next_oid;
        self.inscrire(fs, objet, acces)?;
        match fs.create_at(dossier, &nom(objet), kind) {
            Ok(st) if st.id == objet => Ok(objet),
            Ok(_) => Err(Error::Corrupt("numéro d'objet")),
            Err(e) => {
                if let Some(e) = self.catalogue.remove(&objet) {
                    self.promis.push(e.rang);
                }
                let _ = self.tenir(fs);
                Err(e)
            }
        }
    }

    /// Entrée la plus proche en remontant. Vrai si c'est celle de l'objet même.
    fn suivi<D: Device>(&self, fs: &Engine<D>, objet: u64) -> Result<(Acces, bool)> {
        let mut id = objet;
        for _ in 0..=Engine::<D>::MAX_DIRECTORY_DEPTH + 1 {
            if let Some(e) = self.catalogue.get(&id) {
                // Le remplacement en cours ne regarde que l'objet lui-même.
                return Ok((Acces { transit: e.acces.transit && id == objet, ..e.acces }, id == objet));
            }
            if id == fs.root_id() {
                break;
            }
            id = fs.parent_name(id)?.0;
        }
        Err(Error::Corrupt("objet sans droits"))
    }
    /// Droits d'un objet tels qu'ils s'appliquent.
    pub fn acces<D: Device>(&self, fs: &Engine<D>, st: &Stat) -> Result<(Acces, bool)> {
        let (mut a, propre) = self.suivi(fs, st.id)?;
        if st.kind == Kind::File {
            a.mode &= 0o666;
        } else if !propre {
            a.mode &= 0o777;
        }
        Ok((a, propre))
    }
    fn a_moi(&self, a: &Acces) -> bool {
        a.proprietaire.id == self.qui.moi.id || a.proprietaire.id == SYSTEME && self.qui.administrateur
    }
    pub(super) fn moi(&self, a: &Acces) -> bool {
        a.proprietaire.id == self.qui.moi.id
    }
    fn permis(&self, a: &Acces) -> u8 {
        if a.garde != Garde::Clair && (!self.moi(a) || self.cles.de(&a.garde).is_err()) {
            return 0;
        }
        let decalage = if self.a_moi(a) {
            6
        } else if self.qui.groupes.iter().any(|g| g.id == a.groupe.id) {
            3
        } else {
            0
        };
        (a.mode >> decalage) as u8 & 7
    }
    pub(super) fn exiger<D: Device>(&self, fs: &Engine<D>, st: &Stat, bits: u8) -> Result<()> {
        let a = self.acces(fs, st)?.0;
        if self.permis(&a) & bits == bits {
            return Ok(());
        }
        // Seul le propriétaire apprend qu'il lui suffit d'ouvrir, ou que c'est perdu.
        if self.moi(&a) && self.cles.fichiers.is_some() {
            self.cles.de(&a.garde).map_err(|e| if matches!(e, Error::ReadOnly) { Error::Invalid(PERDU) } else { e })?;
        }
        Err(Error::ReadOnly)
    }
    pub fn garde<D: Device>(&self, fs: &Engine<D>, objet: u64) -> Result<Garde> {
        Ok(self.suivi(fs, objet)?.0.garde)
    }
    /// 0 en clair, 1 chiffré, 2 surprotégé et fermé, 3 surprotégé et ouvert ; 4 de plus
    /// pour une copie.
    pub fn etat(&self, g: &Garde) -> u8 {
        match g {
            Garde::Clair => 0,
            Garde::Compte { .. } => 1,
            Garde::Surprotege { copie, .. } => 2 + u8::from(self.cles.de(g).is_ok()) + 4 * u8::from(*copie),
        }
    }
    pub(super) fn cle_de<D: Device>(&self, fs: &Engine<D>, objet: u64) -> Result<Option<&Secret>> {
        self.cles.de(&self.garde(fs, objet)?)
    }
    pub(super) fn deverrouiller(&mut self, racine: u64, cle: [u8; 32]) {
        self.refermer(racine);
        self.cles.ouvertes.push((racine, Secret::from_bytes(cle)));
    }
    pub(super) fn refermer(&mut self, racine: u64) {
        self.cles.ouvertes.retain(|(r, _)| *r != racine);
    }
    pub fn ouverts(&self) -> bool {
        !self.cles.ouvertes.is_empty()
    }
    /// Garde de ce qu'écrit un programme qui voit une donnée surprotégée : il ne peut pas
    /// la recopier ailleurs en clair. Dans l'arbre même, le dossier suffit.
    pub fn garde_imposee<D: Device>(&self, fs: &Engine<D>, dossier: u64) -> Result<Option<Garde>> {
        let Some((racine, _)) = self.cles.ouvertes.first() else { return Ok(None) };
        let g = Garde::Surprotege { coffre: self.cles.coffre, racine: *racine, copie: true };
        Ok((!g.meme_racine(&self.garde(fs, dossier)?)).then_some(g))
    }
    /// Verrou de l'écran, ou fin du programme accordé : tout se referme.
    pub fn tout_refermer(&mut self) {
        self.cles.ouvertes.clear();
    }
    /// Entrée de l'objet même, sans remonter.
    pub(super) fn acces_propre(&self, objet: u64) -> Result<Acces> {
        self.catalogue.get(&objet).map(|e| e.acces).ok_or(Error::NotFound)
    }
    /// Objets dont le remplacement a été coupé.
    pub(super) fn en_transit(&self) -> Vec<u64> {
        self.catalogue.iter().filter(|(_, e)| e.acces.transit).map(|(id, _)| *id).collect()
    }

    /// Retirer ou renommer un objet d'un dossier, déjà permis en écriture.
    pub(super) fn retirable<D: Device>(&self, fs: &Engine<D>, dossier: &Stat, objet: &Stat) -> Result<()> {
        let d = self.acces(fs, dossier)?.0;
        if d.mode & COLLANT == 0 || self.a_moi(&d) || self.a_moi(&self.acces(fs, objet)?.0) { Ok(()) } else { Err(Error::ReadOnly) }
    }

    /// Droits d'un objet qui vient d'être créé. Sans entrée tant que ceux du dossier
    /// donnent déjà l'objet à son auteur.
    fn adopter<D: Device>(&mut self, fs: &mut Engine<D>, st: &Stat) -> Result<()> {
        let (herite, _) = self.acces(fs, st)?;
        if herite.proprietaire.id == self.qui.moi.id && herite.mode & 0o600 == 0o600 {
            return Ok(());
        }
        let mode = herite.mode & 0o755 | if st.kind == Kind::Directory { 0o700 } else { 0o600 };
        let groupe = if self.qui.groupes.iter().any(|g| g.id == herite.groupe.id) {
            herite.groupe
        } else {
            self.qui.groupes.first().copied().unwrap_or(self.qui.moi)
        };
        self.inscrire(fs, st.id, Acces { proprietaire: self.qui.moi, groupe, mode, ..herite })
    }

    /// Le propriétaire choisit le mode. Le bit collant ne vaut que pour un dossier, le
    /// passage aussi.
    pub fn choisir_mode<D: Device>(&mut self, fs: &mut Engine<D>, st: &Stat, mode: u16) -> Result<()> {
        if mode > MODE_MAX || st.kind == Kind::File && mode & !0o666 != 0 {
            return Err(Error::Invalid("mode"));
        }
        let a = self.acces(fs, st)?.0;
        if !self.a_moi(&a) {
            return Err(Error::ReadOnly);
        }
        self.inscrire(fs, st.id, Acces { mode, ..a })
    }
    /// Le propriétaire choisit parmi ses propres groupes.
    pub fn choisir_groupe<D: Device>(&mut self, fs: &mut Engine<D>, st: &Stat, nom: &[u8]) -> Result<()> {
        let a = self.acces(fs, st)?.0;
        let groupe = self.qui.groupes.iter().find(|g| g.nom.starts_with(nom) && g.nom[nom.len()..].iter().all(|&o| o == 0)).copied();
        match groupe {
            Some(groupe) if self.a_moi(&a) => self.inscrire(fs, st.id, Acces { groupe, ..a }),
            _ => Err(Error::ReadOnly),
        }
    }
    /// Un administrateur donne un objet qu'il peut atteindre. Il ne voit pas pour autant
    /// ce qu'il contient : il doit d'abord se le donner, ce qui reste visible.
    pub fn donner<D: Device>(&mut self, fs: &mut Engine<D>, st: &Stat, a_qui: Personne) -> Result<()> {
        if !self.qui.administrateur || a_qui.id == SYSTEME || st.id == fs.root_id() {
            return Err(Error::ReadOnly);
        }
        let a = self.acces(fs, st)?.0;
        if a.garde != Garde::Clair {
            // La clé ne se donne pas : le nouveau propriétaire ne lirait rien, l'ancien non plus.
            return Err(Error::ReadOnly);
        }
        self.inscrire(fs, st.id, Acces { proprietaire: a_qui, ..a })
    }
}

// --- Accès du service, avec ou sans droits ------------------------------------------
//
// Sans catalogue (disque en mémoire, port série), ces fonctions sont celles du moteur.
// `Error::ReadOnly` est un refus.

fn etapes(chemin: &str) -> Result<Vec<&str>> {
    if chemin.is_empty() || chemin.len() > 1024 || chemin.starts_with('/') {
        return Err(Error::Invalid("chemin"));
    }
    chemin.split('/').map(|n| if matches!(n, "" | "..") { Err(Error::Invalid("composants du chemin")) } else { Ok(n) }).collect()
}
fn suivre<D: Device>(d: &Droits, fs: &Engine<D>, base: u64, etapes: &[&str]) -> Result<Stat> {
    let mut ici = fs.stat_id(base)?;
    for &nom in etapes.iter().filter(|n| **n != ".") {
        if ici.kind != Kind::Directory {
            return Err(Error::NotDirectory);
        }
        d.exiger(fs, &ici, PASSER)?;
        ici = trouver(Some(d), fs, ici.id, nom)?;
    }
    Ok(ici)
}
/// Dossier d'un nom, permis en écriture.
fn place<'p, D: Device>(d: &Droits, fs: &Engine<D>, base: u64, chemin: &'p str) -> Result<(Stat, &'p str)> {
    let e = etapes(chemin)?;
    let (&nom, avant) = e.split_last().ok_or(Error::Invalid("chemin"))?;
    let dossier = suivre(d, fs, base, avant)?;
    if dossier.kind != Kind::Directory {
        return Err(Error::NotDirectory);
    }
    d.exiger(fs, &dossier, ECRIRE | PASSER)?;
    Ok((dossier, nom))
}

/// Nom gardé sur la clé pour `nom` dans ce dossier.
pub fn brut<D: Device>(d: Option<&Droits>, fs: &Engine<D>, dossier: u64, nom: &str) -> Result<String> {
    match d.map(|d| d.cle_de(fs, dossier)).transpose()?.flatten() {
        Some(cle) if !nom.starts_with(TRANSIT) => coffre::cacher(cle, dossier, nom),
        _ => Ok(String::from(nom)),
    }
}
/// L'inverse, pour l'afficher.
pub fn nom<D: Device>(d: Option<&Droits>, fs: &Engine<D>, dossier: u64, brut: String) -> Result<String> {
    match d.map(|d| d.cle_de(fs, dossier)).transpose()?.flatten() {
        Some(cle) if !brut.starts_with(TRANSIT) => coffre::montrer(cle, dossier, &brut),
        _ => Ok(brut),
    }
}
/// Nom provisoire d'un objet qui en remplace un autre. Aucun client ne peut l'écrire.
pub const TRANSIT: &str = "\x1fNovaOS-garde-";
/// Objet de ce nom, sans contrôle des droits.
pub fn trouver<D: Device>(d: Option<&Droits>, fs: &Engine<D>, dossier: u64, nom: &str) -> Result<Stat> {
    fs.lookup_at(dossier, &brut(d, fs, dossier, nom)?)
}
/// Clé du contenu d'un objet, `None` s'il est en clair. `temporaire` : fichier d'une vue
/// privée d'un programme, qui n'a pas de droits mais ne doit rien laisser sur la clé.
pub fn cle<D: Device>(d: Option<&Droits>, temporaire: bool, fs: &Engine<D>, id: u64) -> Result<Option<Secret>> {
    let Some(d) = d else { return Ok(None) };
    let source = if temporaire { Some(&d.cles.ephemere) } else { d.cle_de(fs, id)? };
    source.map(|s| coffre::du_contenu(s, id)).transpose()
}
/// Le même objet, avec la taille de son contenu. La clé n'est pas nécessaire.
/// `temporaire` : fichier chiffré d'une vue privée.
pub fn mesurer<D: Device>(d: Option<&Droits>, temporaire: bool, fs: &Engine<D>, st: Stat) -> Result<Stat> {
    let chiffre = temporaire || d.map(|d| d.garde(fs, st.id)).transpose()?.is_some_and(|g| g != Garde::Clair);
    Ok(if chiffre && st.kind == Kind::File { Stat { size: coffre::taille(st.size)?, ..st } } else { st })
}
/// Garde qu'une copie doit recevoir d'emblée : celle d'une donnée surprotégée l'est aussi,
/// tant que son propriétaire n'en décide pas autrement.
pub fn garde_de_copie<D: Device>(d: Option<&Droits>, fs: &Engine<D>, source: u64) -> Result<Option<Garde>> {
    Ok(match d.map(|d| d.garde(fs, source)).transpose()? {
        Some(Garde::Surprotege { coffre, racine, .. }) => Some(Garde::Surprotege { coffre, racine, copie: true }),
        _ => None,
    })
}

/// Objet au bout du chemin, chaque dossier traversé étant permis.
pub fn chercher<D: Device>(d: Option<&Droits>, fs: &Engine<D>, base: u64, chemin: &str) -> Result<Stat> {
    match d {
        None => fs.lookup_at(base, chemin),
        Some(d) => suivre(d, fs, base, &etapes(chemin)?),
    }
}
/// Vrai si l'objet attend l'accord de son propriétaire, qui est servi ici.
pub fn ferme<D: Device>(d: Option<&Droits>, fs: &Engine<D>, id: u64) -> Result<bool> {
    let Some(d) = d else { return Ok(false) };
    let a = d.suivi(fs, id)?.0;
    Ok(d.moi(&a) && matches!(d.cles.de(&a.garde), Err(Error::Invalid(FERME))))
}
/// Refuse si le compte n'a pas tous ces droits sur l'objet.
pub fn exiger<D: Device>(d: Option<&Droits>, fs: &Engine<D>, id: u64, bits: u8) -> Result<()> {
    d.map_or(Ok(()), |d| d.exiger(fs, &fs.stat_id(id)?, bits))
}
/// Crée un objet et l'attribue à son auteur.
pub fn creer<D: Device>(d: Option<&mut Droits>, fs: &mut Engine<D>, base: u64, chemin: &str, kind: Kind) -> Result<Stat> {
    creer_pour(d, fs, base, chemin, kind, None, None)
}
/// Idem, avec les droits de `modele` s'il doit prendre sa place, et la garde imposée par
/// ce qui y sera copié.
pub fn creer_pour<D: Device>(d: Option<&mut Droits>, fs: &mut Engine<D>, base: u64, chemin: &str, kind: Kind, modele: Option<u64>, garde: Option<Garde>) -> Result<Stat> {
    let Some(d) = d else { return fs.create_at(base, chemin, kind) };
    let (dossier, nom) = place(d, fs, base, chemin)?;
    let modele = match modele {
        Some(id) => {
            let ancien = fs.stat_id(id)?;
            d.exiger(fs, &ancien, ECRIRE)?;
            let a = d.acces(fs, &ancien)?.0;
            // Un contenu surprotégé ne passe pas dans un fichier qui ne l'est pas autant.
            if let Some(Garde::Surprotege { racine, .. }) = garde
                && !matches!(a.garde, Garde::Surprotege { racine: r, .. } if r == racine)
            {
                return Err(Error::Invalid(MELANGE));
            }
            Some(a)
        }
        None => None,
    };
    let nom = &brut(Some(d), fs, dossier.id, nom)?;
    let st = d.naitre(fs, dossier.id, nom, kind)?;
    let fait = match modele {
        Some(a) if d.acces(fs, &st)?.0 == a => Ok(()),
        Some(a) => d.inscrire(fs, st.id, a),
        None => match garde {
            Some(garde) => {
                let groupe = d.qui.groupes.first().copied().unwrap_or(d.qui.moi);
                let mode = if kind == Kind::Directory { 0o700 } else { 0o600 };
                d.inscrire(fs, st.id, Acces { proprietaire: d.qui.moi, groupe, mode, garde, transit: false })
            }
            None => d.adopter(fs, &st),
        },
    };
    if let Err(e) = fait {
        // Un objet sans maître ne reste pas. Si ce retrait échoue aussi, il est vide.
        let _ = fs.unlink_at(dossier.id, nom, kind);
        return Err(e);
    }
    Ok(st)
}
pub fn retirer<D: Device>(d: Option<&mut Droits>, fs: &mut Engine<D>, base: u64, chemin: &str, kind: Kind) -> Result<()> {
    let Some(d) = d else { return fs.unlink_at(base, chemin, kind) };
    let (dossier, nom) = place(d, fs, base, chemin)?;
    let nom = &brut(Some(d), fs, dossier.id, nom)?;
    let st = fs.lookup_at(dossier.id, nom)?;
    d.retirable(fs, &dossier, &st)?;
    fs.unlink_at(dossier.id, nom, kind)?;
    oublier(Some(d), st.id);
    Ok(())
}
/// Déplace un objet, qui garde ses droits.
pub fn deplacer<D: Device>(d: Option<&mut Droits>, fs: &mut Engine<D>, de: u64, ancien: &str, vers: u64, nouveau: &str) -> Result<()> {
    let Some(d) = d else { return fs.rename_at(de, ancien, vers, nouveau) };
    let (source, avant) = place(d, fs, de, ancien)?;
    let (cible, apres) = place(d, fs, vers, nouveau)?;
    let avant = &brut(Some(d), fs, source.id, avant)?;
    let apres = &brut(Some(d), fs, cible.id, apres)?;
    let st = fs.lookup_at(source.id, avant)?;
    d.retirable(fs, &source, &st)?;
    if source.id != cible.id {
        if st.kind == Kind::Directory {
            d.exiger(fs, &st, ECRIRE)?;
        }
        // Un nom pris échouera : ne rien inscrire pour lui.
        if present(fs, cible.id, apres)?.is_some() {
            return Err(Error::Exists);
        }
        let (a, propre) = d.acces(fs, &st)?;
        let mut futur = d.acces(fs, &cible)?.0;
        futur.mode &= if st.kind == Kind::File { 0o666 } else { 0o777 };
        // Un dossier chiffré ne contient rien qui le soit moins : à copier, pas à déplacer.
        if futur.garde != Garde::Clair && a.garde != futur.garde && !a.garde.surprotege() {
            return Err(Error::Invalid(MELANGE));
        }
        if !propre && a != futur {
            // Pour un dossier, l'entrée vaut aussi pour ce qu'il contient.
            d.inscrire(fs, st.id, a)?;
        }
    }
    fs.rename_at(source.id, avant, cible.id, apres)
}
/// Vérifie qu'un fichier préparé peut remplacer l'ancien dans ce dossier. Le nouveau en a
/// repris le propriétaire et les droits : c'est une écriture, pas un retrait.
pub fn remplacable<D: Device>(d: Option<&Droits>, fs: &Engine<D>, dossier: u64, ancien: &Stat) -> Result<()> {
    let Some(d) = d else { return Ok(()) };
    let dossier = fs.stat_id(dossier)?;
    d.exiger(fs, &dossier, ECRIRE | PASSER)?;
    d.exiger(fs, ancien, ECRIRE)
}
/// L'objet n'existe plus et son numéro ne revient jamais : sa place peut resservir.
pub fn oublier(d: Option<&mut Droits>, id: u64) {
    if let Some(d) = d
        && let Some(e) = d.catalogue.remove(&id)
    {
        d.libres.push(e.rang);
    }
}
