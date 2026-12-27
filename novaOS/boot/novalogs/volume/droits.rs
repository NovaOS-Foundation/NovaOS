//! Droits de fichiers du service NovaFS, éprouvés sur la machine de développement.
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
use droits::{Acces, Cles, Droits, ECRIRE, Identite, LIRE, PASSER, Personne};
use novafs::{Engine, Error, Ids, Kind, Mode, Result, time::{Atime, Clock, Timestamp}};
use std::sync::Arc;

const IDS: Ids = Ids { fs: [7; 16], lv: [9; 16] };
struct Fixe;
impl Clock for Fixe {
    fn now(&self) -> Timestamp {
        Timestamp::utc(1_800_000_000, 0).unwrap()
    }
}
type Fs = Engine<Disque>;

fn vierge() -> Disque {
    let mut d = Engine::format_p9(Disque::neuf(2048), IDS, Atime::Relative, Some(Arc::new(Fixe))).unwrap().unmount().unwrap();
    d.ecritures = 0;
    d
}
fn personne(n: u8, nom: &str) -> Personne {
    Personne::neuve([n; 16], nom.as_bytes()).unwrap()
}
fn projet() -> Personne {
    personne(100, "projet")
}
fn qui(n: u8, nom: &str) -> Identite {
    let mut groupes = vec![personne(n + 50, nom)];
    if n != 3 {
        groupes.push(projet());
    }
    Identite { moi: personne(n, nom), administrateur: n == 1, groupes }
}
fn theo() -> Identite {
    qui(1, "theo")
}
fn lea() -> Identite {
    qui(2, "lea")
}
fn max() -> Identite {
    qui(3, "max")
}
/// Ici, personne n'a voulu chiffrer son dossier.
fn cles(q: &Identite) -> Result<Cles> {
    let n = q.moi.id[0];
    Cles::neuves([n; 32], n.into(), false, |b| Ok(b.fill(1)))
}
fn ouvrir(d: Disque, q: Identite) -> Result<(Fs, Droits, u64)> {
    let mut fs = Engine::mount_current(d, IDS, Mode::ReadWrite)?;
    fs.set_clock(Arc::new(Fixe));
    let cles = cles(&q)?;
    let mut d = Droits::ouvrir(&mut fs, q, cles)?;
    let chez = d.chez_soi(&mut fs)?;
    Ok((fs, d, chez))
}
/// Session d'un compte, puis support rendu, comme après un arrêt propre.
fn session(d: Disque, q: Identite, f: impl FnOnce(&mut Fs, &mut Droits, u64)) -> Disque {
    let (mut fs, mut d, chez) = ouvrir(d, q).unwrap();
    f(&mut fs, &mut d, chez);
    fs.verify().unwrap();
    fs.unmount().unwrap()
}
fn poser(fs: &mut Fs, d: &mut Droits, base: u64, chemin: &str, texte: &[u8]) -> Result<u64> {
    let id = droits::creer(Some(d), fs, base, chemin, Kind::File)?.id;
    ecrire(fs, d, id, texte)?;
    Ok(id)
}
fn ecrire(fs: &mut Fs, d: &Droits, id: u64, texte: &[u8]) -> Result<()> {
    droits::exiger(Some(d), fs, id, ECRIRE)?;
    fs.prepare_write_id(id, 0, texte)?.commit().map(|_| ())
}
/// Comme le service : parcours permis, puis lecture permise.
fn lire(fs: &Fs, d: &Droits, chemin: &str) -> Result<Vec<u8>> {
    let st = droits::chercher(Some(d), fs, fs.root_id(), chemin)?;
    droits::exiger(Some(d), fs, st.id, LIRE)?;
    fs.inspect_id(st.id, 0, 4096)
}
fn mode(fs: &mut Fs, d: &mut Droits, chemin: &str, m: u16) -> Result<()> {
    let st = droits::chercher(Some(d), fs, fs.root_id(), chemin)?;
    d.choisir_mode(fs, &st, m)
}
fn acces(fs: &Fs, d: &Droits, chemin: &str) -> (Acces, bool) {
    d.acces(fs, &fs.lookup_at(fs.root_id(), chemin).unwrap()).unwrap()
}
#[track_caller]
fn refuse<T: std::fmt::Debug>(r: Result<T>) {
    assert!(matches!(r, Err(Error::ReadOnly)), "{r:?}");
}

