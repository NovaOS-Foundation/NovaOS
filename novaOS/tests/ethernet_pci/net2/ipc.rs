// SPDX-License-Identifier: MIT
//! Transport privé sur rendez-vous. Une transaction en vol par direction.
//! Les capacités et la génération viennent du noyau, jamais du message reçu.
use super::*;
use crate::runtime as rt;
use core::sync::atomic::{AtomicU64, Ordering};
use ethernet_pci::{
    domaine::{Carte, Region, Sens::*},
    port::{Etat, Port},
    selection::Profil,
    silicium::{Erreur, Lien as EtatLien, Rx as Reception},
};
use ethernet_v1::{Binding, wire::LIMIT};

fn mot(i: usize) -> &'static AtomicU64 {
    assert!(i < 512);
    // Page privée de configuration du témoin, partagée uniquement avec NovaKernel.
    unsafe { &*(0x401000 as *const AtomicU64).add(i) }
}
fn publier(i: usize, v: u64) {
    mot(i).store(v, Ordering::Release)
}
fn signal(i: usize, v: u64) {
    publier(i, v);
    while mot(i).load(Ordering::Acquire) != 0 {
        rt::call(rt::THREAD_YIELD, 0, 0, 0);
    }
}

struct Canal {
    tx: u64,
    rx: u64,
    g: u64,
    serie: u32,
}
impl Canal {
    fn neuf(i: usize) -> Self {
        Self {
            tx: rt::config(i),
            rx: rt::config(i + 1),
            g: rt::config(2),
            serie: 0,
        }
    }
    fn suivant(&mut self) {
        self.serie = self.serie.checked_add(1).unwrap()
    }
    fn envoyer(&self, b: &[u8]) {
        assert!(b.len() <= 1514);
        let mut m = [0; 128];
        m[..4].copy_from_slice(&self.serie.to_le_bytes());
        m[4..6].copy_from_slice(&(b.len() as u16).to_le_bytes());
        let mut i = 0;
        loop {
            let n = (b.len() - i).min(120);
            m[6..8].copy_from_slice(&(i as u16).to_le_bytes());
            m[8..8 + n].copy_from_slice(&b[i..i + n]);
            rt::send_for(self.tx, self.g, &m[..8 + n], 2500).unwrap();
            i += n;
            if i == b.len() {
                break;
            }
        }
    }
    fn lire(&self, b: &mut [u8]) -> usize {
        let (mut i, mut total) = (0, None);
        loop {
            let m = rt::receive_for(self.rx, 2500).unwrap();
            assert!(m.kind == 1 && m.handle == 0 && m.tag == self.g && (8..=128).contains(&m.len));
            let p = &m.payload;
            assert_eq!(p[..4], self.serie.to_le_bytes());
            let n = u16::from_le_bytes([p[4], p[5]]) as usize;
            assert!(
                n <= b.len()
                    && *total.get_or_insert(n) == n
                    && u16::from_le_bytes([p[6], p[7]]) as usize == i
            );
            let j = n.min(i + 120);
            assert_eq!(m.len as usize, 8 + j - i);
            b[i..j].copy_from_slice(&p[8..m.len as usize]);
            i = j;
            if i == n {
                return n;
            }
        }
    }
    fn exact<const N: usize>(&self) -> [u8; N] {
        let mut b = [0; N];
        assert_eq!(self.lire(&mut b), N);
        b
    }
}

struct Journal {
    compte: [u64; 5],
    mesure: bool,
}
impl Journal {
    fn noter(&mut self, sens: usize, f: &[u8]) {
        if f.is_empty() {
            return;
        }
        self.compte[sens] += 1;
        self.compte[sens + 2] += f.len() as u64;
        // Contrôle de concordance de charge. Les dialogues sont aussi relus octet par octet.
        for x in [sens as u8]
            .into_iter()
            .chain((f.len() as u16).to_le_bytes())
            .chain(f.iter().copied())
        {
            self.compte[4] = (self.compte[4] ^ u64::from(x)).wrapping_mul(0x100000001b3);
        }
        if !self.mesure {
            for (i, p) in f.chunks(8).enumerate() {
                let mut b = [0; 8];
                b[..p.len()].copy_from_slice(p);
                publier(32 + i, u64::from_le_bytes(b));
            }
            publier(17, sens as u64);
            signal(16, f.len() as u64);
        }
    }
}

