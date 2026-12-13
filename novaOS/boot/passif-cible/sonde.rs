// SPDX-License-Identifier: MIT
//! Questions D et M, avant ExitBootServices. Aucune opération d'admission.
#![no_std]
use core::fmt::{self, Write};

pub type R<T> = Result<T, Erreur>;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Erreur(pub &'static str, pub usize);
fn exiger(ok: bool, nom: &'static str, v: u32) -> R<()> {
    if ok {
        Ok(())
    } else {
        Err(Erreur(nom, v as usize))
    }
}

// Segment zéro uniquement. Ordre des quatre emplacements recherchés.
// Les autres fonctions ne sont jamais lues en configuration.
pub const BDF: [u16; 4] = [0xf8, 0xfe, 0xe3, 0x300];
pub const LPC: usize = 0;
pub const TGP: usize = 1;
pub const PONT: usize = 2;
pub const ALX: usize = 3;
#[derive(Clone, Copy, Default, PartialEq, Eq)]
pub struct Rattachement {
    pub lignes: u64,
    pub total: u64,
    unique: Option<(usize, usize)>,
}
impl fmt::Debug for Rattachement {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("Rattachement")
            .field("lignes", &self.lignes)
            .field("total", &self.total)
            .field("unique", &self.unique.is_some())
            .finish()
    }
}
impl Rattachement {
    // Conserver les identités pour la comparaison locale du seul cas unique.
    // Ne jamais afficher les handles. Zéro et plusieurs restent indéterminés.
    pub fn ajouter(
        &mut self,
        cible: usize,
        enfant: usize,
        attr: u32,
        n: u32,
        racine: usize,
        agent: usize,
    ) -> R<()> {
        if enfant != cible || attr & 8 == 0 {
            return Ok(());
        }
        exiger(
            attr == 8 && n != 0 && racine != 0 && agent != 0,
            "RACINE",
            attr,
        )?;
        self.lignes = self.lignes.checked_add(1).ok_or(Erreur("LIGNES", 0))?;
        self.total = self
            .total
            .checked_add(n as u64)
            .ok_or(Erreur("COMPTE", 0))?;
        self.unique = (self.lignes == 1).then_some((racine, agent));
        Ok(())
    }
}
#[derive(Clone, Copy, Default, Debug, PartialEq, Eq)]
pub struct Ouverts {
    pub racine: Rattachement,
    pub total: u64,
    pub pilote: u64,
    pub enfant: u64,
}
impl Ouverts {
    pub fn ajouter(&mut self, attr: u32, n: u32) -> R<()> {
        exiger(
            n != 0 && matches!(attr, 1 | 2 | 4 | 8 | 16),
            "OUVERTURE/EXCLUSIF",
            attr,
        )?;
        let ajouter = |x: &mut u64| -> R<()> {
            *x = x.checked_add(n as u64).ok_or(Erreur("COMPTE", 0))?;
            Ok(())
        };
        ajouter(&mut self.total)?;
        match attr {
            8 => ajouter(&mut self.enfant),
            16 => ajouter(&mut self.pilote),
            _ => Ok(()),
        }
    }
}

pub trait Bus {
    // Identités éphémères, non imprimées. Zéro signifie absent.
    fn trouver(&mut self) -> R<[usize; 4]>;
    fn lire(&mut self, place: usize, offset: u8) -> R<u32>;
    fn ouverts(&mut self, place: usize) -> R<Ouverts>;
    fn racine(&mut self, place: usize) -> R<Rattachement>;
}

