// SPDX-License-Identifier: MIT
//! Exclusivement lié aux essais. Le contrôle de pont, les ouvertures et les trois mots manquants sont fictifs.
use novapassif::*;
pub struct Modele(pub bool, pub u32, pub u32);
impl Bus for Modele {
    fn trouver(&mut self) -> R<[usize; 4]> {
        Ok(if self.0 { [1, 2, 0, 0] } else { [1, 0, 3, 4] })
    }
    fn racine(&mut self, _: usize) -> R<Rattachement> {
        let mut r = Rattachement::default();
        r.ajouter(1, 1, 8, 1, 5, 6)?;
        Ok(r)
    }
    fn ouverts(&mut self, _: usize) -> R<Ouverts> {
        Ok(Ouverts {
            racine: Rattachement::default(),
            total: 2,
            pilote: 1,
            enfant: 0,
        })
    }
    fn lire(&mut self, p: usize, o: u8) -> R<u32> {
        Ok(match (self.0, p, o) {
            (true, LPC, 0) => 0xa0828086,
            (true, LPC, 8) => 0x06010020,
            (true, LPC, 0x98) => self.1,
            (false, LPC, 0) => 0xa14e8086,
            (false, LPC, 8) => 0x06010031,
            (_, LPC, 12) => 0x800000,
            (true, TGP, 0) => 0x15fc8086,
            (true, TGP, 8) => 0x02000020,
            (true, TGP, 4) => 0x100006,
            (true, TGP, 12) => 0,
            (true, TGP, 16) => 0x84400000,
            (false, PONT, 0) => 0xa1138086,
            (false, PONT, 8) => 0x060400f1,
            (false, PONT, 12) => 0x810000,
            (false, PONT, 0x18) => 0x30300,
            (false, PONT, 0x20) => 0xdf10df10,
            (false, PONT, 0x3c) => 0,
            (false, ALX, 0) => 0xe0a11969,
            (false, ALX, 8) => 0x02000010,
            (false, ALX, 4) => 0x100007,
            (false, ALX, 12) => 0,
            (false, ALX, 16) => 0xdf100004,
            (false, ALX, 20) => 0,
            (false, ALX, 0x34) => 0x40,
            (false, ALX, 0x40) => 0xf9c35801,
            (false, ALX, 0x58) => 0x1c010,
            (false, ALX, 0xc0) => 0x0188d805,
            (false, ALX, 0xd8) => 0xf0011,
            (false, ALX, 0xdc) => self.1,
            (false, ALX, 0xe0) => self.2,
            _ => return Err(Erreur("LECTURE INTERDITE", o as usize)),
        })
    }
}
