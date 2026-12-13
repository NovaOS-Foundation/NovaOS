// SPDX-License-Identifier: MIT
use super::*;
use fixture::Modele;
use std::{string::String, vec::Vec};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Appel {
    Racine(usize),
    Liste,
    Info(usize),
    Mot(usize, u8),
}
use Appel::*;
struct Banc {
    m: Modele,
    journal: Vec<Appel>,
    defaut: Option<(usize, Option<u32>)>,
}
impl Banc {
    fn neuf(d: bool) -> Self {
        Self {
            m: if d {
                Modele(true, 0x84410001, 0)
            } else {
                Modele(false, 0x2000, 0x2100)
            },
            journal: Vec::new(),
            defaut: None,
        }
    }
    fn passer(&mut self, a: Appel) -> R<Option<u32>> {
        self.journal.push(a);
        match self.defaut {
            Some((n, x)) if n == self.journal.len() => {
                x.map(Some).ok_or(Erreur("REFUS INJECTE", n))
            }
            _ => Ok(None),
        }
    }
}
impl Bus for Banc {
    fn trouver(&mut self) -> R<[usize; 4]> {
        let mut h = self.m.trouver()?;
        if let Some(x) = self.passer(Liste)? {
            h[LPC] = x as usize
        }
        Ok(h)
    }
    fn racine(&mut self, i: usize) -> R<Rattachement> {
        let mut r = Rattachement::default();
        r.ajouter(1, 1, 8, 1, 5, self.passer(Racine(i))?.unwrap_or(6) as usize)?;
        Ok(r)
    }
    fn ouverts(&mut self, i: usize) -> R<Ouverts> {
        let mut x = self.m.ouverts(i)?;
        if let Some(n) = self.passer(Info(i))? {
            x.total = n as u64
        }
        Ok(x)
    }
    fn lire(&mut self, i: usize, o: u8) -> R<u32> {
        self.passer(Mot(i, o))?
            .map_or_else(|| self.m.lire(i, o), Ok)
    }
}
fn ordre(d: bool) -> Vec<Appel> {
    let mut v = Vec::new();
    for tour in 0..3 {
        v.extend([Liste, Info(LPC), Mot(LPC, 0), Mot(LPC, 8), Mot(LPC, 12)]);
        if !d {
            v.push(Info(PONT));
            v.extend([0, 8, 12, 24, 32].map(|o| Mot(PONT, o)));
        }
        let p = if d { TGP } else { ALX };
        v.push(Info(p));
        v.push(Racine(p));
        v.extend([0, 8, 12, 4, 16].map(|o| Mot(p, o)));
        if !d {
            v.extend([20, 52, 64, 88, 192, 216].map(|o| Mot(ALX, o)));
            v.push(Mot(PONT, 60));
        }
        if tour < 2 {
            if d {
                v.push(Mot(LPC, 152))
            } else {
                v.extend([Mot(ALX, 220), Mot(ALX, 224)])
            }
        }
    }
    v
}
#[test]
fn deux_listes_fermees() {
    for d in [true, false] {
        let mut b = Banc::neuf(d);
        let mut s = String::new();
        afficher(&mut s, observer(&mut b)).unwrap();
        assert_eq!(b.journal, ordre(d));
        assert!(s.contains(if d {
            "VETO RECOUVREMENT"
        } else {
            "HORS PAGE +1000"
        }));
        assert!(s.contains("AUCUNE ADMISSION") && s.ends_with("FIN P25-1 / PHOTO\n"));
        assert!(s.lines().count() < 18 && s.lines().all(|l| l.len() < 78));
    }
}
#[test]
fn chaque_erreur_interrompt_sans_resultat() {
    for d in [true, false] {
        let plan = ordre(d);
        for n in 1..=plan.len() {
            let mut b = Banc::neuf(d);
            b.defaut = Some((n, None));
            let mut s = String::new();
            afficher(&mut s, observer(&mut b)).unwrap();
            assert_eq!(b.journal, &plan[..n]);
            assert!(s.contains("STOP REFUS INJECTE") && !s.contains("2 LECTURES"));
        }
    }
}
#[test]
fn variations_et_absences() {
    for d in [true, false] {
        for (i, &appel) in ordre(d).iter().enumerate() {
            let v = match appel {
                Liste => {
                    if i == 0 {
                        0
                    } else {
                        99
                    }
                }
                Info(_) | Racine(_) => 77,
                Mot(LPC, 152) => 1,
                Mot(ALX, 220 | 224) => 0x3000,
                Mot(_, 4) => 0x100407,
                Mot(PONT, 60) => 4,
                Mot(..) => u32::MAX,
            };
            let mut b = Banc::neuf(d);
            b.defaut = Some((i + 1, Some(v)));
            assert!(observer(&mut b).is_err(), "{i} {appel:?}");
        }
    }
}
#[test]
fn pas_de_lecture_speciale_sur_mauvais_profil() {
    for (d, a, v) in [
        (true, Mot(LPC, 0), 0xa0838086),
        (true, Mot(TGP, 8), 0x02000021),
        (true, Mot(TGP, 16), 0x84420000),
        (false, Mot(PONT, 24), 0x040400),
        (false, Mot(PONT, 60), 1 << 22),
        (false, Mot(ALX, 20), 1),
        (false, Mot(ALX, 52), 0xd8),
        (false, Mot(ALX, 64), 0xf9c34001),
        (false, Mot(ALX, 88), 0x1d810),
        (false, Mot(ALX, 192), 0x0189d805),
        (false, Mot(ALX, 216), 0x800f0011),
        (false, Mot(ALX, 216), 0x70011),
        (false, Mot(ALX, 4), 7),
    ] {
        let i = ordre(d).iter().position(|&x| x == a).unwrap();
        let mut b = Banc::neuf(d);
        b.defaut = Some((i + 1, Some(v)));
        assert!(observer(&mut b).is_err());
        assert_eq!(b.journal.last(), Some(&a));
    }
}
#[test]
fn segment_et_unicite() {
    let mut v = [0; 4];
    ranger(&mut v, 1, [1, 0, 31, 0]).unwrap();
    assert_eq!(v, [0; 4]);
    ranger(&mut v, 1, [0, 0, 31, 0]).unwrap();
    for (h, loc) in [
        (2, [0, 0, 31, 0]),
        (1, [0, 3, 0, 0]),
        (0, [0, 0, 0, 0]),
        (2, [0, 0, 32, 0]),
        (2, [0, 0, 1, 8]),
        (2, [0, 256, 1, 0]),
        (2, [65536, 0, 0, 0]),
    ] {
        assert!(ranger(&mut v, h, loc).is_err())
    }
}
#[test]
fn comptes_sans_titre() {
    let mut o = Ouverts::default();
    for a in [1, 2, 4, 8, 16] {
        o.ajouter(a, 2).unwrap()
    }
    assert_eq!((o.total, o.pilote, o.enfant), (10, 2, 2));
    for a in [0, 3, 32, 48, 64] {
        assert!(o.ajouter(a, 1).is_err())
    }
    assert!(o.ajouter(2, 0).is_err());
    o.total = u64::MAX;
    assert!(o.ajouter(1, 1).is_err())
}
#[test]
fn lgmr_exhaustif() {
    for i in 0..65536 {
        let v = i << 16;
        assert_eq!(espi(v), "LGMR INACTIF");
        assert_eq!(
            espi(v | 1),
            if (0x8440..0x8442).contains(&i) {
                "VETO RECOUVREMENT"
            } else {
                "LGMR HORS BAR"
            }
        );
        for j in 1..16 {
            assert_eq!(espi(v | 1 << j), "INCONNU RESERVE")
        }
    }
}
#[test]
fn msix_limites() {
    for (t, p, s) in [
        (0, 256, "HORS PAGE +1000"),
        (0xf00, 0x2000, "HORS PAGE +1000"),
        (0xf08, 0x2000, "VETO PAGE +1000"),
        (0x2000, 0x1ff8, "VETO PAGE +1000"),
        (0, 248, "VETO TABLE/PBA"),
        (0x3ff00, 0, "HORS PAGE +1000"),
        (0x3ff08, 0, "VETO HORS BAR"),
        (0, 0x40000, "VETO HORS BAR"),
        (0xfffffff8, 0, "VETO HORS BAR"),
    ] {
        assert_eq!(zones(t, p), s)
    }
    for i in 1..8 {
        assert_eq!(zones(i, 256), "INCONNU BIR");
        assert_eq!(zones(256, i), "INCONNU BIR")
    }
}

