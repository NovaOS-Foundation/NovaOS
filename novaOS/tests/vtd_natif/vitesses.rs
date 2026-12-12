// SPDX-License-Identifier: MIT
//! Contrôle de lien du profil NET4 multidébit. Instancié dans le lot privé.
//! Les capacités décrivent deux ports logiques, sans identité de silicium.
//! Aucun registre matériel, aucune donnée utilisateur conservée entre appels.
use core::cell::Cell;

#[allow(dead_code)]
#[path = "../../user/ethernet-pci/domaine.rs"]
mod domaine;
#[allow(dead_code)]
#[path = "../../user/killer-e2400/profil.rs"]
mod geometrie;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/phy.rs"]
mod phy;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/registres.rs"]
mod registres;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/selection.rs"]
mod selection;
#[allow(dead_code)]
#[path = "../../user/ethernet-pci/silicium.rs"]
mod silicium;
#[allow(dead_code)]
#[path = "../ethernet_v1/wire.rs"]
mod wire;
use silicium::Lien;

// Le partenaire change ses annonces entre connexions. Les deux capacités
// locales restent constantes. La table ne fournit jamais le mode à configurer.
const ANNONCES: [u16; 10] = [127, 31, 3, 7, 63, 127, 1, 3, 15, 31];
const PORT: u16 = phy::MULTIDEBIT;
const SUPPORT: u16 = phy::MULTIDEBIT;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Etat {
    Attente,
    Offre,
    Incident,
    Configure,
    Confirme,
    Actif,
}

// L'observation appartient au modèle de lien. Le choix du pilote et le
// contrôle du courtier passent chacun par phy::preparer. Aucun attendu du
// lecteur hors ligne n'intervient dans cette décision.
fn observer(pair: u16) -> Lien {
    let commun = PORT & SUPPORT & pair;
    for (bit, mbits) in [(64, 100_000), (32, 10_000), (16, 5_000), (8, 2_500),
                         (4, 1_000), (2, 100), (1, 10)] {
        if commun & bit != 0 {
            return Lien::Actif { mbits, duplex: true };
        }
    }
    Lien::Coupe
}

pub(super) struct Dialogue {
    #[cfg(feature = "ethernet-renegociation-ram")]
    generation: Cell<u64>,
    #[cfg(feature = "ethernet-renegociation-ram")]
    rejets: Cell<[bool; 3]>,
    pair: Cell<u16>,
    preparation: Cell<Option<phy::Configuration>>,
    // Champs configurés du modèle, relus indépendamment de la proposition.
    mac: Cell<[u8; 9]>,
    etat: Cell<Etat>,
    // Instrumentation des demandes effectivement refusées, sans effet sur le droit.
    refus: Cell<[bool; 4]>,
}

impl Dialogue {
    pub(super) fn neuf() -> Self {
        Self {
            #[cfg(feature = "ethernet-renegociation-ram")]
            generation: Cell::new(1),
            #[cfg(feature = "ethernet-renegociation-ram")]
            rejets: Cell::new([false; 3]),
            pair: Cell::new(0),
            preparation: Cell::new(None),
            mac: Cell::new([0; 9]),
            etat: Cell::new(Etat::Attente),
            refus: Cell::new([false; 4]),
        }
    }

    fn noter(&self, n: usize) {
        let mut r = self.refus.get();
        r[n] = true;
        self.refus.set(r);
    }

    pub(super) fn ancien(&self) {
        self.noter(0)
    }

    pub(super) fn refus(&self) -> [bool; 4] {
        self.refus.get()
    }

    pub(super) fn offre(&self, g: u64, w: &mut [u8; 128]) -> Option<(u16, u16, u16, u64, bool)> {
        if self.etat.get() != Etat::Attente || w[16..].iter().any(|&v| v != 0) {
            return None;
        }
        let i = usize::try_from(g.checked_sub(10)?).ok()?;
        let annonce = *ANNONCES.get(i)?;
        #[cfg(feature = "ethernet-renegociation-ram")]
        let annonce = if g == 11 { 127 } else { annonce };
        let pair = self.pair.get();
        let resolu = observer(pair);
        if phy::preparer(PORT, SUPPORT, pair, resolu).is_none() {
            if pair == 0 && resolu == Lien::Coupe {
                self.noter(2);
                // Injection supervisée entre les deux prélèvements du même
                // port avant toute configuration. Aucune reprise après perte.
                self.pair.set(annonce);
            }
            return None;
        }
        let Lien::Actif { mbits, duplex } = resolu else { return None };
        self.ecrire_offre(w, resolu)?;
        self.etat.set(Etat::Offre);
        Some((PORT, SUPPORT, pair, mbits, duplex))
    }

    fn ecrire_offre(&self, w: &mut [u8; 128], resolu: Lien) -> Option<()> {
        let pair = self.pair.get();
        w[16..18].copy_from_slice(&PORT.to_le_bytes());
        w[18..20].copy_from_slice(&SUPPORT.to_le_bytes());
        w[20..22].copy_from_slice(&pair.to_le_bytes());
        w[22..31].copy_from_slice(&resolu.encoder()?);
        Some(())
    }

