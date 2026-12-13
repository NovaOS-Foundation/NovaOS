// SPDX-License-Identifier: MIT
//! Rapprochement privé, sans accès BAR. Le titre positif reste celui de
//! l'arbre PI/GCD de la projection. Le message EFI ne fournit qu'un veto.
#![cfg_attr(test, allow(dead_code))]
#[cfg(not(test))]
use super::{Enfant, Epoque, Etat, PAGE, Protection, R, Ressources};
#[cfg(not(test))]
use crate::hardware::physical_dma::lecture;
use crate::liaison::EnfantEfi;

// Racine du test hôte dans l'assemblage. Réutiliser les vrais types de la
// remise et le format du programme EFI sans ouvrir la projection invitée.
#[cfg(test)]
extern crate alloc;
#[cfg(test)]
extern crate self as novaos_vtd_multi;
#[cfg(test)]
#[path = "../../boot/preparation-a8/parcours_natif_tests.rs"]
mod exercice;
#[cfg(test)]
pub(crate) use exercice::{
    CouvertureDeclaree, admission_a8, annexe_optique, hardware, heap, lecture, rapport, smp,
};
#[cfg(test)]
use exercice::{
    mmio::mac_passif::delegation::{Enfant, Epoque, Etat, Protection},
    rapport::apertures::Ressources,
};
#[cfg(test)]
#[path = "../efi_cooperation/liaison.rs"]
mod liaison;
#[cfg(test)]
const PAGE: u64 = 4096;
#[cfg(test)]
type R<T> = Result<T, &'static str>;
use core::{
    cell::Cell,
    sync::atomic::{AtomicUsize, Ordering},
};

// Une seule installation du bus au démarrage. Mesures monotones, sans
// verrou ni remise à zéro, jamais utilisées pour décider de l'éligibilité.
// L'observateur totalise ici les mots. Leur sélection reste celle du Port.
static POSES: AtomicUsize = AtomicUsize::new(0);
static LECTURES: AtomicUsize = AtomicUsize::new(0);
static RETRAITS: AtomicUsize = AtomicUsize::new(0);

pub(crate) fn poser() {
    POSES.fetch_add(1, Ordering::SeqCst);
}

pub(crate) fn mot_lu(_offset: usize) {
    LECTURES.fetch_add(1, Ordering::SeqCst);
}

pub(crate) fn retirer() {
    RETRAITS.fetch_add(1, Ordering::SeqCst);
}

pub(crate) fn acces() -> (usize, usize) {
    (
        POSES.load(Ordering::SeqCst),
        LECTURES.load(Ordering::SeqCst),
    )
}

pub(crate) fn retraits() -> usize {
    RETRAITS.load(Ordering::SeqCst)
}

#[derive(Default)]
pub(crate) struct Mesures {
    pub pages: Cell<u64>,
    pub protections: Cell<u8>,
    pub transfert: Cell<bool>,
}

