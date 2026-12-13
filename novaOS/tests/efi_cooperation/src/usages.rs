// SPDX-License-Identifier: MIT
//! Inventaire non réduit du parc de test. Aucun appel de protocole ici.
//! La référence des ouvertures privées est le plan d'installation du parc.
//! Le voisin est référencé par l'inventaire Block I/O antérieur au gel.
//! Les usages observés viennent des relectures de Transport::relire.
use super::{Agent, Cible, InventaireUsages, Ligne, OrigineUsages, Protocole, Usage};
use alloc::vec::Vec;

#[derive(Default)]
pub(super) struct Vue {
    usages: Vec<Usage>,
    liens: [(u64, u64); 2],
    stockage: Vec<u64>,
    origine: Option<OrigineUsages>,
}

impl Vue {
    pub(super) fn initialiser(&mut self, agents: [Agent; 2], origine: OrigineUsages) {
        self.usages.clear();
        self.stockage.clear();
        self.liens = agents.map(|a| (a.binding, a.image));
        self.origine = Some(origine);
    }

    pub(super) fn ajouter(
        &mut self,
        hote: u64,
        protocole: Protocole,
        lignes: &[Ligne],
    ) -> Option<()> {
        self.usages.try_reserve(lignes.len()).ok()?;
        for &(agent, cible, attribut, compte) in lignes {
            self.usages.push(Usage {
                hote,
                agent: agent as u64,
                controleur: (cible != 0).then_some(cible as u64),
                protocole,
                attribut,
                compte,
            });
        }
        Some(())
    }

    pub(super) fn voisin(&mut self, disques: &[(usize, Vec<Ligne>)]) -> Option<()> {
        self.stockage.try_reserve_exact(disques.len()).ok()?;
        for (h, lignes) in disques {
            self.stockage.push(*h as u64);
            self.ajouter(*h as u64, Protocole::Autre(9), lignes)?;
        }
        Some(())
    }

    pub(super) fn plan(&mut self, c: Cible, auxiliaire: u64, avant: bool) -> Option<()> {
        // Contrat des deux agents privés, indépendant des listes retournées
        // par les protocoles, y compris si une liste est vide ou tronquée.
        let bus = c.bus.binding;
        let pilote = c.pilote.binding;
        self.usages.try_reserve(5).ok()?;
        let mut ouvrir = |hote, agent, cible, protocole, attribut| {
            self.usages.push(Usage {
                hote,
                agent,
                controleur: Some(cible),
                protocole,
                attribut,
                compte: 1,
            });
        };
        ouvrir(c.racine, bus, c.racine, Protocole::Racine, 16);
        ouvrir(c.racine, bus, c.nic, Protocole::Racine, 8);
        if avant {
            ouvrir(c.nic, pilote, c.nic, Protocole::Pci, 16);
            ouvrir(c.nic, pilote, c.enfant, Protocole::Pci, 8);
            ouvrir(auxiliaire, pilote, auxiliaire, Protocole::Auxiliaire, 16);
        }
        Some(())
    }

    pub(super) fn inventaire(&self) -> Option<InventaireUsages<'_>> {
        Some(InventaireUsages {
            usages: &self.usages,
            liaisons: &self.liens,
            stockage: &self.stockage,
            // Aucun protocole de démarrage dans le parc privé. Le témoin
            // ne sait pas isoler le volume Boot parmi les voisins Block I/O.
            // Protéger chacun, sans fabriquer une désignation particulière.
            demarrage: &[],
            origine: self.origine?,
            sans_cible: false,
            complet: true,
        })
    }
}