pub fn ranger(v: &mut [usize; 4], h: usize, [s, b, d, f]: [usize; 4]) -> R<()> {
    if h == 0 || s > 65535 || b > 255 || d > 31 || f > 7 {
        return Err(Erreur("LOCALISATION", 0));
    }
    if s == 0 {
        let id = ((b << 8) | (d << 3) | f) as u16;
        if let Some(i) = BDF.iter().position(|&x| x == id) {
            if v[i] != 0 || v.contains(&h) {
                return Err(Erreur("DOUBLON", id as usize));
            }
            v[i] = h;
        }
    }
    Ok(())
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Dossier {
    D { lgmr: u32 },
    M { pont: u32, table: u32, pba: u32 },
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Photo {
    pub dossier: Dossier,
    pub commande: u32,
    pub ouverts: Ouverts,
}

fn mot(b: &mut impl Bus, p: usize, o: u8) -> R<u32> {
    let v = b.lire(p, o)?;
    exiger(
        v != u32::MAX,
        "ABSENT FFFF",
        ((BDF[p] as u32) << 8) | o as u32,
    )?;
    Ok(v)
}
fn egal(b: &mut impl Bus, p: usize, o: u8, masque: u32, val: u32) -> R<()> {
    let v = mot(b, p, o)?;
    if v & masque == val {
        Ok(())
    } else {
        Err(Erreur(
            "PROFIL BDF+OCTET",
            ((BDF[p] as usize) << 8) | o as usize,
        ))
    }
}
fn present(h: &[usize; 4], p: usize) -> R<()> {
    exiger(h[p] != 0, "BDF ABSENT", BDF[p] as u32)
}
#[derive(Clone, Copy, PartialEq, Eq)]
struct Contexte {
    h: [usize; 4],
    d: bool,
    pont: u32,
    commande: u32,
    ouverts: Ouverts,
    lpc: Ouverts,
    parent: Ouverts,
}

fn contexte(b: &mut impl Bus) -> R<Contexte> {
    let h = &b.trouver()?;
    present(h, LPC)?;
    let acces_lpc = b.ouverts(LPC)?;
    let lpc = mot(b, LPC, 0)?;
    let d = match lpc {
        0xa0828086 => true,
        0xa14e8086 => false,
        _ => return Err(Erreur("LPC INCONNU", lpc as usize)),
    };
    egal(b, LPC, 8, !0, if d { 0x06010020 } else { 0x06010031 })?;
    egal(b, LPC, 12, 0xff0000, 0x800000)?;
    let p = if d { TGP } else { ALX };
    present(h, p)?;
    let mut pont = 0;
    let mut parent = Ouverts::default();
    if !d {
        present(h, PONT)?;
        parent = b.ouverts(PONT)?;
        egal(b, PONT, 0, !0, 0xa1138086)?;
        egal(b, PONT, 8, !0, 0x060400f1)?;
        egal(b, PONT, 12, 0xff0000, 0x810000)?;
        egal(b, PONT, 0x18, 0xffffff, 0x030300)?;
        egal(b, PONT, 0x20, !0, 0xdf10df10)?;
    }
    let mut ouverts = b.ouverts(p)?;
    ouverts.racine = b.racine(p)?;
    egal(b, p, 0, !0, if d { 0x15fc8086 } else { 0xe0a11969 })?;
    egal(b, p, 8, !0, if d { 0x02000020 } else { 0x02000010 })?;
    egal(b, p, 12, 0xff0000, 0)?;
    let commande = mot(b, p, 4)?;
    exiger(commande & 0x100000 != 0, "CAP ABSENTE", commande)?;
    egal(b, p, 0x10, !0, if d { 0x84400000 } else { 0xdf100004 })?;
    if !d {
        egal(b, p, 0x14, !0, 0)?;
        // Chaîne exacte déjà observée. Ne jamais suivre un pointeur arbitraire.
        // PM v3 -> PCIe v1 -> MSI désactivée -> MSI-X 16 désactivée.
        for (o, m, v) in [
            (0x34, 255, 0x40),
            (0x40, 0x7ffff, 0x35801),
            (0x58, !0, 0x1c010),
            (0xc0, !0, 0x0188d805),
            (0xd8, !0, 0x000f0011),
        ] {
            egal(b, p, o, m, v)?;
        }
        pont = mot(b, PONT, 0x3c)?;
        exiger(pont & (1 << 22) == 0, "PONT RESET", pont)?;
    }
    Ok(Contexte {
        h: *h,
        d,
        pont,
        commande,
        ouverts,
        lpc: acces_lpc,
        parent,
    })
}

fn cible(b: &mut impl Bus, c: Contexte) -> R<Dossier> {
    if c.d {
        Ok(Dossier::D {
            lgmr: mot(b, LPC, 0x98)?,
        })
    } else {
        Ok(Dossier::M {
            pont: c.pont,
            table: mot(b, ALX, 0xdc)?,
            pba: mot(b, ALX, 0xe0)?,
        })
    }
}
pub fn observer(b: &mut impl Bus) -> R<Photo> {
    // Trois contrôles de contexte encadrent les deux lectures spéciales.
    // Une variation entre échantillons peut rester invisible.
    let c = contexte(b)?;
    let dossier = cible(b, c)?;
    if contexte(b)? != c {
        return Err(Erreur("CONTEXTE CHANGE", 1));
    }
    if cible(b, c)? != dossier {
        return Err(Erreur("MOTS DIFFERENTS", 2));
    }
    if contexte(b)? != c {
        return Err(Erreur("CONTEXTE CHANGE", 2));
    }
    // Seuls les comptes passent la borne du relevé. La comparaison
    // de la racine et de son agent est terminée dans les trois contextes.
    let mut ouverts = c.ouverts;
    ouverts.racine.unique = None;
    Ok(Photo {
        dossier,
        commande: c.commande,
        ouverts,
    })
}
pub fn espi(v: u32) -> &'static str {
    if v & 0xfffe != 0 {
        "INCONNU RESERVE"
    } else if v & 1 == 0 {
        "LGMR INACTIF"
    } else if matches!(v, 0x84400001 | 0x84410001) {
        "VETO RECOUVREMENT"
    } else {
        "LGMR HORS BAR"
    }
}
pub fn zones(t: u32, p: u32) -> &'static str {
    // BAR0 historique de 256 Kio seulement. Intervalles semi-ouverts.
    if (t | p) & 7 != 0 {
        return "INCONNU BIR";
    }
    let (t, p) = (u64::from(t), u64::from(p));
    if t + 256 > 0x40000 || p + 8 > 0x40000 {
        return "VETO HORS BAR";
    }
    if t < p + 8 && p < t + 256 {
        return "VETO TABLE/PBA";
    }
    if (t < 0x2000 && t + 256 > 0x1000) || (p < 0x2000 && p + 8 > 0x1000) {
        "VETO PAGE +1000"
    } else {
        "HORS PAGE +1000"
    }
}
pub fn afficher(w: &mut impl Write, r: R<Photo>) -> fmt::Result {
    writeln!(w, "A8 FERME / AUCUNE ADMISSION")?;
    match r {
        Err(Erreur(s, v)) => writeln!(w, "STOP {s} {v:X}")?,
        Ok(Photo {
            dossier,
            commande,
            ouverts: o,
        }) => {
            match dossier {
                Dossier::D { lgmr } => {
                    writeln!(w, "D TGP 00:1F.6 15FC/20 BAR 84400000")?;
                    writeln!(w, "00:1F.0 A082/20 LGMR[98]={lgmr:08X}")?;
                    writeln!(w, "{}", espi(lgmr))?;
                }
                Dossier::M { pont, table, pba } => {
                    writeln!(w, "M ALX 03:00.0 E0A1/10 BAR DF100000")?;
                    writeln!(w, "00:1C.3 A113/F1 [3C]={pont:08X}")?;
                    writeln!(w, "MSIX D8=000F0011 DC={table:08X} E0={pba:08X}")?;
                    writeln!(w, "{}", zones(table, pba))?;
                }
            }
            writeln!(w, "NIC[04]={commande:08X}")?;
            writeln!(w, "PCI_IO OUVERTURES {}", o.total)?;
            writeln!(w, "DRIVER {} ENFANT {}", o.pilote, o.enfant)?;
            writeln!(
                w,
                "ROOT->NIC LIGNES {} OUVERTURES {}",
                o.racine.lignes, o.racine.total
            )?;
            writeln!(w, "2 LECTURES / GEOMETRIE HISTORIQUE")?;
        }
    }
    writeln!(w, "FIN P25-1 / PHOTO")
}

#[cfg(test)]
extern crate self as novapassif;
#[cfg(test)]
extern crate std;
#[cfg(test)]
#[path = "tests/lectures.rs"]
mod essais;
#[cfg(test)]
mod fixture;
