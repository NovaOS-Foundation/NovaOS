//! Demandes de la session pour ouvrir ou changer une donnée surprotégée (`SEAL`).
//!
//! Ce service dit au noyau de quel objet il s'agit. Le service des comptes le montre et
//! demande le mot de passe, puis la clé revient par le noyau : la session n'a que l'accord
//! à attendre, et ne peut ni choisir ce qui est affiché, ni voir la clé.
use super::{droits::Garde, protection::Conversion, *};
use zeroize::Zeroize;

#[allow(dead_code)]
#[path = "../../novaauth/service-comptes/fil.rs"]
pub(super) mod fil;
#[allow(dead_code)]
#[path = "../../../abi/block.rs"]
mod block;
#[allow(dead_code)]
#[path = "../../../abi/terminal.rs"]
mod terminal;

pub(super) struct Demande {
    action: u8,
    programme: u8,
    objet: novafs::Stat,
    racine: u64,
}
#[derive(Default)]
pub(super) struct Etat {
    portail: u64,
    /// Dernier programme accordé.
    programme: u8,
    verrous: u64,
    demande: Option<Demande>,
    conversion: Option<Conversion>,
}

/// Rang de vi dans `terminal::PROGRAMS`.
const VI: u8 = 14;
const _: () = assert!(matches!(terminal::PROGRAMS[VI as usize].as_bytes(), b"vi"));

pub(super) fn alea(b: &mut [u8]) -> novafs::Result<()> {
    if rt::call(rt::RANDOM_FILL, b.as_mut_ptr() as u64, b.len() as u64, 0).status == rt::OK { Ok(()) } else { Err(Error::Unavailable) }
}

/// Clés remises par le noyau au lancement.
pub(super) fn cles() -> novafs::Result<droits::Cles> {
    let mot = |i| rt::identite(fil::C_FICHIERS - 32 + i);
    let mut cle = [0; 32];
    cle.chunks_exact_mut(8).enumerate().for_each(|(i, o)| o.copy_from_slice(&mot(i).to_le_bytes()));
    if cle == [0; 32] && mot(4) == fil::VEILLE {
        return droits::Cles::sans(alea);
    }
    let reste = mot(4).to_le_bytes();
    if cle == [0; 32] || reste[4] > 1 || reste[5..] != [0; 3] {
        return Err(Error::ReadOnly);
    }
    let r = droits::Cles::neuves(cle, u32::from_le_bytes(reste[..4].try_into().unwrap()), reste[4] == 1, alea);
    cle.zeroize();
    r
}

impl Etat {
    pub fn ouvrir(&mut self) -> rt::Result<()> {
        self.portail = rt::identite(fil::C_FICHIERS - 32 + 5);
        Ok(())
    }
    pub(super) fn appel(&self, op: u32, detail: u32, adresse: u64) -> rt::Result<u64> {
        rt::value(rt::call(block::PORTAL, self.portail, u64::from(op) << 32 | u64::from(detail), adresse))
    }
}

impl Session<'_, '_> {
    /// Avant chaque demande : ce qui est surprotégé se referme après un verrou de l'écran ou
    /// la fin du programme accordé. `op` : demande de nsh lui-même, qui n'a pas d'accord. Il
    /// ne peut que préparer le lancement, sauf pour vi, dont il lit et écrit le texte.
    pub(super) fn surveiller(&mut self, op: Option<u8>) {
        if let Some(d) = self.droits.as_mut() {
            if d.ouverts() {
                let vus = self.scellement.appel(fil::F_VERROUS, 0, 0);
                if vus != Ok(self.scellement.verrous) {
                    d.tout_refermer();
                }
            }
            d.cles.admises = op.is_none_or(|op| {
                self.scellement.programme == VI
                    || matches!(op, w::STAGE | w::DELEGATE | w::DIR_OPEN | w::DIR_CLOSE | w::LOOKUP_AT | w::SEAL)
            });
        }
    }

