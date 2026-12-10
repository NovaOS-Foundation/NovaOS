// SPDX-License-Identifier: MIT
//! Station NovaNet. Horloge TCP logique, sans attente murale du RTO.
use super::*;
use tcp_stream::{State, Stream};

fn configuration(l: &mut impl Lien, v: bool) -> Interface<'static> {
    let mut choix = None;
    let mut adresse = None;
    let mut serveur = None;
    let p = if v {
        auto_link::Path {
            local: V6(auto_link::LL),
            remote: V6(auto_link::MULTI6),
            mac: auto_link::MCAST,
            port: 546,
            server: 547,
        }
    } else {
        auto_link::Path {
            local: V4([0; 4]),
            remote: V4([255; 4]),
            mac: [255; 6],
            port: 68,
            server: 67,
        }
    };
    let mut f = [0; 1514];
    let mut d = [0; 600];
    for (phase, offre) in [(dhcp::Phase::Discover, true), (dhcp::Phase::Request, false)] {
        let xid = XID + u32::from(v && !offre);
        let n = (if v { dhcp::request6 } else { dhcp::request4 })(phase, xid, choix, 0, &mut d)
            .unwrap();
        let n = p.encode(&d[..n], &mut f).unwrap();
        let (chemin, b) = auto_link::decode(l.aller_retour(&f[..n]), false).unwrap();
        assert!(chemin.server == p.server && chemin.port == p.port);
        let lire = if v { dhcp::reply6 } else { dhcp::reply4 };
        assert!(lire(b, xid + 1, offre).is_none());
        let bail = lire(b, xid, offre).unwrap();
        if !offre {
            assert!(choix == Some(bail.selected));
        }
        choix = Some(bail.selected);
        adresse = Some(bail.selected.address);
        serveur = bail.dns[0];
    }
    let mut cfg = LAB;
    match adresse.unwrap() {
        V4(ip) => cfg.v4 = ip,
        V6(ip) => cfg.v6 = ip,
    }
    assert!(adresse == Some(local(v)) && serveur == Some(peer(v)));
    let nom = dns::Name::parse(NOM).unwrap();
    let typ = if v { 28 } else { 1 };
    let n = dns::query(456, &nom, typ, &mut d).unwrap();
    let dns = auto_link::Path {
        local: adresse.unwrap(),
        remote: serveur.unwrap(),
        mac: B,
        port: 49168,
        server: 53,
    };
    let n = dns.encode(&d[..n], &mut f).unwrap();
    let (retour, b) = auto_link::decode(l.aller_retour(&f[..n]), false).unwrap();
    assert!(retour == dns && dns::response(b, 457, &nom, typ).is_none());
    let dns::Reply::Answer(r) = dns::response(b, 456, &nom, typ).unwrap() else {
        panic!()
    };
    let attendu: core::net::IpAddr = match dns.remote {
        V4(x) => x.into(),
        V6(x) => x.into(),
    };
    assert!(r.address == attendu && r.ttl == 60);
    cfg
}

