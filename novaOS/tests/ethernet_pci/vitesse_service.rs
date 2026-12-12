// SPDX-License-Identifier: MIT
//! Régression de représentation. Les IPC sont interceptés, le pilote matériel
//! et les réglages du lien ne sont jamais exécutés sur la machine hôte.
#![allow(dead_code)]

#[path = "../../abi/native.rs"]
mod abi;
#[path = "../../user/ethernet/backend.rs"]
mod backend;
#[path = "../../user/ethernet/canal.rs"]
mod canal;
#[path = "../../user/ethernet/servir_backend.rs"]
mod commun;
#[path = "../../user/ethernet-pci/natif.rs"]
mod natif;
#[path = "../../abi/net_config.rs"]
mod ncfg;

use canal::*;
use ethernet_pci::silicium::Lien;
use ethernet_v1::{Binding, Ticket, protocol::Endpoint, wire};
use runtime::*;

mod runtime {
    pub use super::abi::*;
    use super::{backend, canal::*};
    use std::cell::Cell;

    pub const TIMEOUT: u64 = 250;
    pub type Result<T> = core::result::Result<T, u64>;
    thread_local! {
        static OUVERTURE: Cell<bool> = const { Cell::new(false) };
        pub static MOT: Cell<Option<u64>> = const { Cell::new(None) };
        pub static REPONSE: Cell<Option<Vec<u8>>> = const { Cell::new(None) };
    }

    pub fn call(_: u64, _: u64, _: u64, _: u64) -> Reply {
        panic!("appel noyau hors essai")
    }
    pub fn config(_: usize) -> u64 {
        panic!("accès à la page d'un acteur hors essai")
    }
    pub fn value(_: Reply) -> Result<u64> {
        unreachable!()
    }

    pub fn message(tag: u64, bytes: &[u8]) -> ReceiveV1 {
        let mut payload = [0; 128];
        payload[..bytes.len()].copy_from_slice(bytes);
        ReceiveV1 {
            version: VERSION,
            size: 184,
            timeout: 0,
            options: 0,
            reserved: 0,
            kind: 1,
            len: u32::try_from(bytes.len()).unwrap(),
            tag,
            handle: 0,
            aux: 0,
            payload,
        }
    }

    pub fn send_for(dst: u64, tag: u64, bytes: &[u8], _: u64) -> Result<()> {
        match (dst, tag) {
            (1, DRIVER) => {
                assert_eq!(bytes, pair(backend::OUVRIR, 0));
                assert!(!OUVERTURE.replace(true));
            }
            (3, 10) => assert!(REPONSE.replace(Some(bytes.to_vec())).is_none()),
            _ => panic!("message inattendu"),
        }
        Ok(())
    }

    pub fn receive_for(src: u64, _: u64) -> Result<ReceiveV1> {
        assert_eq!(src, 2);
        assert!(OUVERTURE.replace(false));
        Ok(message(DRIVER, &pair(OK, MOT.take().unwrap())))
    }
}

// Méthodes du service et branche OPEN extraites par vitesse_service.py.
include!(env!("NOVA_EXTRAIT"));

const DROITS: u8 = ethernet_v1::OBSERVE | ethernet_v1::ADMIN;

fn entete(op: u16, epoch: u64) -> wire::Header {
    wire::Header {
        op,
        reply: false,
        count: 0,
        epoch,
        request: 1,
    }
}

fn echanger(api: &mut Endpoint, peer: Binding, op: u16, corps: &[u8]) -> Vec<u8> {
    let mut demande = [0; 128];
    let mut reponse = [0; 128];
    let n = entete(op, peer.epoch).encode(&mut demande, corps).unwrap();
    let m = api
        .exchange(peer, &demande[..n], &[], &mut reponse)
        .unwrap();
    wire::Header::decode(&reponse[..m]).unwrap();
    reponse[32..m].to_vec()
}

fn service(mot: u64) -> Service {
    let peer = Binding {
        boot: [1; 16],
        port: 1,
        owner: 2,
        incarnation: 3,
        channel: 4,
        epoch: 5,
    };
    let mut api = Endpoint::new(peer, DROITS, 0, [2, 0, 0, 0, 0, 1]);
    echanger(&mut api, peer, wire::NEGOTIATE, &[0; 16]);
    echanger(&mut api, peer, wire::OPEN, &[DROITS, 0, 0, 0, 0, 0, 0, 0]);
    let io = Canal {
        tx: 1,
        rx: 2,
        page: 0,
        boite: false,
    };
    let mut s = Service {
        api,
        peer,
        client: io,
        io,
        active: [None; backend::CREDITS],
        suffix: [None; 8],
        ns: 0,
        ouverts: false,
        groupes: false,
        perdu: false,
        en_publication: 0,
        dernier: 0,
        admission: None,
        publications: 0,
        lien_ouverture: 0,
    };
    assert!(MOT.replace(Some(mot)).is_none());
    s.ouvrir(entete(wire::OPEN, peer.epoch)).unwrap();
    assert!(MOT.take().is_none());
    assert_eq!(s.lien_ouverture, mot);
    s
}

