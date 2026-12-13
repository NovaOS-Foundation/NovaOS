// SPDX-License-Identifier: MIT
// Projection hôte exclusivement. Aucun titre réel, accès BAR ni appel du cycle.
mod relais {
    include!("relais_dynabook.rs");
}

mod dynabook {
    include!("perimetre_dynabook.rs");
}

use super::liaison_froide::{Incident, verifier as examiner};
use super::*;
use crate::hardware::physical_dma::remise_froide::{self, Liaison, Origine, Periode, TitreTardif};

// Observer le registre et les allocations directement, indépendamment du
// verdict. Les pages de service, du voisin et de PCI sont en RAM protégée
// depuis fixture(). Toute tentative d'écriture sur ces pages fait échouer
// immédiatement le banc (aucun simulateur de file installé).
#[derive(PartialEq)]
struct Etat {
    allocations: (usize, usize),
    disponible: bool,
    profil: (u32, u64, u64),
    file: (usize, u32),
    domaines: Vec<EtatDomaine>,
    pages: Vec<(usize, Vec<u8>)>,
}

#[derive(PartialEq)]
struct EtatDomaine {
    identite: (Group, u16, u16, u64, u64, u64, Option<Token>),
    alias: Vec<u16>,
    quarantaine: bool,
    emprunt: bool,
    moteurs: bool,
    contexte: bool,
    route: Option<(u8, u32)>,
    irq: Option<(usize, u8)>,
    destination: Option<u32>,
    feuilles: Vec<(u16, u64, u64, u8)>,
    traductions: Vec<u64>,
    arbre: Vec<u64>,
    cadres: Vec<u64>,
}

fn relever() -> Etat {
    let slot = UNITES.lock();
    assert_eq!(slot.len(), 1);
    let u = &slot[0];
    let mut pages = Vec::new();
    let mut sauver = |r: Region| {
        let mut octets = vec![0; PAGE];
        r.bytes(0, &mut octets);
        pages.push((r.base(), octets));
    };
    sauver(u.registres);
    for f in &u.service {
        sauver(f.mem);
    }
    let mut domaines = Vec::new();
    for d in &u.domaines {
        for i in &d.identites {
            sauver(i.vue);
        }
        for f in d.arbre.iter().chain(&d.pages) {
            sauver(f.mem);
        }
        domaines.push(EtatDomaine {
            identite: (
                d.groupe,
                d.sid,
                d.did,
                d.titulaire,
                d.incarnation,
                d.epoque,
                d.token,
            ),
            alias: d.alias.clone(),
            quarantaine: d.quarantaine,
            emprunt: d.emprunt,
            moteurs: d.moteurs,
            contexte: d.did_present,
            route: d.route,
            irq: d.irq,
            destination: d.destination_privee,
            feuilles: d
                .feuilles
                .iter()
                .map(|f| (f.did, f.iova, f.cadre, f.droits))
                .collect(),
            traductions: d.traductions_attendues.clone(),
            arbre: d.arbre.iter().map(|f| f.pa).collect(),
            cadres: d.pages.iter().map(|f| f.pa).collect(),
        });
    }
    Etat {
        allocations: bilan(),
        disponible: u.disponible.get(),
        profil: (u.profil.version, u.profil.cap, u.profil.ecap),
        file: (u.queue, u.sequence),
        domaines,
        pages,
    }
}

fn intact(avant: &Etat) {
    let apres = relever();
    assert_eq!(avant.allocations, apres.allocations);
    assert_eq!(avant.disponible, apres.disponible);
    assert_eq!(avant.profil, apres.profil);
    assert_eq!(avant.file, apres.file);
    assert!(
        avant.domaines == apres.domaines,
        "réaffectation du registre"
    );
    assert!(avant.pages == apres.pages, "modification de page");
    let slot = UNITES.lock();
    let u = &slot[0];
    let v = &u.domaines[2];
    assert_eq!(
        (v.sid, v.did, v.irq, v.route),
        (24, 3, Some((5, 0x51)), Some((0x51, 3)))
    );
    assert!(v.did_present && v.moteurs && !v.quarantaine);
    assert_eq!(v.pages[0].mem.r64(0), 0xabc123);
    assert!(!u.domaines[1].quarantaine);
    assert_eq!(u.service[1].mem.r64(8 * 16), 0);
    assert_eq!(u.service[2].mem.r64(6 * 16), 0);
}

// Désignation d'essai fixée indépendamment du jeton et du registre.
fn pci_test(alx: bool) -> (u32, u32) {
    if alx {
        (0xe0a1_1969, 0x0200_0010)
    } else {
        (0x15fc_8086, 0x0200_0020)
    }
}