#[test]
fn format_debug_sans_handles() {
    let mut r = Rattachement::default();
    r.ajouter(1, 1, 8, 1, 9876543, 7654321).unwrap();
    let rendu = std::format!("{r:?}");
    assert!(!rendu.contains("9876543") && !rendu.contains("7654321"));
    assert_eq!(rendu, "Rattachement { lignes: 1, total: 1, unique: true }");
}

#[test]
fn photo_sans_identifiants_locaux_apres_comparaison() {
    for d in [true, false] {
        let mut b = Banc::neuf(d);
        let r = observer(&mut b).unwrap().ouverts.racine;
        assert_eq!((r.lignes, r.total), (1, 1));
        assert!(r.unique.is_none());
        assert_eq!(b.journal, ordre(d));
    }
}

#[test]
fn parent_sans_attribution_implicite() {
    let mut r = Rattachement::default();
    r.ajouter(1, 2, 8, 1, 5, 6).unwrap();
    r.ajouter(1, 1, 16, 1, 5, 6).unwrap();
    assert_eq!(r, Rattachement::default());
    assert!(r.ajouter(1, 1, 8, 1, 5, 0).is_err());
    r.ajouter(1, 1, 8, 2, 5, 6).unwrap();
    let unique = r;
    r.ajouter(1, 1, 8, 1, 7, 8).unwrap();
    assert_eq!((r.lignes, r.total), (2, 3));
    assert_ne!(r, unique);
    for d in [true, false] {
        let mut b = Banc::neuf(d);
        let n = ordre(d)
            .iter()
            .rposition(|a| matches!(a, Racine(_)))
            .unwrap()
            + 1;
        b.defaut = Some((n, Some(7)));
        assert!(observer(&mut b).is_err());
    }
}

// Sortie à rapprocher des en-têtes archivés, sans substituer les champs
// fictifs aux mots absents. Utiliser --nocapture et un seul fil.
#[test]
fn provenance_des_mots() {
    for d in [true, false] {
        let mut b = Banc::neuf(d);
        observer(&mut b).unwrap();
        for appel in b.journal {
            if let Mot(p, o) = appel {
                std::println!(
                    "P25M {} {:04x} {:02x} {:08x}",
                    if d { "D" } else { "M" },
                    BDF[p],
                    o,
                    b.m.lire(p, o).unwrap()
                );
            }
        }
    }
}

#[test]
fn controle_pont_avant_descripteurs() {
    let mut b = Banc::neuf(false);
    let n = ordre(false)
        .iter()
        .position(|a| *a == Mot(PONT, 60))
        .unwrap()
        + 1;
    b.defaut = Some((n, Some(1 << 22)));
    assert_eq!(observer(&mut b), Err(Erreur("PONT RESET", 1 << 22)));
    assert_eq!(b.journal.len(), n);
}
