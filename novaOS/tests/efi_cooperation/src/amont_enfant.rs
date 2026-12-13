// SPDX-License-Identifier: MIT
//! Gestionnaire PI/GCD fictif du PE de laboratoire. Ses plages désignent
//! le BAR du bus représenté, jamais des adresses à utiliser dans ce PE.
//! Aucun PID, titre SEND, cadre réservé par le noyau ni résultat aval.
use super::liaison::{Demande, EnfantEfi, TitreEfi};
use core::fmt;

const PAGE: u64 = 4096;
const BAR: u64 = 0x8000_0000;

// La famille et le repère du lancement viennent d'AMONT.BIN. Le gestionnaire,
// son époque locale et son inventaire ne proviennent ni des descripteurs NVS
// ni de la projection du BSP. Le détenteur PI est celui du parent UC.
pub fn designer(d: &Demande) -> Option<EnfantEfi> {
    let (ident, classe) = match d.famille {
        1 => (0x15fc_8086, 0x0200_0020),
        2 => (0xe0a1_1969, 0x0200_0010),
        _ => return None,
    };
    let mut enfant = EnfantEfi {
        producteur: [3; 32],
        usage: *b"ENFANT01",
        defi: d.defi,
        generation: d.generation,
        epoque: 1,
        racine: (0x6a00_0000, 0x1a42_0000),
        adresse: (0, 0, 8),
        ident,
        classe,
        bar: (BAR, 32 * PAGE),
        plages: [
            TitreEfi {
                debut: BAR,
                octets: 31 * PAGE,
                attributs: 1,
                detenteur: 4097,
            },
            TitreEfi {
                debut: BAR + 31 * PAGE,
                octets: PAGE,
                attributs: 1,
                detenteur: 4097,
            },
        ],
    };

    // Contre-épreuves injectées AVANT les deux dépôts. Les deux pages
    // peuvent ainsi s'accorder sur une désignation pourtant irrecevable.
    match d.variante {
        16 => return None,
        17 => enfant.producteur = [4; 32],
        18 => enfant.racine.1 -= PAGE,
        19 => enfant.adresse.2 = 9,
        21 => enfant.plages[1].detenteur = 4098,
        22 => enfant.plages[1].attributs = 8,
        23 => enfant.plages[0].octets -= PAGE,
        24 => enfant.plages[0].octets += PAGE,
        25 => enfant.defi[15] ^= 1,
        26 => enfant.generation = if d.generation == 1 { 2 } else { 1 },
        34 => enfant.ident ^= 0x0001_0000,
        35 => enfant.classe ^= 1,
        36 => {
            // Le BAR déplacé conserve une couverture complète et disjointe.
            enfant.bar.0 += PAGE;
            for plage in &mut enfant.plages {
                plage.debut += PAGE;
            }
        }
        37 => enfant.adresse.0 = 1,
        38 => enfant.usage = *b"ENFANT02",
        _ => {}
    }
    Some(enfant)
}

// Le producteur est un identifiant public du banc. Le défi est comparé
// à la demande du PE seulement, il n'est jamais imprimé.
pub fn tracer(
    sortie: &mut impl fmt::Write,
    d: &Demande,
    enfant: Option<&EnfantEfi>,
) -> fmt::Result {
    let Some(e) = enfant else {
        return writeln!(sortie, "ENFANT efi absent");
    };
    write!(sortie, "ENFANT efi producteur=")?;
    for octet in e.producteur {
        write!(sortie, "{octet:02x}")?;
    }
    write!(
        sortie,
        " usage={} defi={} generation={} epoque={} parent={},{} fonction={},{},{} ident={} classe={} bar={},{}",
        core::str::from_utf8(&e.usage).map_err(|_| fmt::Error)?,
        u8::from(e.defi == d.defi),
        e.generation,
        e.epoque,
        e.racine.0,
        e.racine.1,
        e.adresse.0,
        e.adresse.1,
        e.adresse.2,
        e.ident,
        e.classe,
        e.bar.0,
        e.bar.1,
    )?;
    for (i, p) in e.plages.iter().enumerate() {
        write!(
            sortie,
            " p{i}={},{},{},{}",
            p.debut, p.octets, p.attributs, p.detenteur
        )?;
    }
    writeln!(sortie)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn demande(famille: u8, variante: u8) -> Demande {
        Demande {
            famille,
            variante,
            defi: [0xab; 16],
            dxe: false,
            ouvertures: false,
            agents: false,
            generation: u64::MAX,
        }
    }

    fn trace(d: &Demande) -> String {
        let mut sortie = String::new();
        tracer(&mut sortie, d, designer(d).as_ref()).unwrap();
        sortie
    }

    #[test]
    fn les_deux_familles_decrivent_le_meme_parent_et_les_32_pages() {
        for (f, id, classe) in [(1, 368869510u32, 33554464), (2, 3768654185, 33554448)] {
            let d = demande(f, 0);
            let e = designer(&d).unwrap();
            assert_eq!(e.defi, d.defi);
            assert_eq!(e.producteur, [3; 32]);
            assert_eq!(
                trace(&d),
                format!(
                    "ENFANT efi producteur={} usage=ENFANT01 defi=1 generation=18446744073709551615 epoque=1 parent=1778384896,440532992 fonction=0,0,8 ident={id} classe={classe} bar=2147483648,131072 p0=2147483648,126976,1,4097 p1=2147610624,4096,1,4097\n",
                    "03".repeat(32)
                )
            );
            for i in 0..32 {
                let page = 0x8000_0000 + i * 4096;
                let mut titres = e
                    .plages
                    .iter()
                    .filter(|p| p.debut <= page && page + 4096 <= p.debut + p.octets);
                let titre = titres.next().unwrap();
                assert_eq!((titre.detenteur, titre.attributs), (4097, 1));
                assert!(titres.next().is_none());
            }
        }
        assert!(designer(&demande(0, 0)).is_none());
    }

    #[test]
    fn defauts_cibles_et_autres_scenarios_independants() {
        for f in [1, 2] {
            let initiale = trace(&demande(f, 0));
            for v in (1..=15).chain([20]).chain(27..=33) {
                assert_eq!(trace(&demande(f, v)), initiale);
            }
            assert_eq!(trace(&demande(f, 16)), "ENFANT efi absent\n");
            for (v, champ) in [
                (17, "producteur=04040404"),
                (18, "parent=1778384896,440528896"),
                (19, "fonction=0,0,9"),
                (21, "p1=2147610624,4096,1,4098"),
                (22, "p1=2147610624,4096,8,4097"),
                (23, "p0=2147483648,122880,1,4097"),
                (24, "p0=2147483648,131072,1,4097"),
                (25, "defi=0"),
                (26, "generation=1 "),
                (
                    36,
                    "bar=2147487744,131072 p0=2147487744,126976,1,4097 p1=2147614720,4096,1,4097",
                ),
                (37, "fonction=1,0,8"),
                (38, "usage=ENFANT02"),
            ] {
                let ligne = trace(&demande(f, v));
                assert!(ligne.contains(champ), "{ligne}");
                assert!(!ligne.contains("abab"));
            }
            let original = designer(&demande(f, 0)).unwrap();
            let autre = |v| designer(&demande(f, v)).unwrap();
            assert_eq!(autre(34).ident ^ original.ident, 1 << 16);
            assert_eq!(autre(35).classe ^ original.classe, 1);
            let g = Demande {
                generation: 1,
                ..demande(f, 26)
            };
            assert_eq!(designer(&g).unwrap().generation, 2);
        }
    }
}