fn local(t: Token, alx: bool, conclure: impl FnOnce((u32, u64, u64)) -> bool) -> Result<()> {
    let (id, classe) = pci_test(alx);
    precontroler_oem_ferme(t, 0, 8, id, classe, 1, conclure)
}

fn interdit(_: (u32, u64, u64)) -> bool {
    panic!("décision atteinte avant validation")
}

#[test]
fn jeton_et_designation_du_domaine_vide() {
    for alx in [false, true] {
        let t = fixture(alx);
        let avant = relever();
        for faux in [
            Token { group: AUTRE, ..t },
            Token { owner: 16, ..t },
            Token {
                demarrage: [12; 16],
                ..t
            },
            Token {
                incarnation: 2,
                ..t
            },
            Token { epoch: 2, ..t },
        ] {
            assert!(local(faux, alx, interdit).is_err());
            intact(&avant);
        }
        let (id, cr) = pci_test(alx);
        for (segment, sid, ident, classe, did) in [
            (1, 8, id, cr, 1),
            (0, 24, id, cr, 1),
            (0, 8, id ^ 0x10000, cr, 1),
            (0, 8, id, cr ^ 1, 1),
            (0, 8, id, cr, 3),
        ] {
            assert!(precontroler_oem_ferme(t, segment, sid, ident, classe, did, interdit).is_err());
            intact(&avant);
        }
        // Un jeton authentique du deuxième domaine ne vaut pas pour le premier.
        let secondaire = ouvrir(AUTRE, 16).unwrap();
        let deux = relever();
        assert!(local(secondaire, alx, interdit).is_err());
        intact(&deux);
        // Une conclusion isolée n'émet ni pièce ni droit d'accès.
        let appels = Cell::new(0);
        local(t, alx, |profil| {
            assert_eq!(profil, (0x10, (47 << 16) | (3 << 54) | (1 << 10), 11));
            appels.set(appels.get() + 1);
            true
        })
        .unwrap();
        assert_eq!(appels.get(), 1);
        let veto = Cell::new(false);
        assert!(
            local(t, alx, |_| {
                veto.set(true);
                false
            })
            .is_err()
        );
        assert!(veto.get());
        intact(&deux);
        temoin();
    }
}

#[test]
fn le_recu_historique_reste_valide_et_ne_peut_servir_a_froid() {
    for alx in [false, true] {
        let t = fixture(alx);
        let base = bilan();
        let recu = demander(t, alx).unwrap();
        reservation::verifier(t, &recu).unwrap();
        let n = if alx { 259 } else { 258 };
        let (cible, destination, pages) = recu.vue(t).unwrap();
        let pages = pages.to_vec();
        assert_eq!(
            (cible.did, cible.index, cible.vecteur, destination),
            (1, 6, 0x56, 1)
        );
        assert_eq!(pages.len(), n);
        assert_eq!(bilan(), (base.0 + n + 5, base.1));
        let reserve = relever();
        assert!(local(t, alx, interdit).is_err());
        intact(&reserve);
        reservation::verifier(t, &recu).unwrap();
        assert_eq!(recu.vue(t).unwrap().2, pages);
        intact(&reserve);
        temoin();
    }
}

#[test]
fn retour_des_valeurs_apres_perte_de_l_unite() {
    for alx in [false, true] {
        let t = fixture(alx);
        let mut avant = relever();
        // La perte est constatée par le contrôleur d'unité existant, hors
        // précontrôle à froid. Celui-ci n'a aucun droit de lire le matériel.
        {
            let mut slot = UNITES.lock();
            let u = &mut slot[0];
            let ancien = core::mem::replace(&mut u.registres, Region::neuve());
            assert_eq!(u.verifier(), Err(Error::Quarantined));
            u.registres = ancien;
            u.verifier().unwrap();
            assert!(!u.disponible.get());
        }
        avant.disponible = false;
        assert!(local(t, alx, interdit).is_err());
        assert!(demander(t, alx).is_err());
        intact(&avant);
        temoin();
    }
}

// Source amont synthétique. La désignation n'emporte ni titulaire, ni
// identifiant de processus prédit, ni pages réservées à des échanges.
pub(super) fn origine(alx: bool, carte: &[u8]) -> Origine<'_> {
    let (ident, classe) = pci_test(alx);
    Origine {
        epoque: Epoque {
            boot: EFI,
            generation: 1,
            cle_efi: 40,
            producteur: [3; 32],
        },
        carte,
        pas: 40,
        enfant: Enfant {
            racine: (0x6a00_0000, 0x1a42_0000),
            bar: (BAR.debut, BAR.octets),
            adresse: (0, 0, 8),
            ident,
            classe,
        },
        unite: UNITE,
        agents: AGENTS,
    }
}

