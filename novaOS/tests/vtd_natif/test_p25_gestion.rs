// SPDX-License-Identifier: MIT
//! Régressions sur le raccord entre l'inventaire stabilisé et son affichage.
//!
//! Identités et relations fictives, propres à chaque essai. Les extraits P25
//! ne permettent pas de reconstruire une Base ou une Vue. Aucun appel EFI.

extern crate alloc;

#[path = "../../boot/passif-gestion/src/raccord.rs"]
mod raccord;

use p252::dependances::Diagnostic;
use p252::{BLOCK, Base, Binding, DB, DISK, DP, FS, G, H, Image, LI, Ligne, PCI, ROOT, Vue};

const PONT: H = 1;
const NIC: H = 2;
const FILS: H = 3;
const PILOTE: H = 4;
const BUS: H = 5;
const VOLUME: H = 10;
const COLLECTEUR: H = 16;

fn ligne(h: H, g: G, agent: H, ctrl: H, attr: u32, n: u32) -> Ligne {
    Ligne {
        h,
        g,
        agent,
        ctrl,
        attr,
        n,
    }
}

fn image(b: &mut Base, v: &mut Vue, i: H) {
    b.proto.insert((i, LI));
    v.images.insert(
        i,
        Image {
            parent: 0,
            device: 13,
            base: i * 4096,
            taille: 4096,
            chemin: vec![127, 255, 4, 0],
        },
    );
}

fn liaison(b: &mut Base, v: &mut Vue, h: H, i: H) {
    b.proto.insert((h, DB));
    v.bindings.insert(
        h,
        Binding {
            declare: h,
            image: i,
            version: 1,
            appels: [i * 4096, i * 4096 + 8, i * 4096 + 16],
        },
    );
    image(b, v, i);
}

fn origine() -> (Base, Vue) {
    let mut b = Base::default();
    b.handles.extend(1..=COLLECTEUR);
    b.proto.extend([
        (PONT, ROOT),
        (NIC, PCI),
        (FILS, DP),
        (VOLUME, DP),
        (VOLUME, BLOCK),
        (VOLUME, DISK),
        (VOLUME, FS),
        (11, DP),
        (12, DP),
        (13, DP),
        (COLLECTEUR, LI),
    ]);
    b.lignes.extend([
        ligne(PONT, ROOT, BUS, PONT, 16, 1),
        ligne(PONT, ROOT, BUS, NIC, 8, 1),
        ligne(NIC, PCI, PILOTE, NIC, 16, 1),
        ligne(NIC, PCI, PILOTE, FILS, 8, 1),
    ]);
    let mut v = Vue {
        boot: VOLUME,
        ..Vue::default()
    };
    v.origines.insert(13, vec![127, 255, 4, 0]);
    liaison(&mut b, &mut v, PILOTE, 6);
    liaison(&mut b, &mut v, BUS, 7);
    (b, v)
}

fn observer(b: &Base, v: &Vue) -> (Diagnostic, Vec<String>) {
    let (d, lignes) = raccord::observer_puis_rapport(b, NIC, v, COLLECTEUR, "LABO", "SS");
    assert!(d.reference_absente && !d.limite);
    assert_eq!(d.lignes, b.lignes.len());
    assert_eq!(
        d.total,
        b.lignes.iter().map(|l| u64::from(l.n)).sum::<u64>()
    );
    assert_eq!(d.stockage, 1); // Trois protocoles sur le même volume.
    if let Some(a) = &d.analyse {
        assert!(a.incomplet && !a.limite);
    }
    (d, lignes.expect("affichage du relevé de laboratoire"))
}

#[test]
fn forme_seule_sans_reference() {
    let (b, v) = origine();
    let (d, _) = observer(&b, &v);
    assert_eq!((d.racines, d.gestions, d.enfants), (1, 1, 1));
    assert_eq!((d.liaisons, d.images, d.lignes, d.total), (2, 2, 4, 4));
    let a = d.analyse.unwrap();
    assert_eq!(a.motif(), "incomplet");
    assert!(!a.stockage && !a.demarrage);
}

#[test]
fn meme_texte_et_dependances_differentes() {
    let (mut b, mut v) = origine();
    liaison(&mut b, &mut v, 8, 14);
    // L'agent 8 consulte la NIC et le contrôleur 11. L'agent 9 n'est
    // ni pilote ni utilisateur direct de la zone. La sélection d'écran
    // omet son lien entre 11 et le volume, même sans limite de pages.
    b.lignes
        .extend([ligne(NIC, PCI, 8, NIC, 2, 1), ligne(11, DP, 8, 11, 4, 1)]);
    let lien = ligne(11, DP, 9, VOLUME, 4, 3);
    b.lignes.insert(lien);
    let (lie, texte) = observer(&b, &v);
    let a = lie.analyse.unwrap();
    assert!(a.consultation && a.stockage && a.demarrage);
    assert!(b.lignes.remove(&lien));
    // L'omission à la source laisse le statut incomplet, même sans
    // dépendance visible. Aucun usage de substitution n'est créé.
    let (absent, _) = observer(&b, &v);
    let a = absent.analyse.unwrap();
    assert!(a.incomplet && !a.stockage && !a.demarrage);
    assert_eq!(
        (absent.lignes + 1, absent.total + 3),
        (lie.lignes, lie.total)
    );
    // Même nombre de lignes et d'ouvertures, autre cible réelle.
    b.lignes.insert(Ligne { ctrl: 12, ..lien });
    let (autre, second) = observer(&b, &v);
    assert_eq!(texte, second);
    assert_eq!((autre.lignes, autre.total), (lie.lignes, lie.total));
    let a = autre.analyse.unwrap();
    assert!(a.consultation && !a.stockage && !a.demarrage);
}