struct Station<'a> {
    c: Canal,
    j: &'a mut Journal,
    r: Trame,
}
impl Lien for Station<'_> {
    fn aller_retour<'a>(&'a mut self, f: &[u8]) -> &'a [u8] {
        self.c.suivant();
        self.j.noter(0, f);
        self.c.envoyer(f);
        let n = self.c.lire(&mut self.r);
        self.j.noter(1, &self.r[..n]);
        &self.r[..n]
    }
    fn mesure(&mut self, debut: bool) {
        if !self.j.mesure {
            self.c.suivant();
            self.c.envoyer(&[1]);
            assert_eq!(self.c.exact::<1>(), [1]);
            self.j.mesure = true;
        }
        signal(15, if debut { 1 } else { 2 });
    }
}

// Le pair vérifie la proposition TX sans utiliser le générateur du pilote.
// Les réponses de silicium sont modélisées. Aucune adresse n'est déréférencée.
fn pair(c: &mut Canal, j: &mut Journal, intel: bool) {
    let mut s = pair::Serveur::neuf();
    let mut f = [0; 1514];
    let mut r = [0; 1514];
    loop {
        c.suivant();
        let n = c.lire(&mut f);
        if n == 0 {
            assert!(j.mesure);
            s.verifier();
            c.envoyer(&[]);
            return;
        }
        if n == 1 {
            assert!(!j.mesure && f[0] == 1);
            j.mesure = true;
            c.envoyer(&[1]);
            continue;
        }
        let d = c.exact::<16>();
        let i = j.compte[0] as u8;
        let a = (0x100000u64 + 2048 * u64::from(i)).to_le_bytes();
        let mut attendu = [0; 16];
        if intel {
            attendu[..8].copy_from_slice(&a);
            attendu[8..10].copy_from_slice(&(n as u16).to_le_bytes());
            attendu[11] = 11
        } else {
            attendu[..2].copy_from_slice(&(n as u16).to_le_bytes());
            attendu[7] = 128;
            attendu[8..].copy_from_slice(&a)
        }
        assert_eq!(d, attendu);
        j.noter(0, &f[..n]);
        if intel {
            attendu[12] = 1;
            c.envoyer(&attendu)
        } else {
            c.envoyer(&[i.wrapping_add(1)])
        }
        let m = s.repondre(&f[..n], &mut r);
        c.envoyer(&(m as u16).to_le_bytes());
        if m > 0 {
            let i = j.compte[1] as u8;
            let pret = c.exact::<16>();
            assert_eq!(u128::from_le_bytes(pret), 0x200000 + 2048 * u128::from(i));
            let mut retour = [0; 16];
            if intel {
                retour[8] = 3;
                retour[12..14].copy_from_slice(&(m as u16).to_le_bytes())
            } else {
                retour[2..4].copy_from_slice(&(u16::from(i) * 16 + 1).to_le_bytes());
                retour[12..14].copy_from_slice(&(m as u16 + 4).to_le_bytes());
                retour[15] = 128
            }
            j.noter(1, &r[..m]);
            c.envoyer(&retour);
            c.envoyer(&r[..m]);
        }
    }
}

fn port_brut(b: Binding, intel: bool) -> Port {
    let profil = if intel {
        Profil::I219Tgp
    } else {
        Profil::AlxB0
    };
    let sens = if intel { DescripteurMixte } else { Lire };
    let region = |base, pages, sens| Region { base, pages, sens };
    let carte = Carte {
        tx: region(4096, 1, sens),
        rx: region(8192, 1, sens),
        retours: (!intel).then_some(region(12288, 1, Ecrire)),
        donnees_tx: region(0x100000, 128, Lire),
        donnees_rx: region(0x200000, 128, Ecrire),
    };
    Port::ouvrir(profil, b, carte, A, B, 0x0800).unwrap()
}
fn preparer_port(b: Binding, intel: bool) -> Port {
    let mut p = port_brut(b, intel);
    p.reseau_ram(b, autorise).unwrap();
    p
}
fn ouvrir(b: Binding, intel: bool) -> Port {
    let mut p = preparer_port(b, intel);
    // NET3/4 attendent le courtier invité. Aucun BAR physique.
    #[cfg(net3_ram)]
    p.soumettre_anneaux(b, crate::relais::plan).unwrap();
    #[cfg(not(net3_ram))]
    p.soumettre_anneaux(b, |_| true).unwrap();
    assert!(p.reseau_ram(b, autorise).is_err());
    #[cfg(vitesses_ram)]
    crate::relais::negocier(&mut p, b).unwrap();
    #[cfg(not(vitesses_ram))]
    assert!(matches!(
        p.lien(b, [0x24; 2], if intel { 0x83 } else { 0xa800 })
            .unwrap(),
        EtatLien::Actif { .. }
    ));
    p
}