#[test]
fn dossier_prive_et_retrouve() {
    let d = session(vierge(), theo(), |fs, d, chez| {
        assert_eq!(fs.parent_name(chez).unwrap().1, "theo");
        poser(fs, d, chez, "note", b"secret").unwrap();
        assert_eq!(acces(fs, d, "home/theo").0.mode, 0o700);
        let (a, propre) = acces(fs, d, "home/theo/note");
        assert_eq!((a.mode, propre), (0o600, false));
    });
    let d = session(d, lea(), |fs, d, chez| {
        refuse(lire(fs, d, "home/theo/note"));
        refuse(lire(fs, d, "home/theo/absent"));
        let theo = fs.lookup_at(fs.root_id(), "home/theo").unwrap().id;
        let note = fs.lookup_at(theo, "note").unwrap().id;
        // Même avec le numéro de l'objet.
        for id in [theo, note] {
            for bits in [LIRE, ECRIRE] {
                refuse(droits::exiger(Some(d), fs, id, bits));
            }
        }
        refuse(droits::exiger(Some(d), fs, theo, PASSER));
        refuse(droits::creer(Some(d), fs, theo, "x", Kind::File));
        refuse(droits::retirer(Some(d), fs, theo, "note", Kind::File));
        refuse(droits::deplacer(Some(d), fs, theo, "note", chez, "note"));
        refuse(droits::creer(Some(d), fs, fs.root_id(), "x", Kind::File));
        refuse(droits::deplacer(Some(d), fs, fs.root_id(), "home/theo", chez, "vol"));
        refuse(mode(fs, d, "home/theo", 0o777));
        refuse(mode(fs, d, "", 0o777).or_else(|e| if matches!(e, Error::Invalid(_)) { Err(Error::ReadOnly) } else { Err(e) }));
    });
    session(d, theo(), |fs, d, _| assert_eq!(lire(fs, d, "home/theo/note").unwrap(), b"secret"));
}

#[test]
fn administrateur_sans_passe_droit() {
    let d = session(vierge(), lea(), |fs, d, chez| {
        poser(fs, d, chez, "note", b"secret").unwrap();
    });
    let d = session(d, theo(), |fs, d, _| {
        refuse(lire(fs, d, "home/lea/note"));
        refuse(mode(fs, d, "home/lea", 0o755));
        // Il peut se donner le dossier, et cela se voit.
        let st = fs.lookup_at(fs.root_id(), "home/lea").unwrap();
        d.donner(fs, &st, theo().moi).unwrap();
        assert_eq!(lire(fs, d, "home/lea/note").unwrap(), b"secret");
        assert_eq!(acces(fs, d, "home/lea").0.proprietaire, theo().moi);
        refuse(d.donner(fs, &fs.stat_id(fs.root_id()).unwrap(), lea().moi));
    });
    session(d, lea(), |fs, d, chez| {
        // Son ancien dossier n'est plus à elle : un autre s'ouvre.
        assert_eq!(fs.parent_name(chez).unwrap().1, "lea-02020202");
        refuse(lire(fs, d, "home/lea/note"));
        let st = fs.stat_id(chez).unwrap();
        refuse(d.donner(fs, &st, max().moi));
    });
}