fn tcp(l: &mut impl Lien, c: &Interface, v: bool) {
    let route = tcp_wire::lab_routes(42101)[v as usize];
    let mut s = Stream::<512>::empty();
    s.open(100, v, None);
    let mut f = [0; 1514];
    let mut temps = 0;
    let mut lu = false;
    for i in 0..10 {
        let seg = s.poll(temps).unwrap();
        let n = tcp_wire::encode(c, route, B, seg, &mut f).unwrap();
        let r = l.aller_retour(&f[..n]);
        if i == 0 {
            assert!(r.is_empty());
            temps = s.rto() as u64;
            assert!(s.poll(temps - 1).is_none());
            continue;
        }
        if !r.is_empty() {
            let (chemin, mac, seg) = tcp_wire::decode(c, r, Rx).unwrap();
            assert!(chemin == route && mac == B);
            s.receive(seg, temps);
        }
        if s.state == State::Established && !lu && !s.readable() && i == 1 {
            assert_eq!(s.send(b"novanet-tcp"), Some(11));
        }
        if s.state == State::Established && s.readable() {
            let mut d = [0; 32];
            assert_eq!(s.recv(&mut d), Some(11));
            assert_eq!(&d[..11], b"novanet-tcp");
            assert!(s.shutdown());
            lu = true;
        }
        if s.state == State::TimeWait && r.is_empty() {
            assert!(lu && s.retransmissions == 1);
            s.expire(temps + 3600);
            assert!(s.state == State::Closed);
            return;
        }
    }
    panic!()
}
// Le titulaire unique du banc traverse la session de socket NovaNet.
// L'appel application -> session est local. Le transport session -> pilote est IPC.
struct Socket {
    s: udp_session::Session<1>,
    h: u64,
    v: bool,
}
impl Socket {
    fn ouvrir(v: bool) -> Self {
        use udp_ipc as w;
        let droits = w::TX | w::RX;
        let mut s = Self {
            s: udp_session::Session::new(udp_session::Grant {
                principal: 0,
                port: 42001,
                rights: droits,
            }),
            h: 0,
            v,
        };
        let mut m = w::Message::new(w::CREATE, 0);
        m.value = droits;
        s.h = s.op(m).handle;
        let mut m = w::Message::new(w::BIND, s.h);
        m.endpoint = Some(w::Endpoint {
            ip: udp_session::ip(local(v)),
            port: 42001,
        });
        s.op(m);
        s
    }
    fn op(&mut self, m: udp_ipc::Message) -> udp_ipc::Message {
        self.s.operation(&m, |_, _, _| panic!()).unwrap()
    }
    fn fermer(mut self) {
        self.op(udp_ipc::Message::new(udp_ipc::CLOSE, self.h));
        assert!(!self.s.has_socket())
    }
    fn udp(&mut self, l: &mut impl Lien, c: &Interface, d: &[u8], perdre: bool) {
        use udp_ipc as w;
        let dest = w::Endpoint {
            ip: udp_session::ip(peer(self.v)),
            port: 43000,
        };
        let mut m = w::Message::new(w::START_TX, self.h);
        m.value = d.len() as u16;
        m.endpoint = Some(dest);
        self.op(m);
        for (i, p) in d.chunks(w::CHUNK).enumerate() {
            let mut m = w::Message::new(w::APPEND, self.h);
            m.offset = (i * w::CHUNK) as u16;
            m.len = p.len();
            m.data[..p.len()].copy_from_slice(p);
            self.op(m);
        }
        let mut f = [0; 1514];
        let mut n = None;
        self.s
            .operation(&w::Message::new(w::TRANSMIT, self.h), |vers, port, data| {
                assert!(vers == dest && port == 42001 && data == d && n.is_none());
                n = udp_wire::encode(
                    c,
                    udp_session::address(vers.ip),
                    B,
                    port,
                    vers.port,
                    data,
                    &mut f,
                );
                Ok(())
            })
            .unwrap();
        let r = l.aller_retour(&f[..n.unwrap()]);
        let lire = w::Message::new(w::READ, self.h);
        if perdre {
            assert!(r.is_empty());
            assert!(matches!(
                self.s.operation(&lire, |_, _, _| panic!()),
                Err(runtime::WOULD_BLOCK)
            ));
            return;
        }
        let p = udp_wire::decode(c, r, Rx).unwrap();
        assert!(p.mac == B && self.s.push(&p));
        // Contre-épreuve sur la file de profondeur un, hors chronométrage.
        if d == b"reprise" {
            assert!(!self.s.push(&p));
        }
        let lu = self.op(lire);
        assert!(lu.endpoint == Some(dest) && lu.value as usize == d.len());
        for (i, p) in d.chunks(w::CHUNK).enumerate() {
            let mut m = w::Message::new(w::SLICE, self.h);
            m.offset = (i * w::CHUNK) as u16;
            let r = self.op(m);
            assert_eq!(&r.data[..r.len], p)
        }
        self.op(w::Message::new(w::CONSUME, self.h));
    }
}

pub fn station(l: &mut impl Lien) {
    use net_stack::{Action, Slot, Stack};
    for v in [false, true] {
        let c = configuration(l, v);
        let mut f = [0; 1514];
        let mut slots = [Slot::Empty];
        let mut requetes = [None];
        let mut pile = Stack::open(c, &mut slots, &mut requetes).unwrap();
        let Action::Send(n) = pile.resolve(peer(v), 0, &mut f) else {
            panic!()
        };
        assert_eq!(
            pile.receive(l.aller_retour(&f[..n]), 1, &mut f),
            Action::Resolved(peer(v))
        );
        assert!(pile.verified_neighbor(peer(v), B, 1));
        let Action::Send(n) = pile.request(peer(v), 42, 1, b"nova-icmp", 1, &mut f) else {
            panic!()
        };
        let r = l.aller_retour(&f[..n]);
        assert_eq!(pile.receive(r, 2, &mut f), Action::Matched(peer(v), 42, 1));
        assert_eq!(pile.receive(r, 2, &mut f), Action::Unmatched);
        let mut s = Socket::ouvrir(v);
        s.udp(l, &c, b"perte", true);
        s.udp(l, &c, b"reprise", false);
        s.fermer();
        tcp(l, &c, v);
        pile.close();
        assert_eq!(pile.resolve(peer(v), 3, &mut f), Action::Closed);
    }
    let mut s = Socket::ouvrir(false);
    for n in [16, 256] {
        s.udp(l, &LAB, &[0x5a; 256][..n], false);
    }
    for n in [16, 256] {
        for _ in 0..3 {
            l.mesure(true);
            for _ in 0..CHARGE {
                s.udp(l, &LAB, &[0x5a; 256][..n], false);
            }
            l.mesure(false);
        }
    }
    s.fermer();
}
