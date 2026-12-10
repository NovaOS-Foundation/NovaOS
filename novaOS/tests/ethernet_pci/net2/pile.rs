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
fn udp(l: &mut impl Lien, c: &Interface, v: bool, d: &[u8], perdre: bool) {
    let mut f = [0; 1514];
    let n = udp_wire::encode(c, peer(v), B, 42001, 43000, d, &mut f).unwrap();
    let r = l.aller_retour(&f[..n]);
    if perdre {
        assert!(r.is_empty());
        return;
    }
    let p = udp_wire::decode(c, r, Rx).unwrap();
    assert!(
        p.mac == B
            && p.remote == peer(v)
            && p.local_port == 42001
            && p.remote_port == 43000
            && p.bytes == d
    );
}
pub fn station(l: &mut impl Lien) {
    for v in [false, true] {
        let c = configuration(l, v);
        let mut f = [0; 1514];
        let n = net_wire::neighbor(&c, peer(v), None, &mut f).unwrap();
        let voisin = net_wire::decode(&c, l.aller_retour(&f[..n]), Rx).unwrap();
        assert!(
            voisin.remote == peer(v)
                && voisin.mac == B
                && matches!(voisin.packet, net_wire::Packet::Advert)
        );
        let m = ipv4::Message {
            kind: ipv4::Kind::Request,
            id: 42,
            seq: 1,
            data: b"nova-icmp",
        };
        let n = net_wire::echo(&c, peer(v), voisin.mac, &m, &mut f).unwrap();
        let r = net_wire::decode(&c, l.aller_retour(&f[..n]), Rx).unwrap();
        let net_wire::Packet::Echo(msg) = r.packet else {
            panic!()
        };
        assert_eq!(
            msg,
            ipv4::Message {
                kind: ipv4::Kind::Reply,
                ..m
            }
        );
        udp(l, &c, v, b"perte", true);
        udp(l, &c, v, b"reprise", false);
        tcp(l, &c, v);
    }
    // Une paire de référence photographiée pour chaque taille avant chronométrage.
    for n in [16, 256] {
        udp(l, &LAB, false, &[0x5a; 256][..n], false);
    }
    for n in [16, 256] {
        for _ in 0..3 {
            l.mesure(true);
            for _ in 0..CHARGE {
                udp(l, &LAB, false, &[0x5a; 256][..n], false);
            }
            l.mesure(false);
        }
    }
}