#[test]
fn partage_et_groupe() {
    let d = session(vierge(), theo(), |fs, d, chez| {
        poser(fs, d, fs.root_id(), "commun/avis", b"a tous").unwrap();
        assert_eq!(acces(fs, d, "commun/avis").0.mode, 0o644);
        // Ce qui vient d'un dossier privé le reste.
        poser(fs, d, chez, "prive", b"p").unwrap();
        droits::deplacer(Some(d), fs, chez, "prive", fs.root_id(), "commun/prive").unwrap();
        droits::creer(Some(d), fs, chez, "album", Kind::Directory).unwrap();
        poser(fs, d, chez, "album/photo", b"p").unwrap();
        droits::deplacer(Some(d), fs, chez, "album", fs.root_id(), "commun/album").unwrap();
        // Dossier de groupe.
        let st = droits::creer(Some(d), fs, fs.root_id(), "commun/projet", Kind::Directory).unwrap();
        d.choisir_groupe(fs, &st, b"projet").unwrap();
        refuse(d.choisir_groupe(fs, &st, b"autre"));
        d.choisir_mode(fs, &st, 0o770).unwrap();
        assert!(matches!(d.choisir_mode(fs, &fs.lookup_at(fs.root_id(), "commun/avis").unwrap(), 0o755), Err(Error::Invalid(_))));
        poser(fs, d, st.id, "plan", b"v1").unwrap();
    });
    let d = session(d, lea(), |fs, d, _| {
        assert_eq!(lire(fs, d, "commun/avis").unwrap(), b"a tous");
        refuse(lire(fs, d, "commun/prive"));
        refuse(lire(fs, d, "commun/album/photo"));
        let racine = fs.root_id();
        let avis = fs.lookup_at(racine, "commun/avis").unwrap();
        refuse(ecrire(fs, d, avis.id, b"x"));
        // Dossier collant : on ne retire pas ce qui est à un autre.
        refuse(droits::retirer(Some(d), fs, racine, "commun/avis", Kind::File));
        refuse(droits::deplacer(Some(d), fs, racine, "commun/avis", racine, "commun/a"));
        // Groupe : lecture, écriture, remplacement qui garde le propriétaire.
        let plan = fs.lookup_at(racine, "commun/projet/plan").unwrap();
        ecrire(fs, d, plan.id, b"v2").unwrap();
        let dossier = fs.lookup_at(racine, "commun/projet").unwrap().id;
        let avant = acces(fs, d, "commun/projet/plan").0;
        droits::creer_pour(Some(d), fs, dossier, ".n", Kind::File, Some(plan.id), None).unwrap();
        assert_eq!(acces(fs, d, "commun/projet/.n").0, avant);
        droits::retirer(Some(d), fs, dossier, ".n", Kind::File).unwrap();
        refuse(droits::creer_pour(Some(d), fs, racine, "commun/.n", Kind::File, Some(avis.id), None));
        // Un fichier créé là appartient à son auteur, et au groupe du dossier.
        poser(fs, d, dossier, "suite", b"s").unwrap();
        let (a, propre) = acces(fs, d, "commun/projet/suite");
        assert_eq!((a.proprietaire, a.groupe, a.mode, propre), (lea().moi, projet(), 0o640, true));
    });
    session(d, max(), |fs, d, _| {
        refuse(lire(fs, d, "commun/projet/plan"));
        refuse(lire(fs, d, "commun/projet/suite"));
        assert_eq!(lire(fs, d, "commun/avis").unwrap(), b"a tous");
    });
}

#[test]
fn revocation_immediate() {
    let d = session(vierge(), theo(), |fs, d, chez| {
        poser(fs, d, chez, "note", b"n").unwrap();
        mode(fs, d, "home/theo", 0o755).unwrap();
        mode(fs, d, "home/theo/note", 0o644).unwrap();
    });
    let d = session(d, lea(), |fs, d, _| assert_eq!(lire(fs, d, "home/theo/note").unwrap(), b"n"));
    let d = session(d, theo(), |fs, d, _| {
        let id = fs.lookup_at(fs.root_id(), "home/theo/note").unwrap().id;
        mode(fs, d, "home/theo/note", 0).unwrap();
        // Un fichier déjà ouvert est jugé à chaque accès.
        refuse(droits::exiger(Some(d), fs, id, LIRE));
        mode(fs, d, "home/theo/note", 0o600).unwrap();
    });
    session(d, lea(), |fs, d, _| refuse(lire(fs, d, "home/theo/note")));
}

