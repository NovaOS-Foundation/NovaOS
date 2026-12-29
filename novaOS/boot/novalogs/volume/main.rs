//! Usage : novaos-volume IDENTITE_DU_DISQUE PAGES [LIBRES]
//!
//! Émet sur stdout un volume NovaFS vierge, celui que NovaOS attend sur la clé dont
//! l'identité GPT est donnée (32 chiffres hexadécimaux, ordre du disque). Mêmes entrées,
//! mêmes octets : ni horloge, ni aléa. LIBRES, pour les essais : le volume est rempli par un
//! fichier caché, à ce nombre de pages près.
mod disque;
use novafs::{Engine, Error, Ids, Kind, Result, time::{Atime, Clock, Timestamp}};
use std::{io::Write, sync::Arc};

struct Fixe;
impl Clock for Fixe {
    fn now(&self) -> Timestamp {
        Timestamp::utc(0, 0).unwrap()
    }
}

/// Remplit le volume, puis rend `libres` pages.
fn lester(v: &mut Engine<disque::Disque>, libres: u64) -> Result<()> {
    let essai = |v: &mut Engine<disque::Disque>, fin: u64| -> Result<u64> {
        let id = v.create_at(v.root_id(), "\x1elest", Kind::File)?.id;
        let (mut de, mut pas) = (0, 65536);
        while de < fin {
            match v.prepare_write_id(id, de, &vec![0x5a; pas.min(fin - de) as usize]).and_then(|w| w.commit().map(|_| ())) {
                Ok(()) => de += pas.min(fin - de),
                Err(Error::NoSpace) if pas > 4096 => pas /= 2,
                Err(Error::NoSpace) => break,
                Err(e) => return Err(e),
            }
        }
        Ok(de)
    };
    let plein = essai(v, u64::MAX)?;
    v.unlink_at(v.root_id(), "\x1elest", Kind::File)?;
    while v.collection_pending()? {
        v.collect()?;
    }
    essai(v, plein.saturating_sub(libres * 4096)).map(|_| ())
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let (disque, pages, libres) = match &args[..] {
        [_, d, p] => (d, p, None),
        [_, d, p, l] => (d, p, Some(l.parse().expect("pages libres"))),
        _ => panic!("usage : novaos-volume IDENTITE_DU_DISQUE PAGES [LIBRES]"),
    };
    assert_eq!(disque.len(), 32, "identité de 16 octets");
    let lv = u128::from_str_radix(disque, 16).expect("identité").to_be_bytes();
    let mut fs = lv;
    fs[15] ^= 1;
    let support = disque::Disque::neuf(pages.parse().expect("pages"));
    let mut volume = Engine::format_p9(support, Ids { fs, lv }, Atime::Relative, Some(Arc::new(Fixe))).expect("format");
    if let Some(libres) = libres {
        lester(&mut volume, libres).expect("lest");
    }
    volume.verify().expect("relecture");
    let support = volume.unmount().expect("fermeture");
    let mut sortie = std::io::stdout().lock();
    for b in &support.blocs {
        sortie.write_all(b).expect("sortie");
    }
}