// La vue indépendante des ressources est issue du bus du gestionnaire,
// jamais initialisée à partir des champs importés. En particulier, le BAR
// ne détermine ni la taille d'un tampon ni le nombre de lectures de mots.
pub(crate) fn rapprocher(
    e: &EnfantEfi,
    lancement: u64,
    etat: &Etat<'_>,
    ressources: Ressources<'_>,
    route: ((u64, u64), u64),
    mesures: &Mesures,
) -> R<()> {
    let a = etat.enfant;
    // Le défi a été contrôlé contre la demande séparée, à l'import.
    if e.usage != *b"ENFANT01" || lancement == 0 || e.generation != lancement {
        return Err("usage");
    }
    if e.producteur != etat.epoque.producteur || e.producteur == [0; 32] {
        return Err("producteur");
    }
    if e.epoque == 0 || e.epoque != etat.epoque.generation {
        return Err("epoque");
    }
    if e.racine != a.racine || route.0 != a.racine {
        return Err("parent");
    }
    if e.adresse.0 != a.adresse.0 {
        return Err("segment");
    }
    if e.adresse != a.adresse {
        return Err("fonction");
    }
    if e.ident != a.ident {
        return Err("identite");
    }
    if e.classe != a.classe {
        return Err("classe");
    }
    let (b, n) = a.bar;
    let fin = b.checked_add(n).ok_or("bar")?;
    if e.bar != a.bar || route.1 != n || n == 0 || (b | n) % PAGE != 0 {
        return Err("bar");
    }
    ressources.verifier_faits()?;
    if !ressources.pi_complet || ressources.interdits.len() % 16 != 0 {
        return Err("parent");
    }
    let f = (0..ressources.interdits.len() / 16)
        .filter_map(|i| ressources.fait(i))
        .find(|f| (f.base, f.taille) == a.racine)
        .ok_or("parent")?;
    if f.genre != 3 || f.titulaire != 4097 || f.attributs != 1 || f.capacites & 1 == 0 {
        return Err("droits");
    }
    // Vérifier chaque page, y compris les trous entre mots autorisés.
    // La carte finale est un veto d'alias, pas une délégation implicite.
    let mut suivant = b;
    for t in &e.plages {
        let limite = t.debut.checked_add(t.octets).ok_or("etendue")?;
        if t.debut != suivant || limite > fin || t.octets == 0 || t.octets % PAGE != 0 {
            return Err("etendue");
        }
        while suivant < limite {
            let z = suivant.checked_add(PAGE).ok_or("etendue")?;
            if suivant < f.base || f.base.checked_add(f.taille).is_none_or(|x| x < z) {
                return Err("parent");
            }
            if t.detenteur != u64::from(f.titulaire) {
                return Err("detenteur");
            }
            if t.attributs != f.attributs {
                return Err("attribut");
            }
            lecture::description_efi(etat.carte, etat.pas, suivant)?;
            mesures.pages.set((z - b) / PAGE);
            suivant = z;
        }
    }
    if suivant != fin {
        return Err("etendue");
    }
    // Le transfert commun contrôle à nouveau le parent, chaque page,
    // les intervalles concurrents et l'affectation par le registre.
    for &(x, taille) in etat.concurrents {
        let z = x.checked_add(taille).ok_or("concurrent")?;
        if taille == 0 || (x < fin && b < z) {
            return Err("concurrent");
        }
    }
    Ok(())
}

// Les événements de coopération et l'exclusion des autres agents sont
// distincts. Cette dernière porte seulement sur le graphe RAM isolé.
// Rien ici n'observe ME, SMM ni un autre agent d'une machine physique.
pub(crate) struct Garde<'a> {
    cible: Enfant,
    origine: Epoque,
    courante: Epoque,
    sortie: Option<u64>,
    fin_boot: bool,
    agents_exclus: bool,
    memoire: Option<(&'a [u8], usize)>,
    route_uc: Option<((u64, u64), u64)>,
    continu: &'a dyn Fn() -> bool,
    perdue: Cell<bool>,
}

impl<'a> Garde<'a> {
    pub(crate) fn ouvrir(
        etat: &Etat<'a>,
        route: ((u64, u64), u64),
        (sortie, fin_boot, agents_exclus): (Option<u64>, bool, bool),
        continu: &'a dyn Fn() -> bool,
    ) -> Self {
        Self {
            cible: etat.enfant,
            origine: etat.epoque,
            courante: etat.epoque,
            sortie,
            fin_boot,
            agents_exclus,
            memoire: Some((etat.carte, etat.pas)),
            route_uc: Some(route),
            continu,
            perdue: Cell::new(false),
        }
    }

    // Le scénario altère exclusivement la source avant la tentative de
    // transfert. Les contrôles et les compteurs ignorent son numéro.
    pub(crate) fn perturber(&mut self, variante: u8) {
        match variante {
            27 => self.courante.generation ^= 2,
            28 => self.sortie = None,
            29 => self.fin_boot = false,
            30 => self.agents_exclus = false,
            31 => self.memoire = None,
            32 => self.route_uc = None,
            _ => {}
        }
    }

    pub(crate) fn courant(&self) -> R<Epoque> {
        if self.perdue.get() || !(self.continu)() {
            self.perdue.set(true);
            return Err("continuite");
        }
        if self.courante != self.origine {
            self.perdue.set(true);
            return Err("epoque");
        }
        Ok(self.courante)
    }

