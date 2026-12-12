// SPDX-License-Identifier: MIT
//! Dialogue invité sous bail unique. Les canaux réveillent le pair.
//! Les trames entre pilote et pair passent exclusivement par PORTAL.
use super::*;
use crate::relais::{ancien, donner, lire, ordre};

fn incident() -> bool {
    rt::config(8) == 1
}
#[cfg(net4_ram)]
#[path = "robustesse.rs"]
mod robuste;
fn actif(intel: bool) -> u32 {
    if intel { 0x83 } else { 0xa800 }
}
fn tx_desc(intel: bool, s: u64, n: usize) -> [u8; 16] {
    let mut d = [0; 16];
    let a = (0x100000u64 + 2048 * ((s - 1) % 256)).to_le_bytes();
    if intel {
        d[..8].copy_from_slice(&a);
        d[8..10].copy_from_slice(&(n as u16).to_le_bytes());
        d[11] = 11
    } else {
        d[..2].copy_from_slice(&(n as u16).to_le_bytes());
        d[7] = 128;
        d[8..].copy_from_slice(&a)
    }
    d
}
// NET3 seulement. ARP NovaNet sur un bail court. Le témoin privé hors profil reste interdit.
fn court() -> bool {
    !cfg!(net4_ram) && rt::config(2) >= 14
}
fn temoin(s: u64) -> [u8; 60] {
    let mut f = [0; 60];
    f[..14].copy_from_slice(&[2, 0, 0, 0, 0, 2, 2, 0, 0, 0, 0, 1, 0x88, 0xb5]);
    f[14..22].copy_from_slice(&rt::config(2).to_le_bytes());
    f[22..30].copy_from_slice(&s.to_le_bytes());
    f
}
fn pair(c: &mut Canal, j: &mut Journal, intel: bool) {
    #[cfg(net4_ram)]
    let mut arp = [0u8; 60];
    #[cfg(net4_ram)]
    let mut derniere = None;
    #[cfg(net4_ram)]
    {
        // Envoi croisé sans réception possible pendant le délai court du pilote.
        c.envoyer(&[9]);
        for i in 0..=8u8 {
            let m = rt::receive_for(c.rx, 2500).unwrap();
            assert!(
                m.kind == 1 && m.handle == 0 && m.tag == c.g && m.len == 1 && m.payload[0] == i
            );
            if i == 0 {
                c.envoyer(&[10]);
            }
        }
        c.envoyer(&[11]);
        assert_eq!(c.exact::<1>(), [10]);
    }
    let mut serveur = pair::Serveur::neuf();
    let mut f = [0; 1514];
    let mut r = [0; 1514];
    loop {
        c.suivant();
        let mut code = c.exact::<3>();
        let s = j.compte[0] + 1;
        if code == [0; 3] {
            assert!(!incident());
            if !court() {
                serveur.verifier()
            }
            c.envoyer(&[]);
            return;
        }
        if code == [1, 0, 0] {
            assert!(!j.mesure);
            j.mesure = true;
            c.envoyer(&[1]);
            continue;
        }
        if code == [2, 0, 0] {
            ordre(30, s);
            c.envoyer(&[0]);
            assert_eq!(c.exact::<1>(), [1]);
            ordre(31, s);
            c.envoyer(&[1]);
            code = c.exact();
        }
        let n = u16::from_le_bytes([code[1], code[2]]) as usize;
        assert!((60..=1514).contains(&n));
        let mut d = lire(22, s, n, &mut f[..n]);
        assert_eq!(d, tx_desc(intel, s, n));
        if code[0] == 4 {
            assert!(incident() && s == 411 && f[..n].ends_with(&[0x5a; 256]));
            #[cfg(net4_ram)]
            assert_eq!(derniere.as_ref().map(|x: &[u8; 298]| &x[..]), Some(&f[..n]));
            serveur.verifier();
            c.envoyer(&[4]);
            #[cfg(net4_ram)]
            robuste::fin_pair(c, j, intel, &arp, n);
            #[cfg(not(net4_ram))]
            return;
        }
        assert_eq!(code[0], 3);
        #[cfg(net4_ram)]
        if s == 410 && incident() {
            derniere = Some(f[..n].try_into().unwrap());
        }
        j.noter(0, &f[..n]);
        let m = if court() && matches!(c.g, 18 | 19) {
            assert!(autorise(&f[..n], true));
            0 // Le pair ne répond pas à ces trois demandes.
        } else {
            serveur.repondre(&f[..n], &mut r)
        };
        if intel {
            d[12] = 1
        } else {
            d = [0; 16];
            d[0] = s as u8
        }
        #[cfg(net4_ram)]
        if s == 4 {
            arp.copy_from_slice(&r[..m]);
            if robuste::reprise(c.g) {
                robuste::ancienne(c.g, intel, &arp);
                assert_eq!(
                    crate::relais::tardif(c.g - 2, 23, s, m, d, &[]),
                    Err(rt::REFUSED)
                );
                // Le pilote attend sans recevoir de complétion, puis réautorise le pair.
                assert_eq!(c.exact::<1>(), [11]);
            }
        }
        // La deuxième complétion attend un vrai RECEIVE endormi.
        let mut essais = 0;
        loop {
            match donner(23, s, m, d, &[]) {
                Ok(()) => break,
                Err(rt::WOULD_BLOCK) if s == 2 && essais < 4096 => {
                    essais += 1;
                    rt::call(rt::THREAD_YIELD, 0, 0, 0);
                }
                _ => panic!("complétion TX refusée"),
            }
        }
        c.envoyer(&(m as u16).to_le_bytes());
        if m > 0 {
            assert_eq!(c.exact::<1>(), [5]);
            let i = j.compte[1] % 256;
            assert_eq!(
                u128::from_le_bytes(lire(26, s, 0, &mut [])),
                0x200000 + 2048 * u128::from(i)
            );
            let mut retour = [0; 16];
            if intel {
                retour[8] = 3;
                retour[12..14].copy_from_slice(&(m as u16).to_le_bytes())
            } else {
                retour[2..4].copy_from_slice(&((i as u16) * 16 + 1).to_le_bytes());
                retour[12..14].copy_from_slice(&(m as u16 + 4).to_le_bytes());
                retour[15] = 128
            }
            j.noter(1, &r[..m]);
            #[cfg(net4_ram)]
            if s == 4 {
                if robuste::reprise(c.g) {
                    assert_eq!(
                        crate::relais::tardif(c.g - 2, 27, s, m, retour, &r[..m]),
                        Err(rt::REFUSED)
                    );
                }
                publier(10, if robuste::reprise(c.g) { 2 } else { 1 });
            }
            donner(27, s, m, retour, &r[..m]).unwrap();
            c.envoyer(&[6]);
            #[cfg(net4_ram)]
            if s == 4 {
                // Le témoin doit répondre avant le premier rendu du port saturé.
                assert_eq!(c.exact::<1>(), [0x51]);
                c.envoyer(&[0x52]);
            }
        }
    }
}
// Le service s'intercale uniquement sur le préfixe du dialogue non mesuré.
// Les deux extrémités suivent le rang des trames, pas celui des fragments IPC.
#[cfg(renegociation_ram)]
fn desservi(g: u64, s: u64) -> bool {
    matches!(g, 10 | 11) && (1..=16).contains(&s)
}