// Seconde entrée fictive du laboratoire, sans appeler origine() ni dériver
// le démarrage long du préfixe du jeton. L'égalité des valeurs n'authentifie
// aucune plateforme. Le dépositaire doit aussi détenir la même période.
pub(super) fn liaison<'a>(
    alx: bool,
    carte: &'a [u8],
    periode: &'a Periode,
    token: Token,
) -> Liaison<'a> {
    Liaison {
        periode,
        origine: Origine {
            epoque: Epoque {
                boot: [
                    13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 13, 1, 1, 1, 1, 1,
                    1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
                ],
                generation: 1,
                cle_efi: 40,
                producteur: [3; 32],
            },
            carte,
            pas: 40,
            enfant: Enfant {
                racine: (0x6a00_0000, 0x1a42_0000),
                bar: (0x8000_0000, 0x20000),
                adresse: (0, 0, 8),
                ident: if alx { 0xe0a1_1969 } else { 0x15fc_8086 },
                classe: if alx { 0x0200_0010 } else { 0x0200_0020 },
            },
            unite: 0xfed9_1000,
            agents: c::Cible {
                racine: 1,
                nic: 2,
                enfant: 3,
                bus: c::Agent {
                    binding: 4,
                    image: 4,
                    mesure: [40; 32],
                },
                pilote: c::Agent {
                    binding: 5,
                    image: 6,
                    mesure: [60; 32],
                },
            },
        },
        token,
        did: 1,
        titre: TitreTardif {
            titulaire: 8,
            incarnation: 1,
            canal: 43,
            noeud: 258,
            endpoint: 257,
        },
    }
}

