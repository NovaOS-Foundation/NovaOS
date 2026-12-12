// SPDX-License-Identifier: MIT
//! Sentinelles du seul banc OEM NovaNet. Chaque direction décrit 128 pages
//! de deux tampons. Un réemploi conserve la queue du passage précédent.
pub(crate) const TAILLE: usize = 2048;
pub(crate) const SLOT: [u8; TAILLE] = {
    let mut slot = [0xd7; TAILLE];
    slot[TAILLE - 1] = 0xae;
    slot
};

pub(crate) fn page_donnees(iova: u64, bases: [u64; 2]) -> bool {
    bases.into_iter().any(|base| {
        iova.checked_sub(base)
            .is_some_and(|delta| delta % 4096 == 0 && delta / 4096 < 128)
    })
}

pub(crate) fn queue(n: usize, lire: impl Fn(usize) -> u8) -> bool {
    (60..=1514).contains(&n) && (n..TAILLE).all(|offset| lire(offset) == SLOT[offset])
}

/// Copie sur la page du lot avant le dépôt, sans réinitialisation entre deux tours.
#[cfg(oem_autonome_ram)]
pub(crate) struct Avant {
    rang: u64,
    image: [u8; TAILLE],
}
#[cfg(oem_autonome_ram)]
impl Avant {
    pub(crate) const VIDE: Self = Self { rang: 0, image: SLOT };
    pub(crate) fn prendre(&mut self, rang: u64, lire: impl FnOnce(&mut [u8])) -> Option<()> {
        (self.rang.checked_add(1)? == rang).then_some(())?;
        lire(&mut self.image);
        if rang <= 256 && self.image != SLOT { return None; }
        self.rang = rang;
        Some(())
    }
    pub(crate) fn intact(&self, rang: u64, n: usize, lire: impl Fn(usize) -> u8) -> bool {
        rang != 0 && self.rang == rang && (60..=1514).contains(&n)
            && (n..TAILLE).all(|i| lire(i) == self.image[i])
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn dhcp_et_queue_jusqu_a_la_fin() {
        let mut ancien = [0; TAILLE];
        ancien[60] = 0xd7;
        ancien[2047] = 0xae;
        ancien[..342].fill(42);
        assert!(!queue(342, |i| ancien[i]));
        for n in 60..=1514 {
            let mut slot = SLOT;
            slot[..n].fill(42);
            assert!(queue(n, |i| slot[i]));
            for bord in [n, n + 1, TAILLE - 1] {
                slot[bord] ^= 1;
                assert!(!queue(n, |i| slot[i]));
                slot[bord] ^= 1;
            }
        }
        for n in [0, 59, 1515, usize::MAX] {
            assert!(!queue(n, |_| unreachable!()));
        }
    }

    #[test]
    #[cfg(oem_autonome_ram)]
    fn queue_apres_reemploi_plus_court() {
        let mut avant = Avant::VIDE;
        let mut page = SLOT;
        for rang in 1..=256 {
            avant.prendre(rang, |s| s.copy_from_slice(&page)).unwrap();
        }
        page[..1514].fill(9);
        avant.prendre(257, |s| s.copy_from_slice(&page)).unwrap();
        page[..95].fill(5);
        assert!(avant.intact(257, 95, |i| page[i]));
        assert!(!avant.intact(1, 95, |i| page[i]));
        for j in [95, 1513, 1514, 2047] {
            page[j] ^= 1;
            assert!(!avant.intact(257, 95, |i| page[i]));
            page[j] ^= 1;
        }
        assert!(avant.prendre(257, |_| unreachable!()).is_none());
    }

    #[test]
    fn seulement_les_pages_tx_rx() {
        let bases = [0x100000, 0x200000];
        for base in bases {
            for j in 0..128 {
                assert!(page_donnees(base + j * 4096, bases));
            }
            for autre in [0x1000, 0x2000, 0x3000, base + 1, base - 4096, base + 128 * 4096, u64::MAX] {
                assert!(!page_donnees(autre, bases));
            }
        }
    }
}
