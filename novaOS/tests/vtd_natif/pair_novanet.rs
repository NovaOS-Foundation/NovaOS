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
    #[cfg(oem_autonome_ram)]
    autonomes: u64,
    #[cfg(oem_autonome_ram)]
    spontane: bool,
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
            #[cfg(oem_autonome_ram)]
            autonomes: 0,
            #[cfg(oem_autonome_ram)]
            spontane: false,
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

    /// Le pair peut alimenter son unique emplacement sans TX précédent.
    /// Une pression ne fait avancer ni la source ni les rangs du contrôleur.
    #[cfg(oem_autonome_ram)]
    pub(super) fn autonome(&mut self, numero: u64) -> Option<usize> {
        if self.incident || self.autonomes.checked_add(1)? != numero {
            return None;
        }
        if self.n != 0 {
            crate::hal::log(format_args!(
                "NOVA pression numero={numero} tx={} rx={} charge={} refuse=1",
                self.tx, self.rx, self.n
            ));
            return None;
        }
        let n = super::station_oem::datagramme_autonome(numero, &mut self.reponse)?;
        let trame = self.reponse.get(..n)?;
        autorise(trame, false).then_some(())?;
        self.n = n;
        self.autonomes = numero;
        self.spontane = true;
        crate::hal::log(format_args!(
            "NOVA source numero={numero} tx={} rx={} charge={n} fnv={:016x}",
            self.tx,
            self.rx,
            fnv(trame)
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
        // Une source nulle désigne une arrivée sans TX. Les véritables
        // rangs TX commencent toujours à 1.
        #[cfg(oem_autonome_ram)]
        let source = if core::mem::take(&mut self.spontane) {
            0
        } else {
            self.tx
        };
        #[cfg(not(oem_autonome_ram))]
        let source = self.tx;
        self.rx = rang_rx;
        self.n = 0;
        crate::hal::log(format_args!(
            "NOVA pair rx={rang_rx} source={} charge={n} fnv={:016x} octets={}\n",
            source,
            fnv(trame),
            Octets(trame)
        ));
        Some((source, n))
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

    #[cfg(oem_autonome_ram)]
    fn jouer(long: bool) {
        let mut p = Pair::neuf();
        let mut autonomes = 0;
        station_oem::station_autonome(long, |tx, sortie| {
            let (t, r, n) = p.bilan();
            assert_eq!(n, 0);
            let source = if let Some(f) = tx {
                if p.soumettre(t + 1, f).unwrap() == 0 {
                    assert_eq!(p.livrer(r + 1, sortie), None);
                    return 0;
                }
                t + 1
            } else {
                autonomes += 1;
                assert_eq!(p.autonome(autonomes - 1), None);
                assert_eq!(p.autonome(autonomes + 1), None);
                p.autonome(autonomes).unwrap();
                if long && autonomes == 1 {
                    assert_eq!(p.autonome(2), None);
                }
                0
            };
            let n = p.longueur();
            sortie.fill(0x5a);
            assert_eq!(p.livrer(r + 1, &mut sortie[..n - 1]), None);
            assert_eq!(p.livrer(r, sortie), None);
            assert_eq!(p.livrer(r + 1, sortie), Some((source, n)));
            assert_eq!(p.livrer(r + 1, sortie), None);
            assert!(sortie[n..].iter().all(|v| *v == 0x5a));
            if tx.is_none() {
                assert!(station_oem::verifier_autonome(autonomes, &sortie[..n]));
                assert!(!station_oem::verifier_autonome(autonomes - 1, &sortie[..n]));
            }
            n
        });
        if long {
            assert_eq!(p.bilan(), (513, 514, 0));
            assert_eq!(autonomes, 7);
            assert_eq!(p.autonome(8), None);
        } else {
            assert_eq!(p.bilan(), (26, 21, 0));
            assert_eq!(autonomes, 1);
        }
        p.serveur.verifier();
    }

    #[cfg(oem_autonome_ram)]
    #[test]
    fn autonome_long() {
        jouer(true);
    }

    #[cfg(oem_autonome_ram)]
    #[test]
    fn autonome_court() {
        jouer(false);
    }

    #[cfg(oem_observe_ram)]
    #[test]
    fn variations_sur_le_meme_binaire() {
        // Les bornes de chaque essai n'entrent que dans la station. Le pair
        // répond selon les octets reçus et ignore combien de TX suivront.
        for (fin, offres, rx) in [
            (0, 1, 1),
            (26, 1, 21),
            (31, 2, 27),
            (257, 7, 258),
            (513, 7, 514),
        ] {
            let mut p = Pair::neuf();
            let (mut t, mut r, mut numero) = (0, 0, 0);
            station_oem::station_variable(fin, offres, |tx, sortie| {
                let source = if let Some(f) = tx {
                    t += 1;
                    if p.soumettre(t, f).unwrap() == 0 {
                        assert!(matches!(t, 6 | 8 | 12 | 18 | 20 | 24));
                        assert_eq!(p.livrer(r + 1, sortie), None);
                        return 0;
                    }
                    t
                } else {
                    numero += 1;
                    p.autonome(numero).unwrap();
                    0
                };
                r += 1;
                let (origine, n) = p.livrer(r, sortie).unwrap();
                assert_eq!(origine, source);
                n
            });
            assert_eq!(p.bilan(), (fin, rx, 0));
            assert_eq!((t, r, numero), (fin, rx, u64::from(offres)));
            if t != 0 {
                p.serveur.verifier();
            }
        }
    }

    #[cfg(oem_observe_ram)]
    #[test]
    fn variation_invalide_avant_echange() {
        for (fin, offres) in [
            (0, 0),
            (0, 2),
            (25, 1),
            (26, 5),
            (27, 8),
            (514, 1),
            (u64::MAX, 1),
        ] {
            assert!(!station_oem::programme_admis(fin, offres));
        }
    }

    #[cfg(oem_autonome_ram)]
    #[test]
    fn reprise_interdite_sur_numero_inconnu_ou_charge_perimee() {
        let mut t = [0xa4; 1514];
        for i in [0, 8, u64::MAX] {
            assert_eq!(station_oem::datagramme_autonome(i, &mut t), None);
            assert_eq!(station_oem::echo_tx(i, &mut t), None);
            assert_eq!(t, [0xa4; 1514]);
        }
        assert_eq!(station_oem::echo_tx(26, &mut t), None);
        assert_eq!(station_oem::echo_tx(514, &mut t), None);
        assert_eq!(station_oem::datagramme_autonome(1, &mut t), Some(t.len()));
        t[1513] ^= 1;
        assert!(!station_oem::verifier_autonome(1, &t));
        assert_eq!(station_oem::datagramme_autonome(2, &mut t), Some(97));
        assert!(!station_oem::verifier_autonome(2, &t[..96]));
    }
}