// Un seul résidu à la fois, sans désigner les pages du voisin. Aucun
// nettoyage correctif du registre pour obtenir un succès tardif.
#[test]
fn dette_ou_ressource_isolee_interdit_la_decision() {
    type EcartLocal = (&'static str, fn(&mut Domaine));
    let defauts: &[EcartLocal] = &[
        ("quarantaine", |d| d.quarantaine = true),
        ("emprunt", |d| d.emprunt = true),
        ("moteurs", |d| d.moteurs = true),
        ("contexte", |d| d.did_present = true),
        ("route", |d| d.route = Some((0x56, 1))),
        ("irq", |d| d.irq = Some((6, 0x56))),
        ("destination", |d| d.destination_privee = Some(1)),
        ("page", |d| d.pages.push(epingler(48).unwrap())),
        ("arbre", |d| d.arbre.push(epingler(48).unwrap())),
        ("traduction", |d| d.traductions_attendues.push(1)),
        ("alias", |d| d.alias.push(16)),
        ("titulaire", |d| d.titulaire = 9),
        ("époque", |d| d.epoque += 1),
        ("incarnation", |d| d.incarnation += 1),
    ];
    for alx in [false, true] {
        for &(nom, modifier) in defauts {
            let t = fixture(alx);
            modifier(&mut UNITES.lock()[0].domaines[0]);
            let avant = relever();
            assert!(local(t, alx, interdit).is_err(), "{nom}, alx={alx}");
            intact(&avant);
        }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Epreuve {
    Accord,
    Perte,
    PerteAuTitre,
    CarteAmont,
    PeriodeEtrangere,
    SansLiaison,
    Demarrage,
    Generation,
    Carte,
    Agent,
    Fonction,
    CleEfi,
    Titulaire,
    Incarnation,
    Canal,
    Noeud,
    Endpoint,
    Jeton,
    DemarrageCourt,
    Profil,
    Did,
    Reserve,
    Dette,
}

fn exercer_froid(alx: bool, epreuve: Epreuve) {
    use Epreuve::*;
    let mut amont = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes).concat();
    let mut tardive = vec![0u8; 40];
    tardive[8..16].copy_from_slice(&0xfed9_0000u64.to_le_bytes());
    tardive[24] = 1;
    assert_ne!(amont.as_ptr(), tardive.as_ptr());
    assert_eq!(amont, tardive);
    if epreuve == CarteAmont {
        amont[39] ^= 1;
    }
    let periode = Periode::laboratoire();
    let origine = origine(alx, &amont);
    let mut piece = Some(periode.emettre(origine).unwrap());

    // La pièce existe avant la création du titulaire, même fictif. Seuls
    // les cas explicitement préengagés prennent une ressource du réseau.
    let t = fixture(alx);
    let recu = (epreuve == Reserve).then(|| demander(t, alx).unwrap());
    if epreuve == Dette {
        UNITES.lock()[0].domaines[0].emprunt = true;
    }
    if epreuve == Profil {
        // Les registres lus par la projection du gestionnaire ne changent
        // pas. Seul le triplet conservé dans le registre du noyau diverge.
        UNITES.lock()[0].profil.cap ^= 1;
    }
    let avant = relever();
    let autre = Periode::laboratoire();
    let mut seconde = None;
    match epreuve {
        Carte => tardive[39] ^= 1,
        PeriodeEtrangere => seconde = Some(autre.emettre(origine).unwrap()),
        Perte => {
            tardive[39] ^= 1;
            assert_ne!(amont, tardive);
            periode.rompre();
            tardive[39] ^= 1;
            assert_eq!(amont, tardive);
            assert!(!periode.continuer());
        }
        _ => (),
    }
    let demandes = Cell::new(0);
    let construire = || {
        demandes.set(demandes.get() + 1);
        if epreuve == SansLiaison {
            return None;
        }
        let mut l = liaison(alx, &tardive, &periode, t);
        match epreuve {
            PerteAuTitre => periode.rompre(),
            PeriodeEtrangere => l.periode = &autre,
            Demarrage => l.origine.epoque.boot[31] ^= 1,
            Generation => l.origine.epoque.generation += 1,
            Agent => l.origine.agents.pilote.image += 1,
            Fonction => l.origine.enfant.adresse.2 = 16,
            CleEfi => l.origine.epoque.cle_efi += 1,
            Titulaire => l.titre.titulaire = 9,
            Incarnation => l.titre.incarnation += 1,
            Canal => l.titre.canal += 1,
            Noeud => l.titre.noeud += 256,
            Endpoint => l.titre.endpoint += 256,
            Jeton => l.token.epoch += 1,
            DemarrageCourt => l.token.demarrage[15] ^= 1,
            Did => l.did = 3,
            _ => (),
        }
        Some(l)
    };
    let attendu = match epreuve {
        Accord => Ok(()),
        Perte | PerteAuTitre => Err("continuite froide rompue"),
        CarteAmont => Err("designation PI discordante"),
        PeriodeEtrangere => Err("autre periode de remise"),
        SansLiaison => Err("liaison tardive absente"),
        Demarrage | Generation | Carte | Agent | Fonction | CleEfi => {
            Err("origine tardive discordante")
        }
        Titulaire | Incarnation | Canal | Noeud | Endpoint => Err("titre tardif discordant"),
        Jeton | DemarrageCourt | Did => Err("domaine tardif discordant"),
        Reserve | Dette | Profil => Err("veto du domaine froid"),
    };
    let resultat = examiner(&mut piece, construire, t, 1, alx, Incident::Aucun);
    assert_eq!(demandes.get(), u32::from(epreuve != Perte), "{epreuve:?}");
    assert_eq!(resultat, attendu, "{epreuve:?}, alx={alx}");
    assert!(piece.is_none());
    assert_eq!(seconde.is_some(), epreuve == PeriodeEtrangere);
    intact(&avant);
    assert_eq!(
        periode.emettre(origine).err(),
        Some("origine froide deja emise")
    );
    let reprise = examiner(
        &mut piece,
        || panic!("nouvelle demande après consommation de la pièce"),
        t,
        1,
        alx,
        Incident::Aucun,
    );
    assert_eq!(reprise, Err("origine froide absente ou consommee"));
    if let Some(recu) = recu {
        reservation::verifier(t, &recu).unwrap();
    }
    intact(&avant);
    if epreuve != Profil {
        // En cas de profil discordant, le contrôle du voisin est celui
        // d'intact(). temoin() exigerait un profil d'unité concordant.
        temoin();
    }
    println!(
        "froid famille={} cas={epreuve:?} issue={resultat:?} reprise=refusee cadres={} rendus={}",
        if alx { "ALX" } else { "TGP" },
        avant.allocations.0,
        avant.allocations.1
    );
}

#[test]
fn association_unique_et_vetos_du_meme_parcours() {
    use Epreuve::*;
    for alx in [false, true] {
        for epreuve in [
            Accord,
            Perte,
            PerteAuTitre,
            CarteAmont,
            PeriodeEtrangere,
            SansLiaison,
            Demarrage,
            Generation,
            Carte,
            Agent,
            Fonction,
            CleEfi,
            Titulaire,
            Incarnation,
            Canal,
            Noeud,
            Endpoint,
            Jeton,
            DemarrageCourt,
            Profil,
            Did,
            Reserve,
            Dette,
        ] {
            exercer_froid(alx, epreuve);
        }
    }
}

#[test]
fn origine_absente_avant_toute_attribution() {
    let avant = bilan();
    let mut absente = None;
    assert_eq!(
        remise_froide::prendre(&mut absente).err(),
        Some("origine froide absente ou consommee")
    );
    assert_eq!(bilan(), avant);
}
