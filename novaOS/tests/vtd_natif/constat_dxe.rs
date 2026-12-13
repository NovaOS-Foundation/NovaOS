// SPDX-License-Identifier: MIT
//! Témoins disjoints du disque et du 82574L Q35. L'appelant sélectionne
//! l'entrée après vérification du format, de l'usage et du défi du lancement.
//! Aucun droit restitué. Aucune de ces cibles ne désigne l'enfant OEM RAM.
#[cfg(not(any(
    test,
    all(
        target_arch = "x86_64",
        target_os = "none",
        feature = "ethernet-oem-amont-ram"
    )
)))]
compile_error!("constat DXE réservé au laboratoire fermé Q35");

use crate::liaison::dxe::{Gcd, ObservationDxe};

// Les identifiants locaux sont des relations, et non des handles à rouvrir.
// On ne compare jamais ImageHandle et DeviceHandle entre eux.
const ENFANT: u8 = 1 << 1;
const RACINE: u8 = 1 << 2;
const OPPOSES: u8 = ENFANT | RACINE;

enum Temoin {
    Disque,
    Ethernet82574,
}

/// L'entrée du disque garde sa cible stricte, sans repli sur le réseau.
pub(crate) fn examiner(o: &ObservationDxe) -> &'static str {
    relever(o, Temoin::Disque)
}

pub(super) fn reseau(o: &ObservationDxe) -> &'static str {
    relever(o, Temoin::Ethernet82574)
}

/// Retourne le premier défaut constaté, ou le niveau d'attribution observé
/// sur la totalité du BAR. Même « enfant » ne constate aucune exclusivité.
fn relever(o: &ObservationDxe, temoin: Temoin) -> &'static str {
    match (o.etape, o.statut) {
        (100, 0) => {}
        (1..=22, 1..) => return "indisponible",
        _ => return "statut",
    }
    if o.chemin != 1 || o.racine != 1 {
        return "origine";
    }
    // isolation_q35.py, banc.py et hardware/physical_dma/banc_q35.rs.
    // La révision reste brute. Le BAR mémoire de chaque cible est un
    // DWORD non préchargeable, aligné sur l'étendue de cette seule région.
    let (devfn, ident, classe, index, taille) = match temoin {
        Temoin::Disque => (5 << 3, 0x1001_1af4, 0x010000, 1, 4096),
        Temoin::Ethernet82574 => (7 << 3, 0x10d3_8086, 0x020000, 0, 0x20000),
    };
    if (o.segment, o.bus, o.devfn) != (0, 0, devfn) {
        return "fonction";
    }
    if o.ident != ident || o.classe >> 8 != classe {
        return "identite";
    }
    // Disque seulement : BAR0 ports (128), donc un seul DWORD avant le BAR1.
    if matches!(temoin, Temoin::Disque) && (!(2..=0xffff).contains(&o.bar0) || o.bar0 & 127 != 1) {
        return "ports";
    }
    if o.index != index || o.registre != 0x10 + index * 4 {
        return "index";
    }
    if o.brut == 0
        || o.brut > u64::from(u32::MAX)
        || o.brut & (taille - 1) != 0
        || (matches!(temoin, Temoin::Ethernet82574) && o.bar0 != o.brut)
    {
        return "bar";
    }
    let Some(fin) = o.hote.checked_add(o.octets) else {
        return "etendue";
    };
    if o.octets != taille || o.granularite != 32 || o.hote == 0 || fin > 1 << 32 {
        return "etendue";
    }
    // Chemin direct Q35 uniquement. Ne pas déduire une translation nulle
    // de deux champs ramenés à 32 bits.
    if o.traduction != 0 || o.hote != o.brut {
        return "traduction";
    }
    if o.attributs != 0 {
        return "attribut";
    }
    let Some((segments, queue)) = usize::try_from(o.nombre)
        .ok()
        .filter(|&n| n != 0)
        .and_then(|n| o.gcd.split_at_checked(n))
    else {
        return "nombre";
    };
    if queue.iter().any(|g| *g != Gcd::default()) {
        return "queue";
    }

    // Conserver les descripteurs entiers. Seule leur intersection avec le
    // BAR intervient dans la marche monotone en octets, sans arrondi de page.
    let mut suivant = o.hote;
    let (mut images, mut appareils) = (0u8, 0u8);
    for g in segments {
        if g.genre != 3 {
            return "type";
        }
        let Some(z) = g.base.checked_add(g.octets) else {
            return "plage";
        };
        if g.base == 0 || g.octets == 0 {
            return "plage";
        }
        if z <= o.hote || g.base >= fin {
            return "hors";
        }
        match g.base.max(o.hote).cmp(&suivant) {
            core::cmp::Ordering::Less => return "ambigu",
            core::cmp::Ordering::Greater => return "trou",
            core::cmp::Ordering::Equal => suivant = z.min(fin),
        }
        // Un cache actif au plus. Une capacité annoncée n'est pas un mode
        // actif. L'absence d'attribut n'ajoute notamment aucune garantie UC.
        if g.attributs & !g.capacites != 0 || (g.attributs & 31).count_ones() > 1 {
            return "attribut";
        }
        if g.image > 3 || g.appareil > 3 {
            return "role";
        }
        images |= 1u8 << g.image;
        appareils |= 1u8 << g.appareil;
    }
    if suivant != fin {
        return "trou";
    }
    if images & OPPOSES == OPPOSES || appareils & OPPOSES == OPPOSES {
        return "conflit";
    }
    // Une image, une couverture géométrique ou la seule fenêtre de la
    // racine ne prouvent pas l'affectation à la fonction de stockage.
    match appareils {
        ENFANT => "enfant",
        RACINE => "parent",
        _ => "inconnu",
    }
}

