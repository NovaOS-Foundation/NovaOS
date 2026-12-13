// SPDX-License-Identifier: MIT
//! Observation passive avant réduction. Aucun appel de service, aucun titre.
//! Le fichier partagé vient de la projection NovaKernel dans l'assemblage.
#[allow(dead_code)]
#[path = "../diagnostic-5u/pcie.rs"]
mod pcie;

use super::transport::{Id, Liste, Observateur, Protocole};
use pcie::roles::{Diagnostic, Pli, Source};

/// La désignation de la cible, la liste et les handles restent internes.
/// Les compteurs décrivent seulement les enregistrements effectivement vus.
#[derive(Default)]
pub(crate) struct Faits {
    pub(crate) listes: u64,
    pub(crate) hors_cible: u64,
    pub(crate) sans_agent: u64,
    pub(crate) sans_controleur: u64,
    pub(crate) consultations: u64,
    pub(crate) collecteur: u64,
    pub(crate) manque: bool,
    pub(crate) aucun_pont: bool,
    pub(crate) epuise: bool,
}

fn compter(n: &mut u64, epuise: &mut bool) {
    match n.checked_add(1) {
        Some(valeur) => *n = valeur,
        None => *epuise = true,
    }
}

/// Pas de variante favorable. Les listes PCI et racine ne contiennent ni
/// inventaire indépendant, ni preuve de liaison ou de fin des usages.
/// Priorité de compte rendu quand plusieurs motifs sont constatés.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub(crate) enum Veto {
    Epuisement,
    Indisponible,
    Incoherent,
    Usages,
    CouvertureAbsente,
}

pub(crate) struct Suivi<'r> {
    commence: bool,
    precedent: Option<Veto>,
    cible: Option<Id<'r>>,
    pli: Option<Pli<Id<'r>>>,
    pub(crate) faits: Faits,
}

impl<'r> Suivi<'r> {
    pub(crate) fn neuf() -> Self {
        Self {
            commence: false,
            precedent: None,
            cible: None,
            pli: None,
            faits: Faits::default(),
        }
    }

    pub(crate) fn diagnostic(&self) -> Option<Diagnostic> {
        self.pli.as_ref().map(Pli::diagnostic)
    }

    pub(crate) fn veto(&self) -> Veto {
        if self.faits.epuise {
            return Veto::Epuisement;
        }
        let Some(d) = self.diagnostic() else {
            return Veto::Indisponible;
        };
        if self.faits.manque || self.faits.aucun_pont {
            Veto::Indisponible
        } else if d.invalide || d.forme || d.agent_discordant || d.parents_multiples {
            Veto::Incoherent
        } else if d.consultation || d.gestion || d.descendant {
            Veto::Usages
        } else if d.inconnus {
            Veto::Indisponible
        } else {
            Veto::CouvertureAbsente
        }
    }

    /// Les comptes décrivent uniquement le dernier contexte. Entre les
    /// contextes du même observer, seul le motif prioritaire est conservé.
    /// Aucune identité ni addition de lignes entre deux inventaires.
    fn motif(&self) -> Veto {
        let v = self.veto();
        self.precedent.map_or(v, |p| p.min(v))
    }

    pub(crate) fn terminer(self) -> (Faits, Option<Diagnostic>, Veto) {
        let motif = self.motif();
        let dernier = self.diagnostic();
        (self.faits, dernier, motif)
    }
}

impl<'r> Observateur<'r> for Suivi<'r> {
    fn commencer(&mut self, cible: Option<Id<'r>>) {
        if self.commence {
            self.precedent = Some(self.motif());
        }
        self.commence = true;
        // Chaque recherche réinitialise entièrement le périmètre, y compris
        // lorsqu'une même valeur numérique réapparaît au passage suivant.
        self.faits = Faits::default();
        self.cible = cible;
        self.pli = cible.map(Pli::nouveau);
    }

    fn lire(&mut self, liste: Liste<'_, 'r>) {
        let f = &mut self.faits;
        if !liste.disponible {
            f.manque = true;
            return;
        }
        let Some(hote) = liste.hote else {
            // Aucun pont nommé. Ne pas inventer une liste vide d'un pont.
            f.aucun_pont = true;
            return;
        };
        compter(&mut f.listes, &mut f.epuise);
        let source = match liste.protocole {
            Protocole::Pci => Source::Pci,
            Protocole::Racine => Source::Racine,
        };
        let cible = self.cible.is_some() && self.cible == liste.cible;
        for l in liste.lignes() {
            if !cible {
                compter(&mut f.hors_cible, &mut f.epuise);
            }
            if l.agent.is_none() {
                compter(&mut f.sans_agent, &mut f.epuise);
            } else if l.agent == liste.collecteur {
                compter(&mut f.collecteur, &mut f.epuise);
            }
            if l.controleur.is_none() {
                compter(&mut f.sans_controleur, &mut f.epuise);
            }
            if cible && matches!(liste.protocole, Protocole::Pci) && matches!(l.attribut, 1 | 2 | 4)
            {
                compter(&mut f.consultations, &mut f.epuise);
            }
        }
        if cible && let Some(pli) = self.pli.as_mut() {
            pli.liste(
                source,
                hote,
                liste
                    .lignes()
                    .map(|u| (u.agent, u.controleur, u.attribut, u.compte)),
            );
        }
    }
}
