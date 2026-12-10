// SPDX-License-Identifier: MIT
use super::*;
#[test]
fn profils() {
    for (rid, id, classe) in [
        (0xfe, 0x15fc8086, 0x02000020),
        (0x300, 0xe0a11969, 0x02000010),
    ] {
        let a = [
            id,
            classe,
            0x800000,
            if rid == 0xfe { 0x00013100 } else { 0x115a1462 },
        ];
        assert_eq!(
            profil(rid, a, a).unwrap().1,
            if rid == 0xfe {
                "3100/0001"
            } else {
                "1462/115A"
            }
        );
        assert!(profil(1, a, a).is_err());
        for i in 0..4 {
            let mut b = a;
            b[i] ^= if i == 2 { 1 << 16 } else { 1 };
            assert!(profil(rid, a, b).is_err());
            {
                assert!(profil(rid, b, b).is_err())
            }
        }
        let x = [id, classe, 0, u32::MAX];
        assert!(profil(rid, x, x).is_err());
        assert!(selection::relever_cuivre(x, x).unwrap().1.is_none());
    }
}
#[test]
fn chemins() {
    let mut p = vec![4, 6, 20, 0];
    p.extend(0..16);
    p.extend([127, 255, 4, 0]);
    assert_eq!(
        chemin(&p).unwrap()[0],
        "FICHIER FV 03020100-0504-0706-0809-0A0B0C0D0E0F"
    );
    for n in 1..p.len() {
        assert!(chemin(&p[..n]).is_err())
    }
    for x in [
        vec![4, 6, 0, 0],
        vec![127, 1, 4, 0],
        vec![127, 255, 4, 0, 0],
        vec![1; 4097],
    ] {
        assert!(chemin(&x).is_err())
    }
}
fn l(h: H, g: G, agent: H, ctrl: H, attr: u32) -> Ligne {
    Ligne {
        h,
        g,
        agent,
        ctrl,
        attr,
        n: 1,
    }
}
#[test]
fn fermeture() {
    let a = l(1, PCI, 2, 0, 2);
    let b = l(1, PCI, 3, 0, 2);
    assert!(ouverture_propre(&[a, b], 2).is_ok());
    for x in [
        vec![b],
        vec![a, a],
        vec![Ligne { n: 2, ..a }],
        vec![Ligne { attr: 16, ..a }],
    ] {
        assert!(ouverture_propre(&x, 2).is_err())
    }
    assert!(stable(&a, &b).is_err());
}
fn cas() -> (Base, Vue) {
    let mut b = Base::default();
    b.handles.extend(1..=12);
    b.proto.extend([(1, ROOT), (2, PCI), (7, BLOCK)]);
    b.lignes.extend([
        l(1, ROOT, 11, 2, 8),
        l(1, ROOT, 11, 1, 16),
        l(2, PCI, 4, 2, 16),
        l(2, PCI, 4, 3, 8),
    ]);
    let mut v = Vue::default();
    v.boot = 8;
    v.bindings.insert(
        4,
        Binding {
            declare: 4,
            image: 5,
            version: 1,
            appels: [100, 101, 102],
        },
    );
    v.images.insert(
        5,
        Image {
            parent: 0,
            device: 6,
            base: 100,
            taille: 3,
            chemin: vec![127, 255, 4, 0],
        },
    );
    v.origines.insert(6, vec![127, 255, 4, 0]);
    v.bindings.insert(
        11,
        Binding {
            declare: 11,
            image: 12,
            ..v.bindings[&4].clone()
        },
    );
    v.images.insert(12, v.images[&5].clone());
    (b, v)
}
fn contient(b: &Base, v: &Vue, x: &str) -> bool {
    rapport(b, 2, v, "D", "SS")
        .unwrap()
        .iter()
        .any(|s| s.contains(x))
}
#[test]
fn distinction() {
    let (b, mut v) = cas();
    assert!(contient(&b, &v, "B4 D4 I5"));
    assert!(contient(&b, &v, "FORME SIMPLE"));
    v.images.get_mut(&5).unwrap().taille = 2;
    assert!(contient(&b, &v, "RESERVE BINDING"));
    v.images.clear();
    assert!(contient(&b, &v, "IMAGE ABSENTE"));
    v.bindings.clear();
    assert!(contient(&b, &v, "AGENT NON RESOLU"));
}
#[test]
fn partage() {
    let (mut b, mut v) = cas();
    v.bindings.insert(
        9,
        Binding {
            declare: 9,
            ..v.bindings[&4].clone()
        },
    );
    b.lignes.extend([l(10, DP, 9, 10, 16), l(10, DP, 11, 7, 8)]);
    assert!(contient(&b, &v, "IMAGE PARTAGEE"));
    assert!(contient(&b, &v, "DEPENDANCE H7 BLOC=1"));
    assert!(!contient(&b, &v, "FORME SIMPLE"));
}
#[test]
fn ambiguites() {
    let (mut b, v) = cas();
    b.lignes.insert(l(3, DP, 4, 2, 8));
    assert!(contient(&b, &v, "RESERVE ENFANT") || contient(&b, &v, "RESERVE AUTRES"));
    b.lignes.insert(l(1, ROOT, 4, 3, 8));
    assert!(contient(&b, &v, "RESERVE PARENTE"));
    b.lignes.insert(l(2, PCI, 4, 9, 8));
    assert!(contient(&b, &v, "RESERVE ENFANT"));
}
#[test]
fn pages() {
    let mut x = vec!["A".into(); MAX_PAGES * LIGNES];
    assert!(!borner(&mut x));
    x.push("B".into());
    assert!(borner(&mut x));
    assert!(x.last().unwrap().starts_with("STOP TRONQUE"))
}

#[test]
fn racine_distincte() {
    let (mut b, mut v) = cas();
    b.lignes.insert(l(1, ROOT, 4, 2, 8));
    assert!(contient(&b, &v, "AGENT COMMUN AU BUS"));
    assert!(contient(&b, &v, "GESTION BUS"));
    v.complets.insert(5, vec![4, 8, 4, 0, 127, 255, 4, 0]);
    assert!(rapport(&b, 2, &v, "D", "SS").is_err());
}
#[test]
fn ascendant_stockage() {
    let (mut b, v) = cas();
    b.lignes.insert(l(7, DP, 11, 6, 8));
    assert!(contient(&b, &v, "DEPENDANCE H7 BLOC=1"));
}
