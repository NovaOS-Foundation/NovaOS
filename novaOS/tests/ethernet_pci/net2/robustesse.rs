// SPDX-License-Identifier: MIT
//! Scénarios du pair et du pilote invités. Aucun accès matériel.
use super::*;

pub(super) fn reprise(g: u64) -> bool {
    matches!(g, 14 | 15 | 18 | 19)
}

fn dd(intel: bool, s: u64, n: usize) -> [u8; 16] {
    if intel {
        let mut d = tx_desc(true, s, n);
        d[12] = 1;
        d
    } else {
        let mut d = [0; 16];
        d[0] = s as u8;
        d
    }
}
fn rx(intel: bool, index: u8) -> [u8; 16] {
    let mut d = [0; 16];
    if intel {
        d[8] = 3;
        d[12] = 60;
    } else {
        d[2..4].copy_from_slice(&(u16::from(index) * 16 + 1).to_le_bytes());
        d[12] = 64;
        d[15] = 128;
    }
    d
}

// Même paire de notifications construites avant et après le changement de bail.
// TX 411 porte la dernière trame de charge. Le prêt RX 405 reçoit une copie
// de la réponse ARP du dialogue, indépendamment de la livraison TX.
pub(super) fn ancienne(g: u64, intel: bool, arp: &[u8; 60]) {
    use crate::relais::tardif;
    assert_eq!(
        tardif(g - 2, 23, 411, 60, dd(intel, 411, 298), &[]),
        Err(rt::REFUSED)
    );
    assert_eq!(
        tardif(g - 2, 27, 411, 60, rx(intel, 404u16 as u8), arp),
        Err(rt::REFUSED)
    );
}
fn refuse(intel: bool, arp: &[u8; 60]) {
    assert_eq!(
        donner(23, 411, 60, dd(intel, 411, 298), &[]),
        Err(rt::REVOKED)
    );
    assert_eq!(
        donner(27, 411, 60, rx(intel, 404u16 as u8), arp),
        Err(rt::REVOKED)
    );
}
pub(super) fn fin_pair(c: &mut Canal, j: &Journal, intel: bool, arp: &[u8; 60], n: usize) -> ! {
    assert_eq!(n, 298);
    assert_eq!(c.exact::<1>(), [12]);
    if c.g < 14 {
        ordre(35, 411);
        refuse(intel, arp);
    }
    c.envoyer(&[13]);
    terminer(j);
    // La barrière du pair ne s'ouvre qu'après join du pilote.
    refuse(intel, arp);
    publier(11, 1);
    apres()
}

// Production locale de descripteurs sur un Port distinct. Aucun transfert
// au courtier, aucune commande de carte. L'unique bail actif reste intact.
pub(super) fn pression(mut b: Binding, intel: bool, tx: &[u8], rx_bytes: &[u8], temoin: &Canal) {
    assert_eq!((tx.len(), rx_bytes.len()), (60, 60));
    // Régression cdabc402. Le profil RAM exige le démarrage du banc.
    // L'instance locale est distinguée par son port, sans capacité en plus.
    let mut hors = b;
    hors.boot = *b"NET4-LOCAL-ONLY!";
    assert_eq!(
        port_brut(hors, intel).reseau_ram(hors, autorise),
        Err(Erreur::Liaison)
    );
    // Le port 2 est maintenant utilisé par le second bail multidébit.
    // Cette sonde locale n'a ni dépôt ni PORTAL de programmation.
    b.port = if cfg!(vitesses_ram) { 3 } else { 2 };
    let mut p = preparer_port(b, intel);
    p.soumettre_anneaux(b, |_| true).unwrap();
    #[cfg(not(vitesses_ram))]
    p.lien(b, [0x24; 2], actif(intel)).unwrap();
    #[cfg(vitesses_ram)]
    {
        use ethernet_pci::{phy::{CUIVRE, preparer}, silicium};
        // Régression du rang 4. Même fixture locale Gigabit qu'auparavant,
        // sans emprunter le droit ni la résolution du bail en cours.
        let profil = if intel { Profil::I219Tgp } else { Profil::AlxB0 };
        let lire = || silicium::lien(profil, [0x24; 2], actif(intel)).unwrap();
        let resolu = lire();
        let plan = preparer(CUIVRE, CUIVRE, CUIVRE, resolu).unwrap();
        assert_eq!(p.preter_rx(b), Err(Erreur::Etat));
        assert_eq!(p.en_vol_ram(), [0, 0]);
        assert_eq!(
            p.lier_ram_auto(b, &plan, CUIVRE, CUIVRE, CUIVRE, resolu, lire()),
            Ok(plan.lien())
        );
    }
    let mut copies = [[0u8; 60]; LIMIT];
    for (i, t) in copies.iter_mut().enumerate() {
        let d = p.emettre(b, i as u8, tx, t).unwrap();
        assert_eq!((d.index, d.serie), (i as u8, i as u64 + 1));
        assert_eq!(t.as_slice(), tx);
    }
    for i in 0..255u64 {
        let r = p.preter_rx(b).unwrap();
        assert_eq!((r.index, r.serie), (i as u8, i + 1));
    }
    let mut sentinelle = [0xa5; 60];
    assert_eq!(p.emettre(b, 0, tx, &mut sentinelle), Err(Erreur::Plein));
    assert_eq!(sentinelle, [0xa5; 60]);
    assert_eq!(p.preter_rx(b), Err(Erreur::Plein));
    assert_eq!(p.en_vol_ram(), [8, 255]);
    temoin.envoyer(&[0x51]);
    assert_eq!(temoin.exact::<1>(), [0x52]);
    assert_eq!(p.en_vol_ram(), [8, 255]);
    for s in 1..=9u64 {
        let rendu = if intel {
            p.dd_intel(b, (s - 1) as u8, s, &dd(true, s, 60))
        } else {
            p.cons_alx(b, s as u16, s)
        };
        assert_eq!(rendu, Ok(1 << ((s - 1) % 8)));
        if s == 1 {
            let d = p.emettre(b, 0, tx, &mut copies[0]).unwrap();
            assert_eq!((d.index, d.serie), (8, 9));
        }
    }
    for s in 1..=256u64 {
        let i = (s - 1) as u8;
        assert_eq!(
            p.recevoir(b, i, s, &rx(intel, i), rx_bytes),
            Ok(Reception::Trame(60))
        );
        if s == 1 {
            let r = p.preter_rx(b).unwrap();
            assert_eq!((r.index, r.serie), (255, 256));
        }
    }
    assert_eq!(p.en_vol_ram(), [0, 0]);
    assert_eq!(p.retirer(b), Ok(Etat::Retire));
}