    pub(super) fn sceller(&mut self, c: &mut Client, peer: Option<&Client>, q: &Frame, a: &mut Frame) -> rt::Result<()> {
        // Un programme lancé par nsh n'a que ses propres vues.
        if c.scoped || c.private_root.is_some() || c.rights & w::DIR_ALL != w::DIR_ALL {
            return Err(rt::DENIED);
        }
        if self.pending.is_some() {
            return Err(w::BUSY);
        }
        shape(w::word(q, 16) == 0 && w::word(q, 32) == 0 && (q[2] == w::SEAL_OPEN || w::word(q, 24) == 0))?;
        let fs = self.fs.as_mut().ok_or(rt::CLOSED)?;
        let d = self.droits.as_mut().ok_or(w::UNSUPPORTED)?;
        let n = w::length(q);
        let action = match q[2] {
            w::SEAL_PROTECT => fil::A_PROTEGER,
            w::SEAL_OPEN => fil::A_OUVRIR,
            w::SEAL_SHARE => fil::A_PARTAGER,
            w::SEAL_COMMIT => {
                shape(n == 0)?;
                let encore = self.scellement.executer(d, fs).map_err(namespace::error)?;
                w::set(a, 32, encore.into());
                return Ok(());
            }
            w::SEAL_CANCEL => {
                shape(n == 0)?;
                self.scellement.demande = None;
                d.tout_refermer();
                return match self.scellement.conversion.take() {
                    Some(k) => k.abandonner(d, fs).map_err(namespace::error),
                    None => Ok(()),
                };
            }
            _ => return Err(rt::BAD_ARGUMENT),
        };
        if self.scellement.conversion.is_some() {
            return Err(w::BUSY);
        }
        self.scellement.demande = None;
        let programme = u8::try_from(w::word(q, 24)).ok().filter(|p| terminal::PROGRAMS.get(usize::from(*p)).is_some_and(|n| !n.is_empty()));
        let programme = if action == fil::A_OUVRIR { programme.ok_or(rt::BAD_ARGUMENT)? } else { 0 };
        let nom = c.take_path(0, &q[w::PAYLOAD..w::PAYLOAD + n])?;
        let (base, chemin) = match nom.strip_prefix('/') {
            Some(r) => (fs.root_id(), if r.is_empty() { "." } else { r }),
            None => (c.cwd.0, nom.as_str()),
        };
        let mut chemin = chemin;
        let objet = loop {
            match droits::chercher(Some(d), fs, base, chemin) {
                // Le nom est dans un dossier surprotégé et fermé : c'est lui qu'il faut ouvrir.
                Err(Error::Invalid(droits::FERME)) if action == fil::A_OUVRIR => {
                    chemin = chemin.rsplit_once('/').ok_or(w::SEALED)?.0;
                }
                r => break r.map_err(namespace::error)?,
            }
        };
        let racine = match action {
            fil::A_OUVRIR => {
                let (acces, _) = d.acces(fs, &objet).map_err(namespace::error)?;
                let Garde::Surprotege { racine, coffre, .. } = acces.garde else { return Err(w::UNPROTECTED) };
                if !d.moi(&acces) {
                    return Err(rt::DENIED);
                }
                if coffre != d.cles.coffre {
                    return Err(w::LOST);
                }
                racine
            }
            _ => {
                let (dossier, _, garde) = d.convertible(fs, &objet).map_err(namespace::error)?;
                let parent = d.garde(fs, dossier).map_err(namespace::error)?;
                // Rien d'ouvert dans l'arbre : son contenu va changer d'objets.
                for v in [Some(&*c), peer].into_iter().flatten().filter(|v| v.mounted && !v.closed) {
                    for id in v.handles.iter().map(|h| h.id).chain([v.cwd.0]) {
                        if contient(fs, objet.id, id).map_err(namespace::error)? {
                            return Err(w::BUSY);
                        }
                    }
                }
                match (action, garde) {
                    (fil::A_PROTEGER, Garde::Surprotege { .. }) => return Err(w::EXISTS),
                    (fil::A_PROTEGER, _) => {
                        let mut b = [0; 8];
                        alea(&mut b).map_err(error)?;
                        u64::from_le_bytes(b) | 1
                    }
                    (_, Garde::Surprotege { racine, copie: true, .. }) if !parent.surprotege() => racine,
                    (_, Garde::Surprotege { .. }) => return Err(w::ORIGINAL),
                    _ => return Err(w::UNPROTECTED),
                }
            }
        };
        let mut b = Vec::from([action, programme, 0, 0, 0, 0, 0, 0]);
        b.extend_from_slice(&racine.to_le_bytes());
        b.extend_from_slice(chemin_affiche(d, fs, objet.id).map_err(namespace::error)?.as_bytes());
        // La fin d'un très long chemin est la plus parlante.
        while b.len() > fil::DEMANDE_MAX {
            b.remove(fil::DEMANDE_TETE);
            while b[fil::DEMANDE_TETE] & 0xc0 == 0x80 {
                b.remove(fil::DEMANDE_TETE);
            }
        }
        let accorde = self.scellement.appel(fil::F_DEMANDER, b.len() as u32, b.as_ptr() as u64)?;
        self.scellement.demande = Some(Demande { action, programme, objet, racine });
        w::set(a, 32, u64::from(accorde == 0));
        Ok(())
    }
}

