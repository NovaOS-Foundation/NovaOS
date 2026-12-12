// SPDX-License-Identifier: MIT
//! Dialogue de laboratoire OEM. Ce module n'importe ni l'IPC ni le bail NET2.
//! La station est dans le client invité, le serveur dans le pair interne.
#![allow(dead_code)]
#[path = "../../../user/ethernet/auto_link.rs"]
mod auto_link;
#[path = "../../../user/ethernet/config_link.rs"]
mod config_link;
#[path = "../../../user/ethernet/dns.rs"]
mod dns;
#[path = "../../../user/ethernet/ipv4.rs"]
mod ipv4;
#[path = "../../../user/ethernet/net_wire.rs"]
mod net_wire;
#[path = "../../../user/ethernet/tcp_stream.rs"]
mod tcp_stream;
#[path = "../../../user/ethernet/tcp_wire.rs"]
mod tcp_wire;
#[path = "../../../user/ethernet/udp_wire.rs"]
mod udp_wire;

#[cfg(any(test, feature = "ethernet-oem-novanet-ram"))]
#[path = "pair.rs"]
mod pair;
#[cfg(any(test, feature = "ethernet-oem-novanet-ram"))]
pub(crate) use pair::Serveur;

pub(crate) use ipv4::LOCAL_MAC as A;
use ipv4::{
    Direction::{Rx, Tx},
    PEER_MAC as B,
};
use net_wire::{
    Address::{self, V4, V6},
    Interface, LAB,
};
use udp_wire::peer;
type Trame = [u8; 1514];
const NOM: &[u8] = b"nova.test";
const XID: u32 = 0x010203;
// Les deux tailles UDP du dialogue sont exercées, sans les boucles de débit.
const CHARGE: usize = 0;

fn local(v6: bool) -> Address {
    if v6 { V6(LAB.v6) } else { V4(LAB.v4) }
}

/// Les décodeurs NovaNet contrôlent séparément le fil du dialogue.
/// Le droit du titulaire et le filtre du Port restent nécessaires.
pub(crate) fn autorise(f: &[u8], tx: bool) -> bool {
    use net_wire::Packet;
    if !(60..=1514).contains(&f.len()) || f[if tx { 6..12 } else { 0..6 }] != A {
        return false;
    }
    let d = if tx { Tx } else { Rx };
    if let Some(p) = net_wire::decode(&LAB, f, d) {
        let v6 = matches!(p.remote, V6(_));
        return p.remote == peer(v6)
            && match p.packet {
                Packet::Ask => {
                    tx && f[..6]
                        == if v6 {
                            net_wire::solicited(config_link::v6(1, 2)).1
                        } else {
                            net_wire::BROADCAST
                        }
                }
                Packet::Advert => !tx && p.mac == B,
                Packet::Echo(m) => {
                    p.mac == B
                        && m.kind
                            == if tx {
                                ipv4::Kind::Request
                            } else {
                                ipv4::Kind::Reply
                            }
                }
            };
    }
    udp_wire::decode(&LAB, f, d).is_some_and(|p| p.local_port == 42001)
        || tcp_wire::decode(&LAB, f, d)
            .is_some_and(|(r, m, _)| m == B && tcp_wire::lab_routes(42101).contains(&r))
        || auto_link::decode(f, tx).is_some_and(|(p, _)| match p.server {
            53 => {
                let v6 = matches!(p.remote, V6(_));
                p.port == 49168 && p.local == local(v6) && p.remote == peer(v6)
            }
            67 if tx => p.local == V4([0; 4]) && p.remote == V4([255; 4]),
            67 => p.local == local(false),
            547 => true, // Le décodeur impose les deux adresses de lien et le groupe DHCPv6.
            _ => false,
        })
}

#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
#[path = "../../../user/ethernet/dhcp.rs"]
mod dhcp;
#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
#[path = "../../../user/ethernet/net_stack.rs"]
mod net_stack;
#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
#[path = "../../../abi/udp.rs"]
mod udp_ipc;
#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
#[path = "../../../user/ethernet/udp_session.rs"]
mod udp_session;
#[cfg(all(not(test), not(feature = "ethernet-oem-novanet-ram")))]
use crate::runtime;
#[cfg(test)]
#[path = "../../../abi/native.rs"]
mod abi;
#[cfg(test)]
mod runtime {
    pub use super::abi::*;
    pub type Result<T> = core::result::Result<T, u64>;
}
#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
#[path = "pile.rs"]
mod pile;