// Autre instance de modèle après la fermeture normale. Aucun acquittement
// ne revient du pair qui a déjà terminé. Vérifier la rétention jusqu'à la
// destruction du modèle. La conservation de cadres réels relève du courtier.
fn saturation(c: &Canal, b: Binding, intel: bool, j: &Journal) -> ! {
    let mut p = ouvrir(b, intel);
    let mut f = [0; 1514];
    let mut copies = [[0; 1514]; LIMIT];
    let n = udp_wire::encode(&LAB, peer(false), B, 42001, 43000, b"attente", &mut f).unwrap();
    for (i, t) in copies.iter_mut().enumerate() {
        p.emettre(b, i as u8, &f[..n], t).unwrap();
    }
    assert_eq!(p.emettre(b, 0, &f[..n], &mut [0; 1514]), Err(Erreur::Plein));
    p.preter_rx(b).unwrap();
    assert!(matches!(rt::receive_for(c.rx, 2), Err(rt::TIMED_OUT)));
    assert_eq!(p.retirer(b), Ok(Etat::Quarantaine));
    assert!(p.preter_rx(b).is_err() && p.emettre(b, 0, &f[..n], &mut [0; 1514]).is_err());
    let [tx, rx] = p.en_vol_ram();
    assert_eq!([tx, rx], [LIMIT as u64, 1]);
    assert!(copies.iter().all(|t| t[..n] == f[..n]));
    publier(26, LIMIT as u64);
    publier(27, tx);
    publier(28, rx);
    publier(29, rt::TIMED_OUT);
    terminer(j);
    // Garder les copies et le registre de prêts vivants jusqu’au refus de sortie.
    core::hint::black_box((&p, &copies));
    rt::exit(rt::TIMED_OUT)
}

