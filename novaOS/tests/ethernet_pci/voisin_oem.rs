// SPDX-License-Identifier: MIT
//! Lecture de secteur normalisée dans le banc hôte. Les octets proviennent
//! de la page témoin, la route et le DID des tables de l'autre acteur.
use super::*;
use p::voisin::{Commande, Lecture, Observateur, Observation, Reference, Ressources};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub(super) enum CasStockage {
    Nominal,
    InitialAbsent,
    AutrePlateforme,
    AncienBail,
    Identite,
    Route,
    Generation,
    Donnees,
    Completion,
    MauvaisRetour,
    OpcodeEcriture,
    CommandeDiscordante,
    Ecriture,
    Flush,
    Recul,
    AncienneLecture,
    Intervalle,
    Perte,
}

pub(super) struct SondeStockage<'a> {
    poste: &'a Poste,
    table: &'a Table,
    origine: remise::Liaison,
    fonction: &'a Fonction,
    bail: p::Bail,
    en_file: Cell<Option<(Commande, u64, u64)>>,
    reference: Reference<'a>,
    lecture: Cell<Option<Lecture>>,
    nombre: Cell<u64>,
    cas: Option<CasStockage>,
}
impl<'a> SondeStockage<'a> {
    pub(super) fn nouvelle(
        poste: &'a Poste,
        table: &'a Table,
        origine: remise::Liaison,
        fonction: &'a Fonction,
        bail: p::Bail,
        intel: bool,
        donnees: &'a [u8; 512],
        cas: Option<CasStockage>,
    ) -> Self {
        let ressources = Ressources {
            adresse: adresse(STOCK),
            unite: UNITE,
            did: VOISIN.did,
            bar: Plage {
                debut: VOISIN.bar,
                octets: 32768,
            },
            index: 6,
            vecteur: VOISIN.vecteur,
            destination: 0,
            generation: 3,
        };
        let commande = if intel {
            Commande::Nvme {
                nsid: 1,
                sqid: 1,
                cid: 19,
            }
        } else {
            Commande::Ahci { port: 0, slot: 2 }
        };
        let mut designation = bail;
        if cas == Some(CasStockage::AutrePlateforme) {
            designation.pci = if intel {
                (0xe0a11969, 0x02000010)
            } else {
                (0x15fc8086, 0x02000020)
            };
        }
        let reference = Reference {
            bail: designation,
            ressources,
            producteur: [89; 32],
            commande,
            lba: 8,
            donnees,
            compteurs: [7, 2, 1],
        };
        Self {
            poste,
            table,
            origine,
            fonction,
            bail,
            reference,
            en_file: Cell::new(None),
            lecture: Cell::new(None),
            nombre: Cell::new(7),
            cas,
        }
    }
    pub(super) fn reference(&self) -> Reference<'_> {
        self.reference
    }
    pub(super) fn nombre(&self) -> u64 {
        self.nombre.get()
    }
    pub(super) fn soumettre(&self) {
        let q = (
            self.reference.commande,
            self.reference.lba,
            self.poste.heure(),
        );
        assert!(self.en_file.replace(Some(q)).is_none());
    }
    pub(super) fn lire(&self) {
        let (commande, lba, soumise) = self.en_file.take().unwrap();
        // Média représenté d'un secteur. Le lecteur stockage consomme la
        // commande et copie le secteur du voisin ; il n'appelle pas le NIC.
        assert_eq!(lba, 8);
        let opcode = match (self.fonction.classe, commande) {
            (
                0x010802,
                Commande::Nvme {
                    nsid: 1, sqid: 1, ..
                },
            ) => 0x02,
            (0x010601, Commande::Ahci { port: 0, slot: 2 }) => 0x25,
            _ => panic!("commande étrangère au contrôleur de laboratoire"),
        };
        let fin = self.poste.heure();
        let donnees = std::array::from_fn(|i| self.table.temoin.lire(i & !3).to_le_bytes()[i % 4]);
        let q = Lecture {
            commande,
            lba,
            nombre_blocs: 1,
            opcode,
            soumise,
            terminee: fin,
            retour: commande,
            statut: 0,
            donnees,
        };
        self.lecture.set(Some(q));
        self.nombre.set(self.nombre.get() + 1);
    }
}
impl Observateur for SondeStockage<'_> {
    fn constater(&self) -> Option<Observation> {
        use CasStockage::*;
        let cas = self.cas?;
        if cas == InitialAbsent {
            return None;
        }
        let (sid, did, vecteur, destination) = self.poste.voisin_actuel()?;
        let voisin = self.table.lignes.get()[1]?;
        let mut o = Observation {
            origine: self.origine,
            bail: self.bail,
            producteur: [89; 32],
            ressources: Ressources {
                adresse: adresse(sid),
                unite: self.origine.unite,
                did,
                index: 6,
                vecteur,
                destination,
                generation: 3,
                bar: Plage {
                    debut: voisin.bar,
                    octets: 32768,
                },
            },
            classe: self.fonction.classe,
            debut: 0,
            fin: self.poste.heure(),
            pertes: 0,
            compteurs: [self.nombre.get(), 2, 1],
            lecture: self.lecture.get()?,
        };
        if self.nombre.get() == 9 {
            match cas {
                AncienBail => o.bail.incarnation -= 1,
                Identite => o.ressources.adresse.rid ^= 1,
                Route => o.ressources.destination ^= 1,
                Generation => o.ressources.generation += 1,
                Donnees => o.lecture.donnees[511] ^= 1,
                MauvaisRetour => {
                    o.lecture.retour = match o.lecture.commande {
                        Commande::Nvme { nsid, sqid, cid } => Commande::Nvme {
                            nsid,
                            sqid,
                            cid: cid + 1,
                        },
                        Commande::Ahci { port, slot } => Commande::Ahci {
                            port,
                            slot: slot + 1,
                        },
                    }
                }
                OpcodeEcriture => o.lecture.opcode = 0x01,
                Completion => o.lecture.statut = 1,
                CommandeDiscordante => o.lecture.lba += 1,
                Ecriture => o.compteurs[1] += 1,
                Flush => o.compteurs[2] += 1,
                Recul => o.compteurs[0] = 7,
                Intervalle => o.fin -= 1,
                Perte => o.pertes = 1,
                _ => (),
            }
        }
        Some(o)
    }
}
#[test]
fn voisin_depuis_remise_jusqu_au_rendu() {
    use CasStockage::*;
    for profil in [Profil::I219Tgp, Profil::AlxB0] {
        for cas in [
            Nominal,
            InitialAbsent,
            AutrePlateforme,
            AncienBail,
            Identite,
            Route,
            Generation,
            Donnees,
            Completion,
            MauvaisRetour,
            OpcodeEcriture,
            CommandeDiscordante,
            Ecriture,
            Flush,
            Recul,
            AncienneLecture,
            Intervalle,
            Perte,
        ] {
            sequence_stockage(
                profil,
                384,
                Panne::Aucune,
                None,
                None,
                Trafic::paires(1),
                Some(cas),
            );
        }
    }
}