impl Etat {
    /// Vrai : redemander la suite.
    fn executer<D: Device>(&mut self, d: &mut droits::Droits, fs: &mut Engine<D>) -> novafs::Result<bool> {
        if self.conversion.is_none() {
            let q = self.demande.take().ok_or(Error::ReadOnly)?;
            // Relevé avant la clé : un verrou entre les deux la refermera.
            let verrous = self.appel(fil::F_VERROUS, 0, 0).map_err(|_| Error::ReadOnly)?;
            if verrous != self.verrous {
                d.tout_refermer();
                self.verrous = verrous;
            }
            let mut b = [0u8; fil::ACCORD];
            self.appel(fil::F_PRENDRE, 0, b.as_mut_ptr() as u64).map_err(|_| Error::ReadOnly)?;
            let pour = b[..8] == q.racine.to_le_bytes();
            if pour {
                d.deverrouiller(q.racine, b[8..].try_into().unwrap());
            }
            b.zeroize();
            if !pour {
                return Err(Error::ReadOnly);
            }
            if q.action == fil::A_OUVRIR {
                self.programme = q.programme;
                return Ok(false);
            }
            let ici = fs.stat_id(q.objet.id).and_then(|st| if st.revision == q.objet.revision { Ok(st) } else { Err(Error::Busy) });
            let debut = ici.and_then(|st| {
                let garde = if q.action == fil::A_PROTEGER {
                    Garde::Surprotege { coffre: d.cles.coffre, racine: q.racine, copie: false }
                } else {
                    let dossier = fs.parent_name(st.id)?.0;
                    d.garde(fs, dossier)?
                };
                d.convertir(fs, st, garde, Some(q.racine))
            });
            match debut {
                Ok(k) => self.conversion = Some(k),
                Err(e) => {
                    d.refermer(q.racine);
                    return Err(e);
                }
            }
        }
        let fini = self.conversion.as_mut().unwrap().avancer(d, fs);
        if let Ok(false) = fini {
            return Ok(true);
        }
        let k = self.conversion.take().unwrap();
        fini.map(|_| false).or_else(|e| k.abandonner(d, fs).and(Err(e)))
    }
}

fn contient<D: Device>(fs: &Engine<D>, arbre: u64, mut id: u64) -> novafs::Result<bool> {
    while id != fs.root_id() {
        if id == arbre {
            return Ok(true);
        }
        id = fs.parent_name(id)?.0;
    }
    Ok(false)
}
fn chemin_affiche<D: Device>(d: &droits::Droits, fs: &Engine<D>, mut id: u64) -> novafs::Result<String> {
    let mut noms = Vec::new();
    while id != fs.root_id() {
        let (parent, brut) = fs.parent_name(id)?;
        noms.push(droits::nom(Some(d), fs, parent, brut)?);
        id = parent;
    }
    let mut t = String::new();
    noms.iter().rev().for_each(|n| {
        t.push('/');
        // Un nom ne peut pas dessiner autre chose dans la question du noyau.
        t.extend(n.chars().map(|c| if c.is_control() || matches!(c, '\u{061c}' | '\u{200b}'..='\u{200f}' | '\u{2028}'..='\u{202e}' | '\u{2066}'..='\u{2069}' | '\u{feff}') { '?' } else { c }));
    });
    Ok(t)
}
