// SPDX-License-Identifier: MIT
//! Compiler avec rustc en binaire hôte autonome sans le harnais parallèle.
//! Ne jamais lancer dans un environnement partageant ce tas avec un autre fil.
extern crate alloc;
#[path = "../../src/raccord.rs"]
mod raccord;
use p252::{dependances::Diagnostic, *};

#[global_allocator]
static TAS: raccord::Tas = raccord::Tas::neuf();

fn fixture() -> (Base, Vue) {
    let mut b = Base::default();
    let mut v = Vue::default();
    b.handles.extend(1..=12);
    b.proto
        .extend([(1, ROOT), (2, PCI), (7, BLOCK), (7, DISK), (7, FS)]);
    let ligne = |h, g, agent, ctrl, attr| Ligne {
        h,
        g,
        agent,
        ctrl,
        attr,
        n: 1,
    };
    b.lignes.extend([
        ligne(1, ROOT, 11, 2, 8),
        ligne(1, ROOT, 11, 1, 16),
        ligne(2, PCI, 4, 2, 16),
        ligne(2, PCI, 4, 3, 8),
    ]);
    v.boot = 8;
    for (h, i) in [(4, 5), (11, 12)] {
        b.proto.extend([(h, DB), (i, LI)]);
        v.bindings.insert(
            h,
            Binding {
                declare: h,
                image: i,
                version: 1,
                appels: [101, 102, 103],
            },
        );
        v.images.insert(
            i,
            Image {
                parent: 0,
                device: 6,
                base: 100,
                taille: 4,
                chemin: vec![127, 255, 4, 0],
            },
        );
    }
    (b, v)
}

fn mesurer(b: &Base, v: &Vue) -> Diagnostic {
    let debut = TAS.occupation();
    // SAFETY: binaire autonome, un seul fil et aucun rappel.
    let d = unsafe { TAS.temporaire(b, 2, v, 9) }.expect("garde libre");
    assert_eq!(debut, TAS.occupation());
    d
}

fn reduire_disponible(reste: usize) {
    let len = raccord::MAX
        .checked_sub(TAS.occupation())
        .unwrap()
        .checked_sub(reste)
        .unwrap();
    let mut temoin = Vec::<u8>::new();
    temoin.try_reserve_exact(len).unwrap();
    core::hint::black_box(temoin);
    // L'arène ne recycle pas les allocations ordinaires.
    assert_eq!(TAS.occupation(), raccord::MAX - reste);
}

fn verifier_ambiguite() {
    let (mut b, mut v) = fixture();
    b.lignes.insert(Ligne {
        h: 9,
        g: ROOT,
        agent: 11,
        ctrl: 2,
        attr: 8,
        n: 1,
    });
    b.proto.insert((9, ROOT));
    let d = p252::dependances::observer(&b, 2, &v, 9);
    assert!(d.cible_inconnue && d.analyse.is_none() && d.racines == 2);
    b.lignes.retain(|l| l.h != 9);
    let mut autre = v.bindings.remove(&4).unwrap();
    let d = p252::dependances::observer(&b, 2, &v, 9);
    assert!(d.liaison_inconnue && d.analyse.is_none());
    autre.declare = 9;
    v.bindings.insert(4, autre);
    v.boot = 0;
    b.proto.retain(|(h, _)| *h != 7);
    b.lignes.insert(Ligne {
        h: 2,
        g: PCI,
        agent: 0,
        ctrl: 0,
        attr: 2,
        n: u32::MAX,
    });
    let d = p252::dependances::observer(&b, 2, &v, 9);
    assert!(d.liaison_discordante && d.analyse.unwrap().invalide);
    assert!(d.boot_inconnu && d.stockage_inconnu);
    assert_eq!((d.agents_nuls, d.controles_nuls), (1, 1));
    assert_eq!(d.total, 4 + u64::from(u32::MAX));
}

fn main() {
    verifier_ambiguite();
    let (b, v) = fixture();
    // SAFETY: même exclusivité que dans mesurer.
    unsafe { TAS.verifier_reentree(&b, &v) };
    let (mut grosse, _) = fixture();
    // Un protocole différent par usage sur le même enfant. Le nombre varie
    // avec cette épreuve de coût et n'est pas une limite d'admission.
    for i in 1u128..=1300 {
        let g = i.to_le_bytes();
        grosse.proto.insert((3, g));
        grosse.lignes.insert(Ligne {
            h: 3,
            g,
            agent: 4,
            ctrl: 0,
            attr: 2,
            n: 1,
        });
    }
    let canari = Box::new([0x5au8; 1024]);
    let (d, lignes) = raccord::observer_puis_rapport(&b, 2, &v, 9, "D", "SS");
    let lignes = lignes.unwrap();
    assert_eq!(d.stockage, 1);
    assert_eq!(d.analyse.unwrap().motif(), "incomplet");
    assert!(d.reference_absente);
    assert_eq!(mesurer(&b, &v), d);
    let etendu = mesurer(&grosse, &v);
    assert!(!etendu.limite && etendu.analyse.unwrap().consultation);
    assert_eq!(etendu.controles_nuls, 1300);
    assert_eq!(mesurer(&b, &v), d);

    // Les premiers tableaux tiennent, puis le budget physiquement restant
    // empêche la réservation des sommets dans le contrôleur commun.
    reduire_disponible(256 << 10);
    let commun = mesurer(&grosse, &v);
    assert!(commun.limite && commun.analyse.unwrap().limite);
    assert_eq!(mesurer(&b, &v), d);
    // Ici la conversion même du tableau des usages ne tient plus.
    reduire_disponible(96 << 10);
    let local = mesurer(&grosse, &v);
    assert!(local.limite && local.analyse.is_none());
    assert_eq!(mesurer(&b, &v), d);
    assert!(canari.iter().all(|x| *x == 0x5a));
    assert_eq!(
        lignes,
        raccord::observer_puis_rapport(&b, 2, &v, 9, "D", "SS")
            .1
            .unwrap()
    );
    println!("arene={} recul_exact=7 reentree=refus ambiguite=refus lignes={} limite_commune=262144 limite_locale=98304 canari=ok ecran=identique",raccord::MAX,etendu.lignes);
}