#[test]
fn compte_tardif_absent_apres_cadrage() {
    let (mut b, v) = origine();
    // Lignes réelles de la Base. Le nombre de protocoles sert uniquement
    // à dépasser les deux formats d'écran, sans toucher à leurs limites.
    for i in 1..=210 {
        let g = [i; 16];
        b.proto.insert((NIC, g));
        b.lignes.insert(ligne(NIC, g, PILOTE, NIC, 2, 1));
    }
    let tardive = ligne(FILS, DP, PILOTE, FILS, 2, 6);
    b.lignes.insert(tardive);
    let (premier, mut texte) = observer(&b, &v);
    assert!(b.lignes.remove(&tardive));
    b.lignes.insert(Ligne { n: 7, ..tardive });
    let (second, mut suivant) = observer(&b, &v);
    assert_ne!(texte, suivant);
    assert_eq!((premier.lignes, premier.total), (215, 220));
    assert_eq!((second.lignes, second.total), (215, 221));
    assert!(premier.analyse.unwrap().consultation && second.analyse.unwrap().consultation);
    for affichage in [&mut texte, &mut suivant] {
        #[cfg(not(feature = "complement"))]
        {
            assert!(p252::borner(affichage));
            assert_eq!(affichage.last().unwrap(), "STOP TRONQUE / INEXPLOITABLE");
        }
        #[cfg(feature = "complement")]
        {
            p252::complement::cadrer(affichage);
            assert_eq!(affichage.len(), 1);
            assert!(affichage[0].starts_with("STOP EXTRAIT "));
        }
    }
    assert_eq!(texte, suivant);
}

#[test]
fn chemin_par_image_partagee() {
    let (mut b, mut v) = origine();
    liaison(&mut b, &mut v, 8, 14);
    liaison(&mut b, &mut v, 9, 14);
    b.lignes.extend([
        ligne(NIC, PCI, 8, NIC, 2, 1),
        ligne(VOLUME, DP, 9, VOLUME, 4, 3),
    ]);
    let (partage, _) = observer(&b, &v);
    assert_eq!((partage.liaisons, partage.images), (4, 3));
    let a = partage.analyse.unwrap();
    assert!(a.image_partagee && a.stockage && a.demarrage);
    // Une liaison à une autre image suffit à séparer les deux composantes.
    liaison(&mut b, &mut v, 9, 15);
    let (distinct, _) = observer(&b, &v);
    let a = distinct.analyse.unwrap();
    assert!(a.consultation && !a.image_partagee && !a.stockage && !a.demarrage);
}

#[test]
fn image_directe_sans_liaison_et_controleur_nul() {
    let (mut b, mut v) = origine();
    liaison(&mut b, &mut v, 8, 14);
    image(&mut b, &mut v, 9);
    b.lignes.extend([
        ligne(NIC, PCI, 8, NIC, 2, 1),
        ligne(NIC, PCI, 9, 0, 1, 12),
        ligne(VOLUME, DP, PILOTE, VOLUME, 4, 3),
    ]);
    let (d, _) = observer(&b, &v);
    assert_eq!((d.lignes, d.total, d.controles_nuls), (7, 20, 1));
    assert_eq!((d.liaisons, d.images), (3, 4));
    assert!(d.liaison_inconnue && !d.image_inconnue);
    let a = d.analyse.unwrap();
    assert!(a.consultation && a.stockage && a.demarrage);
    assert!(!a.sans_cible);
}

#[test]
fn utilisateur_sans_image_ni_binding() {
    let (mut b, v) = origine();
    // Agent connu dans l'annuaire, sans Loaded Image ni Driver Binding.
    b.lignes.insert(ligne(NIC, PCI, 9, 0, 1, 12));
    let (d, _) = observer(&b, &v);
    assert_eq!((d.liaisons, d.images, d.controles_nuls), (2, 2, 1));
    assert!(!d.handle_inconnu);
    assert!(d.liaison_inconnue && d.image_inconnue);
    assert!(d.analyse.unwrap().consultation);
}

#[test]
fn origine_des_images_et_des_rappels() {
    let (b, mut v) = origine();
    v.bindings.get_mut(&PILOTE).unwrap().appels[2] += 4096;
    assert!(observer(&b, &v).0.rappels_inconnus);
    v.images.remove(&6);
    assert!(observer(&b, &v).0.image_inconnue);
    v.bindings.get_mut(&PILOTE).unwrap().declare = BUS;
    assert!(observer(&b, &v).0.liaison_discordante);
    v.bindings.remove(&PILOTE);
    let (d, _) = observer(&b, &v);
    assert!(d.liaison_inconnue && d.analyse.is_none());
}

#[test]
fn erreur_de_rapport_apres_observation() {
    let (mut b, v) = origine();
    b.proto.remove(&(NIC, PCI));
    let (d, texte) = raccord::observer_puis_rapport(&b, NIC, &v, COLLECTEUR, "LABO", "SS");
    assert_eq!(texte.unwrap_err(), "NIC ABSENTE");
    assert!(d.reference_absente && d.protocole_inconnu);
    assert_eq!((d.lignes, d.total), (4, 4));
}