    fn lire(&self) -> Option<Lien> {
        let pair = self.pair.get();
        let relu = Lien::decoder(self.mac.get())?;
        self.preparation.get()?.confirmer(PORT, SUPPORT, pair, observer(pair), relu)
    }

    pub(super) fn proposer(&self, w: &mut [u8; 128]) -> Option<()> {
        if self.etat.get() != Etat::Offre {
            return None;
        }
        let pair = self.pair.get();
        let c = phy::preparer(PORT, SUPPORT, pair, observer(pair))?;
        let mode = Lien::decoder(w[16..25].try_into().ok()?)?;
        if mode != c.lien() {
            self.noter(1);
            return None;
        }
        self.etat.set(Etat::Incident);
        self.preparation.set(Some(c));
        self.mac.set(mode.encoder()?);
        w[16..25].copy_from_slice(&self.lire()?.encoder()?);
        self.etat.set(Etat::Configure);
        Some(())
    }

    // Une confirmation étrangère ne change pas la configuration du modèle.
    pub(super) fn confirmer(&self, w: &[u8; 128]) -> Option<(u64, bool, u64)> {
        (self.etat.get() == Etat::Configure).then_some(())?;
        let lu = self.lire()?;
        let propose = Lien::decoder(w[16..25].try_into().ok()?)?;
        if propose != lu {
            self.noter(3);
            return None;
        }
        let Lien::Actif { mbits, duplex } = propose else { return None };
        let Lien::Actif { mbits: relu, .. } = lu else { return None };
        self.etat.set(Etat::Confirme);
        Some((mbits, duplex, relu))
    }

    pub(super) fn pret(&self) -> bool {
        self.etat.get() == Etat::Confirme && self.lire().is_some()
    }

    pub(super) fn pilote(&self, w: &[u8; 128]) -> Option<(u64, bool)> {
        self.pret().then_some(())?;
        let mode = Lien::decoder(w[16..25].try_into().ok()?)?;
        (self.lire()? == mode).then_some(())?;
        let Lien::Actif { mbits, duplex } = mode else { return None };
        self.etat.set(Etat::Actif);
        Some((mbits, duplex))
    }

    pub(super) fn actif(&self) -> bool {
        self.etat.get() == Etat::Actif && self.lire().is_some()
    }
}

// La génération de configuration appartient au même lot. Seul le courtier
// passe d'une annonce à la suivante. Aucun rang de trame ne donne le mode.
#[cfg(feature = "ethernet-renegociation-ram")]
impl Dialogue {
    pub(super) fn initial(&self) -> bool {
        self.generation.get() == 1
    }

    pub(super) fn generation(&self) -> u64 {
        self.generation.get()
    }

    pub(super) fn suspendre(&self, cfg: u64, w: &mut [u8; 128]) -> Option<(u16, u64)> {
        if !self.actif() || cfg != self.generation.get().checked_add(1)?
            || w[16..32].iter().any(|&v| v != 0) {
            return None;
        }
        // Dernière modification des annonces sans changement du meilleur mode.
        const PARTENAIRE: [u16; 3] = [15, 95, 127];
        let pair = *PARTENAIRE.get(usize::try_from(cfg.checked_sub(2)?).ok()?)?;
        // Ferme le passage actif, y compris si l'observation suivante échoue.
        self.etat.set(Etat::Incident);
        self.generation.set(cfg);
        self.preparation.set(None);
        self.pair.set(pair);
        self.rejets.set([false; 3]);
        let resolu = observer(pair);
        phy::preparer(PORT, SUPPORT, pair, resolu)?;
        let Lien::Actif { mbits, .. } = resolu else { return None };
        self.ecrire_offre(w, resolu)?;
        self.etat.set(Etat::Offre);
        Some((pair, mbits))
    }

    // Les trois indicateurs sont de l'instrumentation des refus, jamais
    // une précondition pour accepter la nouvelle configuration.
    pub(super) fn accord(&self, cfg: u64, w: &[u8; 128]) -> Option<()> {
        let mut rejets = self.rejets.get();
        if self.etat.get() == Etat::Configure && cfg.checked_add(1) == Some(self.generation()) {
            rejets[0] = true;
        } else if cfg != self.generation() || self.initial() {
            return None;
        } else if self.pret() {
            rejets[2] = true;
        } else if self.etat.get() == Etat::Configure {
            if self.confirmer(w).is_some() {
                return Some(());
            }
            rejets[1] = true;
        }
        self.rejets.set(rejets);
        None
    }

    pub(super) fn rejets(&self) -> [bool; 3] {
        self.rejets.get()
    }

    pub(super) fn applicable(&self, cfg: u64, w: &[u8; 128]) -> Option<u64> {
        (cfg == self.generation() && !self.initial() && self.pret()).then_some(())?;
        let lu = self.lire()?;
        (lu.encoder()? == w[16..25]).then_some(())?;
        let Lien::Actif { mbits, duplex: true } = lu else { return None };
        Some(mbits)
    }
}
