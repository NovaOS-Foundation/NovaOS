// SPDX-License-Identifier: MIT
//! Répondeur déterministe du réseau de documentation, sans socket hôte.
//! Même bibliothèque fil que la station. Le lecteur Python contrôle le fil séparément.
use super::*;
use tcp_stream::{State, Stream};
const AUTRE: Interface = Interface {
    mac: B,
    v4: ipv4::PEER_IP,
    v6: config_link::v6(1, 2),
    links: &[A],
    ..LAB
};

fn remplir(out: &mut [u8], parties: &[&[u8]]) -> usize {
    let mut n = 0;
    for p in parties {
        out[n..n + p.len()].copy_from_slice(p);
        n += p.len();
    }
    n
}
fn offrir(v: bool, q: &[u8], offre: bool, d: &mut [u8]) -> Option<usize> {
    Some(if v {
        (q.len() >= 4 && q[0] == if offre { 1 } else { 3 }).then_some(())?;
        remplir(
            d,
            &[
                &[if offre { 2 } else { 7 }],
                &q[1..4],
                &[0, 1, 0, 10, 0, 3, 0, 1],
                &A,
                &[0, 2, 0, 7, 0, 2, 0, 0, 0, 42, 1],
                &[0, 3, 0, 40],
                &1u32.to_be_bytes(),
                &5u32.to_be_bytes(),
                &8u32.to_be_bytes(),
                &[0, 5, 0, 24],
                &LAB.v6,
                &10u32.to_be_bytes(),
                &20u32.to_be_bytes(),
                &[0, 23, 0, 16],
                &AUTRE.v6,
            ],
        )
    } else {
        (q.len() >= 240 && q[0] == 1 && q[28..34] == A).then_some(())?;
        d[..240].fill(0);
        d[..3].copy_from_slice(&[2, 1, 6]);
        d[4..8].copy_from_slice(&q[4..8]);
        d[16..20].copy_from_slice(&LAB.v4);
        d[28..34].copy_from_slice(&A);
        236 + remplir(
            &mut d[236..],
            &[
                &[99, 130, 83, 99, 53, 1, if offre { 2 } else { 5 }, 54, 4],
                &AUTRE.v4,
                &[
                    1, 4, 255, 255, 255, 248, 51, 4, 0, 0, 0, 20, 3, 4, 192, 0, 2, 3, 6, 4,
                ],
                &AUTRE.v4,
                &[255],
            ],
        )
    })
}
pub struct Serveur {
    flux: [Stream<512>; 2],
    syn: [u8; 2],
    baux: [u8; 2],
    pertes: [u8; 2],
}
impl Serveur {
    pub fn neuf() -> Self {
        Self {
            flux: [const { Stream::empty() }; 2],
            syn: [0; 2],
            baux: [0; 2],
            pertes: [0; 2],
        }
    }
    pub fn verifier(&self) {
        assert_eq!(self.syn, [2; 2]);
        assert_eq!(self.baux, [2; 2]);
        assert_eq!(self.pertes, [1; 2]);
        assert!(self.flux.iter().all(|s| s.state == State::Closed));
    }
    pub fn repondre(&mut self, f: &[u8], out: &mut Trame) -> usize {
        self.reponse_verifiee(f, out)
            .expect("dialogue du banc NET2")
    }

    /// Une trame étrangère provoque un refus distinct du silence volontaire.
    /// Après un refus le dialogue doit être abandonné, sans rejouer la requête.
    pub fn reponse_verifiee(&mut self, f: &[u8], out: &mut Trame) -> Option<usize> {
        autorise(f, true).then_some(())?;
        if let Some((p, q)) = auto_link::decode(f, true) {
            let v = matches!(p.remote, V6(_));
            let mut d = [0; 512];
            let mut cfg = AUTRE;
            let mut dst = local(v);
            let n = if p.server == 53 {
                let mut attendu = [0; 128];
                let taille = dns::query(
                    456,
                    &dns::Name::parse(NOM)?,
                    if v { 28 } else { 1 },
                    &mut attendu,
                )?;
                (q == &attendu[..taille]).then_some(())?;
                let ip: &[u8] = if v { &AUTRE.v6 } else { &AUTRE.v4 };
                remplir(
                    &mut d,
                    &[
                        &q[..2],
                        &[0x81, 0x80, 0, 1, 0, 1, 0, 0, 0, 0],
                        &q[12..],
                        &[192, 12],
                        &q[q.len() - 4..],
                        &[0, 0, 0, 60, 0, ip.len() as u8],
                        ip,
                    ],
                )
            } else {
                if v {
                    cfg.v6 = auto_link::SERVER_LL;
                    dst = V6(auto_link::LL)
                }
                let i = v as usize;
                (self.baux[i] < 2).then_some(())?;
                let n = offrir(v, q, self.baux[i] == 0, &mut d)?;
                self.baux[i] += 1;
                n
            };
            return udp_wire::encode_via(
                &cfg,
                dst,
                A,
                p.server,
                p.port,
                &d[..n],
                out,
                |_, m, a, b| m == A && a == p.server && b == p.port,
            );
        }
        if let Some(r) = net_wire::decode(&LAB, f, Tx) {
            let dst = local(matches!(r.remote, V6(_)));
            return match r.packet {
                net_wire::Packet::Ask => net_wire::neighbor(&AUTRE, dst, Some(A), out),
                net_wire::Packet::Echo(m) if m.kind == ipv4::Kind::Request => net_wire::echo(
                    &AUTRE,
                    dst,
                    A,
                    &ipv4::Message {
                        kind: ipv4::Kind::Reply,
                        ..m
                    },
                    out,
                ),
                _ => None,
            };
        }
        if let Some(d) = udp_wire::decode(&LAB, f, Tx) {
            let v = matches!(d.remote, V6(_));
            if d.bytes == b"perte" {
                let compteur = &mut self.pertes[v as usize];
                *compteur = compteur.checked_add(1)?;
                return Some(0);
            }
            return udp_wire::encode_via(
                &AUTRE,
                local(v),
                A,
                43000,
                42001,
                d.bytes,
                out,
                |r, m, a, b| r == local(v) && m == A && a == 43000 && b == 42001,
            );
        }
        let (route, _, seg) = tcp_wire::decode(&LAB, f, Tx)?;
        let v = matches!(route.remote, V6(_));
        let i = v as usize;
        let s = &mut self.flux[i];
        if seg.flags == tcp_wire::SYN {
            self.syn[i] = self.syn[i].checked_add(1)?;
            if self.syn[i] == 1 {
                return Some(0);
            }
            s.open(900, v, Some(seg))
        } else {
            s.receive(seg, 0)
        }
        if s.state == State::Established && s.readable() {
            let mut d = [0; 32];
            let n = s.recv(&mut d)?;
            (s.send(&d[..n]) == Some(n)).then_some(())?;
        }
        if s.state == State::CloseWait {
            s.shutdown().then_some(())?;
        }
        let Some(seg) = s.poll(0) else { return Some(0) };
        let retour = tcp_wire::Route {
            local: route.remote,
            remote: route.local,
            local_port: route.remote_port,
            remote_port: route.local_port,
        };
        tcp_wire::encode(&AUTRE, retour, A, seg, out)
    }
}