#[cfg(test)]
mod tests_constat {
    use super::*;
    const BASE: u64 = 0x9000_0000;

    // Copies locales. Aucun handle et aucun emprunt du bus du noyau.
    fn temoin() -> ObservationDxe {
        let mut o = ObservationDxe {
            etape: 100,
            chemin: 1,
            racine: 1,
            devfn: 0x28,
            ident: 0x1001_1af4,
            classe: 0x0100_0000,
            bar0: 0xc001,
            index: 1,
            registre: 0x14,
            brut: BASE,
            hote: BASE,
            octets: 4096,
            granularite: 32,
            nombre: 1,
            ..Default::default()
        };
        o.gcd[0] = Gcd {
            base: BASE,
            octets: 4096,
            genre: 3,
            attributs: 0,
            capacites: 1,
            image: 3,
            appareil: 1,
        };
        o
    }

    #[track_caller]
    fn attendre(motif: &str, changer: impl FnOnce(&mut ObservationDxe)) {
        let mut o = temoin();
        changer(&mut o);
        assert_eq!(examiner(&o), motif, "{o:?}");
    }

    #[test]
    fn aucune_promotion_d_un_releve_incomplet() {
        for etape in 1..=22 {
            for statut in [1, 1 << 63, u64::MAX] {
                attendre("indisponible", |o| {
                    o.etape = etape;
                    o.statut = statut;
                });
            }
            attendre("statut", |o| o.etape = etape);
        }
        for etape in [0, 23, 99, 100, 101, u64::MAX] {
            attendre("statut", |o| {
                o.etape = etape;
                o.statut = u64::MAX;
            });
        }
        for marque in [0, 2, u64::MAX] {
            attendre("origine", |o| o.chemin = marque);
            attendre("origine", |o| o.racine = marque);
        }
        assert_eq!(examiner(&temoin()), "enfant");
    }

    #[test]
    fn fonction_complete_et_index_du_bar() {
        attendre("fonction", |o| o.segment = 1 << 16);
        attendre("fonction", |o| o.bus = 1 << 8);
        attendre("fonction", |o| o.devfn = 0x29);
        attendre("fonction", |o| o.devfn = 0x128);
        attendre("identite", |o| o.ident = 0x1042_1af4);
        attendre("identite", |o| o.ident |= 1 << 32);
        attendre("identite", |o| o.classe = 0x0200_0020);
        attendre("identite", |o| o.classe |= 1 << 32);
        for bar0 in [0, 1, 0xc000, 0xc041, 0x1_c001] {
            attendre("ports", |o| o.bar0 = bar0);
        }
        attendre("index", |o| o.index = 0);
        attendre("index", |o| o.registre = 16);
        attendre("enfant", |o| o.classe |= 0xff);
    }

    #[test]
    fn geometrie_et_traduction_sans_troncature() {
        for brut in [
            0,
            BASE | 1,
            BASE | 4,
            BASE | 8,
            BASE + 2048,
            BASE + (1 << 32),
        ] {
            attendre("bar", |o| o.brut = brut);
        }
        for hote in [0, 0xffff_f001, BASE + (1 << 32), u64::MAX - 4095] {
            attendre("etendue", |o| o.hote = hote);
        }
        for octets in [0, 4095, 4097, 8192, u64::MAX] {
            attendre("etendue", |o| o.octets = octets);
        }
        attendre("etendue", |o| o.granularite = 64);
        attendre("traduction", |o| o.traduction = 1 << 32);
        attendre("traduction", |o| o.hote = BASE + 4096);
        // Une autre traduction arithmétiquement cohérente ne change pas le profil.
        attendre("traduction", |o| {
            o.traduction = 4096;
            o.hote = BASE - 4096;
        });
        attendre("attribut", |o| o.attributs = 6);
        attendre("enfant", |o| {
            o.brut = 0xffff_f000;
            o.hote = o.brut;
            o.gcd[0].base = o.hote;
        });
    }