trait Lien {
    fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8];
    fn mesure(&mut self, debut: bool);
}

#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
pub fn station(echange: impl FnMut(&[u8], &mut [u8; 1514]) -> usize) {
    struct Canal<F>(F, Trame);
    impl<F: FnMut(&[u8], &mut Trame) -> usize> Lien for Canal<F> {
        fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8] {
            assert!(autorise(f, true));
            let n = (self.0)(f, &mut self.1);
            let reponse = &self.1[..n];
            assert!(n == 0 || autorise(reponse, false));
            reponse
        }
        fn mesure(&mut self, _: bool) {}
    }
    pile::station(&mut Canal(echange, [0; 1514]));
}

/// Première émission seulement pour l'épreuve de perte avec prêt RX dû.
#[cfg(any(test, not(feature = "ethernet-oem-novanet-ram")))]
pub fn decouverte(trame: &mut [u8; 1514]) -> usize {
    let mut d = [0; 600];
    let n = dhcp::request4(dhcp::Phase::Discover, XID, None, 0, &mut d).unwrap();
    auto_link::Path {
        local: V4([0; 4]),
        remote: V4([255; 4]),
        mac: [255; 6],
        port: 68,
        server: 67,
    }
    .encode(&d[..n], trame)
    .unwrap()
}

// Les numéros des datagrammes autonomes sont internes au pair. Ils ne
// remplacent ni les rangs absolus RX ni les générations de la session.
#[cfg(oem_autonome_ram)]
fn taille_autonome(numero: u64) -> Option<usize> {
    let i = usize::try_from(numero.checked_sub(1)?).ok()?;
    [1514, 97, 96, 95, 191, 192, 193].get(i).copied()
}

// Le marqueur et le numéro entier distinguent les tours. Seul le motif de
// remplissage des octets restants a une période de 256.
#[cfg(oem_autonome_ram)]
fn motif(numero: u64, autonome: bool) -> impl Iterator<Item = u8> {
    let prefixe = if autonome { *b"NVA1" } else { *b"NVE1" };
    let octets = numero.to_le_bytes();
    prefixe
        .into_iter()
        .chain(octets)
        .chain(core::iter::successors(Some(octets[0]), |n| {
            Some(n.wrapping_add(37))
        }))
}

/// Émission spontanée du pair vers la station. Aucun paquet TX n'est fabriqué.
/// Le client invité ne compile pas ce producteur.
#[cfg(all(oem_autonome_ram, any(test, feature = "ethernet-oem-novanet-ram")))]
pub(crate) fn datagramme_autonome(numero: u64, sortie: &mut Trame) -> Option<usize> {
    let longueur = taille_autonome(numero)?.checked_sub(42)?;
    let mut charge = [0; 1472];
    let corps = charge.get_mut(..longueur)?;
    for (octet, valeur) in corps.iter_mut().zip(motif(numero, true)) {
        *octet = valeur;
    }
    let source = Interface {
        mac: B,
        v4: ipv4::PEER_IP,
        links: &[A],
        ..LAB
    };
    udp_wire::encode_via(
        &source,
        local(false),
        A,
        43000,
        42001,
        corps,
        sortie,
        |adresse, mac, port, dest| {
            adresse == local(false) && mac == A && port == 43000 && dest == 42001
        },
    )
}

#[cfg(all(oem_autonome_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
pub(crate) fn echo_tx(rang: u64, sortie: &mut Trame) -> Option<usize> {
    (27..=513).contains(&rang).then_some(())?;
    let taille = [96, 97, 60, 61, 110, 87, 104, 95][usize::try_from(rang % 8).ok()?];
    let mut charge = [0; 68];
    let corps = charge.get_mut(..taille - 42)?;
    for (octet, valeur) in corps.iter_mut().zip(motif(rang, false)) {
        *octet = valeur;
    }
    udp_wire::encode(&LAB, peer(false), B, 42001, 43000, corps, sortie)
}

