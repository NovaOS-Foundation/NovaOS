//! Changer la garde d'un fichier ou d'un dossier : le surprotéger, ou rendre une copie
//! partageable.
//!
//! Le contenu est réécrit dans un objet neuf, sous un nom provisoire du même dossier, puis
//! les deux échangent leurs noms en une seule écriture. L'entrée du neuf porte la marque
//! `transit` du début à la fin : après une coupure, l'ouverture du volume retire celui des
//! deux qui a perdu, sans avoir besoin d'aucune clé.
use super::{
    coffre,
    droits::{self, Acces, Droits, Garde},
};
use alloc::{format, string::String, vec::Vec};
use novafs::{Device, Engine, Error, Kind, Result, Stat, View};

/// Objets traités ou octets copiés avant de rendre la main.
const PAS_OBJETS: usize = 8;
const PAS_OCTETS: usize = 64 * 1024;

fn provisoire(neuf: u64) -> String {
    format!("{}{neuf:016x}", droits::TRANSIT)
}

enum Travail {
    Fichier { de: u64, vers: u64, fait: u64 },
    Dossier { de: u64, vers: u64, apres: Option<String> },
}

pub struct Conversion {
    dossier: u64,
    /// Nom de l'ancien, tel qu'il est sur la clé.
    brut: String,
    ancien: Stat,
    neuf: u64,
    pile: Vec<Travail>,
    /// Les noms sont échangés : il ne reste qu'à retirer l'ancien.
    echange: bool,
    /// À refermer à la fin : la clé n'a servi qu'à cette conversion.
    refermer: Option<u64>,
}

/// Retire un objet et ce qu'il contient, sans rien lire de son contenu. Rend faux tant
/// qu'il en reste après `budget` retraits.
fn vider<D: Device>(d: &mut Droits, fs: &mut Engine<D>, dossier: u64, brut: &str, budget: &mut usize) -> Result<bool> {
    let st = fs.lookup_at(dossier, brut)?;
    let mut pile = Vec::from([(dossier, String::from(brut), st)]);
    while let Some((parent, nom, st)) = pile.last() {
        if st.kind == Kind::Directory
            && let Some(suivant) = fs.inspect_dir(st.id, None, 1)?.pop()
        {
            let enfant = fs.lookup_at(st.id, &suivant)?;
            pile.push((st.id, suivant, enfant));
            continue;
        }
        if *budget == 0 {
            return Ok(false);
        }
        *budget -= 1;
        fs.unlink_at(*parent, nom, st.kind)?;
        droits::oublier(Some(d), st.id);
        pile.pop();
    }
    Ok(true)
}

impl Droits {
    /// Ce qu'il faut savoir d'un objet pour changer sa garde : son dossier, son nom gardé
    /// et sa garde. Il doit être à celui qui le demande, et pouvoir être remplacé.
    pub fn convertible<D: Device>(&self, fs: &Engine<D>, st: &Stat) -> Result<(u64, String, Garde)> {
        let (dossier, brut) = if st.id == fs.root_id() { return Err(Error::ReadOnly) } else { fs.parent_name(st.id)? };
        let a = self.acces(fs, st)?.0;
        let parent = fs.stat_id(dossier)?;
        self.exiger(fs, &parent, droits::ECRIRE | droits::PASSER)?;
        self.retirable(fs, &parent, st)?;
        if self.moi(&a) { Ok((dossier, brut, a.garde)) } else { Err(Error::ReadOnly) }
    }
    /// Commence à réécrire `ancien` sous la garde `garde`.
    pub fn convertir<D: Device>(&mut self, fs: &mut Engine<D>, ancien: Stat, garde: Garde, refermer: Option<u64>) -> Result<Conversion> {
        let (dossier, brut, _) = self.convertible(fs, &ancien)?;
        self.exiger(fs, &ancien, if ancien.kind == Kind::Directory { 7 } else { droits::LIRE | droits::ECRIRE })?;
        // L'entrée avant l'objet, dont le numéro est déjà connu : jamais d'objet neuf sans
        // la marque qui permet de le retirer.
        let neuf = fs.manifest().next_oid;
        let a = self.acces(fs, &ancien)?.0;
        self.inscrire(fs, neuf, Acces { garde, transit: true, ..a })?;
        if fs.create_at(dossier, &provisoire(neuf), ancien.kind)?.id != neuf {
            return Err(Error::Corrupt("numéro d'objet"));
        }
        let mut pile = Vec::new();
        pile.push(match ancien.kind {
            Kind::File => Travail::Fichier { de: ancien.id, vers: neuf, fait: 0 },
            Kind::Directory => Travail::Dossier { de: ancien.id, vers: neuf, apres: None },
        });
        Ok(Conversion { dossier, brut, ancien, neuf, pile, echange: false, refermer })
    }

