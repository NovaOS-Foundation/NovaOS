// SPDX-License-Identifier: MIT
//! Sentinelles du seul banc OEM NovaNet. Chaque direction décrit 128 pages
//! de deux tampons. Le scénario fait un seul passage par case, sans remise à zéro.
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