#[cfg(all(oem_autonome_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
fn reception(numero: u64, autonome: bool, f: &[u8]) -> bool {
    udp_wire::decode(&LAB, f, Rx).is_some_and(|p| {
        p.local_port == 42001
            && p.remote == peer(false)
            && p.bytes.len() + 42 == f.len()
            && p.bytes
                .iter()
                .copied()
                .eq(motif(numero, autonome).take(p.bytes.len()))
    })
}

#[cfg(all(oem_autonome_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
pub fn verifier_autonome(numero: u64, trame: &[u8]) -> bool {
    taille_autonome(numero) == Some(trame.len()) && reception(numero, true, trame)
}

/// Le client attend une émission du pair sans transmettre de trame par TX.
/// La demande de réception ne contient aucune donnée de la réponse attendue.
#[cfg(all(oem_autonome_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
pub fn station_autonome(long: bool, echange: impl FnMut(Option<&[u8]>, &mut Trame) -> usize) {
    let (fin, offres) = if long { (513, 7) } else { (26, 1) };
    dialogue_autonome(fin, offres, echange);
}

#[cfg(all(oem_observe_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
pub(crate) fn programme_admis(fin_tx: u64, autonomes: u8) -> bool {
    matches!(
        (fin_tx, autonomes),
        (0, 1) | (26, 1..=4) | (27..=513, 1..=7)
    )
}

/// Paramètres du client de test. Le pair et le courtier ne reçoivent ni
/// l'objectif de rang ni les comptes attendus pour décider d'une fin.
#[cfg(all(oem_observe_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
pub fn station_variable(
    fin_tx: u64,
    autonomes: u8,
    echange: impl FnMut(Option<&[u8]>, &mut Trame) -> usize,
) {
    // Une arrivée initiale, trois places après le dialogue de pile, puis
    // trois après le premier écho. Le plafond de deux tours est celui de
    // la recette d'échos, sans effet sur la capacité du Port.
    assert!(programme_admis(fin_tx, autonomes));
    dialogue_autonome(fin_tx, u64::from(autonomes), echange);
}

#[cfg(all(oem_autonome_ram, any(test, not(feature = "ethernet-oem-novanet-ram"))))]
fn dialogue_autonome(
    fin_tx: u64,
    offres: u64,
    mut echange: impl FnMut(Option<&[u8]>, &mut Trame) -> usize,
) {
    fn recevoir(e: &mut impl FnMut(Option<&[u8]>, &mut Trame) -> usize, numero: u64) {
        let mut rx = [0; 1514];
        let n = e(None, &mut rx);
        assert!(verifier_autonome(numero, &rx[..n]));
    }
    recevoir(&mut echange, 1);
    if fin_tx == 0 {
        return;
    }
    station(|tx, rx| echange(Some(tx), rx));
    for i in 2..=offres.min(4) {
        recevoir(&mut echange, i);
    }
    let mut tx = [0; 1514];
    let mut rx = [0; 1514];
    for rang in 27..=fin_tx {
        let n = echo_tx(rang, &mut tx).unwrap();
        let k = echange(Some(&tx[..n]), &mut rx);
        assert!(n == k && reception(rang, false, &rx[..k]));
        if rang == 27 {
            for i in 5..=offres {
                recevoir(&mut echange, i);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn erreurs_de_protocole_distinctes_du_silence() {
        let mut f = [0; 1514];
        let mut nom = [0; 128];
        let taille = dns::query(457, &dns::Name::parse(NOM).unwrap(), 1, &mut nom).unwrap();
        let questions = [
            (
                auto_link::Path {
                    local: local(false),
                    remote: peer(false),
                    mac: B,
                    port: 49168,
                    server: 53,
                },
                &nom[..taille],
            ),
            (
                auto_link::Path {
                    local: V6(auto_link::LL),
                    remote: V6(auto_link::MULTI6),
                    mac: auto_link::MCAST,
                    port: 546,
                    server: 547,
                },
                &[1][..],
            ),
        ];
        for (chemin, question) in questions {
            let n = chemin.encode(question, &mut f).unwrap();
            let mut p = Serveur::neuf();
            assert!(autorise(&f[..n], true));
            let mut out = [0x5a; 1514];
            assert_eq!(p.reponse_verifiee(&f[..n], &mut out), None);
            assert_eq!(out, [0x5a; 1514]);
        }
    }
}