struct Poste<'a> {
    station: Station<'a>,
    dernier: Trame,
    n: usize,
}
impl Lien for Poste<'_> {
    fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8] {
        let s = self.station.j.compte[0] + 1;
        self.n = f.len();
        self.dernier[..self.n].copy_from_slice(f);
        if s == 1 {
            assert_eq!(donner(34, s, 0, [0; 16], &[]), Err(rt::REFUSED));
        }
        #[cfg(renegociation_ram)]
        let client = desservi(self.station.c.g, s);
        #[cfg(renegociation_ram)]
        if client {
            renegociation::client_avant(s, f.len());
        }
        donner(20, s, f.len(), [0; 16], f).unwrap();
        let r = self.station.aller_retour(f);
        let n = r.len();
        donner(29, s, r.len(), [0; 16], r).unwrap();
        #[cfg(renegociation_ram)]
        if client {
            // Le client rend compte après réception des réponses du service.
            // Le pilote ne passe au palier suivant qu'après ce rendez-vous.
            let bilan = renegociation::client_apres(s, r.len());
            for (i, mot) in bilan.into_iter().enumerate() {
                publier(223 + i, mot);
            }
            signal(222, s);
            self.station.c.envoyer(&[0x76]);
        }
        &self.station.r[..n]
    }
    fn mesure(&mut self, debut: bool) {
        self.station.mesure(debut)
    }
}
// Source de laboratoire privée. La cause oriente la lecture, jamais le crédit.
fn notification(p: &mut Port, b: Binding, intel: bool, tx: bool, recus: &mut u64) {
    let m = rt::receive_for(rt::config(11), 2500).unwrap();
    assert!(m.kind == 2 && m.len == 0 && m.tag == 0 && m.handle == 0 && m.payload == [0; 128]);
    let cause = u32::try_from(m.aux).unwrap();
    let irq = p.irq(b, cause).unwrap();
    assert!(irq.tx == tx && irq.rx != tx && !irq.lien);
    assert_eq!(irq.acquitter, (!intel).then_some(cause));
    *recus += 1;
}
fn pilote(c: &mut Canal, j: &mut Journal, intel: bool) -> ! {
    let (mut recus, mut delais) = (0u64, 0u64);
    let cle = rt::config(11);
    assert!(cle != 0);
    assert_eq!(rt::send_for(cle, 0, &[1], 1), Err(rt::DENIED));
    let mut fil = Canal::neuf(5);
    let b = Binding {
        boot: *b"NET2-ISOLATION01",
        port: if cfg!(vitesses_ram) && !intel { 2 } else { 1 },
        owner: rt::config(9),
        incarnation: c.g,
        channel: rt::config(7),
        epoch: c.g,
    };
    #[cfg(net4_ram)]
    {
        assert_eq!(rt::send_for(fil.tx, fil.g, &[0xff], 2), Err(rt::TIMED_OUT));
        // Le pair ne lit la FIFO qu'après son rendez-vous inverse.
        for i in 0..8u8 {
            rt::send_frame(fil.tx, fil.g, &[i], 0, false).unwrap();
        }
        assert_eq!(
            rt::send_frame(fil.tx, fil.g, &[0xff], 0, false),
            Err(rt::WOULD_BLOCK)
        );
        assert_eq!(fil.exact::<1>(), [9]);
        assert_eq!(fil.exact::<1>(), [10]);
        rt::send_frame(fil.tx, fil.g, &[8], 0, false).unwrap();
        assert_eq!(fil.exact::<1>(), [11]);
        fil.envoyer(&[10]);
    }
    let mut p = ouvrir(b, intel);
    #[cfg(renegociation_ram)]
    let mut service = desservi(c.g, 1).then(|| renegociation::Service::neuf(b, A));
    if court() && c.g >= 16 {
        assert_eq!(
            p.emettre(b, 0, &temoin(1), &mut [0; 60]),
            Err(Erreur::Filtre)
        );
        assert_eq!(p.en_vol_ram(), [0, 0]);
    }
    assert_eq!(ancien(), Err(rt::REFUSED));
    c.envoyer(&[7]);
    let mut f = [0; 1514];
    let mut t = [0; 1514];
    let (mut credits, mut retours) = (0u64, 0u64);
    loop {
        c.suivant();
        fil.suivant();
        let s = credits + 1;
        #[cfg(renegociation_ram)]
        let mut courant = service.as_mut().filter(|_| desservi(c.g, s));
        #[cfg(renegociation_ram)]
        if let Some(svc) = courant.as_deref_mut() {
            if matches!(s, 5 | 9 | 13) {
                crate::relais::renegocier(&mut p, b).unwrap();
            }
            svc.avant(s, p.generation_ram(), p.mode_ram().unwrap().vers_ouverture().unwrap());
        }
        let mut n = c.lire(&mut f);
        if n == 0 {
            assert!(!incident());
            fil.envoyer(&[0; 3]);
            fil.exact::<0>();
            assert_eq!(p.retirer(b), Ok(Etat::Retire));
            ordre(34, s);
            assert_eq!(ancien(), Err(rt::REVOKED));
            c.envoyer(&[]);
            break;
        }
        if n == 1 && f[0] == 1 {
            assert!(!j.mesure);
            fil.envoyer(&[1, 0, 0]);
            assert_eq!(fil.exact::<1>(), [1]);
            j.mesure = true;
            c.envoyer(&[1]);
            continue;
        }
        let interrompre = n == 1 && f[0] == 4;
        if interrompre {
            assert!(incident() && s == 411);
            n = c.lire(&mut f)
        }
        if s == 27 && !cfg!(vitesses_ram) {
            fil.envoyer(&[2, 0, 0]);
            assert_eq!(fil.exact::<1>(), [0]);
            assert_eq!(p.lien(b, [0, 0], 0), Ok(EtatLien::Coupe));
            assert_eq!(p.emettre(b, 0, &f[..n], &mut t), Err(Erreur::Etat));
            assert_eq!(
                donner(21, s, n, tx_desc(intel, s, n), &f[..n]),
                Err(rt::REFUSED)
            );
            assert_eq!(p.en_vol_ram(), [0, 0]);
            fil.envoyer(&[1]);
            assert_eq!(fil.exact::<1>(), [1]);
            assert!(matches!(
                p.lien(b, [0, 0x24], actif(intel)),
                Ok(EtatLien::Actif { .. })
            ));
        }
        #[cfg(renegociation_ram)]
        if let Some(svc) = courant.as_deref_mut() {
            svc.deposer(&mut f[..n]);
        }
        let d = p.emettre(b, 0, &f[..n], &mut t).unwrap();
        assert_eq!(d.serie, s);
        assert_eq!(p.emettre(b, 0, &f[..n], &mut t), Err(Erreur::Etat));
        if s == 1 {
            let mut faux = d.octets;
            faux[0] ^= 1;
            assert_eq!(donner(21, s, n, faux, &t[..n]), Err(rt::REFUSED));
            t[0] ^= 1;
            assert_eq!(donner(21, s, n, d.octets, &t[..n]), Err(rt::REFUSED));
            t[0] ^= 1;
        }
        donner(21, s, n, d.octets, &t[..n]).unwrap();
        #[cfg(renegociation_ram)]
        if let Some(svc) = courant.as_deref_mut() {
            svc.publier();
            if s == 1 {
                crate::relais::transition_occupee(&mut p, b);
            }
        }
        if s == 1 {
            assert_eq!(donner(34, s, 0, [0; 16], &[]), Err(rt::REFUSED));
        }
        let [lo, hi] = (n as u16).to_le_bytes();
        if interrompre {
            fil.envoyer(&[4, lo, hi]);
            assert_eq!(fil.exact::<1>(), [4]);
            let pret = p.preter_rx(b).unwrap();
            assert_eq!(pret.serie, retours + 1);
            donner(25, s, 0, pret.octets, &[]).unwrap();
            #[cfg(net4_ram)]
            {
                assert_eq!(donner(25, s, 0, pret.octets, &[]), Err(rt::REFUSED));
                assert_eq!(donner(21, s, n, d.octets, &t[..n]), Err(rt::REFUSED));
                assert_eq!(donner(34, s, 0, [0; 16], &[]), Err(rt::REFUSED));
                fil.envoyer(&[12]);
                assert_eq!(fil.exact::<1>(), [13]);
                if c.g < 14 {
                    assert_eq!(p.lien(b, [0, 0], 0), Ok(EtatLien::Coupe));
                    assert_eq!(p.emettre(b, 1, &f[..n], &mut t), Err(Erreur::Etat));
                    assert_eq!(donner(32, s, 0, [0; 16], &[]), Err(rt::REVOKED));
                }
            }
            #[cfg(not(net4_ram))]
            assert!(matches!(rt::receive_for(fil.rx, 2), Err(rt::TIMED_OUT)));
            assert_eq!(p.en_vol_ram(), [1, 1]);
            // Aucun retrait. Le profil net4 impose la disparition à la barrière.
            c.envoyer(&[4]);
            break;
        }
        j.noter(0, &t[..n]);
        fil.envoyer(&[3, lo, hi]);
        #[cfg(net4_ram)]
        if s == 4 && robuste::reprise(c.g) {
            assert!(matches!(rt::receive_for(fil.rx, 2), Err(rt::TIMED_OUT)));
            assert_eq!(p.en_vol_ram(), [1, 0]);
            fil.envoyer(&[11]);
        }
        if s == 2 {
            notification(&mut p, b, intel, true, &mut recus);
        }
        let m = u16::from_le_bytes(fil.exact()) as usize;
        if s == 3 {
            // Le premier examen trouve une cause encore masquée, sans crédit.
            assert_eq!(donner(24, s, m, [0; 16], &[]), Err(rt::WOULD_BLOCK));
            assert_eq!(p.en_vol_ram(), [1, 0]);
        }
        if s == 4 {
            assert!(matches!(rt::receive_for(cle, 2), Err(rt::TIMED_OUT)));
            assert_eq!(p.en_vol_ram(), [1, 0]);
            delais += 1;
        } else if s != 2 {
            notification(&mut p, b, intel, true, &mut recus);
        }
        let dd = lire(24, s, m, &mut []);
        let credit = if intel {
            p.dd_intel(b, d.index, d.serie, &dd)
        } else {
            assert_eq!(dd[1..], [0; 15]);
            p.cons_alx(b, u16::from(dd[0]), d.serie)
        };
        assert_eq!(credit, Ok(1));
        ordre(32, s);
        #[cfg(renegociation_ram)]
        if let Some(svc) = courant.as_deref_mut() {
            svc.solder_tx();
        }
        if s == 1 {
            assert_eq!(donner(32, s, 0, [0; 16], &[]), Err(rt::REFUSED));
        }
        credits += 1;
        if s == 5 {
            // Notification répétée après solde, sans nouvelle complétion.
            notification(&mut p, b, intel, true, &mut recus);
            assert_eq!(p.en_vol_ram(), [0, 0]);
            assert_eq!(donner(32, s, 0, [0; 16], &[]), Err(rt::REFUSED));
            assert!(matches!(rt::receive_for(cle, 2), Err(rt::TIMED_OUT)));
        }
        if m > 0 {
            let pret = p.preter_rx(b).unwrap();
            assert_eq!(pret.serie, retours + 1);
            donner(25, s, 0, pret.octets, &[]).unwrap();
            #[cfg(renegociation_ram)]
            if s == 1 && courant.is_some() {
                crate::relais::transition_occupee(&mut p, b);
            }
            fil.envoyer(&[5]);
            assert_eq!(fil.exact::<1>(), [6]);
            notification(&mut p, b, intel, false, &mut recus);
            let retour = lire(28, s, m, &mut t[..m]);
            assert_eq!(
                p.recevoir(b, pret.index, pret.serie, &retour, &t[..m]),
                Ok(Reception::Trame(m))
            );
            ordre(33, s);
            #[cfg(renegociation_ram)]
            if let Some(svc) = courant.as_deref_mut() {
                svc.recevoir(&mut t[..m]);
            }
            #[cfg(net4_ram)]
            if s == 4 {
                robuste::pression(b, intel, &f[..n], &t[..m], &fil);
                publier(10, 1);
            }
            retours += 1;
            j.noter(1, &t[..m]);
        }
        assert_eq!(p.en_vol_ram(), [0, 0]);
        c.envoyer(&t[..m]);
        #[cfg(renegociation_ram)]
        if let Some(svc) = courant {
            svc.apres();
            assert_eq!(c.exact::<1>(), [0x76]);
        }
    }
    publier(32, recus);
    publier(33, delais);
    let perte = u64::from(incident());
    for (i, x) in [
        credits,
        retours,
        perte,
        perte,
        perte,
        if cfg!(net4_ram) {
            0
        } else {
            perte * rt::TIMED_OUT
        },
    ]
    .into_iter()
    .enumerate()
    {
        publier(24 + i, x)
    }
    #[cfg(net4_ram)]
    if incident() {
        for (i, v) in j.compte.into_iter().enumerate() {
            publier(19 + i, v)
        }
        publier(18, 1);
        // Attente réelle sur le canal de réponse. Le noyau constate la
        // suspension et arrête le processus sans libérer cette attente.
        let _ = rt::receive_for(fil.rx, 15000);
        panic!("le pilote interrompu a repris");
    }
    terminer(j);
    #[cfg(net4_ram)]
    assert!(
        !incident(),
        "le pilote interrompu ne doit jamais quitter volontairement"
    );
    core::hint::black_box(&p);
    rt::exit(perte * rt::TIMED_OUT)
}
pub(super) fn executer(mut c: Canal, j: &mut Journal, intel: bool) -> ! {
    match rt::config(0) {
        31 => {
            assert_eq!(c.exact::<1>(), [7]);
            let mut s = Poste {
                station: Station { c, j, r: [0; 1514] },
                dernier: [0; 1514],
                n: 0,
            };
            if court() {
                let n = match rt::config(2) {
                    14 | 15 => 0,
                    18 | 19 => 3,
                    _ => 1,
                };
                for _ in 0..n {
                    use net_stack::{Action, Slot, Stack};
                    let mut slots = [Slot::Empty];
                    let mut requetes = [None];
                    let mut pile = Stack::open(LAB, &mut slots, &mut requetes).unwrap();
                    let mut f = [0; 1514];
                    let Action::Send(l) = pile.resolve(peer(false), 0, &mut f) else {
                        panic!()
                    };
                    let r = s.aller_retour(&f[..l]);
                    if n == 3 {
                        assert!(r.is_empty())
                    } else {
                        assert_eq!(pile.receive(r, 1, &mut f), Action::Resolved(peer(false)));
                        assert!(pile.verified_neighbor(peer(false), B, 1));
                    }
                }
            } else {
                pile::station(&mut s)
            }
            s.station.c.suivant();
            if incident() {
                let f = &s.dernier[..s.n];
                donner(20, 411, f.len(), [0; 16], f).unwrap();
                s.station.c.envoyer(&[4]);
                s.station.c.envoyer(f);
                assert_eq!(s.station.c.exact::<1>(), [4]);
            } else {
                s.station.c.envoyer(&[]);
                s.station.c.exact::<0>();
            }
        }
        32 => pilote(&mut c, j, intel),
        33 => pair(&mut c, j, intel),
        _ => panic!(),
    }
    #[cfg(net4_ram)]
    if incident() && rt::config(0) == 31 {
        for (i, v) in j.compte.into_iter().enumerate() {
            publier(19 + i, v)
        }
        publier(18, 1);
        while mot(12).load(Ordering::Acquire) != 2 * rt::config(2) {
            rt::call(rt::THREAD_YIELD, 0, 0, 0);
        }
        publier(13, 2 * rt::config(2));
        while mot(12).load(Ordering::Acquire) != rt::config(2) {
            rt::call(rt::THREAD_YIELD, 0, 0, 0);
        }
        publier(13, rt::config(2));
        while mot(18).load(Ordering::Acquire) != 0 {
            rt::call(rt::THREAD_YIELD, 0, 0, 0);
        }
        apres()
    }
    terminer(j);
    apres()
}
fn apres() -> ! {
    assert_eq!(ancien(), Err(rt::REVOKED));
    publier(31, rt::REVOKED);
    assert!(matches!(rt::receive_for(rt::config(4), 2), Err(rt::DENIED)));
    publier(30, rt::DENIED);
    signal(18, 2);
    rt::exit(0)
}
