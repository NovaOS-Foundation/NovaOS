// SPDX-License-Identifier: MIT
//! Pair interne OEM RAM. Une réponse en attente au plus, sans accès à l'anneau,
//! aux notifications ni au journal de prêts. Les rangs TX et RX sont distincts.
use super::station_oem::{Serveur, autorise};
use core::fmt;

pub(super) struct Pair {
    serveur: Serveur,
    reponse: [u8; 1514],
    n: usize,
    tx: u64,
    rx: u64,
    incident: bool,
}

pub(crate) struct Octets<'a>(pub(crate) &'a [u8]);
impl fmt::Display for Octets<'_> {
    fn fmt(&self, out: &mut fmt::Formatter<'_>) -> fmt::Result {
        for b in self.0 {
            write!(out, "{b:02x}")?;
        }
        Ok(())
    }
}

fn fnv(f: &[u8]) -> u64 {
    f.iter().fold(0xcbf29ce484222325, |h, b| {
        (h ^ u64::from(*b)).wrapping_mul(0x100000001b3)
    })
}

impl Pair {
    pub(super) fn neuf() -> Self {
        Self {
            serveur: Serveur::neuf(),
            reponse: [0; 1514],
            n: 0,
            tx: 0,
            rx: 0,
            incident: false,
        }
    }

    /// Lit les octets consommés sur TX. Une absence de réponse ne simule
    /// jamais de fin RX (UDP perdu, premier SYN, ACK final).
    pub(super) fn soumettre(&mut self, rang_tx: u64, trame: &[u8]) -> Option<usize> {
        if self.incident
            || self.n != 0
            || rang_tx != self.tx.checked_add(1)?
            || !autorise(trame, true)
        {
            return None;
        }
        // Une erreur après mutation du serveur interdit de poursuivre le dialogue.
        self.incident = true;
        let n = self.serveur.reponse_verifiee(trame, &mut self.reponse)?;
        if n != 0 && !autorise(self.reponse.get(..n)?, false) {
            return None;
        }
        self.tx = rang_tx;
        self.n = n;
        self.incident = false;
        crate::hal::log(format_args!(
            "NOVA pair tx={rang_tx} charge={} fnv={:016x} reponse={n} octets={}\n",
            trame.len(),
            fnv(trame),
            Octets(trame)
        ));
        Some(n)
    }

    pub(super) fn longueur(&self) -> usize {
        self.n
    }

    /// La capacité, le rang ou le sens incorrect laissent la réponse intacte.
    /// La production de ces octets précède le dépôt du contrôleur et ne l'acquitte pas.
    pub(super) fn livrer(&mut self, rang_rx: u64, sortie: &mut [u8]) -> Option<(u64, usize)> {
        if self.incident || self.n == 0 || rang_rx != self.rx.checked_add(1)? {
            return None;
        }
        let n = self.n;
        let trame = sortie.get_mut(..n)?;
        trame.copy_from_slice(&self.reponse[..n]);
        self.rx = rang_rx;
        self.n = 0;
        crate::hal::log(format_args!(
            "NOVA pair rx={rang_rx} source={} charge={n} fnv={:016x} octets={}\n",
            self.tx,
            fnv(trame),
            Octets(trame)
        ));
        Some((self.tx, n))
    }

    pub(super) fn bilan(&self) -> (u64, u64, usize) {
        (self.tx, self.rx, self.n)
    }
}

#[cfg(test)]
mod tests {
    use super::{super::station_oem, Pair};
    #[test]
    fn dialogue_sur_les_deux_familles_ip() {
        let mut p = Pair::neuf();
        let mut sans_reponse = [0; 6];
        let mut silences = 0;
        station_oem::station(|trame, out| {
            let (tx, rx, n) = p.bilan();
            assert_eq!(n, 0);
            let rang = tx + 1;
            assert_eq!(p.soumettre(tx, trame), None);
            assert_eq!(p.soumettre(rang + 1, trame), None);
            let n = p.soumettre(rang, trame).unwrap();
            assert_eq!(p.longueur(), n);
            assert_eq!(p.soumettre(rang, trame), None);
            out.fill(0x5a);
            if n > 0 {
                assert_eq!(p.soumettre(rang + 1, trame), None);
                assert_eq!(p.livrer(rx + 1, &mut out[..n - 1]), None);
                assert_eq!(p.livrer(rx, out), None);
                assert_eq!(p.livrer(rx + 2, out), None);
                assert!(out.iter().all(|b| *b == 0x5a));
                assert_eq!(p.livrer(rx + 1, out), Some((rang, n)));
            } else {
                sans_reponse[silences] = rang;
                silences += 1;
            }
            assert_eq!(p.livrer(rx + 1, out), None);
            assert!(out[n..].iter().all(|b| *b == 0x5a));
            n
        });
        assert_eq!(sans_reponse, [6, 8, 12, 18, 20, 24]);
        assert_eq!(p.bilan(), (26, 20, 0));
        p.serveur.verifier();
    }

    #[test]
    fn perte_avant_livraison() {
        let mut p = Pair::neuf();
        let mut trame = [0; 1514];
        let n = station_oem::decouverte(&mut trame);
        let f = &mut trame[..n];
        assert!(!station_oem::autorise(f, false));
        f[0] ^= 1;
        assert_eq!(p.soumettre(1, f), None);
        f[0] ^= 1;
        assert_eq!(p.soumettre(1, &f[..n - 1]), None);
        assert_eq!(p.soumettre(1, f), Some(316));
        assert_eq!(p.bilan(), (1, 0, 316));
    }
}
