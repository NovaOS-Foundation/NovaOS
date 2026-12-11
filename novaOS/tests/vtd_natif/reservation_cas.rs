// SPDX-License-Identifier: MIT
//! La racine, le voisin et les vues PCI sont des données de test, jamais des titres.
use super::super::suivi_irq::files::anneaux::Bases;
use super::*;
use crate::hardware::block::io::{bilan, figer, initialiser, panne};
use novaos_vtd_multi::{Adresse, Droits, Fonction, Inventaire};
use reservation::{Recu, annuler, reserver, verifier};

const UNITE: u64 = 4096;
const NIC: Group = Group {
    unit: UNITE,
    group: 8,
};
const AUTRE: Group = Group {
    unit: UNITE,
    group: 16,
};
const TX: u64 = 0x100000;
const RX: u64 = 0x200000;
fn bases(alx: bool) -> Bases {
    Bases {
        tx: 4096,
        rx: 8192,
        retour: alx.then_some(12288),
    }
}
fn demander(t: Token, alx: bool) -> Result<Recu> {
    unsafe { reserver(t, bases(alx), TX, RX, 1) }
}

fn domaine(groupe: Group, did: u16, alx: bool, stockage: bool) -> Domaine {
    let rid = groupe.group as u16;
    let (id, classe_revision) = if stockage {
        (0x29228086, 0x01060100)
    } else if alx {
        (0xe0a11969, 0x02000010)
    } else {
        (0x15fc8086, 0x02000020)
    };
    let vue = Region::neuve();
    vue.w32(0, id);
    vue.w32(8, classe_revision);
    let r = Remise {
        vecteur: if stockage { 0x51 } else { VECTEUR },
        groupe,
        rid,
        segment: 0,
        titulaire: rid as u64,
        registres: vue,
        largeur: 48,
        x2apic: false,
        budget_cadres: 269,
    };
    Domaine::nouveau(
        &r,
        did,
        vec![rid],
        vec![Identite {
            rid,
            vue,
            id,
            classe_revision,
            commande: 0,
        }],
    )
}
fn fixture(alx: bool) -> Token {
    avec_voisin(alx, false)
}
fn avec_voisin(alx: bool, actif: bool) -> Token {
    let mut slot = UNITES.lock();
    slot.clear();
    initialiser();
    let mut d = [0u8; 64];
    d[..4].copy_from_slice(b"DMAR");
    d[4] = 64;
    d[8] = 1;
    d[36] = 47;
    d[37] = 1;
    d[50] = 16;
    d[52] = 1;
    d[56..].copy_from_slice(&UNITE.to_le_bytes());
    d[9] = 0u8.wrapping_sub(d.iter().copied().fold(0u8, u8::wrapping_add));
    let fs = [8, 16, 24].map(|rid| {
        let adresse = Adresse { segment: 0, rid };
        Fonction {
            adresse,
            titulaire: Some(adresse),
            classe: if rid == 24 { 0x010601 } else { 0x020000 },
            pont: None,
        }
    });
    let perimetre = Inventaire::decouvrir_groupes(&[&d], &fs)
        .unwrap()
        .perimetre_froid(fs[0].adresse)
        .unwrap();
    let service: [Frame; 5] = std::array::from_fn(|_| epingler(48).unwrap());
    service[0].mem.w64(0, service[1].pa | 1);
    let profil = ProfilUnite {
        version: 0x10,
        cap: (47 << 16) | (3 << 54) | (1 << 10),
        ecap: 11,
    };
    let r = Region::neuve();
    r.w32(0, profil.version);
    r.w64(8, profil.cap);
    r.w64(16, profil.ecap);
    r.w32(0x1c, ACTIF);
    r.w64(0x20, service[0].pa);
    r.w64(0xb8, service[2].pa | 7);
    r.w64(0x90, service[3].pa);
    let mut u = Unite {
        segment: 0,
        base: UNITE,
        registres: r,
        largeur: 48,
        x2apic: false,
        service,
        contextes: vec![(0, service[1])],
        domaines: vec![
            domaine(NIC, 1, alx, false),
            domaine(AUTRE, 2, alx, false),
            domaine(
                Group {
                    unit: UNITE,
                    group: 24,
                },
                3,
                false,
                true,
            ),
        ],
        boot: [13; 16],
        queue: 0,
        sequence: 0,
        ligne: 0,
        disponible: Cell::new(true),
        profil,
        perimetre,
    };
    // Contexte, route et tampon témoins déjà publiés dans cette RAM.
    construire_prive(&mut u, 2, 4, [(TX, 1)].into_iter()).unwrap();
    u.ecrire_contextes(2, true).unwrap();
    let voisin = &mut u.domaines[2];
    voisin.pages[0].mem.w64(0, 0xabc123);
    voisin.irq = Some((5, 0x51));
    voisin.route = Some((0x51, 3));
    voisin.moteurs = true;
    voisin.quarantaine = false;
    service[2].mem.w64(80, (3 << 40) | (0x51 << 16) | 1);
    service[2].mem.w64(88, (1 << 18) | 24);
    if actif {
        construire_prive(&mut u, 1, 4, [(TX, 1)].into_iter()).unwrap();
        u.ecrire_contextes(1, true).unwrap();
        let autre = &mut u.domaines[1];
        autre.irq = Some((6, VECTEUR));
        autre.route = Some((VECTEUR, 2));
        autre.moteurs = true;
        autre.quarantaine = false;
        service[2].mem.w64(96, (2 << 40) | (0x56 << 16) | 1);
        service[2].mem.w64(104, (1 << 18) | 16);
    }
    u.verifier().unwrap();
    slot.push(u);
    drop(slot);
    figer();
    ouvrir(NIC, 8).unwrap()
}