    pub(crate) fn proteger(&self, condition: Protection, cible: Enfant) -> R<Epoque> {
        let e = self.courant()?;
        use Protection::*;
        let erreur = if cible != self.cible {
            "fonction"
        } else {
            match condition {
                SortieServices
                    if self.sortie.is_none() || self.sortie != u64::try_from(e.cle_efi).ok() =>
                {
                    "sortie"
                }
                FinProducteurBoot if !self.fin_boot => "boot",
                AgentsPersistantsExclus if !self.agents_exclus => "agents",
                MemoireContinue if self.memoire.is_none() => "memoire",
                RouteEtCacheExclusifs if self.route_uc != Some((cible.racine, cible.bar.1)) => {
                    "route"
                }
                SortieServices
                | FinProducteurBoot
                | AgentsPersistantsExclus
                | MemoireContinue
                | RouteEtCacheExclusifs => return Ok(e),
            }
        };
        self.perdue.set(true);
        Err(erreur)
    }

    // Ce précontrôle ne remplace jamais les revérifications de Lecture.
    pub(crate) fn avant_transfert(&self, t: &Etat<'_>, mesures: &Mesures) -> R<()> {
        if self.courant()? != t.epoque {
            return Err("epoque");
        }
        use Protection::*;
        for (i, p) in [
            SortieServices,
            FinProducteurBoot,
            AgentsPersistantsExclus,
            MemoireContinue,
            RouteEtCacheExclusifs,
        ]
        .into_iter()
        .enumerate()
        {
            self.proteger(p, t.enfant)?;
            if p == MemoireContinue && self.memoire != Some((t.carte, t.pas)) {
                return Err("memoire");
            }
            mesures
                .protections
                .set(mesures.protections.get() | (1 << i));
        }
        self.courant().map(|_| ())
    }
}

#[cfg(test)]
mod tests_gestion {
    use super::*;
    use liaison::{Carte, Demande};
    const RACINE: (u64, u64) = (0x6a00_0000, 0x1a42_0000);
    const BAR: (u64, u64) = (0x8000_0000, 0x20000);