fn statut(service: &mut Service, epoch: u64, attendu: u64) -> Option<ncfg::PortStatus> {
    let mut q = ncfg::Frame::new(ncfg::Op::PortStatus);
    q.generation = epoch;
    let msg = message(10, &q.encode());
    assert!(!service.consulter(&msg, &mut 0, 3, true).unwrap());
    let bytes = REPONSE.take().unwrap();
    let r = ncfg::Frame::decode(&bytes[..ncfg::SIZE]).unwrap();
    assert_eq!(r.op, q.op);
    assert_eq!(u64::from(r.status), attendu);
    if attendu == OK {
        assert_eq!(r.generation, epoch);
        Some(ncfg::PortStatus::decode(&bytes[ncfg::SIZE..]).unwrap())
    } else {
        assert_eq!(bytes.len(), ncfg::SIZE);
        None
    }
}

#[test]
fn formats_et_services() {
    for (mbits, bps) in [
        (10, 10_000_000u64),
        (100, 100_000_000),
        (1_000, 1_000_000_000),
        (2_500, 2_500_000_000),
        (5_000, 5_000_000_000),
        (10_000, 10_000_000_000),
        (65_535, 65_535_000_000),
        (65_536, 65_536_000_000),
        (100_000, 100_000_000_000),
        (1_600_000, 1_600_000_000_000),
    ] {
        let mode = Lien::Actif {
            mbits,
            duplex: true,
        };
        let recu = Lien::decoder(mode.encoder().unwrap()).unwrap();
        assert_eq!(recu, mode);
        assert_eq!(recu.vers_bps(), Some(bps));
        let mut s = service(recu.vers_ouverture().unwrap());
        let epoch = s.peer.epoch;
        // Diagnostic historique de l'échantillon OUVRIR, borné à 16 bits.
        if mbits <= 65_535 {
            let r = statut(&mut s, epoch, OK).unwrap();
            assert!(r.full_duplex);
            assert_eq!(u64::from(r.mbps), mbits);
            assert_eq!(recu.vers_etroit(), Some(r.mbps));
        } else {
            assert_eq!(statut(&mut s, epoch, REFUSED), None);
            assert_eq!(recu.vers_etroit(), None);
        }

        // Protocole LINK distinct. L'ouverture ne fabrique pas un SET_LINK.
        let inconnu = echanger(&mut s.api, s.peer, wire::LINK, &[]);
        assert_eq!(inconnu, [0; 16]);
        let mut etat = [0; 16];
        etat[..2].copy_from_slice(&[2, 2]);
        etat[8..].copy_from_slice(&recu.vers_bps().unwrap().to_le_bytes());
        echanger(&mut s.api, s.peer, wire::SET_LINK, &etat);
        let retour = echanger(&mut s.api, s.peer, wire::LINK, &[]);
        assert_eq!(retour, etat);
        assert_eq!(u64::from_le_bytes(retour[8..].try_into().unwrap()), bps);
        println!(
            "{mbits} Mbit/s LINK={bps} bit/s PortStatus={:?}",
            recu.vers_etroit()
        );
    }
}

#[test]
fn bornes_et_absences() {
    let actif = |mbits| Lien::Actif {
        mbits,
        duplex: true,
    };
    assert_eq!(
        actif(100_000).encoder(),
        Some([0xa0, 0x86, 1, 0, 0, 0, 0, 0, 1])
    );
    assert_eq!(actif(100_000).vers_ouverture(), Some(200_001));
    let max = u64::MAX / 1_000_000;
    assert_eq!(actif(max).vers_bps(), Some(max * 1_000_000));
    assert_eq!(
        Lien::decoder(actif(max).encoder().unwrap()),
        Some(actif(max))
    );
    for mode in [
        Lien::Coupe,
        Lien::Negociation,
        actif(0),
        actif(max + 1),
        actif(u64::MAX),
    ] {
        assert_eq!(mode.encoder(), None);
        assert_eq!(mode.vers_bps(), None);
        assert_eq!(mode.vers_etroit(), None);
        assert_eq!(mode.vers_ouverture(), None);
    }
    assert_eq!(Lien::decoder([0; 9]), None);
    for valeur in [0, max + 1, u64::MAX] {
        let mut mots = [1; 9];
        mots[..8].copy_from_slice(&valeur.to_le_bytes());
        assert_eq!(Lien::decoder(mots), None);
    }
    for duplex in 2..=255 {
        assert_eq!(Lien::decoder([100, 0, 0, 0, 0, 0, 0, 0, duplex]), None);
    }
    let demi = Lien::Actif {
        mbits: 100,
        duplex: false,
    };
    assert_eq!(Lien::decoder(demi.encoder().unwrap()), Some(demi));
    assert_eq!(demi.vers_ouverture(), Some(200));
    let mut s = service(200);
    let epoch = s.peer.epoch;
    assert!(!statut(&mut s, epoch, OK).unwrap().full_duplex);
    let mut obsolete = service(200);
    assert_eq!(statut(&mut obsolete, epoch - 1, REVOKED), None);
    for mot in [0, 1, u64::MAX] {
        let mut sans_vitesse = service(mot);
        assert_eq!(statut(&mut sans_vitesse, epoch, REFUSED), None);
    }
}