fn temoin() {
    let slot = UNITES.lock();
    let u = &slot[0];
    u.verifier().unwrap();
    assert_eq!((u.queue, u.sequence), (0, 0));
    let voisin = &u.domaines[2];
    assert!(voisin.did_present && voisin.moteurs && !voisin.quarantaine);
    assert_eq!(voisin.pages[0].mem.r64(0), 0xabc123);
    assert_eq!(voisin.route, Some((0x51, 3)));
    assert_eq!(u.service[1].mem.r64(8 * 16), 0);
    assert_eq!(u.service[2].mem.r64(6 * 16), 0);
}

#[test]
fn plans_discontinus_et_annulation_unique() {
    for alx in [false, true] {
        let t = fixture(alx);
        let (depart, _) = bilan();
        let mut r = demander(t, alx).unwrap();
        verifier(t, &r).unwrap();
        let (cible, dest, lot) = r.vue(t).unwrap();
        assert_eq!(
            (cible.did, cible.index, cible.vecteur, dest),
            (1, 6, 0x56, 1)
        );
        assert_eq!(
            (cible.boot, cible.titulaire, cible.incarnation, cible.epoque),
            ([13; 16], 8, 1, 1)
        );
        let n = if alx { 259 } else { 258 };
        assert_eq!(lot.len(), n);
        assert_eq!(bilan(), (depart + n + 5, 0));
        {
            let slot = UNITES.lock();
            let u = &slot[0];
            let d = &u.domaines[0];
            assert_eq!(u.did_libre(), Some(4));
            assert_eq!(index_libre(u), Ok(7));
            assert!(!d.moteurs && !d.did_present && d.route.is_none());
            for (i, m) in lot.iter().enumerate() {
                let (a, bits) = match i {
                    0 | 1 => ((i as u64 + 1) * 4096, if alx { 1 } else { 3 }),
                    2 if alx => (12288, 2),
                    _ if i < n - 128 => (TX + (i + 256 - n) as u64 * 4096, 1),
                    _ => (RX + (i + 128 - n) as u64 * 4096, 2),
                };
                assert_eq!((m.traduction.iova, m.traduction.ram.octets), (a, 4096));
                assert_eq!(
                    m.traduction.droits,
                    [Droits::Lecture, Droits::Ecriture, Droits::LectureEcriture][bits - 1]
                );
                // Lire les tables privées par les seuls cadres du registre.
                let mut table = d.arbre[0];
                for shift in [39, 30, 21] {
                    let mot = table.mem.r64(((a >> shift) & 511) as usize * 8);
                    assert_eq!(mot & 4095, 3);
                    table = *d.arbre.iter().find(|f| f.pa == mot & !4095).unwrap();
                }
                assert_eq!(
                    table.mem.r64(((a >> 12) & 511) as usize * 8),
                    m.traduction.ram.debut | bits as u64
                );
            }
        }
        temoin();
        annuler(t, &mut r).unwrap();
        assert_eq!(bilan(), (depart, n + 5));
        assert!(annuler(t, &mut r).is_err() && r.vue(t).is_err());
        let next = ouvrir(NIC, 8).unwrap();
        assert_ne!(t, next);
        let mut suivant = demander(next, alx).unwrap();
        assert!(annuler(next, &mut r).is_err() && verifier(t, &r).is_err());
        verifier(next, &suivant).unwrap();
        annuler(next, &mut suivant).unwrap();
        temoin();
    }
}