#[test]
fn compte_recree_sous_le_meme_nom() {
    let d = session(vierge(), lea(), |fs, d, chez| {
        poser(fs, d, chez, "note", b"secret").unwrap();
    });
    session(d, qui(9, "lea"), |fs, d, chez| {
        assert_eq!(fs.parent_name(chez).unwrap().1, "lea-09090909");
        refuse(lire(fs, d, "home/lea/note"));
    });
}

fn catalogue(fs: &Fs) -> u64 {
    let nom = fs.inspect_dir(fs.root_id(), None, 1).unwrap().pop().unwrap();
    assert!(droits::cache(&nom));
    fs.lookup_at(fs.root_id(), &nom).unwrap().id
}

/// Un octet changé, une entrée en double, un catalogue retiré ou d'un autre volume.
#[test]
fn catalogue_abime_ferme_tout() {
    let sain = session(vierge(), theo(), |fs, d, chez| {
        poser(fs, d, chez, "note", b"n").unwrap();
        poser(fs, d, fs.root_id(), "commun/avis", b"n").unwrap();
    });
    let abimer = |f: &dyn Fn(&mut Fs, u64)| {
        let mut fs = Engine::mount_current(sain.clone(), IDS, Mode::ReadWrite).unwrap();
        fs.set_clock(Arc::new(Fixe));
        let id = catalogue(&fs);
        f(&mut fs, id);
        let r = ouvrir(fs.unmount().unwrap(), theo()).map(|_| ());
        assert!(matches!(r, Err(Error::Corrupt(_))), "{r:?}");
    };
    let taille = Engine::mount_current(sain.clone(), IDS, Mode::ReadOnly).map(|fs| fs.stat_id(catalogue(&fs)).unwrap().size).unwrap();
    assert_eq!(taille % 128, 0);
    for at in 0..taille {
        abimer(&|fs, id| {
            let o = fs.inspect_id(id, at, 1).unwrap()[0];
            fs.prepare_write_id(id, at, &[o ^ 1]).unwrap().commit().unwrap();
        });
    }
    abimer(&|fs, id| {
        let double = fs.inspect_id(id, 128, 128).unwrap();
        fs.prepare_write_id(id, taille, &double).unwrap().commit().unwrap();
    });
    abimer(&|fs, id| {
        fs.prepare_write_id(id, taille, b"x").unwrap().commit().unwrap();
    });
    abimer(&|fs, _| {
        let nom = fs.inspect_dir(fs.root_id(), None, 1).unwrap().pop().unwrap();
        fs.unlink_at(fs.root_id(), &nom, Kind::File).unwrap();
    });
}

