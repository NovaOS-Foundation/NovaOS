// SPDX-License-Identifier: MIT
//! Répondeur Clause 22 sur RAM, distinct des décodeurs du pilote et
//! du courtier. Identité fictive, horloge logique, aucune écriture NVM.
use super::*;

pub(super) struct Media {
    numero: u64,
    traite: u64,
    en_cours: Option<(u64, u8, u32)>,
    occupes: u8,
    couper: bool,
    premiere: bool,
    cause: u16,
}
impl Media {
    pub(super) fn neuf() -> Self {
        Self {
            numero: 0,
            traite: 0,
            en_cours: None,
            occupes: 0,
            couper: false,
            premiere: true,
            cause: 0,
        }
    }
    pub(super) fn couper(&mut self, v: bool) {
        self.couper = v;
        self.premiere = true
    }
    pub(super) fn transition(&mut self) {
        self.cause = 0x0800
    }
}
pub(super) struct Dialogue<'a, 'b> {
    pub actif: &'a Actif<'b>,
    pub t: &'a Table,
    pub cible: qi::Cible,
}
impl Dialogue<'_, '_> {
    fn intel(&self) -> bool {
        self.actif.profil == Profil::I219Tgp
    }
    fn offset(&self) -> usize {
        if self.intel() { 0x20 } else { 0x1414 }
    }
    fn tenu(&self) -> Option<()> {
        if !self.t.cpu.get()
            || self.t.isole.get()
            || !matches!(self.t.cfg.lire(4), 0x80100402 | 0x80100406)
            || self.t.cfg.lire(0) != self.cible.pci.0
            || self.t.cfg.lire(8) != self.cible.pci.1
            || self.intel() && self.t.bar.lire(0xf00) != 0x12340020
        {
            return None;
        }
        self.actif.verifier(self.cible)
    }
}
impl CanalPhy for Dialogue<'_, '_> {
    fn garde(&self, cible: qi::Cible, n: u64) -> Option<()> {
        (cible == self.cible && self.actif.media.borrow().numero == n).then_some(())?;
        self.tenu()
    }
    fn demander(&mut self, n: u64, r: u8, cmd: u32) -> Option<()> {
        let mut m = self.actif.media.borrow_mut();
        if m.en_cours.is_some() || m.traite.checked_add(1) != Some(n) {
            return None;
        }
        let o = self.offset();
        let ancien = self.t.bar.lire(o);
        if self.intel() && n > 1 && ancien & (1 << 28) == 0
            || !self.intel() && ancien & 0x08800000 != 0
        {
            return None;
        }
        m.en_cours = Some((n, r, cmd));
        m.occupes = 1;
        self.t
            .bar
            .poser(o, if self.intel() { cmd } else { cmd | 1 << 27 });
        Some(())
    }
    fn relire(&mut self) -> Option<(u64, u32)> {
        let mut m = self.actif.media.borrow_mut();
        let (n, r, cmd) = m.en_cours?;
        let o = self.offset();
        if m.occupes > 0 || self.actif.panne == Panne::MdioDelai {
            m.occupes = m.occupes.saturating_sub(1);
            return Some((n, self.t.bar.lire(o)));
        }
        let valeur = match r {
            1 => {
                let latche = m.premiere;
                m.premiere = false;
                if latche || m.couper { 0 } else { 0x24 }
            }
            2 => 0x1234,
            3 => {
                if self.actif.panne == Panne::Identite {
                    0x5002
                } else {
                    0x5001
                }
            }
            17 if !self.intel() => 0xa800,
            19 if !self.intel() => {
                if self.actif.panne == Panne::Phy {
                    0
                } else {
                    std::mem::take(&mut m.cause)
                }
            }
            _ => return None,
        };
        let mut v = (if self.intel() {
            cmd | 1 << 28
        } else {
            cmd & !(1 << 23)
        }) | u32::from(valeur);
        if self.actif.panne == Panne::MdioEcho {
            v ^= 1 << 16
        }
        self.t.bar.poser(o, v);
        m.en_cours = None;
        m.traite = n;
        // Réponse apparemment correcte, rupture brève avant la lecture
        // de garde de sortie. Le client ne doit jamais recevoir le mot.
        if self.actif.panne == Panne::MdioRupture {
            self.actif.poste.incident(Panne::Exclusion);
        }
        Some((
            if self.actif.panne == Panne::MdioAncien {
                n - 1
            } else {
                n
            },
            self.t.bar.lire(o),
        ))
    }
}
impl ethernet_pci::phy::Canal for Dialogue<'_, '_> {
    fn lire(&mut self, r: u8, cmd: u32) -> Option<u32> {
        let n = {
            let mut m = self.actif.media.borrow_mut();
            m.numero = m.numero.checked_add(1)?;
            m.numero
        };
        // Quatre lectures au maximum pour cette fixture (une occupée,
        // une terminée nominalement). Une expiration ne prouve aucun repos.
        lire_phy(self, self.cible, n, r, cmd, 4)
    }
    fn statut_mac(&mut self) -> Option<u32> {
        self.tenu()?;
        self.intel().then(|| self.t.bar.lire(8))
    }
}
impl Actif<'_> {
    pub(super) fn repos_lu(&self, t: &Table) -> Option<ReposActif> {
        let m = self.media.borrow();
        if m.en_cours.is_some()
            || m.traite == 0
            || m.traite != m.numero
            || m.cause != 0
            || t.cpu.get()
            || t.route.get()
            || t.cfg.lire(4) & 4 != 0
        {
            return None;
        }

        Some(if self.profil == Profil::I219Tgp {
            ReposActif::Tgp {
                anneaux: t.cfg.lire(0xe4) as u16,
                mdic: t.bar.lire(0x20),
            }
        } else {
            ReposActif::Alx {
                mac: t.bar.lire(0x1410),
                mdio: t.bar.lire(0x1414),
            }
        })
    }
}