    /// Fin des remplacements coupés. Ne lit que des noms provisoires, jamais chiffrés.
    pub(super) fn reprendre<D: Device>(&mut self, fs: &mut Engine<D>) -> Result<()> {
        for neuf in self.en_transit() {
            let (dossier, brut) = fs.parent_name(neuf)?;
            let nom = provisoire(neuf);
            // Encore provisoire : l'échange n'a pas eu lieu, l'ancien est intact.
            let perdant = match fs.lookup_at(dossier, &nom) {
                Ok(st) => st.id,
                Err(Error::NotFound) => 0,
                Err(e) => return Err(e),
            };
            if perdant != 0 {
                vider(self, fs, dossier, &nom, &mut { usize::MAX })?;
            }
            if perdant != neuf && brut != nom {
                let a = self.acces_propre(neuf)?;
                self.inscrire(fs, neuf, Acces { transit: false, ..a })?;
            }
        }
        Ok(())
    }
}

impl Conversion {
    /// Un pas. Vrai quand tout est fini.
    pub fn avancer<D: Device>(&mut self, d: &mut Droits, fs: &mut Engine<D>) -> Result<bool> {
        let (mut objets, mut octets) = (PAS_OBJETS, PAS_OCTETS);
        while objets != 0 && octets != 0 {
            match self.pile.last_mut() {
                Some(Travail::Fichier { de, vers, fait }) => {
                    let (source, cible) = (droits::cle(Some(d), false, fs, *de)?, droits::cle(Some(d), false, fs, *vers)?);
                    let b = coffre::lire(fs, source.as_ref(), *de, *fait, PAS_OCTETS / 2, false)?;
                    if b.is_empty() {
                        let (de, vers) = (*de, *vers);
                        self.pile.pop();
                        dater(fs, de, vers)?;
                        objets -= 1;
                        continue;
                    }
                    coffre::ecrire(fs, cible.as_ref(), d.cles.alea, *vers, *fait, &b)?;
                    *fait += b.len() as u64;
                    octets = octets.saturating_sub(b.len());
                }
                Some(Travail::Dossier { de, vers, apres }) => {
                    let (de, vers) = (*de, *vers);
                    let Some(brut) = fs.inspect_dir(de, apres.as_deref(), 1)?.pop() else {
                        self.pile.pop();
                        dater(fs, de, vers)?;
                        continue;
                    };
                    *apres = Some(brut.clone());
                    let st = fs.lookup_at(de, &brut)?;
                    let a = d.acces(fs, &st)?.0;
                    // Tout l'arbre doit être au même propriétaire, et gardé d'une seule façon.
                    if !d.moi(&a) {
                        return Err(Error::ReadOnly);
                    }
                    if a.garde != d.garde(fs, de)? {
                        return Err(Error::Invalid(droits::MELANGE));
                    }
                    let nom = droits::nom(Some(d), fs, de, brut)?;
                    let neuf = fs.create_at(vers, &droits::brut(Some(d), fs, vers, &nom)?, st.kind)?.id;
                    if let Ok(propre) = d.acces_propre(st.id) {
                        let garde = d.garde(fs, vers)?;
                        d.inscrire(fs, neuf, Acces { garde, transit: false, ..propre })?;
                    }
                    self.pile.push(match st.kind {
                        Kind::File => Travail::Fichier { de: st.id, vers: neuf, fait: 0 },
                        Kind::Directory => Travail::Dossier { de: st.id, vers: neuf, apres: None },
                    });
                    objets -= 1;
                }
                None if !self.echange => {
                    if fs.lookup_at(self.dossier, &self.brut)?.id != self.ancien.id {
                        return Err(Error::Busy);
                    }
                    fs.exchange(self.dossier, &self.brut, &provisoire(self.neuf))?;
                    self.echange = true;
                }
                None => {
                    if !vider(d, fs, self.dossier, &provisoire(self.neuf), &mut objets)? {
                        return Ok(false);
                    }
                    let a = d.acces_propre(self.neuf)?;
                    d.inscrire(fs, self.neuf, Acces { transit: false, ..a })?;
                    // Rendre tout de suite les blocs de l'ancien.
                    while fs.collection_pending()? {
                        fs.collect()?;
                    }
                    self.finir(d);
                    return Ok(true);
                }
            }
        }
        Ok(false)
    }
    fn finir(&mut self, d: &mut Droits) {
        if let Some(racine) = self.refermer.take() {
            d.refermer(racine);
        }
    }
    /// Abandon avant l'échange : l'ancien n'a pas bougé. Après, il n'y a qu'à finir.
    pub fn abandonner<D: Device>(mut self, d: &mut Droits, fs: &mut Engine<D>) -> Result<()> {
        self.finir(d);
        if self.echange {
            return d.reprendre(fs);
        }
        vider(d, fs, self.dossier, &provisoire(self.neuf), &mut { usize::MAX }).map(|_| ())
    }
}

/// Le contenu n'a pas changé : sa date non plus.
fn dater<D: Device>(fs: &mut Engine<D>, de: u64, vers: u64) -> Result<()> {
    let t = fs.times_id(de)?;
    fs.set_times_id(vers, Some(t.atime), Some(t.mtime))
}
