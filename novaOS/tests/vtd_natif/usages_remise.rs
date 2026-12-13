// SPDX-License-Identifier: MIT
// Deux bancs de coopération RAM, chacun avec son propre gel. Dans ce modèle
// fermé les trois objets des protocoles privés n'hébergent ni Boot ni stockage.
// Le domaine voisin conserve ses propres preuves de pages, routes et soldes.
// Aucun de ces objets n'est une identité d'un protocole du firmware.

impl Banc<'_> {
    fn graphe(&self, q: c::Point) -> Option<c::Graphe<'_>> {
        use c::{
            Protocole::{Pci, Racine},
            Usage,
        };
        // Inventaire du banc en fonction des travaux encore engagés.
        // La gestion de la racine reste visible même après l'arrêt de la NIC.
        static ACTIFS: [Usage; 4] = [
            Usage {
                hote: 1,
                agent: 4,
                controleur: Some(1),
                protocole: Racine,
                attribut: 16,
                compte: 1,
            },
            Usage {
                hote: 1,
                agent: 4,
                controleur: Some(2),
                protocole: Racine,
                attribut: 8,
                compte: 1,
            },
            Usage {
                hote: 2,
                agent: 5,
                controleur: Some(2),
                protocole: Pci,
                attribut: 16,
                compte: 1,
            },
            Usage {
                hote: 2,
                agent: 5,
                controleur: Some(3),
                protocole: Pci,
                attribut: 8,
                compte: 1,
            },
        ];
        static IMAGES: [(u64, u64); 2] = [(4, 4), (5, 6)];
        let ouverte = if self.dettes == [1; 5] {
            true
        } else if self.dettes == [0; 5] {
            false
        } else {
            return None;
        };
        let gel = self.gel?;
        let lecture = c::InventaireUsages {
            origine: c::OrigineUsages {
                boot: gel.origine.boot,
                generation: gel.origine.generation,
                incarnation: gel.bail.incarnation,
                rang: self.operations.try_into().ok()?,
            },
            usages: &ACTIFS[..if ouverte { 4 } else { 2 }],
            liaisons: &IMAGES,
            stockage: &[],
            demarrage: &[],
            sans_cible: false,
            complet: true,
        };
        // Plan de couverture du superviseur fixé avant le gel. Son état
        // attendu dépend du Point demandé, jamais de la liste relue ni des
        // dettes. Deux sources de test séparées, aucune provenance physique.
        static PLAN: [Usage; 4] = [
            Usage {
                hote: AGENTS.nic,
                agent: NIC_EFI.binding,
                controleur: Some(AGENTS.enfant),
                protocole: Pci,
                attribut: 8,
                compte: 1,
            },
            Usage {
                hote: AGENTS.nic,
                agent: NIC_EFI.binding,
                controleur: Some(AGENTS.nic),
                protocole: Pci,
                attribut: 16,
                compte: 1,
            },
            Usage {
                hote: AGENTS.racine,
                agent: BUS.binding,
                controleur: Some(AGENTS.nic),
                protocole: Racine,
                attribut: 8,
                compte: 1,
            },
            Usage {
                hote: AGENTS.racine,
                agent: BUS.binding,
                controleur: Some(AGENTS.racine),
                protocole: Racine,
                attribut: 16,
                compte: 1,
            },
        ];
        static LIAISONS: [(u64, u64); 2] =
            [(NIC_EFI.binding, NIC_EFI.image), (BUS.binding, BUS.image)];
        let (rang, debut) = match q.operation {
            c::Operation::Inventaire => (1, 0),
            c::Operation::Detacher { .. } => (2, 2),
            _ => return None,
        };
        let reference = c::InventaireUsages {
            origine: c::OrigineUsages {
                boot: self.a.vue.lien.boot,
                generation: self.b.epoque,
                incarnation: self.b.incarnation,
                rang,
            },
            usages: &PLAN[debut..],
            liaisons: &LIAISONS,
            stockage: &[],
            demarrage: &[],
            sans_cible: false,
            complet: true,
        };
        Some(c::Graphe {
            dependances: c::Dependances { lecture, reference },
            lignes: &RELATIONS[..if ouverte { 3 } else { 1 }],
            liaisons: &IMAGES,
            images: &[BUS, NIC_EFI],
            complet: true,
            enfant_present: ouverte,
            dependance_demarrage: false,
        })
    }
}
