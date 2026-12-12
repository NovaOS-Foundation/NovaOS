// SPDX-License-Identifier: MIT
//! Banc privé sans accès matériel. Trois exemplaires de l'image utilisateur,
//! un espace et des capacités directionnelles propres à chaque rôle.
#![allow(dead_code)]
#[path = "../../../user/ethernet/auto_link.rs"]
mod auto_link;
#[path = "../../../user/ethernet/config_link.rs"]
mod config_link;
#[path = "../../../user/ethernet/dhcp.rs"]
mod dhcp;
#[path = "../../../user/ethernet/dns.rs"]
mod dns;
#[cfg(not(test))]
mod ipc;
#[cfg(renegociation_ram)]
use crate::backend::renegociation;
#[path = "../../../user/ethernet/ipv4.rs"]
mod ipv4;
#[path = "../../../user/ethernet/net_wire.rs"]
mod net_wire;
mod pair;
mod pile;
#[path = "../../../user/ethernet/tcp_stream.rs"]
mod tcp_stream;
#[path = "../../../user/ethernet/tcp_wire.rs"]
mod tcp_wire;
#[path = "../../../user/ethernet/udp_wire.rs"]
mod udp_wire;
#[cfg(not(test))]
pub use ipc::run;
use ipv4::{
    Direction::{Rx, Tx},
    LOCAL_MAC as A, PEER_MAC as B,
};
use net_wire::{
    Address::{self, V4, V6},
    Interface, LAB,
};
use udp_wire::peer;
type Trame = [u8; 1514];
const NOM: &[u8] = b"nova.test";
const XID: u32 = 0x010203;
const CHARGE: usize = 64;
fn local(v6: bool) -> Address {
    if v6 { V6(LAB.v6) } else { V4(LAB.v4) }
}
fn autorise(f: &[u8], tx: bool) -> bool {
    let d = if tx { Tx } else { Rx };
    net_wire::decode(&LAB, f, d).is_some_and(|p| {
        (p.mac == B || tx && matches!(p.packet, net_wire::Packet::Ask))
            && p.remote == peer(matches!(p.remote, V6(_)))
    }) || udp_wire::decode(&LAB, f, d).is_some()
        || tcp_wire::permitted(f, d)
        || auto_link::decode(f, tx).is_some_and(|(p, _)| match p.server {
            53 => {
                p.port == 49168
                    && p.local == local(matches!(p.remote, V6(_)))
                    && p.remote == peer(matches!(p.remote, V6(_)))
            }
            67 => {
                if tx {
                    p.local == V4([0; 4]) && p.remote == V4([255; 4])
                } else {
                    p.local == local(false)
                }
            }
            547 => true,
            _ => false,
        })
}

trait Lien {
    fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8];
    fn mesure(&mut self, debut: bool);
}

#[cfg(test)]
mod tests {
    use super::*;
    struct Boucle(pair::Serveur, Trame, usize);
    impl Lien for Boucle {
        fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8] {
            assert!(autorise(f, true), "{:x?}", &f[..60]);
            let n = self.0.repondre(f, &mut self.1);
            if n > 0 {
                assert!(autorise(&self.1[..n], false), "{:x?}", &self.1[..60]);
            }
            &self.1[..n]
        }
        fn mesure(&mut self, _: bool) {
            self.2 += 1;
        }
    }
    #[test]
    fn dialogues() {
        let mut l = Boucle(pair::Serveur::neuf(), [0; 1514], 0);
        pile::station(&mut l);
        l.0.verifier();
        assert_eq!(l.2, 12);
    }
    #[test]
    fn trame_invalide() {
        let mut f = [0; 1514];
        let n = udp_wire::encode(&LAB, peer(false), B, 42001, 43000, b"test", &mut f).unwrap();
        assert!(autorise(&f[..n], true));
        assert!(!autorise(&f[..n], false));
        f[42] ^= 1;
        assert!(!autorise(&f[..n], true));
    }
}

#[path = "../../../user/ethernet/net_stack.rs"]
mod net_stack;
#[path = "../../../abi/udp.rs"]
mod udp_ipc;
#[path = "../../../user/ethernet/udp_session.rs"]
mod udp_session;
#[cfg(not(test))]
use crate::runtime;
#[cfg(test)]
#[path = "../../../abi/native.rs"]
mod abi;
#[cfg(test)]
mod runtime {
    pub use super::abi::*;
    pub type Result<T> = core::result::Result<T, u64>;
}