/// Alimentation coupée après chaque écriture, à la première session comme ensuite.
#[test]
fn coupures() {
    // Le support est perdu avec le moteur : la copie partagée garde ce qui a été écrit.
    use std::{cell::RefCell, rc::Rc};
    struct Partage(Rc<RefCell<Disque>>);
    impl novafs::Device for Partage {
        fn blocks(&self) -> u64 {
            self.0.borrow().blocks()
        }
        fn read(&self, b: u64) -> Result<novafs::Block> {
            self.0.borrow().read(b)
        }
        fn write(&mut self, b: u64, x: &novafs::Block) -> Result<()> {
            self.0.borrow_mut().write(b, x)
        }
        fn flush(&mut self) -> Result<()> {
            self.0.borrow_mut().flush()
        }
    }
    fn jouer(d: Partage) -> Result<()> {
        let mut fs = Engine::mount_current(d, IDS, Mode::ReadWrite)?;
        fs.set_clock(Arc::new(Fixe));
        let mut d = Droits::ouvrir(&mut fs, theo(), cles(&theo())?)?;
        let chez = d.chez_soi(&mut fs)?;
        let racine = fs.root_id();
        let secret = droits::creer(Some(&mut d), &mut fs, racine, "commun/secret", Kind::File)?;
        d.choisir_mode(&mut fs, &secret, 0o600)?;
        fs.prepare_write_id(secret.id, 0, b"secret")?.commit()?;
        let prive = droits::creer(Some(&mut d), &mut fs, chez, "prive", Kind::File)?;
        fs.prepare_write_id(prive.id, 0, b"secret")?.commit()?;
        droits::deplacer(Some(&mut d), &mut fs, chez, "prive", racine, "commun/prive")?;
        droits::retirer(Some(&mut d), &mut fs, racine, "commun/secret", Kind::File)?;
        droits::creer(Some(&mut d), &mut fs, racine, "commun/autre", Kind::File)?;
        fs.unmount().map(|_| ())
    }
    let depart = vierge();
    let essai = |n: usize| {
        let mut d = depart.clone();
        d.reste = n;
        let d = Rc::new(RefCell::new(d));
        let fini = jouer(Partage(d.clone())).is_ok();
        let mut d = d.borrow().clone();
        d.reste = usize::MAX;
        (fini, d)
    };
    let (fini, tout) = essai(usize::MAX);
    assert!(fini);
    let total = tout.ecritures;
    for n in 0..total {
        let (fini, d) = essai(n);
        assert!(!fini, "coupure {n}/{total}");
        // Le volume se rouvre pour chacun, et rien n'a fui.
        let d = session(d, lea(), |fs, d, _| {
            for chemin in ["commun/secret", "commun/prive", "home/theo/prive"] {
                match lire(fs, d, chemin) {
                    Ok(b) => assert!(b.is_empty(), "coupure {n} : {chemin} lisible"),
                    Err(Error::ReadOnly | Error::NotFound) => (),
                    Err(e) => panic!("coupure {n} : {e:?}"),
                }
            }
        });
        session(d, theo(), |fs, d, chez| {
            assert_eq!(fs.parent_name(chez).unwrap().1, "theo", "coupure {n}");
            poser(fs, d, chez, "apres", b"ok").unwrap();
        });
    }
}

#[test]
fn places_reprises() {
    session(vierge(), theo(), |fs, d, _| {
        let racine = fs.root_id();
        let id = catalogue(fs);
        poser(fs, d, racine, "commun/a", b"x").unwrap();
        let taille = fs.stat_id(id).unwrap().size;
        for _ in 0..5 {
            droits::retirer(Some(d), fs, racine, "commun/a", Kind::File).unwrap();
            poser(fs, d, racine, "commun/a", b"x").unwrap();
        }
        assert_eq!(fs.stat_id(id).unwrap().size, taille);
        // Le nom du catalogue ne se nomme pas par le protocole, qui refuse les octets de commande.
        assert!(fs.inspect_dir(racine, None, 1).unwrap()[0].bytes().next().unwrap() < 32);
    });
}

#[test]
fn identite_du_noyau() {
    let mut b = vec![0u8; 512];
    b[0] = 1;
    b[1] = 1;
    b[8..24].fill(5);
    b[24..28].copy_from_slice(b"theo");
    b[56..72].fill(6);
    b[72..75].copy_from_slice(b"adm");
    let lire = |b: &[u8]| Identite::lire(|k| u64::from_le_bytes(b[8 * k..8 * k + 8].try_into().unwrap()));
    let q = lire(&b).unwrap();
    assert!(q.administrateur && q.moi == Personne::neuve([5; 16], b"theo").unwrap() && q.groupes[0].id == [6; 16]);
    for (at, o) in [(0, 2u8), (1, 65), (3, 1), (24, b'T'), (30, b'x'), (72, 0)] {
        let mut b = b.clone();
        b[at] = o;
        assert!(lire(&b).is_none(), "octet {at}");
    }
    b[8..24].fill(0);
    assert!(lire(&b).is_none());
}
