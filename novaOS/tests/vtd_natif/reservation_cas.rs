// SPDX-License-Identifier: MIT
//! La racine, le voisin et les vues PCI sont des données de test, jamais des titres.
use super::super::suivi_irq::files::anneaux::Bases;
use super::*;
use crate::hardware::block::io::{bilan, figer, initialiser, panne};
use novaos_vtd_multi::{Adresse, Droits, Fonction, Inventaire};
use reservation::{Recu, annuler, reserver, verifier};

#[cfg(not(remise_fermee))]
const UNITE: u64 = 4096;
// Adresse de la DRHD de la projection A8, sans accès à cette adresse.
#[cfg(remise_fermee)]
const UNITE: u64 = 0xfed9_1000;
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

fn domaine(groupe: Group, did: u16, alx: bool, stockage: bool, nvme: bool) -> Domaine {
    let rid = groupe.group as u16;
    let (id, classe_revision) = if stockage && nvme {
        (0x0001_1e0f, 0x0108_0200)
    } else if stockage {
        (0x29228086, 0x01060100)
    } else if alx {
        (0xe0a11969, 0x02000010)
    } else {
        (0x15fc8086, 0x02000020)
    };
    let vue = Region::neuve();
    if stockage && nvme {
        vue.w32(16, 0x9000_0000);
    }
    vue.w32(0, id);
    vue.w32(8, classe_revision);
    let commande = if cfg!(remise_fermee) && rid == 8 { 0x402u16 } else { 0 };
    if commande != 0 {
        vue.w32(4, u32::from(commande));
        vue.w32(16, 0x80000000);
    }
    let r = Remise {
        vecteur: if stockage { 0x51 } else { VECTEUR },
        groupe,
        rid,
        segment: 0,
        titulaire: if stockage && nvme { 0x423e } else { rid as u64 },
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
            commande,
        }],
    )
}
fn fixture(alx: bool) -> Token {
    avec_voisin(alx, false)
}
fn avec_voisin(alx: bool, actif: bool) -> Token {
    peupler(alx, actif, None)
}
fn peupler(alx: bool, actif: bool, voisin: Option<Domaine>) -> Token {
    let mut slot = UNITES.lock();
    let nvme = voisin.is_some();
    if nvme {
        // Le superviseur a déjà préparé le voisin et figé sa page PCI.
        assert!(slot.is_empty());
    } else {
        slot.clear();
        initialiser();
    }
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
            classe: match (rid, nvme) {
                (24, true) => 0x010802,
                (24, false) => 0x010601,
                _ => 0x020000,
            },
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
            domaine(NIC, 1, alx, false, false),
            domaine(AUTRE, 2, alx, false, false),
            voisin.unwrap_or_else(|| {
                domaine(Group { unit: UNITE, group: 24 }, 3, false, true, false)
            }),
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

// Les seuls détenteurs de cette autorité de test vivent dans le binaire
// Darwin. Aucune construction à partir d'un reçu, aucune opération de port.
mod transition {
    #[cfg(remise_fermee)]
    mod continuite_efi {
        include!("remise_fermee.rs");
        #[cfg(prise_froide)]
        mod liaison_froide {
            include!("liaison_froide.rs");
        }
        #[cfg(prise_froide)]
        mod prise_froide {
            include!("prise_froide.rs");
        }
    }
    include!("reservation_duree.rs");
    include!("reservation_phy.rs");
    include!("reservation_activite.rs");
    include!("reservation_scellement.rs");
    use super::super::super::{port_oem::retrait::Autorite, suivi_irq::Suivi};
    use super::*;
    use crate::hardware::block::io::{Panne, depots, simuler};
    use crate::sched::process::ipc;
    use novaos_vtd_multi::Mapping;
    use reservation::{Issue, Phase, Publication};

    struct Lot {
        cible: acquits::Cible,
        pages: Vec<(u64, u64, u8)>,
    }
    use reservation::BorneRetrait::{self as Borne, *};
    const BORNES: [Borne; 12] = [
        Entree, Revocation, Masque, Drainage, PurgeAvant, Iec, PurgeApres, DmaAvant, DmaApres,
        Sources, Prets, Rendre,
    ];

    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    enum Ecart {
        Aucun,
        Origine,
        Garde,
        Agents,
        Droit,
        Inconnu,
        ArmePuisArrete,
        TraficSolde,
        PretRendu,
        DetteTx,
        DetteRx,
        Incident,
        Contradiction,
        Veto(Borne),
        Fin(Borne),
        Manque(usize),
        ImageAbsente,
        ImageDivergente,
        Pointeurs,
        Cause,
        SourcesOuvertes,
        PortPerdu,
        PriseLocale(Borne),
        ReposLocal(Borne),
        PretOmis,
        FeuilleFinale,
        TitreAncien,
        PlanEtranger,
        FileEtrangere,
        FermetureAuRetour,
        PerteAuRetour,
        ActiviteBme,
        TitulaireEtranger,
        TraitementTardif,
    }
    impl Regie {
        // Injection sur les allocations privées du banc. Le titre de la
        // régie reste favorable pour éprouver le contrôle local du Port.
        fn etat_local(&self, borne: Borne, normal: bool) {
            let Some(t) = &self.ram else { return };
            if self.ecart == Ecart::PriseLocale(borne) {
                if t.alx {
                    t.cfg.poser(4, if normal { 0x80100402 } else { 0x80100002 });
                } else {
                    t.bar.poser(0xf00, if normal { 32 } else { 0 });
                }
            }
            if self.ecart == Ecart::ReposLocal(borne) {
                if t.alx {
                    t.bar.poser(0x1410, u32::from(!normal));
                } else {
                    t.bar.poser(0x5f04, if normal { 4096 } else { 0 });
                }
            }
        }

        fn point(&self, nom: &str) -> Option<()> {
            let i = self.ordre.get();
            let (operation, commandes) = if self.ram.is_some() {
                [
                    ("révoquer", 2),
                    ("masquer", 2),
                    ("drainer", 2),
                    ("purger", 2),
                    ("purger", 3),
                    ("corroborer", 5),
                    ("fermer", 5),
                    ("confirmer", 5),
                    ("corroborer", 5),
                    ("solder", 5),
                    ("confirmer", 5),
                ][i]
            } else {
                [
                    ("révoquer", 2),
                    ("masquer", 2),
                    ("drainer", 2),
                    ("purger", 2),
                    ("purger", 3),
                    ("corroborer", 5),
                    ("fermer", 5),
                    ("confirmer", 5),
                    ("solder", 5),
                    ("corroborer", 5),
                    ("confirmer", 5),
                ][i]
            };
            assert_eq!(operation, nom);
            assert_eq!(depots().iter().filter(|x| x.0 == 4).count(), commandes);
            assert_eq!(self.initial, bilan());
            self.ordre.set(i + 1);
            (self.ecart != Ecart::Manque(i)).then_some(())
        }
    }
    fn retrait(alx: bool, ecart: Ecart, panne: Panne, attendu: Issue, n: usize) {
        std::thread::spawn(move || {
            let (t,mut l)=preparer(alx,panne);
            let avant=bilan();
            let mut a=regie(None);
            a.ecart=ecart;
            let issue=ipc::cycle(&mut a,&mut l);
            assert_eq!(issue,attendu,"{alx} {ecart:?} {panne:?}");
            let coups=depots();
            let qi: Vec<_>=coups.iter().filter(|x| x.0==4).map(|x| x.2).collect();
            assert_eq!(qi,&[48,80,112,160,208][..n]);
            let solde=bilan();
            let rendu=solde.1-avant.1;
            let nb=if alx {264} else {263};
            assert_eq!(rendu,if issue==Issue::Rendu {nb} else {0});
            assert_eq!(solde.0+rendu,avant.0);
            {
                let slot=UNITES.lock();
                let u=&slot[0];
                voisin(u);
                let d=&u.domaines[0];
                assert_eq!(d.route.is_some(),n==2);
                assert_eq!(d.did_present,n<5);
                assert!(!d.moteurs && !d.emprunt);
                if issue==Issue::Rendu {
                    assert!(d.irq.is_none() && d.token.is_none() && d.destination_privee.is_none());
                    assert!(d.pages.is_empty() && d.arbre.is_empty() && !d.quarantaine);
                    assert_eq!((u.queue,u.sequence),(208,5));
                    u.verifier().unwrap();
                    assert_eq!((a.ordre.get(),a.etapes.get()),(11,12));
                    assert!(a.suivi.disponible_pour_prise() && !a.isole);
                } else {
                    assert!(d.quarantaine && d.token==Some(t) && d.destination_privee==Some(1));
                    assert_eq!(d.irq,Some((6,0x56)));
                    assert_eq!((d.pages.len(),d.arbre.len()),(nb-5,5));
                    if matches!(issue,Issue::Conserve(Phase::Retrait(_))) {
                        assert!(a.isole && a.suivi.incident());
                    }
                }
            }
            assert_eq!(ipc::cycle(&mut a,&mut l),Issue::Refus);
            assert_eq!(ipc::lancer(Some((&mut a,&mut l)),71,false),Issue::Refus);
            if issue==Issue::Rendu {
                ipc::vide();
                assert!(retirer_ferme(t).is_err());
                let autre=ouvrir(NIC,8).unwrap();
                assert_ne!(t.epoch,autre.epoch);
                assert!(retirer_ferme(t).is_err());
                assert_eq!(UNITES.lock()[0].domaines[0].token,Some(autre));
                retirer_ferme(autre).unwrap();
            } else {
                ipc::expose(false);
                ipc::ancienne_annulation();
                assert!(ouvrir(NIC,8).is_err());
                assert!(retirer_ferme(t).is_err());
            }
            assert_eq!(solde,bilan());
            assert_eq!(coups,depots());
            println!("CYCLE alx={alx} ecart={ecart:?} panne={panne:?} issue={issue:?} qi={n} rendu={rendu} reserve={}",nb-rendu);
        }).join().unwrap();
    }
    fn refus(alx: bool, e: Ecart, p: Panne, b: Borne, n: usize) {
        retrait(alx, e, p, Issue::Conserve(Phase::Retrait(b)), n);
    }
    #[test]
    fn recu_ancien_sur_reservation_suivante() {
        for alx in [false, true] {
            let ancien = fixture(alx);
            let mut r = demander(ancien, alx).unwrap();
            annuler(ancien, &mut r).unwrap();
            let t = ouvrir(NIC, 8).unwrap();
            let suivant = demander(t, alx).unwrap();
            let mut l = lot(alx, Panne::Aucune);
            l.cible.epoque = t.epoch;
            let avant = bilan();
            assert!(!r.confirme(8) && !r.annuler_pour(8));
            assert!(suivant.confirme(8));
            ipc::rattacher(suivant, 3);
            ipc::refuser_ancien(r);
            assert_eq!(bilan(), avant);
            assert!(depots().is_empty());
            assert_eq!(ipc::cycle(&mut regie(None), &mut l), Issue::Rendu);
            ipc::vide();
            let n = if alx { 264 } else { 263 };
            assert_eq!(bilan(), (avant.0 - n, avant.1 + n));
            assert_eq!(t.epoch, ancien.epoch + 1);
            // Le témoin privé antérieur exige une QI vierge. Ici les
            // cinq WAIT ont été effectivement consommés sur la même unité.
            let slot = UNITES.lock();
            let u = &slot[0];
            u.verifier().unwrap();
            voisin(u);
            assert_eq!((u.queue, u.sequence), (208, 5));
            assert_eq!(u.service[1].mem.r64(8 * 16), 0);
            assert_eq!(u.service[2].mem.r64(6 * 16), 0);
            println!("EPOQUE alx={alx} ancienne=1 courante=2 refus=1 rendu={n} qi=5");
        }
    }
    #[test]
    fn immediat_une_seule_fois() {
        for alx in [false, true] {
            retrait(alx, Ecart::Aucun, Panne::Aucune, Issue::Rendu, 5);
            retrait(
                alx,
                Ecart::Aucun,
                Panne::Attente(1),
                Issue::Conserve(Phase::Contextes),
                1,
            );
            retrait(
                alx,
                Ecart::Aucun,
                Panne::Attente(2),
                Issue::Conserve(Phase::Route),
                2,
            );
        }
    }
    #[test]
    fn histoire_et_maitrise() {
        for alx in [false, true] {
            for e in [
                Ecart::Origine,
                Ecart::Garde,
                Ecart::Agents,
                Ecart::Droit,
                Ecart::Inconnu,
                Ecart::ArmePuisArrete,
                Ecart::TraficSolde,
                Ecart::PretRendu,
            ] {
                refus(alx, e, Panne::Aucune, Entree, 2);
            }
            for e in [Ecart::DetteTx, Ecart::DetteRx] {
                refus(alx, e, Panne::Aucune, Prets, 5);
            }
            refus(alx, Ecart::Incident, Panne::Aucune, PurgeApres, 3);
            refus(alx, Ecart::Contradiction, Panne::Aucune, Rendre, 5);
        }
    }
    #[test]
    fn fermeture_ou_perte_a_chaque_borne() {
        for alx in [false, true] {
            for (b, n) in BORNES.into_iter().zip([2, 2, 2, 2, 2, 3, 3, 4, 5, 5, 5, 5]) {
                for e in [Ecart::Veto(b), Ecart::Fin(b)] {
                    refus(alx, e, Panne::Aucune, b, n);
                }
            }
        }
    }
    #[test]
    fn preuves_et_acquittements_absents() {
        for alx in [false, true] {
            for (i, (b, n)) in [
                (Revocation, 2),
                (Masque, 2),
                (Drainage, 2),
                (PurgeAvant, 2),
                (PurgeApres, 3),
                (Sources, 5),
                (Sources, 5),
                (Sources, 5),
                (Prets, 5),
                (Rendre, 5),
                (Rendre, 5),
            ]
            .into_iter()
            .enumerate()
            {
                refus(alx, Ecart::Manque(i), Panne::Aucune, b, n);
            }
            for (s, b) in [(3, Iec), (4, DmaAvant), (5, DmaApres)] {
                for p in [Panne::Attente(s), Panne::Relire(s), Panne::Fermeture(s)] {
                    refus(alx, Ecart::Aucun, p, b, s as usize);
                }
            }
        }
    }
    use super::super::super::{
        port_oem::Port,
        suivi_irq::files::anneaux::{MotAnneau, PlanAnneaux},
    };
    use reservation::{BorneProgrammation as Etape, ProgrammationAnneaux, VuePubliee};
    use std::cell::{RefCell, UnsafeCell};

    #[derive(Debug, Clone, Copy, PartialEq, Eq)]
    enum Faute {
        Aucune,
        Epoque,
        Autre,
        DernierMot,
        BaseAnneau,
        FermeturePage,
        Largeur,
        DerniereBase,
        DroitFinal,
        FeuilleModifiee,
        TitrePrise,
        Page,
        Bme,
        Moteur,
        Agents,
        Heritage,
        Initialisation,
        Sem,
        DepotIgnore,
        Relecture,
        AncienMot,
        SansSource,
        SourcePerdue,
        SansImage,
        Image,
        Veto(Etape),
        Fin(Etape),
    }
    #[repr(align(4096))]
    struct RegionRam(UnsafeCell<[u32; 32768]>);
    impl RegionRam {
        fn adresse(&self) -> usize {
            self.0.get().cast::<u32>() as usize
        }
        fn lire(&self, o: usize) -> u32 {
            assert!(o % 4 == 0 && o < 131072);
            unsafe { self.0.get().cast::<u32>().add(o / 4).read_volatile() }
        }
        fn poser(&self, o: usize, v: u32) {
            assert!(o % 4 == 0 && o < 131072);
            unsafe { self.0.get().cast::<u32>().add(o / 4).write_volatile(v) }
        }
    }
    // Seule l'instance de test crée les vues de RAM et l'autorité.
    // Les zones et le port restent détenus après le dernier contrôle.
    struct Transport {
        sonde: Option<Arc<SondePlan>>,
        moteur: RefCell<()>,
        ecarte: RefCell<Option<Port<'static, u64>>>,
        port: RefCell<Option<Port<'static, u64>>>,
        cfg: Box<RegionRam>,
        bar: Box<RegionRam>,
        cible: acquits::Cible,
        alx: bool,
        faute: Faute,
        ecrits: Cell<usize>,
        lus: Cell<usize>,
        image: Cell<Option<[u32; 9]>>,
        etape: Cell<Etape>,
        actif: Cell<bool>,
        pages: Cell<usize>,
        derniere: (Region, usize),
        emprunts: Cell<usize>,
        ordres: Cell<usize>,
        pointeurs: Cell<bool>,
        source: Cell<bool>,
        derniere_borne: Cell<Option<Borne>>,
    }
    const fn titres(id: u32, cr: u32) -> [(u16, u32); 7] {
        [
            (0, id),
            (4, 0x80100402),
            (8, cr),
            (12, 0),
            (16, 0x80000000),
            (52, 128),
            (128, 0x30001),
        ]
    }
    const TGP: [(u16, u32); 7] = titres(0x15fc8086, 0x02000020);
    const ALX: [(u16, u32); 7] = titres(0xe0a11969, 0x02000010);
    impl Transport {
        fn neuf(cible: acquits::Cible, alx: bool, faute: Faute) -> Self {
            let t = Self {
                sonde: None,
                moteur: RefCell::new(()),
                ecarte: RefCell::new(None),
                port: RefCell::new(None),
                cfg: Box::new(RegionRam(UnsafeCell::new([0; 32768]))),
                bar: Box::new(RegionRam(UnsafeCell::new([0; 32768]))),
                cible,
                alx,
                faute,
                ecrits: Cell::new(0),
                lus: Cell::new(0),
                image: Cell::new(None),
                etape: Cell::new(Etape::Plan),
                actif: Cell::new(false),
                pages: Cell::new(0),
                emprunts: Cell::new(0),
                ordres: Cell::new(0),
                pointeurs: Cell::new(false),
                source: Cell::new(true),
                derniere_borne: Cell::new(None),
                derniere: {
                    let slot = UNITES.lock();
                    let d = &slot[0].domaines[0];
                    let a = RX + 127 * 4096;
                    let mut table = d.arbre[0];
                    for shift in [39, 30, 21] {
                        let mot = table.mem.r64(((a >> shift) & 511) as usize * 8);
                        table = *d.arbre.iter().find(|f| f.pa == mot & !4095).unwrap();
                    }
                    (table.mem, ((a >> 12) & 511) as usize * 8)
                },
            };
            for (o, v) in if alx { ALX } else { TGP } {
                t.cfg.poser(o as usize, v);
            }
            if !alx {
                t.bar.poser(0x5f04, 4096);
            }
            t
        }
        // Attendu indépendant du pilote et de la prescription du noyau.
        fn attendu(&self) -> PlanAnneaux {
            let mots = if self.alx {
                [
                    (0x1544, 0),
                    (0x1580, 4096),
                    (0x1584, 256),
                    (0x1540, 0),
                    (0x1550, 8192),
                    (0x1560, 256),
                    (0x1564, 2048),
                    (0x1568, 12288),
                    (0x1578, 256),
                    (0x1534, 1),
                ]
            } else {
                [
                    (0x3800, 4096),
                    (0x3804, 0),
                    (0x3808, 4096),
                    (0x3810, 0),
                    (0x3818, 0),
                    (0x2800, 8192),
                    (0x2804, 0),
                    (0x2808, 4096),
                    (0x2810, 0),
                    (0x2818, 0),
                ]
            };
            mots.map(|(o, v)| (o, 32, v))
        }
    }
    impl Regie {
        fn transport(&self) -> &Transport {
            self.ram.as_ref().unwrap()
        }
    }
    impl ProgrammationAnneaux<u64> for Regie {
        fn bases(&self, c: acquits::Cible) -> Option<Bases> {
            let t = self.transport();
            (c == t.cible).then_some(bases(t.alx))
        }
        fn apres_depot(&self, c: acquits::Cible, m: MotAnneau) -> Option<()> {
            let t = self.transport();
            assert!(t.actif.get() && c == t.cible && self.suivi.ouvert());
            let i = t.ecrits.get();
            let plan = t.attendu();
            assert_eq!(m, plan[i]);
            assert_eq!(t.pages.get(), if t.alx { 1 } else { 6 });
            assert_eq!(t.cfg.lire(4), 0x80100402);
            if !t.alx {
                assert_eq!(t.bar.lire(0xf00), 32);
            }
            assert_eq!(t.bar.lire(m.0 as usize), m.2);
            if t.faute == Faute::DepotIgnore && m.0 == if t.alx { 0x1580 } else { 0x3800 } {
                assert_ne!(m.2, 0);
                t.bar.poser(m.0 as usize, 0); // registre conservant sa valeur initiale
            }
            if t.faute == Faute::Relecture && i == 4 {
                t.bar.poser(m.0 as usize, m.2 ^ 1);
            }
            if let Some(o) = self.activite() {
                o.mots[i].store(t.bar.lire(m.0 as usize), SeqCst);
            }
            t.ecrits.set(i + 1);
            if let Some(h) = &t.sonde {
                h.ecrits.store(i + 1, SeqCst);
            }
            if (!t.alx && i == 0) || (t.alx && i == 9) {
                t.pointeurs.set(true);
            }
            if i == 0 && t.faute == Faute::FeuilleModifiee {
                // Inversion de permission dans la dernière feuille RX représentée.
                // Le reçu et les observations de la régie restent inchangés.
                let (table, o) = t.derniere;
                let mot = table.r64(o);
                assert_eq!(mot & 3, 2);
                table.w64(o, mot ^ 3);
            }
            if i == 4 && t.faute == Faute::AncienMot {
                t.bar.poser(plan[0].0 as usize, 42);
            }
            if t.alx && i == 9 {
                assert_eq!(t.lus.get(), 18);
                // Le modèle capture neuf registres, indépendamment de l'écho de l'impulsion.
                let mut copie = core::array::from_fn(|j| t.bar.lire(plan[j].0 as usize));
                if t.faute == Faute::Image {
                    copie[8] ^= 1;
                }
                if t.faute != Faute::SansImage {
                    t.image.set(Some(copie));
                }
            }
            Some(())
        }
        fn apres_lecture(&self, c: acquits::Cible, o: u16, valeur: u32) -> Option<()> {
            let t = self.transport();
            assert!(t.actif.get() && c == t.cible);
            let i = t.lus.get();
            let n = if t.alx { 9 } else { 10 };
            assert_eq!(o, t.attendu()[i % n].0);
            t.lus.set(i + 1);
            if let Some(h) = &t.sonde {
                h.lus.store(i + 1, SeqCst);
            }
            assert_eq!(valeur, t.bar.lire(o as usize));
            Some(())
        }
        fn charge_alx(&self, c: acquits::Cible) -> Option<[u32; 9]> {
            let t = self.transport();
            assert!(t.actif.get() && c == t.cible && t.alx && t.ecrits.get() == 10);
            t.image.get()
        }
        fn verifier_programmation(
            &self,
            cle: &u64,
            lot: &Lot,
            v: &VuePubliee<'_>,
            _: &PlanAnneaux,
            b: Etape,
        ) -> Option<()> {
            let t = self.transport();
            t.etape.set(b);
            assert_eq!(v.cible, t.cible);
            assert_eq!(bilan(), self.initial);
            (self.verifier_lot(cle, lot, v.canal, v.cible, v.destination, v.cartes)? == v.bar)
                .then_some(())?;
            if t.faute == Faute::Fin(b) {
                ipc::fermeture();
            }
            if b == Etape::Acces(4) && t.faute == Faute::Sem {
                if t.alx {
                    t.cfg.poser(4, 0x80100002);
                } else {
                    t.bar.poser(0xf00, 0);
                }
            }
            let dernier = v.cartes.last()?.traduction;
            (t.faute != Faute::Veto(b)
                && !matches!(
                    t.faute,
                    Faute::Agents | Faute::Heritage | Faute::Initialisation
                )
                && dernier.iova
                    == RX
                        + 127 * 4096
                        + if t.faute == Faute::DerniereBase {
                            4096
                        } else {
                            0
                        }
                && dernier.droits
                    == if t.faute == Faute::DroitFinal {
                        Droits::Lecture
                    } else {
                        Droits::Ecriture
                    })
            .then_some(())
        }
        fn verifier_prise(&self, _: &u64, _: &Lot, _: &VuePubliee<'_>) -> Option<()> {
            (self.transport().faute != Faute::TitrePrise).then_some(())
        }
        fn page_active(&self, bus: u64, va: usize) -> Option<()> {
            let t = self.transport();
            if t.faute == Faute::FermeturePage && t.etape.get() == Etape::Acces(4) {
                ipc::fermeture();
            }
            let p = va.checked_sub(t.bar.adresse())?;
            assert!(if t.alx {
                p == 4096
            } else {
                matches!(p, 8192 | 12288)
            });
            assert_eq!(bus, 0x80000000 + p as u64);
            t.pages.set(t.pages.get() | (1 << (p / 4096 - 1)));
            (t.faute != Faute::Page || (!t.alx && p == 8192)).then_some(())
        }
        fn observation_charge_disponible(&self, c: acquits::Cible) -> Option<()> {
            let t = self.transport();
            assert!(t.alx && c == t.cible);
            (t.faute != Faute::SansSource
                && !(t.faute == Faute::SourcePerdue && t.etape.get() == Etape::Acces(29)))
            .then_some(())
        }
        fn avec_port(&self, action: impl FnOnce(&mut Port<'_, u64>) -> Option<()>) -> Option<()> {
            let port = self.port_neuf()?;
            let t = self.transport();
            let mut p = t.port.try_borrow_mut().ok()?;
            if p.is_some() {
                return None;
            }
            *p = Some(port);
            if let Some(h) = &t.sonde {
                assert_eq!(h.prises.fetch_add(1, SeqCst), 0);
                h.adresse
                    .store(std::ptr::from_ref(p.as_ref()?).addr(), SeqCst);
            }
            t.actif.set(true);
            let res = action(p.as_mut()?);
            if let Some(s) = &self.phy {
                s.io.store(p.as_ref()?.io_locales.load(SeqCst), SeqCst);
            }
            t.actif.set(false);
            res
        }
    }
    impl Regie {
        fn port_neuf(&self) -> Option<Port<'static, u64>> {
            let t = self.transport();
            let (id, cr) = t.cible.pci;
            if t.actif.get() || t.port.try_borrow().ok()?.is_some() || t.emprunts.get() != 0 {
                return None;
            }
            assert_eq!(t.emprunts.replace(1), 0);
            // RAM alignée exclusivement détenue par le banc, aucun MMIO physique.
            let port = unsafe {
                Port::lier(
                    71,
                    t.cfg.adresse(),
                    t.bar.adresse(),
                    131072,
                    0x80000000,
                    id,
                    cr,
                    if t.alx { &ALX } else { &TGP },
                )?
            };
            if t.faute == Faute::Bme {
                t.cfg.poser(4, 0x80100406);
            }
            if t.faute == Faute::Moteur {
                t.bar.poser(if t.alx { 0x1480 } else { 0x100 }, 2);
            }
            Some(port)
        }
    }

    impl reservation::FinProgrammee<'static, u64> for Regie {
        fn extraire_port(&mut self) -> Option<Port<'static, u64>> {
            if self.ecart == Ecart::PretOmis || self.transport().emprunts.get() != 0 {
                return None;
            }
            let port = self.port_neuf()?;
            assert!(!self.transport().actif.replace(true));
            Some(port)
        }
        fn ranger_port(&mut self, port: Port<'static, u64>) -> Option<()> {
            self.ranger_exclusif(port)
        }
        fn verifier_fin_programmee(
            &self,
            _: &u64,
            lot: &Lot,
            v: &VuePubliee<'_>,
            plan: &PlanAnneaux,
            b: Borne,
        ) -> Option<()> {
            let t = self.transport();
            assert_eq!(t.emprunts.get(), 1);
            assert_eq!(t.actif.get(), b != Rendre);
            assert_eq!(t.port.borrow().is_some(), b == Rendre);
            assert_eq!(t.etape.get(), Etape::Retour);
            assert_eq!(t.ecrits.get(), 10);
            assert_eq!(t.lus.get(), if t.alx { 18 } else { 20 });
            assert_eq!(bilan(), self.initial);
            assert_eq!(v.cible, lot.cible);
            assert_eq!(*plan, t.attendu());
            assert_eq!(
                t.derniere_borne.replace(Some(b)),
                if b == Entree {
                    None
                } else {
                    bornes(t.alx).take_while(|x| *x != b).last()
                }
            );
            if b == Entree {
                assert!(self.suivi.ouvert() && t.pointeurs.get());
                if self.ecart == Ecart::Cause {
                    self.suivi.signaler(true);
                }
                if self.ecart == Ecart::ImageAbsente {
                    t.image.set(None);
                }
                if self.ecart == Ecart::ImageDivergente {
                    let mut m = t.image.get()?;
                    m[8] ^= 1;
                    t.image.set(Some(m));
                }
            }
            // Une apparente restauration à la borne suivante ne doit pas
            // réhabiliter un état local invalide observé avant cette borne.
            if matches!(b, Drainage | Sources) {
                self.etat_local(b, true);
            }
            if b == Arret(0) && self.ecart == Ecart::PortPerdu {
                if t.alx {
                    t.cfg.poser(4, 0x80100002);
                } else {
                    t.bar.poser(0xf00, 0);
                }
            }
            if b == AvantRetour && self.ecart == Ecart::FeuilleFinale {
                let (table, o) = t.derniere;
                table.w64(o, table.r64(o) ^ 3);
            }
            // L'image vient de l'impulsion de charge, les pointeurs du
            // modèle ne sont neutralisés que par son événement de drainage.
            if t.alx && t.image.get()? != core::array::from_fn(|i| plan[i].2) {
                return None;
            }
            if matches!(b, Entree | Revocation | Masque | Arret(_) | Repos) {
                assert!(t.pointeurs.get());
            } else if t.pointeurs.get() {
                return None;
            }
            if matches!(b, Sources | Prets | AvantRetour | RetourPort | Rendre) && t.source.get() {
                return None;
            }
            if b == RetourPort && self.ecart == Ecart::TraitementTardif {
                self.suivi.signaler(true);
            }
            (t.cible == v.cible).then_some(())
        }
    }
    fn bornes(alx: bool) -> impl Iterator<Item = Borne> {
        [Entree, Revocation, Masque]
            .into_iter()
            .chain((0..if alx { 4 } else { 3 }).map(Arret))
            .chain([
                Repos,
                Drainage,
                PurgeAvant,
                Iec,
                PurgeApres,
                DmaAvant,
                DmaApres,
                Sources,
                Prets,
                AvantRetour,
                RetourPort,
                Rendre,
            ])
    }
    fn ouvrir_pilote(alx: bool, l: &Lot) -> (ethernet_pci::port::Port, ethernet_v1::Binding) {
        use ethernet_pci::{
            domaine::{Carte, Region, Sens::*},
            port,
            selection::Profil,
        };
        let c = l.cible;
        let bail = ethernet_v1::Binding {
            boot: c.boot,
            port: 71,
            owner: c.titulaire,
            incarnation: c.incarnation,
            channel: 43,
            epoch: c.epoque,
        };
        let profil = if alx { Profil::AlxB0 } else { Profil::I219Tgp };
        let sens = if alx { Lire } else { DescripteurMixte };
        let carte = Carte {
            tx: Region {
                base: 4096,
                pages: 1,
                sens,
            },
            rx: Region {
                base: 8192,
                pages: 1,
                sens,
            },
            retours: alx.then_some(Region {
                base: 12288,
                pages: 1,
                sens: Ecrire,
            }),
            donnees_tx: Region {
                base: TX,
                pages: 128,
                sens: Lire,
            },
            donnees_rx: Region {
                base: RX,
                pages: 128,
                sens: Ecrire,
            },
        };
        carte
            .correspond(
                profil,
                l.pages.iter().map(|&(i, _, d)| {
                    (
                        i,
                        match d {
                            1 => Lire,
                            2 => Ecrire,
                            3 => DescripteurMixte,
                            _ => panic!(),
                        },
                    )
                }),
            )
            .unwrap();
        let pilote = port::Port::ouvrir(profil, bail, carte, [2; 6], [4; 6], 0x88b5).unwrap();
        (pilote, bail)
    }
    fn programme(alx: bool, f: Faute, depots_attendus: usize) {
        std::thread::spawn(move || {
            let (token, mut l) = preparer(alx, Panne::Aucune);
            let ancien = bilan();
            let mut r = regie(None);
            r.ram = Some(Transport::neuf(l.cible, alx, f));
            let c = l.cible;
            let (mut pilote, bail) = ouvrir_pilote(alx, &l);
            let mut issue = Issue::Refus;
            let transmis = pilote.soumettre_anneaux(bail, |lot| {
                let mut plan = lot.map(|m| (m.offset, m.bits, m.valeur));
                assert_eq!(plan, r.transport().attendu());
                let mut origine = c;
                match f {
                    Faute::Autre => origine.titulaire += 1,
                    Faute::Epoque => origine.epoque += 1,
                    Faute::DernierMot => plan[9].2 ^= 1,
                    Faute::BaseAnneau => plan[if alx { 7 } else { 5 }].2 = 0x4000,
                    Faute::Largeur => plan[9].1 = 16,
                    _ => (),
                }
                issue = ipc::programmer(&mut r, &mut l, reservation::Cycle::anneaux(origine, plan));
                issue == Issue::Programme
            });
            assert_eq!(
                transmis.is_ok(),
                f == Faute::Aucune,
                "{alx} {f:?} {issue:?}"
            );
            assert!(
                pilote
                    .soumettre_anneaux(bail, |_| panic!("second dépôt"))
                    .is_err()
            );
            if f == Faute::Aucune {
                assert_eq!(issue, Issue::Programme);
                assert_eq!(r.transport().lus.get(), if alx { 18 } else { 20 });
                assert_eq!(r.transport().etape.get(), Etape::Retour);
            } else {
                assert!(matches!(issue, Issue::Conserve(_)) && r.suivi.incident() && r.isole);
            }
            let e = r.transport().ecrits.get();
            assert_eq!(e, depots_attendus, "{alx} {f:?} {issue:?}");
            let plan = r.transport().attendu();
            assert_eq!(
                ipc::programmer(&mut r, &mut l, reservation::Cycle::anneaux(c, plan)),
                Issue::Refus
            );
            assert_eq!(ipc::cycle(&mut r, &mut l), Issue::Refus);
            assert_eq!(
                ipc::programmer(
                    &mut r,
                    &mut l,
                    reservation::Cycle::anneaux_et_retrait(c, plan)
                ),
                Issue::Refus
            );
            ipc::ancienne_annulation();
            ipc::expose(f == Faute::Aucune);
            assert_eq!(r.transport().ecrits.get(), e);
            assert_eq!(bilan(), ancien);
            let slot = UNITES.lock();
            let u = &slot[0];
            voisin(u);
            let d = &u.domaines[0];
            assert_eq!(d.token, Some(token));
            assert_eq!((u.queue, u.sequence), (80, 2));
            assert!(d.quarantaine && d.did_present && !d.moteurs && !d.emprunt);
            assert_eq!(d.route, Some((0x56, 1)));
            assert_eq!(
                (d.pages.len(), d.arbre.len()),
                (if alx { 259 } else { 258 }, 5)
            );
            println!(
                "PROG alx={alx} cas={f:?} ecrits={e} lus={} reserve={} rendu=0 qi=2 voisin=1",
                r.transport().lus.get(),
                d.pages.len() + 5
            );
        })
        .join()
        .unwrap();
    }

    #[test]
    fn programmation_privee_et_exclusion_du_retrait() {
        use self::Faute::*;
        for alx in [false, true] {
            programme(alx, Aucune, 10);
            for f in [
                Epoque,
                Autre,
                DernierMot,
                BaseAnneau,
                Largeur,
                DerniereBase,
                DroitFinal,
                TitrePrise,
                Page,
                Bme,
                Moteur,
                Agents,
                Heritage,
                Initialisation,
            ] {
                programme(alx, f, 0);
            }
            programme(alx, FermeturePage, 1);
            programme(alx, FeuilleModifiee, 1);
            programme(alx, Sem, 1);
            programme(alx, DepotIgnore, if alx { 2 } else { 1 });
            programme(alx, Relecture, 5);
            programme(alx, AncienMot, if alx { 9 } else { 10 });
            if alx {
                programme(true, SansSource, 0);
                programme(true, SourcePerdue, 9);
                programme(true, SansImage, 10);
                programme(true, Image, 10);
            }
        }
    }

    #[test]
    fn perte_a_chaque_borne() {
        use Etape::*;
        for alx in [false, true] {
            for panne in [Faute::Veto, Faute::Fin] {
                for b in [Plan, Prise, Detention, Fin, Retour] {
                    programme(
                        alx,
                        panne(b),
                        if matches!(b, Fin | Retour) { 10 } else { 0 },
                    );
                }
                for i in 1..=if alx { 31 } else { 32 } {
                    let n = if alx && i >= 30 {
                        10
                    } else {
                        ((i - 1) / 2).min(if alx { 9 } else { 10 })
                    };
                    programme(alx, panne(Acces(i)), n as usize);
                }
            }
        }
    }

    fn sortie(alx: bool, ecart: Ecart, panne: Panne, n: usize) {
        std::thread::spawn(move || scenario_sortie(alx, ecart, panne, n))
            .join()
            .unwrap();
    }
    fn scenario_sortie(alx: bool, ecart: Ecart, panne: Panne, n: usize) {
        let (token, mut l) = if ecart == Ecart::Aucun && panne == Panne::Aucune {
            let precedent = fixture(alx);
            let mut perime = demander(precedent, alx).unwrap();
            annuler(precedent, &mut perime).unwrap();
            let token = ouvrir(NIC, 8).unwrap();
            assert_ne!(token.epoch, precedent.epoch);
            let courant = demander(token, alx).unwrap();
            let mut l = lot(alx, panne);
            l.cible.epoque = token.epoch;
            let solde = bilan();
            ipc::rattacher(courant, 3);
            ipc::refuser_ancien(perime);
            assert_eq!(bilan(), solde);
            assert!(depots().is_empty());
            (token, l)
        } else {
            preparer(alx, panne)
        };
        let ancien = bilan();
        let c = l.cible;
        let (mut pilote, bail) = ouvrir_pilote(alx, &l);
        let mut r = regie(None);
        r.ecart = ecart;
        r.ram = Some(Transport::neuf(c, alx, Faute::Aucune));
        let mut issue = Issue::Refus;
        let ok = ecart == Ecart::Aucun && panne == Panne::Aucune;
        let attendu = r.transport().attendu();
        let transmis = pilote.soumettre_anneaux(bail, |lot| {
            let mut plan = lot.map(|m| (m.offset, m.bits, m.valeur));
            assert_eq!(plan, attendu);
            let mut origine = c;
            match ecart {
                Ecart::TitreAncien => origine.epoque += 1,
                Ecart::PlanEtranger => plan[9].2 ^= 1,
                Ecart::FileEtrangere => origine.service[2] ^= 4096,
                Ecart::TitulaireEtranger => origine.titulaire += 1,
                _ => (),
            }
            issue = ipc::programmer(
                &mut r,
                &mut l,
                reservation::Cycle::anneaux_et_retrait(origine, plan),
            );
            issue == Issue::Rendu
        });
        assert_eq!(transmis.is_ok(), ok, "{alx} {ecart:?} {panne:?} {issue:?}");
        let coups = depots();
        let qi: Vec<_> = coups.iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
        assert_eq!(
            qi,
            &[48, 80, 112, 160, 208][..n],
            "{ecart:?} {panne:?} {issue:?}"
        );
        let nb = if alx { 264 } else { 263 };
        let solde = bilan();
        let rendu = solde.1 - ancien.1;
        assert_eq!(rendu, if ok { nb } else { 0 });
        assert_eq!(solde.0 + rendu, ancien.0);
        let t = r.transport();
        let rejete = matches!(
            ecart,
            Ecart::PretOmis
                | Ecart::TitreAncien
                | Ecart::PlanEtranger
                | Ecart::FileEtrangere
                | Ecart::TitulaireEtranger
        );
        assert_eq!(t.emprunts.get(), usize::from(!rejete));
        assert_eq!(t.ecrits.get(), if rejete { 0 } else { 10 });
        assert!(!t.actif.get());
        assert_eq!(t.port.borrow().is_some(), !rejete);
        let prise_perdue = matches!(ecart, Ecart::PortPerdu | Ecart::PriseLocale(_));
        if let Ecart::PriseLocale(b) | Ecart::ReposLocal(b) = ecart {
            assert_eq!(
                t.derniere_borne.get(),
                Some(if b == Drainage { Repos } else { DmaApres })
            );
            if ecart == Ecart::ReposLocal(b) {
                assert_eq!(
                    t.bar.lire(if alx { 0x1410 } else { 0x5f04 }),
                    u32::from(alx)
                );
            }
        }
        assert_eq!(
            t.cfg.lire(4),
            if alx && prise_perdue {
                0x80100002
            } else {
                0x80100402
            }
        );
        if !rejete {
            assert!(reservation::FinProgrammee::extraire_port(&mut r).is_none());
        }
        let t = r.transport();
        let ordres = t.ordres.get();
        let dep = t.ecrits.get();
        let sw = t.bar.lire(0xf00);
        if !alx {
            let rendu_local = matches!(t.derniere_borne.get(), Some(RetourPort | Rendre))
                || matches!(
                    ecart,
                    Ecart::Fin(RetourPort) | Ecart::Veto(RetourPort) | Ecart::Manque(10)
                );
            assert_eq!(
                sw,
                if dep == 0 || rendu_local || prise_perdue {
                    0
                } else {
                    32
                },
                "{ecart:?}"
            );
        }
        {
            let slot = UNITES.lock();
            let u = &slot[0];
            voisin(u);
            let d = &u.domaines[0];
            assert!(!d.moteurs && !d.emprunt);
            assert_eq!(d.route.is_some(), n == 2);
            assert_eq!(d.did_present, n < 5);
            if ok {
                assert_eq!(issue, Issue::Rendu);
                assert_eq!(ordres, if alx { 4 } else { 3 });
                assert_eq!(r.etapes.get(), bornes(alx).count());
                assert_eq!(r.ordre.get(), 11);
                assert!(!t.pointeurs.get() && !t.source.get() && sw == 0);
                assert!(!r.suivi.disponible_pour_prise() && r.suivi.scelle_avec(0) && !r.isole);
                assert!(d.pages.is_empty() && d.arbre.is_empty() && d.token.is_none());
                assert!(!d.quarantaine && d.irq.is_none() && d.destination_privee.is_none());
                assert_eq!((u.queue, u.sequence), (208, 5));
                u.verifier().unwrap();
            } else {
                assert!(matches!(issue, Issue::Conserve(_)) && r.isole && r.suivi.incident());
                assert!(d.quarantaine && d.token == Some(token) && d.destination_privee == Some(1));
                assert_eq!(d.irq, Some((6, 0x56)));
                assert_eq!((d.pages.len(), d.arbre.len()), (nb - 5, 5));
            }
        }
        assert_eq!(
            ipc::programmer(
                &mut r,
                &mut l,
                reservation::Cycle::anneaux_et_retrait(c, attendu)
            ),
            Issue::Refus
        );
        assert_eq!(ipc::cycle(&mut r, &mut l), Issue::Refus);
        assert!(retirer_ferme(token).is_err());
        if ok {
            ipc::vide();
            let autre = ouvrir(NIC, 8).unwrap();
            assert_ne!(token.epoch, autre.epoch);
            assert!(retirer_ferme(token).is_err());
            assert_eq!(UNITES.lock()[0].domaines[0].token, Some(autre));
            retirer_ferme(autre).unwrap();
        } else {
            ipc::ancienne_annulation();
            ipc::expose(false);
            assert!(ouvrir(NIC, 8).is_err());
        }
        assert_eq!(bilan(), solde);
        assert_eq!(depots(), coups);
        if ok {
            println!(
                "RENDU alx={alx} epoque={} did={} index={} vecteur={} pages={} tables=5 bornes={} rappels={} qi={qi:?} prets_port={} restants={} voisin=1",
                c.epoque,
                c.did,
                c.index,
                c.vecteur,
                nb - 5,
                r.etapes.get(),
                r.ordre.get(),
                r.transport().emprunts.get(),
                nb - rendu
            );
        }
        println!(
            "SORTIE alx={alx} ecart={ecart:?} panne={panne:?} issue={issue:?} ecrits={dep} ordres={ordres} sw={sw} qi={n} rendu={rendu} reserve={} voisin=1",
            nb - rendu
        );
    }
    #[test]
    fn retrait_sans_activite_verifie_encore_le_port() {
        for alx in [false, true] {
            for (b, n) in [(Drainage, 2), (Sources, 5)] {
                sortie(alx, Ecart::PriseLocale(b), Panne::Aucune, n);
                sortie(alx, Ecart::ReposLocal(b), Panne::Aucune, n);
            }
        }
    }

    #[test]
    fn retrait_programme_sous_titre() {
        for alx in [false, true] {
            sortie(alx, Ecart::Aucun, Panne::Aucune, 5);
            for e in [
                Ecart::Origine,
                Ecart::Garde,
                Ecart::Droit,
                Ecart::Agents,
                Ecart::Inconnu,
                Ecart::ArmePuisArrete,
                Ecart::ActiviteBme,
                Ecart::TraficSolde,
                Ecart::PretRendu,
                Ecart::TitreAncien,
                Ecart::TitulaireEtranger,
                Ecart::PlanEtranger,
                Ecart::FileEtrangere,
                Ecart::PretOmis,
                Ecart::PortPerdu,
                Ecart::Cause,
                Ecart::Pointeurs,
            ] {
                sortie(alx, e, Panne::Aucune, 2);
            }
            if alx {
                for e in [Ecart::ImageAbsente, Ecart::ImageDivergente] {
                    sortie(alx, e, Panne::Aucune, 2);
                }
            }
            for e in [
                Ecart::SourcesOuvertes,
                Ecart::Contradiction,
                Ecart::DetteTx,
                Ecart::DetteRx,
                Ecart::FeuilleFinale,
                Ecart::FermetureAuRetour,
                Ecart::PerteAuRetour,
                Ecart::TraitementTardif,
            ] {
                sortie(alx, e, Panne::Aucune, 5);
            }
            sortie(alx, Ecart::Incident, Panne::Aucune, 3);
        }
    }
    #[test]
    fn bornes_et_acquittements_programmes() {
        for alx in [false, true] {
            for b in bornes(alx) {
                let n = match b {
                    Entree | Revocation | Masque | Arret(_) | Repos | Drainage | PurgeAvant => 2,
                    Iec | PurgeApres => 3,
                    DmaAvant => 4,
                    _ => 5,
                };
                for e in [Ecart::Veto(b), Ecart::Fin(b)] {
                    sortie(alx, e, Panne::Aucune, n);
                }
            }
            for i in 0..(if alx { 15 } else { 14 }) {
                sortie(
                    alx,
                    Ecart::Manque(i),
                    Panne::Aucune,
                    match i {
                        0..=3 | 11.. => 2,
                        4 => 3,
                        _ => 5,
                    },
                );
            }
            for i in 3..=5 {
                for p in [Panne::Attente(i), Panne::Relire(i), Panne::Fermeture(i)] {
                    sortie(alx, Ecart::Aucun, p, i as usize);
                }
            }
        }
    }

    struct Regie {
        secours: Option<Port<'static, u64>>,
        ram: Option<Transport>,
        phy: Option<Arc<SondePhy>>,
        reseau: Option<ActifRam>,
        ecart: Ecart,
        ordre: Cell<usize>,
        etapes: Cell<usize>,
        initial: (usize, usize),
        isole: bool,
        suivi: Suivi,
        refus: Option<Phase>,
        appels: Cell<u8>,
        alias: u16,
        destination: u32,
    }
    impl reservation::Exclusif for Regie {}
    impl Publication<u64> for Regie {
        fn verifier_publication(
            &self,
            cle: &u64,
            lot: &Lot,
            canal: u64,
            c: acquits::Cible,
            dest: u32,
            cartes: &[Mapping],
            phase: Phase,
        ) -> Option<(u64, usize)> {
            let i = self.appels.get();
            assert_eq!(
                phase,
                [Phase::Avant, Phase::Contextes, Phase::Route][usize::from(i)]
            );
            self.appels.set(i + 1);
            #[cfg(remise_fermee)]
            continuite_efi::intercaler();
            if Some(phase) == self.refus {
                return None;
            }
            self.verifier_lot(cle, lot, canal, c, dest, cartes)
        }
        fn verifier_retrait_non_arme(
            &self,
            cle: &u64,
            lot: &Lot,
            canal: u64,
            c: acquits::Cible,
            dest: u32,
            cartes: &[Mapping],
            bar: (u64, usize),
            b: Borne,
        ) -> Option<()> {
            let i = self.etapes.get();
            if let Some(t) = &self.ram {
                assert_eq!(bornes(t.alx).nth(i), Some(b));
            } else {
                assert_eq!(BORNES[i], b);
            }
            self.etapes.set(i + 1);
            assert_eq!(self.initial, bilan());
            assert_eq!(self.appels.get(), 3);
            if self.ram.is_some() {
                assert_eq!(self.suivi.ouvert(), matches!(b, Entree | Revocation));
            } else {
                assert!(!self.suivi.ouvert());
            }
            if self.ecart == Ecart::Fin(b) {
                ipc::fermeture();
            }
            if self.ecart == Ecart::Incident && b == PurgeApres {
                self.suivi.signaler(false);
            }
            if self.ecart == Ecart::Veto(b)
                || self.ecart == Ecart::Droit
                || self.ecart == Ecart::Origine
                || self.ecart == Ecart::Garde
                || self.ecart == Ecart::Agents
            {
                return None;
            }
            // Historique synthétique indépendant des compteurs finaux.
            // Chaque couple ramène le solde de son activité à zéro.
            let histoire: &[i8] = match self.ecart {
                Ecart::Inconnu => return None,
                Ecart::ActiviteBme => &[4, -4],
                Ecart::ArmePuisArrete => &[1, -1],
                Ecart::TraficSolde => &[2, -2],
                Ecart::PretRendu => &[3, -3],
                _ => &[],
            };
            assert_eq!(histoire.iter().sum::<i8>(), 0);
            (histoire.is_empty() && self.verifier_lot(cle, lot, canal, c, dest, cartes)? == bar)
                .then_some(())
        }
    }
    impl Regie {
        fn verifier_lot(
            &self,
            cle: &u64,
            lot: &Lot,
            canal: u64,
            c: acquits::Cible,
            dest: u32,
            cartes: &[Mapping],
        ) -> Option<(u64, usize)> {
            if *cle != 71
                || canal != 43
                || dest != self.destination
                || c != lot.cible
                || cartes.len() != lot.pages.len()
            {
                return None;
            }
            for (m, &(iova, pa, droits)) in cartes.iter().zip(&lot.pages) {
                let t = m.traduction;
                let d = match t.droits {
                    Droits::Lecture => 1,
                    Droits::Ecriture => 2,
                    Droits::LectureEcriture => 3,
                };
                if (t.iova, t.ram.debut, d) != (iova, pa, droits)
                    || t.ram.octets != 4096
                    || m.domaine.unite != UNITE
                    || m.domaine.did != 1
                {
                    return None;
                }
            }
            Some((0x80000000, 0x20000))
        }
    }
    impl acquits::File for &mut Regie {
        fn vue(&self) -> Option<acquits::Vue<'_>> {
            panic!("vue active")
        }
        fn enlever_route(&mut self) -> Option<()> {
            panic!()
        }
        fn enlever_contextes(&mut self) -> Option<()> {
            panic!()
        }
        fn soumettre(&mut self, _: &[u64]) -> Option<acquits::Recu> {
            panic!()
        }
    }
    impl Autorite<u64> for Regie {
        type Lot = Lot;
        type Alias = [u16; 1];
        type Constat = u8;
        fn alias(&self, _: &u64, _: &Lot) -> Option<Self::Alias> {
            Some([self.alias])
        }
        fn garde(&self, cle: &u64, lot: &Lot, pci: (u32, u32), bar: (u64, usize)) -> Option<()> {
            (*cle == 71 && pci == lot.cible.pci && bar == (0x80000000, 0x20000)).then_some(())
        }
        fn cible(&self, _: &u64, lot: &Lot) -> Option<acquits::Cible> {
            Some(lot.cible)
        }
        fn irq(&self) -> &Suivi {
            &self.suivi
        }
        fn files(&self, cle: &u64, c: acquits::Cible) -> Option<Constat<acquits::Cible>> {
            (*cle == 71).then_some(())?;
            self.constat_actif(c)
        }
        fn repos_actif(&self, cle: &u64) -> Option<ReposActif> {
            (*cle == 71).then_some(())?;
            self.repos_modele()
        }
        fn revoquer(&mut self, _: &u64) -> Option<()> {
            if self.reseau.is_some() {
                assert!(self.extraire_exclusif().is_none());
            } else if self.ram.is_some() {
                // Refus effectif d'un second prêt pendant le premier.
                assert!(reservation::FinProgrammee::extraire_port(self).is_none());
            }
            self.point("révoquer")
        }
        fn masquer_irq(&mut self, _: &u64) -> Option<()> {
            self.point("masquer")
        }
        fn apres_ordre(&mut self, _: &u64, i: usize) -> Option<()> {
            let t = self.transport();
            assert!(t.actif.get() && !self.suivi.ouvert());
            assert_eq!(t.ordres.replace(i + 1), i);
            assert_eq!(t.cfg.lire(4), 0x80100402);
            if !t.alx {
                assert_eq!(t.bar.lire(0xf00), 32);
                if i == 0 {
                    assert_eq!(t.bar.lire(0xd8), u32::MAX);
                    t.bar.poser(0xd0, 0);
                }
            }
            (self.ecart != Ecart::Manque(11 + i)).then_some(())
        }
        fn drainer(&mut self, _: &u64) -> Option<()> {
            self.point("drainer")?;
            self.etat_local(Drainage, false);
            if let Some(o) = self.activite() {
                if let Some(vol) = o.vol.get() {
                    assert!(!vol.livre.load(SeqCst));
                    match vol.moment {
                        LivraisonAncienne::Avant => vol.livrer(self),
                        LivraisonAncienne::Inconnue => return None,
                        // Le double contradictoire omet l'opération. Aucun
                        // changement du contrat de drainage de production.
                        LivraisonAncienne::Apres => (),
                    }
                }
                let [tx, ft, st, rx, fr, sr] = o.soldes();
                (tx > 0 && rx > 0 && tx == ft && ft == st && rx == fr && fr == sr
                    && o.cause() == 0 && !o.arme.load(SeqCst))
                    .then_some(())?;
            }
            if let Some(t) = &self.ram {
                assert_eq!(t.ordres.get(), if t.alx { 4 } else { 3 });
                assert!(t.pointeurs.get());
                // Événement indépendant de neutralisation du double de carte.
                // Aucun geste MAC, PHY ou reset ajouté au noyau.
                if self.ecart != Ecart::Pointeurs {
                    t.pointeurs.set(false);
                }
            }
            Some(())
        }
        fn purger_irq(&mut self, _: &u64) -> Option<()> {
            if let Some(o) = self.activite() {
                (o.cause() == 0 && !o.arme.load(SeqCst)).then_some(())?;
                o.purges.fetch_add(1, SeqCst);
            }
            self.point("purger")
        }
        fn unite(&mut self) -> impl acquits::File + '_ {
            &mut *self
        }
        fn corroborer(&self, _: &u64) -> Option<u8> {
            self.point("corroborer")?;
            Some(u8::from(
                self.ecart == Ecart::Contradiction
                    && self.ordre.get() == if self.ram.is_some() { 9 } else { 10 },
            ))
        }
        fn fermer_sources(&mut self, _: &u64) -> Option<()> {
            self.point("fermer")?;
            self.etat_local(Sources, false);
            if let Some(t) = &self.ram {
                if self.ecart != Ecart::SourcesOuvertes {
                    t.source.set(false);
                }
            }
            Some(())
        }
        fn solder_prets(&mut self, _: &u64, _: &u8, _: &acquits::Fin<[u16; 1]>) -> Option<()> {
            if self.reseau.is_some() {
                self.constat_actif(self.transport().cible)?;
                (!self.transport().source.get()).then_some(())?;
            }
            self.point("solder")?;
            (!matches!(self.ecart, Ecart::DetteTx | Ecart::DetteRx)).then_some(())
        }
        fn confirme_scellement(&self, _: &u64, _: &u8) -> Option<()> {
            self.point("confirmer")?;
            if let Some(vol) = self.activite().and_then(|o| o.vol.get()) {
                assert!(self.suivi.scelle_avec(2));
                if !vol.scelle.swap(true, SeqCst) && vol.moment == LivraisonAncienne::Apres {
                    vol.livrer(self);
                }
            }
            Some(())
        }
        fn isoler(&mut self, _: &u64) {
            if self.ecart == Ecart::PerteAuRetour && self.transport().sonde.is_some() {
                assert!(self.secours.is_some() && self.transport().port.borrow().is_none());
            }
            assert!(!self.isole);
            self.isole = true;
        }
    }

    fn lot(alx: bool, panne: Panne) -> Lot {
        let slot = UNITES.lock();
        let u = &slot[0];
        let f = u.service;
        simuler(
            [
                f[1].mem,
                f[2].mem,
                f[3].mem,
                f[4].mem,
                u.registres,
                f[0].mem,
            ],
            panne,
        );
        let d = &u.domaines[0];
        Lot {
            cible: acquits::Cible {
                boot: [13; 16],
                titulaire: 8,
                incarnation: 1,
                epoque: 1,
                unite: UNITE,
                segment: 0,
                sid: 8,
                pci: if alx {
                    (0xe0a11969, 0x02000010)
                } else {
                    (0x15fc8086, 0x02000020)
                },
                did: 1,
                index: 6,
                vecteur: 0x56,
                service: [f[0].pa, f[2].pa | 7, f[3].pa, f[4].pa],
            },
            pages: d
                .feuilles
                .iter()
                .map(|x| (x.iova, x.cadre, x.droits))
                .collect(),
        }
    }
    fn voisin(u: &Unite) {
        let v = &u.domaines[2];
        assert!(v.did_present && v.moteurs && !v.quarantaine);
        assert_eq!(v.pages[0].mem.r64(0), 0xabc123);
        assert_eq!(u.service[1].mem.r64(24 * 16), v.arbre[0].pa | 1);
        assert_eq!(u.service[1].mem.r64(24 * 16 + 8), (3 << 8) | 2);
        assert_eq!(u.service[2].mem.r64(80), (3 << 40) | (0x51 << 16) | 1);
        assert_eq!(u.service[2].mem.r64(88), (1 << 18) | 24);
    }
    fn regie(refus: Option<Phase>) -> Regie {
        Regie {
            secours: None,
            ram: None,
            phy: None,
            reseau: None,
            ecart: Ecart::Aucun,
            ordre: Cell::new(0),
            etapes: Cell::new(0),
            initial: bilan(),
            isole: false,
            suivi: Suivi::neuf(),
            refus,
            appels: Cell::new(0),
            alias: 8,
            destination: 1,
        }
    }
    fn preparer(alx: bool, panne: Panne) -> (Token, Lot) {
        let t = fixture(alx);
        let r = demander(t, alx).unwrap();
        let l = lot(alx, panne);
        ipc::rattacher(r, 3);
        (t, l)
    }
    #[test]
    fn refus_prives_et_annulation() {
        for alx in [false, true] {
            let (_, mut l) = preparer(alx, Panne::Aucune);
            let avant = bilan();
            assert_eq!(ipc::lancer::<Regie>(None, 71, false), Issue::Refus);
            let mut a = regie(None);
            assert_eq!(ipc::lancer(Some((&mut a, &mut l)), 71, true), Issue::Refus);
            assert_eq!(a.appels.get(), 0);
            for cas in 0..10 {
                let c = l.cible;
                let mut a = regie((cas == 0).then_some(Phase::Avant));
                match cas {
                    1 => l.cible.boot[15] ^= 1,
                    2 => l.cible.epoque += 1,
                    3 => l.cible.incarnation += 1,
                    4 => l.cible.titulaire += 1,
                    5 => l.pages.last_mut().unwrap().1 += 4096,
                    6 => a.suivi.bloquer(),
                    8 => a.alias = 24,
                    9 => a.destination = 2,
                    _ => {}
                }
                assert_eq!(
                    ipc::lancer(
                        Some((&mut a, &mut l)),
                        if cas == 7 { 72 } else { 71 },
                        false
                    ),
                    Issue::Prive
                );
                assert_eq!(bilan(), avant);
                assert!(depots().is_empty());
                l.cible = c;
                if cas == 5 {
                    l.pages.last_mut().unwrap().1 -= 4096;
                }
            }
            ipc::fermeture();
            assert_eq!(ipc::lancer(Some((&mut a, &mut l)), 71, false), Issue::Refus);
            ipc::traiter(true);
            let n = if alx { 264 } else { 263 };
            assert_eq!(bilan(), (avant.0 - n, avant.1 + n));
            assert!(depots().is_empty());
            temoin();
            println!("OEM alx={alx} annulation={n} depots=0");
        }
    }
    #[test]
    fn fermeture_pendant_verification() {
        for alx in [false, true] {
            let (_, mut l) = preparer(alx, Panne::Aucune);
            let avant = bilan();
            ipc::programmer_fermeture();
            assert_eq!(
                ipc::lancer(Some((&mut regie(None), &mut l)), 71, false),
                Issue::Annule
            );
            ipc::vide();
            let n = if alx { 264 } else { 263 };
            assert_eq!(bilan(), (avant.0 - n, avant.1 + n));
            assert!(depots().is_empty());
            temoin();
            println!("OEM alx={alx} annulation={n} depots=0");
        }
    }

    fn scenario(alx: bool, panne: Panne, refus: Option<Phase>, alt: bool, attendu: Issue) {
        let (t, mut l) = preparer(alx, panne);
        let avant = bilan();
        if alt {
            UNITES.lock()[0].domaines[0]
                .arbre
                .last()
                .unwrap()
                .mem
                .w64(4088, 1);
        }
        let mut a = regie(refus);
        assert_eq!(ipc::lancer(Some((&mut a, &mut l)), 71, false), attendu);
        let coups = depots();
        let phase = match attendu {
            Issue::Publie => Phase::Route,
            Issue::Conserve(p) => p,
            _ => panic!(),
        };
        let contexte = phase != Phase::Avant;
        let route = phase == Phase::Route;
        let u = &UNITES.lock()[0];
        let d = &u.domaines[0];
        assert_eq!(d.quarantaine, attendu != Issue::Publie);
        assert_eq!((d.did_present, d.route.is_some()), (contexte, route));
        assert_eq!(d.irq, Some((6, 0x56)));
        assert!(!d.moteurs && !d.emprunt && d.token == Some(t));
        assert_eq!(d.pages.len(), if alx { 259 } else { 258 });
        let commandes: Vec<_> = coups.iter().filter(|x| x.0 == 4).map(|x| x.2).collect();
        assert_eq!(
            commandes,
            if route {
                vec![48, 80]
            } else if contexte {
                vec![48]
            } else {
                vec![]
            }
        );
        if !contexte {
            assert!(coups.is_empty());
        }
        assert_eq!(
            u.service[1].mem.r64(128),
            if contexte { d.arbre[0].pa | 1 } else { 0 }
        );
        assert_eq!(
            u.service[2].mem.r64(96),
            if route {
                (1 << 40) | (0x56 << 16) | 1
            } else {
                0
            }
        );
        if attendu == Issue::Publie {
            u.verifier().unwrap();
            assert_eq!(a.appels.get(), 3);
            assert_eq!((u.queue, u.sequence), (80, 2));
        }
        voisin(u);
        assert_eq!(bilan(), avant);
        assert_eq!(ipc::lancer(Some((&mut a, &mut l)), 71, false), Issue::Refus);
        assert_eq!(ipc::cycle(&mut a, &mut l), Issue::Refus);
        let proposition = reservation::Cycle::anneaux(l.cible, [(0, 32, 0); 10]);
        assert_eq!(ipc::programmer(&mut a, &mut l, proposition), Issue::Refus);
        ipc::expose(attendu == Issue::Publie);
        assert_eq!(bilan(), avant);
        assert_eq!(coups, depots());
        println!(
            "OEM alx={alx} panne={panne:?} veto={refus:?} issue={attendu:?} pages={} qi={commandes:?} rendu=0",
            d.pages.len()
        );
    }
    fn verifier(alx: bool, panne: Panne, refus: Option<Phase>, alt: bool, attendu: Issue) {
        // Une fixture isolée par cas terminal. Le thread est joint avant le suivant.
        std::thread::spawn(move || {
            scenario(alx, panne, refus, alt, attendu);
            let garde = (bilan(), depots());
            ipc::ancienne_annulation();
            assert_eq!(garde, (bilan(), depots()));
            assert!(ouvrir(NIC, 8).is_err());
            let t = UNITES.lock()[0].domaines[0].token.unwrap();
            assert!(retirer_ferme(t).is_err());
        })
        .join()
        .unwrap();
    }
    #[test]
    fn publication_et_fermeture_sans_rendu() {
        for a in [false, true] {
            verifier(a, Panne::Aucune, None, false, Issue::Publie);
            verifier(a, Panne::Aucune, None, true, Issue::Conserve(Phase::Avant));
        }
    }
    #[test]
    fn refus_aux_deux_bornes_et_pannes_qi() {
        for a in [false, true] {
            for (i, p) in [(1, Phase::Contextes), (2, Phase::Route)] {
                verifier(a, Panne::Aucune, Some(p), false, Issue::Conserve(p));
                for panne in [Panne::Attente(i), Panne::Relire(i), Panne::Fermeture(i)] {
                    verifier(a, panne, None, false, Issue::Conserve(p));
                }
            }
        }
    }
}