#[test]
fn exclusivite_et_chemins_historiques() {
    let t = fixture(false);
    let autre = ouvrir(AUTRE, 16).unwrap();
    let mut r = demander(t, false).unwrap();
    assert_eq!(ouvrir(NIC, 8), Err(Error::Busy));
    assert!(matches!(demander(autre, false), Err(Error::Busy)));
    assert_eq!(router(autre, VECTEUR, Some(2)), Err(Error::Busy));
    assert!(preparer(t, &[1], TX).is_err() && retirer_ferme(t).is_err());
    assert!(router(t, VECTEUR, None).is_err());
    assert!(annuler(autre, &mut r).is_err());
    for faux in [
        Token { owner: 16, ..t },
        Token {
            demarrage: [7; 16],
            ..t
        },
        Token {
            incarnation: 2,
            ..t
        },
        Token { epoch: 2, ..t },
    ] {
        assert!(annuler(faux, &mut r).is_err() && verifier(faux, &r).is_err());
    }
    verifier(t, &r).unwrap();
    annuler(t, &mut r).unwrap();
    let mut r = demander(autre, false).unwrap();
    annuler(autre, &mut r).unwrap();
    temoin();
}

#[test]
fn geometrie_portee_et_destination() {
    let t = fixture(true);
    let avant = bilan();
    for (a, tx, rx, dest) in [
        (bases(true), TX + 1, RX, 1),
        (bases(true), TX, TX + 4096, 1),
        (bases(true), TX, u64::MAX - 4095, 1),
        (bases(true), TX, 1 << 48, 1),
        (bases(false), TX, RX, 1),
        (bases(true), TX, RX, 255),
        (
            Bases {
                retour: Some(1 << 32),
                ..bases(true)
            },
            TX,
            RX,
            1,
        ),
        (bases(true), 0, RX, 1),
    ] {
        assert!(unsafe { reserver(t, a, tx, rx, dest) }.is_err());
    }
    for faux in [
        Token { owner: 16, ..t },
        Token {
            demarrage: [7; 16],
            ..t
        },
        Token {
            incarnation: 2,
            ..t
        },
        Token { epoch: 2, ..t },
    ] {
        assert!(demander(faux, true).is_err());
    }
    assert_eq!(bilan(), avant);
    assert!(matches!(
        unsafe { reserver(t, bases(true), 0x1_0000_0000, 0x2_0000_0000, 1) },
        Err(Error::Exhausted)
    ));
    retirer_ferme(t).unwrap();
    temoin();
}

#[test]
fn echecs_partiels_sans_rendu_voisin() {
    for alx in [false, true] {
        let t = fixture(alx);
        let n = if alx { 259 } else { 258 };
        let depart = bilan().0;
        for i in [0, 1, n - 1, n, n + 4] {
            panne(Some(i));
            let liberes = bilan().1;
            assert!(matches!(demander(t, alx), Err(Error::Exhausted)));
            assert_eq!(bilan(), (depart, liberes + i));
            temoin();
        }
        panne(None);
        let mut r = demander(t, alx).unwrap();
        annuler(t, &mut r).unwrap();
        temoin();
    }
}

#[test]
fn incertitude_conserve_pages_et_vecteur() {
    let t = fixture(true);
    let mut r = demander(t, true).unwrap();
    let avant = bilan();
    {
        let mut slot = UNITES.lock();
        let d = &mut slot[0].domaines[0];
        d.arbre.last().unwrap().mem.w64(4088, 1);
    }
    assert!(annuler(t, &mut r).is_err() && annuler(t, &mut r).is_err());
    assert_eq!(bilan(), avant);
    assert!(UNITES.lock()[0].domaines[0].quarantaine);
    let autre = ouvrir(AUTRE, 16).unwrap();
    assert!(matches!(demander(autre, true), Err(Error::Busy)));
    assert_eq!(router(autre, VECTEUR, Some(1)), Err(Error::Busy));
    assert!(retirer_ferme(t).is_err());
    temoin();
}

#[test]
fn collision_avec_route_ethernet_deja_active() {
    let t = avec_voisin(false, true);
    let avant = bilan();
    assert!(matches!(demander(t, false), Err(Error::Busy)));
    assert_eq!(router(t, VECTEUR, Some(1)), Err(Error::Busy));
    assert_eq!(bilan(), avant);
    retirer_ferme(t).unwrap();
    let slot = UNITES.lock();
    let u = &slot[0];
    u.verifier().unwrap();
    assert_eq!(u.domaines[1].route, Some((VECTEUR, 2)));
    assert_eq!(u.domaines[2].pages[0].mem.r64(0), 0xabc123);
}