    #[test]
    fn compte_et_coherence_des_descripteurs() {
        for nombre in [0, 5, 1 << 32, u64::MAX] {
            attendre("nombre", |o| o.nombre = nombre);
        }
        attendre("queue", |o| o.gcd[3].appareil = 1);
        attendre("type", |o| o.gcd[0].genre = 2);
        attendre("plage", |o| o.gcd[0].octets = 0);
        attendre("plage", |o| o.gcd[0].octets = u64::MAX);
        attendre("hors", |o| o.gcd[0].base = BASE + 4096);
        attendre("hors", |o| o.gcd[0].base = BASE - 4096);
        attendre("trou", |o| o.gcd[0].base = BASE + 1);
        attendre("trou", |o| o.gcd[0].octets = 4095);
        attendre("attribut", |o| o.gcd[0].attributs = 1 << 63);
        attendre("attribut", |o| {
            o.gcd[0].attributs = 3;
            o.gcd[0].capacites = 3;
        });
        attendre("role", |o| o.gcd[0].image = 4);
        attendre("role", |o| o.gcd[0].appareil = u64::MAX);
        attendre("enfant", |o| o.gcd[0].capacites = 0);
        attendre("enfant", |o| o.gcd[0].attributs = 1);
    }

    #[test]
    fn couverture_exacte_aux_4095_coupures() {
        let ok = temoin();
        for rupture in 1..4096 {
            let mut o = ObservationDxe { nombre: 2, ..ok };
            o.gcd[0] = Gcd {
                base: BASE - 1,
                octets: rupture + 1,
                ..ok.gcd[0]
            };
            o.gcd[1] = Gcd {
                base: BASE + rupture,
                octets: 4097 - rupture,
                ..ok.gcd[0]
            };
            assert_eq!(examiner(&o), "enfant");
            o.gcd[0].octets -= 1;
            assert_eq!(examiner(&o), if rupture == 1 { "hors" } else { "trou" });
            o.gcd[0].octets += 2;
            assert_eq!(examiner(&o), "ambigu");
        }
        let mut o = ObservationDxe { nombre: 2, ..ok };
        o.gcd[1] = o.gcd[0];
        assert_eq!(examiner(&o), "ambigu");
    }

    #[test]
    fn la_couverture_ne_vaut_pas_affectation() {
        let ok = temoin();
        let mut o = ObservationDxe { nombre: 4, ..ok };
        for i in 0..4 {
            o.gcd[i] = Gcd {
                base: BASE + i as u64 * 1024,
                octets: 1024,
                ..ok.gcd[0]
            };
        }
        assert_eq!(examiner(&o), "enfant");
        o.gcd[3].appareil = 0;
        assert_eq!(examiner(&o), "inconnu");
        o.gcd[3].appareil = 2;
        assert_eq!(examiner(&o), "conflit");
        for g in &mut o.gcd {
            g.appareil = 2;
        }
        assert_eq!(examiner(&o), "parent");
        for g in &mut o.gcd {
            g.appareil = 3;
            g.image = 1;
        }
        assert_eq!(examiner(&o), "inconnu");
        o.gcd[3].image = 2;
        assert_eq!(examiner(&o), "conflit");
        let mut parent = ok;
        parent.gcd[0] = Gcd {
            base: BASE - 4096,
            octets: 8 * 4096,
            appareil: 2,
            ..ok.gcd[0]
        };
        assert_eq!(examiner(&parent), "parent");
        parent.gcd[0].appareil = 0;
        parent.gcd[0].image = 1;
        assert_eq!(examiner(&parent), "inconnu");
    }

    #[test]
    fn une_piece_intacte_ne_justifie_pas_un_autre_peripherique() {
        use crate::liaison::{self, Carte, Demande, TAILLE};
        let c = Carte {
            cle: 5,
            taille: 96,
            pas: 48,
            version: 1,
            empreinte: [3; 32],
        };
        for famille in [1, 2] {
            let d = Demande {
                defi: [34; 16],
                generation: 200,
                famille,
                variante: 0,
                dxe: true,
                ouvertures: false,
                agents: false,
            };
            for (source, motif) in [
                (temoin(), "enfant"),
                (
                    ObservationDxe {
                        devfn: 8,
                        ..temoin()
                    },
                    "fonction",
                ),
                (
                    ObservationDxe {
                        ident: 0x15fc_8086,
                        ..temoin()
                    },
                    "identite",
                ),
                (
                    ObservationDxe {
                        ident: 0xe0a1_1969,
                        ..temoin()
                    },
                    "identite",
                ),
            ] {
                let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
                liaison::emettre(&mut p, &d, &c);
                liaison::temoin(&mut t, &d, &c);
                assert!(source.joindre(&mut p, &d));
                liaison::signaler(&mut t);
                let mut recu = liaison::verifier(&d, &p, &t).unwrap();
                let copie = recu.retirer_dxe().unwrap();
                assert_eq!(copie, source);
                assert_eq!(examiner(&copie), motif);
                assert!(recu.retirer_dxe().is_none());
                assert!(recu.correspond(&d));
            }
        }
    }
}
