//! Contenu, noms et données surprotégées du service NovaFS, sur la machine de développement.
extern crate alloc;
#[allow(dead_code)]
#[path = "../../../user/novafs/files/coffre.rs"]
mod coffre;
mod disque;
#[allow(dead_code)]
#[path = "../../../user/novafs/files/droits.rs"]
mod droits;
#[allow(dead_code)]
#[path = "../../../user/novafs/files/protection.rs"]
mod protection;
#[allow(dead_code)]
#[path = "../../../abi/files.rs"]
mod protocol;

use disque::Disque;
use droits::{Cles, Droits, ECRIRE, Garde, Identite, LIRE, Personne};
use novafs::{Engine, Error, Ids, Kind, Mode, Result, View, crypto::Secret, time::{Atime, Clock, Timestamp}};
use std::sync::{Arc, atomic::{AtomicU64, Ordering}};

const IDS: Ids = Ids { fs: [7; 16], lv: [9; 16] };
const SECRET: &[u8] = b"PHRASE-TRES-SECRETE";
struct Fixe;
impl Clock for Fixe {
    fn now(&self) -> Timestamp {
        Timestamp::utc(1_800_000_000, 0).unwrap()
    }
}
type Fs = Engine<Disque>;

fn alea(b: &mut [u8]) -> Result<()> {
    static N: AtomicU64 = AtomicU64::new(1);
    for m in b.chunks_mut(8) {
        // Jamais deux fois la même valeur : c'est tout ce qu'un nonce demande ici.
        let v = N.fetch_add(1, Ordering::Relaxed).wrapping_mul(0x9e37_79b9_7f4a_7c15).to_le_bytes();
        m.copy_from_slice(&v[..m.len()]);
    }
    Ok(())
}
fn vierge() -> Disque {
    Engine::format_p9(Disque::neuf(4096), IDS, Atime::Relative, Some(Arc::new(Fixe))).unwrap().unmount().unwrap()
}
#[derive(Clone, Copy)]
struct Compte(u8, &'static str, bool);
const THEO: Compte = Compte(1, "theo", false);
const LEA: Compte = Compte(2, "lea", true);
/// Léa, avec un autre coffre.
const LEA_NEUVE: Compte = Compte(20, "lea", true);

fn ouvrir(d: Disque, c: Compte) -> Result<(Fs, Droits, u64)> {
    let mut fs = Engine::mount_current(d, IDS, Mode::ReadWrite)?;
    fs.set_clock(Arc::new(Fixe));
    // Comme le service : de quoi lancer des programmes sur un volume plein.
    fs.reserve_directory_admission();
    let id = c.0 % 10 + u8::from(c.0 == 20) * 2;
    let moi = Personne::neuve([id; 16], c.1.as_bytes()).unwrap();
    let qui = Identite { moi, administrateur: id == 1, groupes: vec![Personne::neuve([id + 50; 16], c.1.as_bytes()).unwrap()] };
    let mut d = Droits::ouvrir(&mut fs, qui, Cles::neuves([c.0; 32], c.0.into(), c.2, alea)?)?;
    let chez = d.chez_soi(&mut fs)?;
    Ok((fs, d, chez))
}
fn session(d: Disque, c: Compte, f: impl FnOnce(&mut Fs, &mut Droits, u64)) -> Disque {
    let (mut fs, mut d, chez) = ouvrir(d, c).unwrap();
    f(&mut fs, &mut d, chez);
    fs.verify().unwrap();
    fs.unmount().unwrap()
}
fn poser(fs: &mut Fs, d: &mut Droits, base: u64, chemin: &str, texte: &[u8]) -> Result<u64> {
    let id = droits::creer(Some(d), fs, base, chemin, Kind::File)?.id;
    ecrire(fs, d, id, 0, texte)?;
    Ok(id)
}
fn ecrire(fs: &mut Fs, d: &Droits, id: u64, de: u64, texte: &[u8]) -> Result<()> {
    droits::exiger(Some(d), fs, id, ECRIRE)?;
    let cle = droits::cle(Some(d), false, fs, id)?;
    coffre::ecrire(fs, cle.as_ref(), alea, id, de, texte)
}
fn lire(fs: &mut Fs, d: &Droits, base: u64, chemin: &str) -> Result<Vec<u8>> {
    let st = droits::chercher(Some(d), fs, base, chemin)?;
    droits::exiger(Some(d), fs, st.id, LIRE)?;
    let cle = droits::cle(Some(d), false, fs, st.id)?;
    let b = coffre::lire(fs, cle.as_ref(), st.id, 0, 65536, true)?;
    assert_eq!(droits::mesurer(Some(d), false, fs, st)?.size, b.len() as u64);
    Ok(b)
}
fn noms(fs: &Fs, d: &Droits, dossier: u64) -> Vec<String> {
    let bruts = fs.inspect_dir(dossier, None, 64).unwrap();
    let mut v: Vec<_> = bruts.into_iter().map(|n| droits::nom(Some(d), fs, dossier, n).unwrap()).collect();
    v.sort();
    v
}
fn visible(d: &Disque, texte: &[u8]) -> bool {
    d.blocs.iter().any(|b| b.windows(texte.len()).any(|f| f == texte))
}
fn ferme<T: std::fmt::Debug>(r: Result<T>) {
    assert!(matches!(r, Err(Error::Invalid(droits::FERME))), "{r:?}");
}
fn refuse<T: std::fmt::Debug>(r: Result<T>) {
    assert!(matches!(r, Err(Error::ReadOnly)), "{r:?}");
}
fn melange<T: std::fmt::Debug>(r: Result<T>) {
    assert!(matches!(r, Err(Error::Invalid(droits::MELANGE))), "{r:?}");
}
const R: u64 = 77;
fn garde(c: Compte) -> Garde {
    Garde::Surprotege { coffre: c.0.into(), racine: R, copie: false }
}
/// Comme `scellement.rs`, une fois le mot de passe donné.
fn surproteger(fs: &mut Fs, d: &mut Droits, c: Compte, base: u64, chemin: &str) -> Result<()> {
    let st = droits::chercher(Some(d), fs, base, chemin)?;
    d.deverrouiller(R, [99; 32]);
    let mut k = d.convertir(fs, st, garde(c), None)?;
    loop {
        match k.avancer(d, fs) {
            Ok(true) => return Ok(()),
            Ok(false) => {}
            Err(e) => {
                let _ = k.abandonner(d, fs);
                return Err(e);
            }
        }
    }
}

#[test]
fn ecritures_a_toute_place_comme_en_clair() {
    let cle = Secret::from_bytes([5; 32]);
    let mut fs = Engine::mount_current(vierge(), IDS, Mode::ReadWrite).unwrap();
    fs.set_clock(Arc::new(Fixe));
    let id = fs.create_at(fs.root_id(), "f", Kind::File).unwrap().id;
    let mut modele = Vec::new();
    let mut graine = 7u64;
    let mut hasard = |n: u64| {
        graine = graine.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        (graine >> 33) % n
    };
    // Autour des bords d'un morceau, d'un lot et de la fin, avec et sans trou.
    let mut cas: Vec<(u64, usize)> = vec![
        (0, 1), (1, 4055), (4056, 1), (4057, 4055), (8112, 4056), (12168, 1), (20000, 3), (0, 65536), (65536, 65536), (131072, 9000),
        (4055, 2), (140072, 1),
    ];
    cas.extend((0..60).map(|_| (hasard(150_000), 1 + hasard(20_000) as usize)));
    for (i, (de, n)) in cas.into_iter().enumerate() {
        let b: Vec<u8> = (0..n).map(|k| (k * 31 + i * 7) as u8 | 1).collect();
        coffre::ecrire(&mut fs, Some(&cle), alea, id, de, &b).unwrap();
        let fin = de as usize + n;
        modele.resize(modele.len().max(fin), 0);
        modele[de as usize..fin].copy_from_slice(&b);
        assert_eq!(coffre::taille(fs.stat_id(id).unwrap().size).unwrap(), modele.len() as u64);
        for (de, n) in [(0, 65536), (de.saturating_sub(5), 65536), (hasard(modele.len() as u64 + 10), 1 + hasard(65536) as usize)] {
            let attendu = modele.get(de as usize..).unwrap_or(&[]);
            let lu = coffre::lire(&mut fs, Some(&cle), id, de, n, false).unwrap();
            assert!(lu == attendu[..attendu.len().min(n)], "cas {i} : {de}+{n}");
        }
    }
}

#[test]
fn morceau_change_deplace_ou_coupe_refuse() {
    let cle = Secret::from_bytes([5; 32]);
    let mut fs = Engine::mount_current(vierge(), IDS, Mode::ReadWrite).unwrap();
    let [a, b] = ["a", "b"].map(|n| fs.create_at(fs.root_id(), n, Kind::File).unwrap().id);
    let texte = vec![b'x'; 4056 * 3];
    for id in [a, b] {
        coffre::ecrire(&mut fs, Some(&coffre::du_contenu(&cle, id).unwrap()), alea, id, 0, &texte).unwrap();
    }
    let k = coffre::du_contenu(&cle, a).unwrap();
    let bon = fs.inspect_id(a, 0, 65536).unwrap();
    let faux = |fs: &mut Fs, octets: &[u8]| {
        let id = fs.create_at(fs.root_id(), "faux", Kind::File).unwrap().id;
        fs.prepare_write_id(id, 0, octets).unwrap().commit().unwrap();
        // Même clé, mais un autre fichier : son numéro ne correspond pas.
        assert!(matches!(coffre::lire(fs, Some(&k), id, 0, 65536, false), Err(Error::Invalid(coffre::ALTERE))));
        fs.unlink_at(fs.root_id(), "faux", Kind::File).unwrap();
    };
    faux(&mut fs, &bon);
    let mut essai = |octets: &[u8]| {
        // Remis en place sous le même numéro.
        fs.prepare_write_id(a, 0, octets).unwrap().commit().unwrap();
        let r = coffre::lire(&mut fs, Some(&k), a, 0, 65536, false);
        fs.prepare_write_id(a, 0, &bon).unwrap().commit().unwrap();
        r
    };
    assert_eq!(essai(&bon).unwrap(), texte);
    for o in [0, 23, 24, 39, 40, 4095, 4096, 12287] {
        let mut b = bon.clone();
        b[o] ^= 1;
        assert!(matches!(essai(&b), Err(Error::Invalid(coffre::ALTERE))), "octet {o}");
    }
    let mut b = bon.clone();
    b[..4096].copy_from_slice(&bon[4096..8192]);
    assert!(essai(&b).is_err());
    let autre = fs.inspect_id(b_id(&fs), 0, 4096).unwrap();
    fs.prepare_write_id(a, 0, &autre).unwrap().commit().unwrap();
    assert!(coffre::lire(&mut fs, Some(&k), a, 0, 10, false).is_err());
    // Coupé à la fin d'un morceau.
    let court = fs.create_at(fs.root_id(), "court", Kind::File).unwrap().id;
    let kc = coffre::du_contenu(&cle, court).unwrap();
    coffre::ecrire(&mut fs, Some(&kc), alea, court, 0, &texte).unwrap();
    let entier = fs.inspect_id(court, 0, 65536).unwrap();
    assert!(coffre::taille(4096 + 40).is_err() && coffre::taille(1).is_err() && coffre::taille(0).unwrap() == 0);
    assert_eq!(entier.len(), 3 * 4096);
}
fn b_id(fs: &Fs) -> u64 {
    fs.lookup_at(fs.root_id(), "b").unwrap().id
}

#[test]
fn noms_caches_et_retrouves() {
    let (a, b) = (Secret::from_bytes([1; 32]), Secret::from_bytes([2; 32]));
    for nom in ["a", "notes.txt", "été à la mer", &"x".repeat(15), &"x".repeat(16), &"é".repeat(coffre::NOM_MAX / 2)] {
        let c = coffre::cacher(&a, 5, nom).unwrap();
        assert!(c.len() <= 255 && !c.contains('/') && !c.contains(nom) | (nom.len() == 1));
        assert_eq!(c, coffre::cacher(&a, 5, nom).unwrap());
        assert_eq!(coffre::montrer(&a, 5, &c).unwrap(), nom);
        assert_ne!(c, coffre::cacher(&a, 6, nom).unwrap());
        assert!(coffre::montrer(&a, 6, &c).is_err() && coffre::montrer(&b, 5, &c).is_err());
        for i in 0..c.len() {
            let mut t = c.clone().into_bytes();
            t[i] = if t[i] == b'A' { b'B' } else { b'A' };
            assert!(coffre::montrer(&a, 5, core::str::from_utf8(&t).unwrap()).is_err());
        }
    }
    // Des noms de longueurs voisines ne se distinguent pas.
    assert_eq!(coffre::cacher(&a, 5, "a").unwrap().len(), coffre::cacher(&a, 5, "mot-de-passe").unwrap().len());
    assert!(matches!(coffre::cacher(&a, 5, &"x".repeat(coffre::NOM_MAX + 1)), Err(Error::Limit(_))));
    assert!(coffre::montrer(&a, 5, "").is_err() && coffre::montrer(&a, 5, "note.txt").is_err());
}

#[test]
fn dossier_chiffre_illisible_sur_la_cle() {
    let d = session(vierge(), LEA, |fs, d, chez| {
        droits::creer(Some(d), fs, chez, "dossier-discret", Kind::Directory).unwrap();
        poser(fs, d, chez, "dossier-discret/nom-discret", SECRET).unwrap();
        poser(fs, d, chez, "dossier-discret/autre", b"x").unwrap();
        droits::deplacer(Some(d), fs, chez, "dossier-discret/autre", chez, "renomme-discret").unwrap();
        poser(fs, d, fs.root_id(), "commun/avis", b"A-TOUS").unwrap();
    });
    for t in [SECRET, b"discret"] {
        assert!(!visible(&d, t));
    }
    assert!(visible(&d, b"A-TOUS"), "/commun reste en clair");
    // Les droits larges et l'administrateur n'y changent rien.
    let d = session(d, LEA, |fs, d, chez| {
        assert_eq!(lire(fs, d, chez, "dossier-discret/nom-discret").unwrap(), SECRET);
        assert_eq!(noms(fs, d, chez), ["dossier-discret", "renomme-discret"]);
        assert!(fs.lookup_at(chez, "dossier-discret").is_err());
        d.choisir_mode(fs, &fs.stat_id(chez).unwrap(), 0o777).unwrap();
        let st = droits::chercher(Some(d), fs, chez, "renomme-discret").unwrap();
        d.choisir_mode(fs, &st, 0o666).unwrap();
        // Un objet en clair ne vient pas dans un dossier chiffré sans l'être.
        melange(droits::deplacer(Some(d), fs, fs.root_id(), "commun/avis", chez, "avis"));
    });
    let d = session(d, THEO, |fs, d, chez| {
        let racine = fs.root_id();
        refuse(droits::chercher(Some(d), fs, racine, "home/lea/renomme-discret"));
        let lea = droits::chercher(Some(d), fs, racine, "home/lea").unwrap();
        let brut = fs.inspect_dir(lea.id, None, 1).unwrap().pop().unwrap();
        let st = fs.lookup_at(lea.id, &brut).unwrap();
        for id in [lea.id, st.id] {
            for bits in [LIRE, ECRIRE, 1] {
                refuse(droits::exiger(Some(d), fs, id, bits));
            }
            refuse(droits::cle(Some(d), false, fs, id).map(|_| ()));
            let st = fs.stat_id(id).unwrap();
            refuse(d.choisir_mode(fs, &st, 0o666));
            refuse(d.donner(fs, &st, Personne::neuve([1; 16], b"theo").unwrap()));
        }
        refuse(droits::deplacer(Some(d), fs, racine, "home/lea", chez, "vol"));
        // Le sien n'est pas chiffré : c'est son choix.
        poser(fs, d, chez, "clair", b"EN-CLAIR").unwrap();
    });
    assert!(visible(&d, b"EN-CLAIR"));
}

#[test]
fn coffre_abandonne() {
    let d = session(vierge(), LEA, |fs, d, chez| {
        poser(fs, d, chez, "note", SECRET).unwrap();
    });
    let d = session(d, LEA_NEUVE, |fs, d, chez| {
        assert_eq!(fs.parent_name(chez).unwrap().1, "lea-02020202");
        let r = lire(fs, d, fs.root_id(), "home/lea/note");
        assert!(matches!(r, Err(Error::Invalid(droits::PERDU))), "{r:?}");
        assert!(noms(fs, d, chez).is_empty());
    });
    session(d, LEA, |fs, d, chez| assert_eq!(lire(fs, d, chez, "note").unwrap(), SECRET));
}

#[test]
fn surprotege_ferme_ouvert_et_copie() {
    for c in [LEA, Compte(2, "lea", false)] {
        let d = session(vierge(), c, |fs, d, chez| {
            let id = poser(fs, d, chez, "secret", SECRET).unwrap();
            let st = fs.stat_id(id).unwrap();
            d.choisir_mode(fs, &st, 0o640).unwrap();
            surproteger(fs, d, c, chez, "secret").unwrap();
            assert_eq!(noms(fs, d, chez), ["secret"]);
            let neuf = droits::chercher(Some(d), fs, chez, "secret").unwrap();
            assert!(neuf.id != id && fs.stat_id(id).is_err());
            let (a, propre) = d.acces(fs, &neuf).unwrap();
            assert_eq!((a.garde, a.mode, a.transit, propre), (garde(c), 0o640, false, true));
            assert_eq!(lire(fs, d, chez, "secret").unwrap(), SECRET);
            d.tout_refermer();
            ferme(lire(fs, d, chez, "secret"));
            ferme(ecrire(fs, d, neuf.id, 0, b"x"));
            assert_eq!(d.etat(&a.garde), 2);
        });
        let d = session(d, c, |fs, d, chez| {
            ferme(lire(fs, d, chez, "secret"));
            // Renommer ou sortir du dossier n'ouvre rien.
            droits::deplacer(Some(d), fs, chez, "secret", fs.root_id(), "commun/secret").unwrap();
            ferme(lire(fs, d, fs.root_id(), "commun/secret"));
            d.deverrouiller(R, [99; 32]);
            assert_eq!(lire(fs, d, fs.root_id(), "commun/secret").unwrap(), SECRET);
            // Une mauvaise clé ne rend rien.
            d.deverrouiller(R, [98; 32]);
            assert!(matches!(lire(fs, d, fs.root_id(), "commun/secret"), Err(Error::Invalid(coffre::ALTERE))));
            d.deverrouiller(R, [99; 32]);
            // La copie naît surprotégée, et ne remplace pas un fichier qui l'est moins.
            let st = droits::chercher(Some(d), fs, fs.root_id(), "commun/secret").unwrap();
            let g = droits::garde_de_copie(Some(d), fs, st.id).unwrap();
            assert_eq!(g, Some(Garde::Surprotege { coffre: c.0.into(), racine: R, copie: true }));
            let banal = poser(fs, d, chez, "banal", b"b").unwrap();
            melange(droits::creer_pour(Some(d), fs, chez, "t", Kind::File, Some(banal), g));
            let copie = droits::creer_pour(Some(d), fs, chez, "copie", Kind::File, None, g).unwrap();
            ecrire(fs, d, copie.id, 0, SECRET).unwrap();
            // Puis redevient un fichier de son dossier.
            let vers = d.garde(fs, chez).unwrap();
            let mut k = d.convertir(fs, copie, vers, Some(R)).unwrap();
            while !k.avancer(d, fs).unwrap() {}
            assert_ne!(d.etat(&Garde::Surprotege { coffre: c.0.into(), racine: R, copie: false }), 1);
            assert_eq!(lire(fs, d, chez, "copie").unwrap(), SECRET);
        });
        let d = session(d, THEO, |fs, d, _| {
            refuse(lire(fs, d, fs.root_id(), "commun/secret"));
            d.deverrouiller(R, [99; 32]);
            refuse(lire(fs, d, fs.root_id(), "commun/secret"));
            let st = droits::chercher(Some(d), fs, fs.root_id(), "commun/secret").unwrap();
            refuse(d.choisir_mode(fs, &st, 0o666));
            refuse(d.donner(fs, &st, Personne::neuve([1; 16], b"theo").unwrap()));
        });
        drop(d);
    }
}

/// Un dossier qui existe déjà, ce qu'il contient, et ce qui y sera créé ensuite.
#[test]
fn dossier_surprotege_recursif() {
    let gros: Vec<u8> = (0..200_000).map(|i| (i * 7 % 251) as u8).collect();
    let d = session(vierge(), LEA, |fs, d, chez| {
        for n in ["album", "album/ete", "album/vide"] {
            droits::creer(Some(d), fs, chez, n, Kind::Directory).unwrap();
        }
        let id = droits::creer(Some(d), fs, chez, "album/ete/film", Kind::File).unwrap().id;
        for (i, b) in gros.chunks(60_000).enumerate() {
            ecrire(fs, d, id, i as u64 * 60_000, b).unwrap();
        }
        for i in 0..20 {
            poser(fs, d, chez, &format!("album/photo{i}"), SECRET).unwrap();
        }
        surproteger(fs, d, LEA, chez, "album").unwrap();
        poser(fs, d, chez, "album/ete/neuf", b"neuf").unwrap();
        let album = droits::chercher(Some(d), fs, chez, "album").unwrap().id;
        assert_eq!(noms(fs, d, album).len(), 22);
        // Un fichier ordinaire n'y entre pas sans changer de garde.
        poser(fs, d, chez, "dehors", b"d").unwrap();
        melange(droits::deplacer(Some(d), fs, chez, "dehors", chez, "album/dehors"));
        // Un dossier qui en contient un autre surprotégé est refusé, et reste intact.
        droits::creer(Some(d), fs, chez, "tout", Kind::Directory).unwrap();
        droits::deplacer(Some(d), fs, chez, "album", chez, "tout/album").unwrap();
        poser(fs, d, chez, "tout/a", b"a").unwrap();
        melange(surproteger(fs, d, LEA, chez, "tout"));
        assert_eq!(lire(fs, d, chez, "tout/a").unwrap(), b"a");
        assert_eq!(noms(fs, d, chez), ["dehors", "tout"]);
    });
    session(d, LEA, |fs, d, chez| {
        ferme(lire(fs, d, chez, "tout/album/photo3"));
        ferme(droits::creer(Some(d), fs, chez, "tout/album/x", Kind::File));
        d.deverrouiller(R, [99; 32]);
        assert_eq!(lire(fs, d, chez, "tout/album/photo3").unwrap(), SECRET);
        assert_eq!(lire(fs, d, chez, "tout/album/ete/neuf").unwrap(), b"neuf");
        let film = droits::chercher(Some(d), fs, chez, "tout/album/ete/film").unwrap().id;
        let cle = droits::cle(Some(d), false, fs, film).unwrap();
        let lu: Vec<u8> = (0..4).flat_map(|i| coffre::lire(fs, cle.as_ref(), film, i * 60_000, 60_000, false).unwrap()).collect();
        assert!(lu == gros);
    });
}

/// Support perdu à chaque écriture d'une conversion : au retour, l'ancien ou le neuf, entier.
#[test]
fn conversion_coupee_partout() {
    let depart = session(vierge(), LEA, |fs, d, chez| {
        droits::creer(Some(d), fs, chez, "album", Kind::Directory).unwrap();
        for i in 0..3 {
            poser(fs, d, chez, &format!("album/photo{i}"), SECRET).unwrap();
        }
    });
    let (mut avant, mut apres) = (0, 0);
    for reste in 1.. {
        let (mut fs, mut d, chez) = ouvrir(depart.clone(), LEA).unwrap();
        let st = droits::chercher(Some(&d), &fs, chez, "album").unwrap();
        // Le support disparaît : rien n'est nettoyé avant le retour.
        let mut disque = fs.unmount().unwrap();
        disque.reste = reste;
        fs = Engine::mount_current(disque, IDS, Mode::ReadWrite).unwrap();
        fs.set_clock(Arc::new(Fixe));
        d.deverrouiller(R, [99; 32]);
        let fait = d.convertir(&mut fs, st, garde(LEA), None).and_then(|mut k| {
            while !k.avancer(&mut d, &mut fs)? {}
            Ok(())
        });
        let mut disque = fs.into_device();
        disque.reste = usize::MAX;
        let (mut fs, mut d, chez) = ouvrir(disque, LEA).unwrap();
        fs.verify().unwrap();
        assert_eq!(noms(&fs, &d, chez), ["album"], "coupure à {reste}");
        assert!(d.en_transit().is_empty());
        let album = droits::chercher(Some(&d), &fs, chez, "album").unwrap();
        if d.garde(&fs, album.id).unwrap().surprotege() {
            apres += 1;
            ferme(lire(&mut fs, &d, chez, "album/photo1"));
            d.deverrouiller(R, [99; 32]);
        } else {
            avant += 1;
            assert_eq!(album.id, st.id);
        }
        for i in 0..3 {
            assert_eq!(lire(&mut fs, &d, chez, &format!("album/photo{i}")).unwrap(), SECRET);
        }
        if fait.is_ok() {
            break;
        }
    }
    assert!(avant > 10 && apres > 1, "{avant} {apres}");
}

#[test]
fn temporaires_chiffres_pour_la_session_seule() {
    let d = session(vierge(), THEO, |fs, d, _| {
        let id = fs.create_at(fs.root_id(), "\x1fessai", Kind::File).unwrap().id;
        let cle = droits::cle(Some(d), true, fs, id).unwrap();
        coffre::ecrire(fs, cle.as_ref(), alea, id, 0, SECRET).unwrap();
        assert_eq!(coffre::lire(fs, cle.as_ref(), id, 0, 99, false).unwrap(), SECRET);
        assert_eq!(droits::mesurer(None, true, fs, fs.stat_id(id).unwrap()).unwrap().size, SECRET.len() as u64);
    });
    assert!(!visible(&d, SECRET));
    session(d, THEO, |fs, d, _| {
        let id = fs.lookup_at(fs.root_id(), "\x1fessai").unwrap().id;
        let cle = droits::cle(Some(d), true, fs, id).unwrap();
        assert!(coffre::lire(fs, cle.as_ref(), id, 0, 99, false).is_err());
    });
}

/// Volume rempli jusqu'au dernier bloc, puis à chaque niveau proche : un refus dit « plus de
/// place », ne laisse rien d'à moitié fait, et la place se reprend toujours.
#[test]
fn volume_presque_plein() {
    fn remplir(fs: &mut Fs, d: &mut Droits, chez: u64) -> u64 {
        let id = droits::creer(Some(d), fs, chez, "lest", Kind::File).unwrap().id;
        let (mut de, mut pas) = (0, 65536);
        loop {
            match fs.prepare_write_id(id, de, &vec![7; pas]).and_then(|w| w.commit().map(|_| ())) {
                Ok(()) => de += pas as u64,
                Err(Error::NoSpace) if pas == 4096 => return de,
                Err(Error::NoSpace) => pas /= 2,
                Err(e) => panic!("remplissage : {e:?}"),
            }
        }
    }
    let depart = session(vierge(), LEA, |fs, d, chez| {
        poser(fs, d, chez, "note", SECRET).unwrap();
        droits::creer(Some(d), fs, chez, "album", Kind::Directory).unwrap();
        for i in 0..3 {
            poser(fs, d, chez, &format!("album/photo{i}"), SECRET).unwrap();
        }
    });
    let mut plein = 0;
    session(depart.clone(), LEA, |fs, d, chez| plein = remplir(fs, d, chez));
    assert!(plein > 4 << 20, "{plein}");
    let (mut refus, mut faits) = (0, 0);
    // Jusqu'au dernier nom : le lest entier, puis des fichiers vides.
    let mut petits = 0;
    let lester = |fs: &mut Fs, d: &mut Droits, chez: u64, fin: u64| {
        let id = droits::creer(Some(d), fs, chez, "lest", Kind::File).unwrap().id;
        for de in (0..fin).step_by(65536) {
            fs.prepare_write_id(id, de, &vec![7; 65536.min(fin - de) as usize]).unwrap().commit().unwrap();
        }
    };
    session(depart.clone(), LEA, |fs, d, chez| {
        lester(fs, d, chez, plein);
        loop {
            match droits::creer(Some(d), fs, chez, &format!("petit{petits}"), Kind::File) {
                Ok(_) => petits += 1,
                Err(Error::NoSpace) => break,
                Err(e) => panic!("petit{petits} : {e:?}"),
            }
        }
    });
    for libres in -(petits as i64)..16 {
        let d = session(depart.clone(), LEA, |fs, d, chez| {
            lester(fs, d, chez, plein - libres.max(0) as u64 * 4096);
            for n in 0..-libres {
                droits::creer(Some(d), fs, chez, &format!("petit{n}"), Kind::File).unwrap();
            }
        });
        // Première connexion d'un autre compte : son dossier, ou « plus de place », puis tout revient.
        match ouvrir(d.clone(), THEO) {
            Ok((fs, ..)) => fs.verify().unwrap(),
            Err(Error::NoSpace) => {}
            Err(e) => panic!("{libres} blocs : première connexion, {e:?}"),
        }
        for essai in 0..6 {
            // Ce que fait une commande, avec ce que le service rend à l'utilisateur.
            let (mut fs, mut d, chez) = ouvrir(d.clone(), LEA).unwrap_or_else(|e| panic!("{libres} blocs : session refusée, {e:?}"));
            let racine = fs.root_id();
            let r = match essai {
                0 => poser(&mut fs, &mut d, chez, "neuf", SECRET).map(|_| ()),
                1 => droits::creer(Some(&mut d), &mut fs, chez, "dossier", Kind::Directory).map(|_| ()),
                2 => { let st = droits::chercher(Some(&d), &fs, chez, "note").unwrap(); ecrire(&mut fs, &d, st.id, SECRET.len() as u64, &[8; 9000]) }
                3 => { let st = droits::chercher(Some(&d), &fs, chez, "note").unwrap(); d.choisir_mode(&mut fs, &st, 0o644) }
                4 => surproteger(&mut fs, &mut d, LEA, chez, "album"),
                _ => droits::deplacer(Some(&mut d), &mut fs, chez, "note", chez, "deplacee"),
            };
            match r {
                Ok(()) => faits += 1,
                Err(Error::NoSpace) => refus += 1,
                Err(e) => panic!("{libres} blocs, essai {essai} : {e:?}"),
            }
            fs.verify().unwrap_or_else(|e| panic!("{libres} blocs, essai {essai} : {e:?}"));
            // Même sans rien retirer, la session suivante s'ouvre.
            fs = ouvrir(fs.unmount().unwrap(), LEA).map(|(f, neuf, _)| { d = neuf; f }).unwrap_or_else(|e| panic!("{libres} blocs, essai {essai} : réouverture, {e:?}"));
            // La même session continue : elle reprend de la place, puis écrit.
            droits::retirer(Some(&mut d), &mut fs, chez, "lest", Kind::File).unwrap_or_else(|e| panic!("{libres} blocs, essai {essai} : lest, {e:?}"));
            while fs.collection_pending().unwrap() {
                fs.collect().unwrap();
            }
            for nom in ["suite", "suite2"] {
                poser(&mut fs, &mut d, chez, nom, SECRET).unwrap_or_else(|e| panic!("{libres} blocs, essai {essai} : {nom}, {e:?}"));
            }
            droits::creer(Some(&mut d), &mut fs, racine, "commun/suite", Kind::File).unwrap_or_else(|e| panic!("{libres} blocs, essai {essai} : commun, {e:?}"));
            fs.verify().unwrap();
            // Au démarrage suivant : tout est là, rien ne reste d'un travail refusé.
            session(fs.unmount().unwrap(), LEA, |fs, d, chez| {
                assert!(d.en_transit().is_empty(), "{libres} blocs, essai {essai}");
                let note = if essai == 5 && r.is_ok() { "deplacee" } else { "note" };
                assert!(lire(fs, d, chez, note).unwrap().starts_with(SECRET));
                for nom in ["suite", "suite2"] {
                    assert_eq!(lire(fs, d, chez, nom).unwrap(), SECRET);
                }
                let album = droits::chercher(Some(d), fs, chez, "album").unwrap();
                // Faute de place après l'échange, la surprotection se termine à l'ouverture suivante.
                let protege = d.garde(fs, album.id).unwrap().surprotege();
                assert!(if r.is_ok() { protege == (essai == 4) } else { essai == 4 || !protege }, "{libres} blocs, essai {essai}");
                if protege {
                    ferme(lire(fs, d, chez, "album/photo1"));
                    d.deverrouiller(R, [99; 32]);
                }
                for i in 0..3 {
                    assert_eq!(lire(fs, d, chez, &format!("album/photo{i}")).unwrap(), SECRET);
                }
                let n = noms(fs, d, chez);
                assert!(n.iter().all(|n| ["note", "deplacee", "album", "suite", "suite2", "neuf", "dossier"].contains(&&**n) || n.starts_with("petit")), "{libres} blocs, essai {essai} : {n:?}");
            });
        }
    }
    assert!(refus > 4 && faits > 60, "{refus} {faits}");
}

/// Surprotection coupée ou refusée avant que l'objet neuf existe : son numéro va à l'objet
/// suivant, celui d'un autre compte, qui ne doit rien hériter d'elle.
#[test]
fn numero_promis_jamais_donne() {
    let depart = session(vierge(), LEA, |fs, d, chez| {
        poser(fs, d, chez, "note", SECRET).unwrap();
    });
    let depart = session(depart, THEO, |_, _, _| {});
    for reste in 1..60 {
        let (mut fs, mut d, chez) = ouvrir(depart.clone(), LEA).unwrap();
        let st = droits::chercher(Some(&d), &fs, chez, "note").unwrap();
        let mut disque = fs.unmount().unwrap();
        disque.reste = reste;
        fs = Engine::mount_current(disque, IDS, Mode::ReadWrite).unwrap();
        fs.set_clock(Arc::new(Fixe));
        d.deverrouiller(R, [99; 32]);
        let _ = d.convertir(&mut fs, st, garde(LEA), None);
        let mut disque = fs.into_device();
        disque.reste = usize::MAX;
        let disque = session(disque, THEO, |fs, d, chez| {
            poser(fs, d, chez, "a-theo", SECRET).unwrap();
            poser(fs, d, chez, "aussi", SECRET).unwrap();
        });
        let disque = session(disque, THEO, |fs, d, chez| {
            for nom in ["a-theo", "aussi"] {
                let st = droits::chercher(Some(d), fs, chez, nom).unwrap();
                assert_eq!(d.garde(fs, st.id).unwrap(), Garde::Clair, "coupure à {reste} : {nom}");
                assert_eq!(lire(fs, d, chez, nom).unwrap(), SECRET, "coupure à {reste} : {nom}");
            }
        });
        session(disque, LEA, |fs, d, chez| {
            assert_eq!(noms(fs, d, chez), ["note"], "coupure à {reste}");
            assert_eq!(lire(fs, d, chez, "note").unwrap(), SECRET);
        });
    }
}
