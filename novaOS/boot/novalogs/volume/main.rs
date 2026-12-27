//! Usage : novaos-volume IDENTITE_DU_DISQUE PAGES
//!
//! Émet sur stdout un volume NovaFS vierge, celui que NovaOS attend sur la clé dont
//! l'identité GPT est donnée (32 chiffres hexadécimaux, ordre du disque). Mêmes entrées,
//! mêmes octets : ni horloge, ni aléa.
mod disque;
use novafs::{Engine, Ids, time::{Atime, Clock, Timestamp}};
use std::{io::Write, sync::Arc};

struct Fixe;
impl Clock for Fixe {
    fn now(&self) -> Timestamp {
        Timestamp::utc(0, 0).unwrap()
    }
}

fn main() {
    let args: Vec<_> = std::env::args().collect();
    let [_, disque, pages] = &args[..] else { panic!("usage : novaos-volume IDENTITE_DU_DISQUE PAGES") };
    assert_eq!(disque.len(), 32, "identité de 16 octets");
    let lv = u128::from_str_radix(disque, 16).expect("identité").to_be_bytes();
    let mut fs = lv;
    fs[15] ^= 1;
    let support = disque::Disque::neuf(pages.parse().expect("pages"));
    let volume = Engine::format_p9(support, Ids { fs, lv }, Atime::Relative, Some(Arc::new(Fixe))).expect("format");
    volume.verify().expect("relecture");
    let support = volume.unmount().expect("fermeture");
    let mut sortie = std::io::stdout().lock();
    for b in &support.blocs {
        sortie.write_all(b).expect("sortie");
    }
}