fn pilote(c: &mut Canal, j: &mut Journal, intel: bool) {
    let mut fil = Canal::neuf(5);
    let b = Binding {
        boot: *b"NET2-ISOLATION01",
        port: 1,
        owner: 32,
        incarnation: c.g,
        channel: c.rx,
        epoch: c.g,
    };
    let mut p = ouvrir(b, intel);
    let mut f = [0; 1514];
    let mut t = [0; 1514];
    let mut credits = 0;
    let mut rendus = 0;
    loop {
        c.suivant();
        fil.suivant();
        let n = c.lire(&mut f);
        if n <= 1 {
            assert!(n == 0 || (!j.mesure && f[0] == 1));
            fil.envoyer(&f[..n]);
            assert_eq!(fil.lire(&mut t), n);
            assert_eq!(t[..n], f[..n]);
            if n == 0 {
                break;
            }
            j.mesure = true;
            c.envoyer(&t[..n]);
            continue;
        }
        if credits == 0 {
            assert_eq!(
                p.emettre(
                    Binding {
                        epoch: b.epoch - 1,
                        ..b
                    },
                    0,
                    &f[..n],
                    &mut t
                ),
                Err(Erreur::Liaison)
            );
            let mut faux = f;
            faux[6] ^= 1;
            assert_eq!(p.emettre(b, 0, &faux[..n], &mut t), Err(Erreur::Filtre));
            assert_eq!(p.en_vol_ram(), [0, 0]);
        }
        let d = p.emettre(b, 0, &f[..n], &mut t).unwrap();
        assert_eq!(d.serie, credits + 1);
        assert_eq!(d.index, credits as u8);
        assert_eq!(p.emettre(b, 0, &f[..n], &mut [0; 1514]), Err(Erreur::Etat));
        j.noter(0, &t[..n]);
        fil.envoyer(&t[..n]);
        fil.envoyer(&d.octets);
        let masque = if intel {
            p.dd_intel(b, d.index, d.serie, &fil.exact())
        } else {
            p.cons_alx(b, u16::from(fil.exact::<1>()[0]), d.serie)
        };
        assert_eq!(masque, Ok(1));
        credits += 1;
        let m = u16::from_le_bytes(fil.exact()) as usize;
        let cause = match (intel, m > 0) {
            (true, true) => 0x81,
            (true, false) => 1,
            (false, true) => 0x18000,
            (false, false) => 0x8000,
        };
        let irq = p.irq(b, cause).unwrap();
        assert!(irq.tx && irq.rx == (m > 0));
        if m > 0 {
            let pret = p.preter_rx(b).unwrap();
            assert_eq!(pret.serie, rendus + 1);
            fil.envoyer(&pret.octets);
            let retour = fil.exact();
            assert_eq!(fil.lire(&mut t), m);
            assert_eq!(
                p.recevoir(b, pret.index, pret.serie, &retour, &t[..m]),
                Ok(Reception::Trame(m))
            );
            rendus += 1;
            j.noter(1, &t[..m]);
        }
        assert_eq!(p.en_vol_ram(), [0, 0]);
        c.envoyer(&t[..m]);
    }
    assert_eq!(p.retirer(b), Ok(Etat::Retire));
    assert!(p.preter_rx(b).is_err());
    publier(24, credits);
    publier(25, rendus);
    c.envoyer(&[]);
    saturation(
        &fil,
        Binding {
            incarnation: b.incarnation + 100,
            epoch: b.epoch + 100,
            ..b
        },
        intel,
        j,
    )
}
#[cfg(net3_ram)]
#[path = "courtier.rs"]
mod courtier;
#[cfg(net4_ram)]
fn refus_anneaux() -> ! {
    let role = rt::config(0);
    if role == 33 {
        signal(18, 1);
        rt::exit(0)
    }
    let g = rt::config(2);
    let b = Binding {
        boot: *b"NET2-ISOLATION01",
        port: 1,
        owner: rt::config(9),
        incarnation: g,
        channel: rt::config(7),
        epoch: g,
    };
    let mut p = preparer_port(b, rt::config(1) == 1);
    if role == 32 {
        signal(18, 1)
    }
    assert!(p.soumettre_anneaux(b, crate::relais::plan).is_err());
    assert!(p.soumettre_anneaux(b, |_| panic!("second dépôt")).is_err());
    if role == 31 {
        signal(18, 1)
    } else {
        assert_eq!(crate::relais::ancien(), Err(rt::REVOKED));
        assert_eq!(crate::relais::ancien(), Err(rt::REVOKED));
        if g < 10 {
            if matches!(g, 2 | 3) {
                let fermer = || rt::value(rt::call(rt::IPC_CLOSE, rt::config(7), 0, 0));
                assert_eq!(fermer(), Ok(0));
                assert_eq!(fermer(), Err(rt::DENIED));
            }
            signal(19, 1)
        }
    }
    rt::exit(0)
}
pub fn run() -> ! {
    #[cfg(net4_ram)]
    if rt::config(8) == 2 {
        refus_anneaux()
    }
    let mut j = Journal {
        compte: [0, 0, 0, 0, 0xcbf29ce484222325],
        mesure: false,
    };
    let mut c = Canal::neuf(3);
    let intel = rt::config(1) == 1;
    #[cfg(net3_ram)]
    courtier::executer(c, &mut j, intel);
    #[cfg(not(net3_ram))]
    {
        match rt::config(0) {
            31 => {
                let mut station = Station {
                    c,
                    j: &mut j,
                    r: [0; 1514],
                };
                pile::station(&mut station);
                station.c.suivant();
                station.c.envoyer(&[]);
                station.c.exact::<0>();
            }
            32 => pilote(&mut c, &mut j, intel),
            33 => pair(&mut c, &mut j, intel),
            _ => panic!(),
        }
        terminer(&j);
        // Le noyau libère ces deux acteurs seulement après la mort du pilote.
        let e = rt::receive_for(rt::config(4), 2).err().unwrap();
        assert_eq!(e, rt::DENIED);
        publier(30, e);
        signal(18, 2);
        rt::exit(0)
    }
}
fn terminer(j: &Journal) {
    for (i, v) in j.compte.into_iter().enumerate() {
        publier(19 + i, v)
    }
    signal(18, 1);
}