    fn deux_familles(mut tester: impl FnMut(&EnfantEfi, &mut Etat<'_>, Ressources<'_>)) {
        let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes);
        let faits =
            [RACINE.0, RACINE.1, 0xc300000000026001, 1, 3 | (4097 << 32)].map(u64::to_le_bytes);
        let faits = faits.as_flattened();
        let r = Ressources {
            faits_pi: Some(faits),
            pci: &[],
            fixes: &[],
            plateforme: &[],
            interdits: &faits[..16],
            pi_complet: true,
            ecam_reserve: false,
            pont: None,
        };
        for (famille, ident, classe) in
            [(1, 0x15fc_8086, 0x0200_0020), (2, 0xe0a1_1969, 0x0200_0010)]
        {
            let d = Demande {
                defi: [17; 16],
                generation: 97,
                dxe: false,
                ouvertures: false,
                agents: false,
                famille,
                variante: 0,
            };
            let c = Carte {
                cle: 29,
                taille: 96,
                pas: 48,
                version: 1,
                empreinte: [7; 32],
            };
            let (mut p, mut t) = ([0; liaison::TAILLE], [0; liaison::TAILLE]);
            liaison::emettre(&mut p, &d, &c);
            liaison::temoin(&mut t, &d, &c);
            liaison::signaler(&mut t);
            let entree = liaison::verifier(&d, &p, &t).unwrap();
            let mut etat = Etat {
                epoque: Epoque {
                    boot: [44; 32],
                    generation: 1,
                    cle_efi: 40,
                    producteur: [3; 32],
                },
                carte: carte.as_flattened(),
                pas: 40,
                enfant: Enfant {
                    racine: RACINE,
                    bar: BAR,
                    adresse: (0, 0, 8),
                    ident,
                    classe,
                },
                concurrents: &[],
            };
            tester(entree.enfant(), &mut etat, r);
        }
    }

    #[test]
    fn gestionnaire_independant_du_message() {
        deux_familles(|efi, etat, mut r| {
            let route = (RACINE, BAR.1);
            let controle = |etat: &Etat<'_>, r| {
                let m = Mesures::default();
                let resultat = rapprocher(efi, 97, etat, r, route, &m);
                (resultat, m.pages.get())
            };
            assert_eq!(controle(etat, r), (Ok(()), 32));
            let original = etat.enfant;
            for (indice, motif) in ["segment", "fonction", "identite", "classe", "bar", "parent"]
                .into_iter()
                .enumerate()
            {
                let e = &mut etat.enfant;
                match indice {
                    0 => e.adresse.0 ^= 1,
                    1 => e.adresse.1 ^= 1,
                    2 => e.ident ^= 1 << 16,
                    3 => e.classe ^= 1,
                    4 => e.bar.1 -= PAGE,
                    _ => e.racine.1 += PAGE,
                }
                assert_eq!(controle(etat, r), (Err(motif), 0));
                etat.enfant = original;
            }
            etat.epoque.generation = 97;
            assert_eq!(controle(etat, r), (Err("epoque"), 0));
            etat.epoque.generation = 1;
            etat.concurrents = &[(BAR.0 + BAR.1 - PAGE, PAGE)];
            assert_eq!(controle(etat, r), (Err("concurrent"), 32));
            etat.concurrents = &[(BAR.0 + BAR.1, PAGE)];
            assert_eq!(controle(etat, r), (Ok(()), 32));
            r.faits_pi = None;
            assert_eq!(controle(etat, r), (Err("parent"), 0));
        });
    }

    #[test]
    fn aucune_troncature_sur_la_derniere_page() {
        deux_familles(|efi, etat, r| {
            let route = (RACINE, BAR.1);
            let controle = |e: &EnfantEfi| {
                let m = Mesures::default();
                let resultat = rapprocher(e, 97, etat, r, route, &m);
                (resultat, m.pages.get())
            };
            let mut autre = EnfantEfi {
                plages: efi.plages,
                ..*efi
            };
            autre.plages[1].detenteur |= 1 << 32;
            assert_eq!(controle(&autre), (Err("detenteur"), 31));
            autre.plages = efi.plages;
            autre.plages[1].attributs |= 1 << 63;
            assert_eq!(controle(&autre), (Err("attribut"), 31));
            autre.plages = efi.plages;
            autre.plages[1].octets = u64::MAX;
            assert_eq!(controle(&autre), (Err("etendue"), 31));
            autre.plages = efi.plages;
            autre.plages[0].octets -= PAGE;
            assert_eq!(controle(&autre), (Err("etendue"), 30));
            autre.plages = efi.plages;
            autre.producteur[31] ^= 1;
            assert_eq!(controle(&autre), (Err("producteur"), 0));
            assert_eq!(controle(efi), (Ok(()), 32));
        })
    }

    #[test]
    fn protections_distinctes_avant_transfert_et_perte_memorisee() {
        deux_familles(|_, etat, _| {
            let valide = Cell::new(true);
            let continu = || valide.get();
            let garde = || Garde::ouvrir(etat, (RACINE, BAR.1), (Some(40), true, true), &continu);
            for (injection, motif, masque) in [
                (27, "epoque", 0),
                (28, "sortie", 0),
                (29, "boot", 1),
                (30, "agents", 3),
                (31, "memoire", 7),
                (32, "route", 15),
            ] {
                let m = Mesures::default();
                let mut g = garde();
                g.perturber(injection);
                assert_eq!(g.avant_transfert(etat, &m), Err(motif));
                assert_eq!(m.protections.get(), masque);
                assert!(!m.transfert.get());
                assert!(g.courant().is_err());
            }
            let m = Mesures::default();
            let mut g = garde();
            g.sortie = Some(39);
            assert_eq!(g.avant_transfert(etat, &m), Err("sortie"));
            g.sortie = Some(40);
            assert!(g.courant().is_err());
            let g = garde();
            assert_eq!(g.avant_transfert(etat, &m), Ok(()));
            assert_eq!(m.protections.get(), 31);
            valide.set(false);
            assert_eq!(g.courant().err(), Some("continuite"));
            valide.set(true);
            assert_eq!(
                g.proteger(Protection::SortieServices, etat.enfant).err(),
                Some("continuite")
            );
        });
    }
}