#[test]
fn incertitude_sur_la_destination_ou_le_demarrage() {
    for perte in [false, true] {
        let t = fixture(false);
        let mut recu = demander(t, false).unwrap();
        let avant = bilan();
        {
            let mut slot = UNITES.lock();
            if perte {
                slot[0].boot[15] ^= 1;
            } else {
                slot[0].domaines[0].destination_privee = Some(3);
            }
        }
        assert!(recu.vue(t).is_err());
        {
            let mut slot = UNITES.lock();
            slot[0].boot = t.demarrage;
            slot[0].domaines[0].destination_privee = Some(1);
        }
        assert!(annuler(t, &mut recu).is_err());
        assert_eq!(bilan(), avant);
        assert!(UNITES.lock()[0].domaines[0].quarantaine);
        temoin();
    }
}

#[test]
fn adresses_hautes_prefixes_discontinus_et_borne_exacte() {
    let t = fixture(true);
    // Fenêtres de données inversées, toutes les pages du dernier tampon
    // se terminent exactement à la limite du remappeur.
    let tx = (1u64 << 48) - 128 * 4096;
    let rx = 0x1_0000_0000;
    let n = 259 + 4 + 3 + 2;
    let avant = bilan().0;
    {
        let mut slot = UNITES.lock();
        // Budget de fixture calculé, aucune modification du profil de production.
        slot[0].domaines[0].budget_cadres = n + 5;
    }
    let mut recu = unsafe { reserver(t, bases(true), tx, rx, 254) }.unwrap();
    let (_, dest, lot) = recu.vue(t).unwrap();
    assert_eq!(
        (dest, lot[130].traduction.iova, lot[258].traduction.iova),
        (254, (1u64 << 48) - 4096, rx + 127 * 4096)
    );
    assert_eq!(bilan(), (avant + n, 0));
    annuler(t, &mut recu).unwrap();
    assert_eq!(bilan(), (avant, n));
    temoin();
}

#[test]
fn garde_commune_perdue() {
    let t = fixture(false);
    let mut r = demander(t, false).unwrap();
    let avant = bilan();
    let original = {
        let mut slot = UNITES.lock();
        core::mem::replace(&mut slot[0].registres, Region::neuve())
    };
    assert_eq!(annuler(t, &mut r), Err(Error::Quarantined));
    UNITES.lock()[0].registres = original;
    assert!(r.vue(t).is_err() && annuler(t, &mut r).is_err());
    assert_eq!(bilan(), avant);
    assert!(!UNITES.lock()[0].disponible.get());
    temoin();
}

#[test]
fn pilote_prive_titre_sortie_revocation() {
    for alx in [false, true] {
        for cas in 0..3 {
            let t = fixture(alx);
            let avant = bilan();
            let r = demander(t, alx).unwrap();
            let n = if alx { 264 } else { 263 };
            crate::sched::process::ipc::rattacher(r, cas);
            assert_eq!(bilan(), (avant.0 + n, avant.1));
            assert_eq!(ouvrir(NIC, 8), Err(Error::Busy));
            crate::sched::process::ipc::traiter(true);
            assert_eq!(bilan(), (avant.0, avant.1 + n));
            let nouveau = ouvrir(NIC, 8).unwrap();
            assert_ne!(nouveau.epoch, t.epoch);
            assert!(matches!(demander(t, alx), Err(Error::Denied)));
            let mut r = demander(nouveau, alx).unwrap();
            annuler(nouveau, &mut r).unwrap();
            temoin();
        }
    }
}

fn retenu_apres_sortie(alx: bool) {
    let t = fixture(alx);
    let r = demander(t, alx).unwrap();
    let avant = bilan();
    crate::sched::process::ipc::rattacher(r, 2);
    // Perte après disparition du processus, avant contrôle du superviseur.
    UNITES.lock()[0].domaines[0]
        .arbre
        .last()
        .unwrap()
        .mem
        .w64(4088, 1);
    crate::sched::process::ipc::traiter(false);
    assert_eq!(ouvrir(NIC, 8), Err(Error::Quarantined));
    assert_eq!(bilan(), avant);
    let autre = ouvrir(AUTRE, 16).unwrap();
    assert!(matches!(demander(autre, alx), Err(Error::Busy)));
    temoin();
}
#[test]
fn tgp_perte_apres_sortie() {
    retenu_apres_sortie(false);
}
#[test]
fn alx_perte_apres_sortie() {
    retenu_apres_sortie(true);
}

#[test]
fn cloture_sous_garde_sans_mutex_bloquant() {
    let t = fixture(false);
    let r = demander(t, false).unwrap();
    let avant = bilan();
    crate::sched::process::ipc::rattacher(r, 2);
    crate::sched::process::ipc::masquer();
    let slot = UNITES.lock();
    crate::sched::process::ipc::traiter(false);
    assert_eq!(bilan(), avant);
    drop(slot);
    assert_eq!(ouvrir(NIC, 8), Err(Error::Busy));
    temoin();
}
