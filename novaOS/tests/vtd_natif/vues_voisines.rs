// SPDX-License-Identifier: MIT
// Géométries de test pour la seule projection Darwin de la voie froide.
// Aucun alias n'est posé. Les rappels mesurent la vérification des feuilles.
use super::*;
use remise_froide::relais_froid::vues::{
    Affectation, Demande, Mac, Observateur, Plans, Refus, RegistreVues,
};

const ETH: u64 = 0x8000_0000;
const STOCKAGE: u64 = 0x9000_0000;
const N: usize = 0x2_0000;
const VA: usize = crate::memory::IO_BASE as usize + 0x80_0000;
const VS: usize = crate::memory::IO_BASE as usize + 324 * 4096;
type Page = (usize, u64, usize);

#[test]
fn plans_ethernet_et_controle_des_feuilles() {
    // Translation fictive non nulle du seul calcul du pilote. Le veto de
    // plateforme en cas de translation reste exercé dans son propre chemin.
    let pa = 0xa000_0000;
    for (mac, pages, attendues) in [
        (
            Mac::Tgp,
            &[(0, pa, VA), (0x5000, pa + 0x5000, VA + 0x5000)][..],
            &[(ETH, pa, VA), (ETH + 0x5000, pa + 0x5000, VA + 0x5000)][..],
        ),
        (
            Mac::Alx,
            &[(0x1000, pa + 0x1000, VA + 0x1000)][..],
            &[(ETH + 0x1000, pa + 0x1000, VA + 0x1000)][..],
        ),
    ] {
        let mut vues = Vec::new();
        assert_eq!(
            mac.vue_cpu(ETH, pa, N, pages, |b, p, v| {
                vues.push((b, p, v));
                true
            }),
            Some(VA)
        );
        assert_eq!(vues, attendues);
        // Une seule feuille discordante suffit, sans consultation ultérieure.
        for i in 0..attendues.len() {
            vues.clear();
            assert!(
                mac.vue_cpu(ETH, pa, N, pages, |b, p, v| {
                    vues.push((b, p, v));
                    vues.len() <= i
                })
                .is_none()
            );
            assert_eq!(vues, attendues[..=i]);
        }
    }
}

#[test]
fn feuille_alx_seule_et_exacte() {
    // Le même prédicat de feuille doit être appelé par les deux vues.
    // Aucun témoin ALX ne réemploie le domaine du relais NVMe.
    let va = VA + 0x1000;
    let pa = ETH + 0x1000;
    let exacte = (1_u64 << 63) | pa | 0x1b;
    for (entree, accord) in [
        (exacte, true),
        (exacte | 0x60, true), // A/D
        (exacte ^ 0x1000, false),
        (exacte ^ 8, false),
        (exacte & !2, false),
        (exacte & !(1_u64 << 63), false),
    ] {
        crate::memory::feuilles(&[(va, entree)]);
        let controle = crate::memory::vue_io_exacte;
        let ancien = Mac::Alx.vue(ETH, N, &[(0x1000, va)], controle);
        let actuel = Mac::Alx.vue_cpu(ETH, ETH, N, &[(0x1000, pa, va)], |b, p, v| {
            assert_eq!(b, pa);
            controle(p, v)
        });
        assert_eq!(ancien, accord.then_some(VA));
        assert_eq!(actuel, ancien);
        assert_eq!(crate::memory::lectures(), 2);
    }
}

#[test]
fn ecart_tardif_avant_toute_verification_de_feuille() {
    // L'ancien contrôle avait déjà consulté la première page TGP quand
    // la seconde adresse virtuelle se révélait discordante.
    let mut anciennes = Vec::new();
    assert!(
        Mac::Tgp
            .vue(ETH, N, &[(0, VA), (0x5000, VA + 0x6000)], |b, v| {
                anciennes.push((b, v));
                true
            })
            .is_none()
    );
    assert_eq!(anciennes, [(ETH, VA)]);
    let t0 = (0, ETH, VA);
    let t5 = (0x5000, ETH + 0x5000, VA + 0x5000);
    let a1 = (0x1000, ETH + 0x1000, VA + 0x1000);
    let couper = |mac: Mac, bus, pa, pages: &[Page]| {
        assert!(
            mac.vue_cpu(bus, pa, N, pages, |_, _, _| panic!("feuille prématurée"))
                .is_none()
        );
    };
    for pages in [
        &[t0, (0x5000, ETH + 0x5000, VA + 0x6000)][..],
        &[t0, (0x5000, ETH + 0x6000, VA + 0x5000)],
        &[t0, (0x4000, ETH + 0x5000, VA + 0x5000)],
        &[t5, t0],
        &[t0, t0],
        &[t0],
        &[t0, a1, t5],
    ] {
        couper(Mac::Tgp, ETH, ETH, pages);
    }
    for pages in [&[][..], &[t0], &[t0, a1], &[a1, t5]] {
        couper(Mac::Alx, ETH, ETH, pages);
    }
    let haut = u64::MAX - (N as u64 - 1);
    couper(Mac::Tgp, haut, ETH, &[t0, t5]);
    for pa in [0, ETH + 1, haut] {
        couper(
            Mac::Tgp,
            ETH,
            pa,
            &[(0, pa, VA), (0x5000, pa + 0x5000, VA + 0x5000)],
        );
    }
    let haut = usize::MAX - (N - 1);
    couper(Mac::Alx, ETH, ETH, &[(0x1000, ETH + 0x1000, haut + 0x1000)]);
}

// BAR et fenêtres du relais de test. L'index de BAR PCI n'est pas
// l'index d'IRQ du voisin. La fonction 24 est ici exclusivement NVMe.
const TGP: Affectation = Affectation {
    fonction: (0, 8, 0x15fc_8086, 0x020000),
    index: 0,
    bus: ETH,
    physique: ETH,
    octets: N as u64,
    parent: (0x6a00_0000, 0x1a42_0000),
};
const NVME: Affectation = Affectation {
    fonction: (0, 24, 0x0001_1e0f, 0x010802),
    index: 0,
    bus: STOCKAGE,
    physique: STOCKAGE,
    octets: 0x4000,
    parent: (STOCKAGE, 0x4000),
};
const RESEAU: [Page; 2] = [(0, ETH, VA), (0x5000, ETH + 0x5000, VA + 0x5000)];
const PREFIXE: [Page; 2] = [(0, STOCKAGE, VS), (0x1000, STOCKAGE + 0x1000, VS + 0x1000)];

fn deplacer(mut a: Affectation, base: u64) -> Affectation {
    a.bus = base;
    a.physique = base;
    a.parent = (base, a.octets);
    a
}

#[test]
fn reservations_integrales_meme_hors_des_feuilles() {
    // Ces BAR de laboratoire sont naturellement alignés. Les suffixes ne
    // sont ni lus ni mappés. Une troisième fonction peut prétendre à une
    // seule page, contrairement à un déplacement non aligné du BAR NVMe.
    let tiers = Affectation {
        // Fonction fictive quelconque, sans prétendre au profil I219.
        fonction: (0, 16, 0x1234_abcd, 0xff0000),
        octets: 0x1000,
        ..TGP
    };
    let trou = deplacer(tiers, ETH + 0x1000);
    let derniere = deplacer(tiers, STOCKAGE + 0x3000);
    let suivante = deplacer(tiers, STOCKAGE + 0x4000);
    let niche = deplacer(NVME, ETH + 0x8000);
    // Chaque prétention est valide séparément. Aucune des pages
    // demandées ne se rencontrerait dans les trois cas de recouvrement.
    for a in [derniere, suivante, niche, trou] {
        assert!(RegistreVues::verifier(&[a], 48).is_ok());
    }
    for mut affectations in [
        [TGP, NVME, derniere],
        [TGP, niche, suivante],
        [TGP, NVME, trou],
    ] {
        for _ in 0..2 {
            assert_eq!(
                RegistreVues::verifier(&affectations, 48).err(),
                Some(Refus::ConflitPci)
            );
            affectations.reverse();
        }
    }
    // Adjacence de deux BAR complets puis d'une troisième réservation.
    let adjacent = deplacer(NVME, ETH + N as u64);
    let apres = deplacer(tiers, adjacent.bus + adjacent.octets);
    let r = RegistreVues::verifier(&[apres, TGP, adjacent], 48).unwrap();
    // Les VA du préfixe s'insèrent dans le trou de la vue TGP.
    let pages = [
        (0, adjacent.bus, VA + 0x1000),
        (0x1000, adjacent.bus + 0x1000, VA + 0x2000),
    ];
    let separer = |r: &RegistreVues, reseau: Affectation, stockage: Affectation| {
        r.separer(
            Demande {
                reservation: r.reservation(TGP.fonction, 0).unwrap(),
                attendu: reseau,
                base_cpu: VA,
                offsets: Mac::Tgp.pages(),
                pages: &RESEAU,
            },
            Demande {
                reservation: r.reservation(adjacent.fonction, 0).unwrap(),
                attendu: stockage,
                base_cpu: VA + 0x1000,
                offsets: &[0, 0x1000],
                pages: &pages,
            },
        )
    };
    assert_eq!(separer(&r, TGP, adjacent), Ok(()));
    let parent = Affectation {
        parent: (ETH, N as u64),
        ..TGP
    };
    assert_eq!(separer(&r, parent, adjacent), Err(Refus::Affectation));
    let ahci = Affectation {
        fonction: (0, 24, 0x2922_8086, 0x010601),
        index: 5,
        ..adjacent
    };
    assert!(r.reservation(ahci.fonction, ahci.index).is_none());
    // Un BAR AHCI ne vaut jamais celui d'un NVMe au même BDF.
    assert_eq!(separer(&r, TGP, ahci), Err(Refus::Identite));
}

#[test]
fn affectation_et_bornes_de_la_fenetre() {
    let hors = deplacer(NVME, 1 << 48);
    let dernier = deplacer(NVME, (1 << 48) - NVME.octets);
    assert!(RegistreVues::verifier(&[TGP, dernier], 48).is_ok());
    for (a, motif) in [
        (hors, Refus::Plage),
        (
            Affectation {
                parent: (STOCKAGE, 0x3000),
                ..NVME
            },
            Refus::Plage,
        ),
        (
            Affectation {
                parent: (STOCKAGE, u64::MAX - 4095),
                ..NVME
            },
            Refus::Plage,
        ),
        (
            Affectation {
                physique: STOCKAGE + 0x4000,
                ..NVME
            },
            Refus::Translation,
        ),
        (deplacer(NVME, STOCKAGE + 0x1000), Refus::Plage),
    ] {
        assert_eq!(
            RegistreVues::verifier(&[TGP, a], 48).err(),
            Some(motif),
            "{a:?}"
        );
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Ecart {
    Conforme,
    Absence,
    Parent,
    AutreFonction,
    Index,
    Provenance,
    Registre,
    PageEnTrop,
    PageManquante,
    Suffixe,
    Translation,
    Decalage,
    AliasVirtuel,
    ChangementVa,
    Feuille(usize),
    DescripteurTgp,
    Largeur,
    BaseStockage,
    PerteFeuille,
    DescripteurPa,
    DescripteurDroit,
    SansReference,
    Trou,
    RetourRoute,
    SendRetour,
}

// Le registre conserve les réservations. La sonde prête les plans et
// enregistre seulement ce que le consommateur lui demande de contrôler.
// Aucun titre MAC, de domaine ou de continuité ne vient de cette sonde.
struct Sonde<'a> {
    stockage: &'a Stockage,
    cas: Ecart,
    cible: usize,
    principal: RegistreVues,
    autre: RegistreVues,
    ethernet: Affectation,
    voisin: Affectation,
    releves: Cell<usize>,
    feuilles: Cell<[usize; 4]>,
}

impl Sonde<'_> {
    fn rang(&self) -> usize {
        match self.stockage.borne.get() {
            BorneStockage::Entree => 0,
            BorneStockage::Passage => 1,
            BorneStockage::Decision => 2,
            BorneStockage::Retour => 3,
        }
    }
}

impl Observateur for Sonde<'_> {
    fn relever(&self) -> Option<Plans<'_>> {
        use Ecart::*;
        let i = self.rang();
        assert_eq!(self.releves.get(), i, "borne omise ou répétée");
        self.releves.set(i + 1);
        let cas = if i == self.cible { self.cas } else { Conforme };
        if cas == Absence {
            return None;
        }
        let registre = if cas == Registre {
            &self.autre
        } else {
            &self.principal
        };
        let origine = if cas == Provenance {
            &self.autre
        } else {
            registre
        };
        let mut plans = Plans {
            registre,
            reseau: registre
                .reservation(self.ethernet.fonction, self.ethernet.index)
                .unwrap(),
            stockage: origine
                .reservation(self.voisin.fonction, self.voisin.index)
                .unwrap(),
            pages_reseau: &RESEAU,
            pages_stockage: &PREFIXE,
            base_reseau: VA,
            base_stockage: VS,
        };
        // Chaque écart porte sur une entrée empruntée, jamais sur
        // l'inventaire du domaine ou le compte attendu par son contrôle.
        const EXTRA: &[Page] = &[RESEAU[0], (0x1000, ETH + 0x1000, VA + 0x1000), RESEAU[1]];
        const FIN: &[Page] = &[PREFIXE[0], (0x3000, STOCKAGE + 0x3000, VS + 0x3000)];
        const PA: &[Page] = &[RESEAU[0], (0x5000, ETH + 0x6000, VA + 0x5000)];
        const OFFSET: &[Page] = &[RESEAU[0], (0x4000, ETH + 0x4000, VA + 0x4000)];
        const ALIAS: &[Page] = &[(0, ETH, VS - 0x4000), (0x5000, ETH + 0x5000, VS + 0x1000)];
        const AUTRE: &[Page] = &[(0, ETH, VA + 0x20000), (0x5000, ETH + 0x5000, VA + 0x25000)];
        match cas {
            BaseStockage => {
                plans.base_stockage = VS + 0x10000;
                plans.pages_stockage = &[
                    (0, STOCKAGE, VS + 0x10000),
                    (0x1000, STOCKAGE + 0x1000, VS + 0x11000),
                ];
            }
            PerteFeuille => crate::memory::retirer(VA + 0x5000),
            PageEnTrop => plans.pages_reseau = EXTRA,
            PageManquante => plans.pages_reseau = &RESEAU[..1],
            Suffixe => plans.pages_stockage = FIN,
            Translation => plans.pages_reseau = PA,
            Decalage => plans.pages_reseau = OFFSET,
            AliasVirtuel => {
                plans.base_reseau = VS - 0x4000;
                plans.pages_reseau = ALIAS;
            }
            ChangementVa => {
                plans.base_reseau = VA + 0x20000;
                plans.pages_reseau = AUTRE;
            }
            _ => {}
        }
        Some(plans)
    }

    fn correspond(&self, bus: u64, pa: u64, va: usize) -> bool {
        let i = self.rang();
        assert_eq!(self.releves.get(), i + 1);
        let mut compte = self.feuilles.get();
        let k = compte[i];
        let attendu = [
            (ETH, ETH, VA),
            (ETH + 0x5000, ETH + 0x5000, VA + 0x5000),
            (STOCKAGE, STOCKAGE, VS),
            (STOCKAGE + 0x1000, STOCKAGE + 0x1000, VS + 0x1000),
        ];
        assert_eq!((bus, pa, va), attendu[k]);
        compte[i] += 1;
        self.feuilles.set(compte);
        i != self.cible || self.cas != Ecart::Feuille(k)
    }
}

fn controler(cas: Ecart, cible: usize, attendu: Verdict<()>, nombre: usize) {
    let (serie, ecart) = match cas {
        Ecart::SansReference => (Cas::Conforme, EcartNvme::SansReference),
        Ecart::Trou => (Cas::Conforme, EcartNvme::Trou),
        Ecart::RetourRoute => (Cas::Conforme, EcartNvme::RetourRoute),
        Ecart::SendRetour => (Cas::SendRetour, EcartNvme::Conforme),
        _ => (Cas::Conforme, EcartNvme::Conforme),
    };
    let historique = serie != Cas::Conforme || ecart != EcartNvme::Conforme;
    let stockage = Stockage::detenu(ecart);
    let mut ethernet = TGP;
    let mut voisin = NVME;
    match cas {
        Ecart::Parent => ethernet.parent = (ETH, N as u64),
        Ecart::AutreFonction => ethernet.fonction.1 = 16,
        Ecart::Index => voisin.index = 5,
        _ => {}
    }
    let largeur = if cas == Ecart::Largeur { 52 } else { 48 };
    let construire = || RegistreVues::verifier(&[ethernet, voisin], largeur).unwrap();
    let sonde = Sonde {
        stockage: &stockage,
        cas,
        cible,
        principal: construire(),
        autre: construire(),
        ethernet,
        voisin,
        releves: Cell::new(0),
        feuilles: Cell::new([0; 4]),
    };
    // Table de test fixée indépendamment des propositions. Une feuille
    // étrangère ou en lecture seule doit être détectée même
    // si le rappel de contrôle de la sonde a accepté toutes les demandes.
    const ATTRIBUTS: u64 = (1u64 << 63) | 0x1b;
    let mut table = [
        (VA, ETH | ATTRIBUTS),
        (VA + 0x5000, (ETH + 0x5000) | ATTRIBUTS),
        (VS, STOCKAGE | ATTRIBUTS),
        (VS + 0x1000, (STOCKAGE + 0x1000) | ATTRIBUTS),
    ];
    match cas {
        Ecart::DescripteurTgp => table[1].1 = (ETH + 0x1000) | ATTRIBUTS,
        Ecart::DescripteurPa => table[3].1 = (STOCKAGE + 0x3000) | ATTRIBUTS,
        Ecart::DescripteurDroit => table[3].1 &= !2,
        _ => {}
    }
    crate::memory::feuilles(&table);
    let source = (ecart != EcartNvme::SansReference).then_some(&stockage as &dyn Superviseur);
    let (issue, e) = exercer_avec_vues(serie, ecart, source, Some(&stockage), &sonde);
    let releves = sonde.releves.get();
    let feuilles = sonde.feuilles.get();
    let descripteurs = crate::memory::lectures();
    let bornes = [e.preparations, e.confrontations, e.decisions, e.retours];
    let nom = ["Entree", "Passage", "Decision", "Retour"][cible];
    println!(
        "vues voisines cas={cas:?} cible={nom} releves={releves} feuilles={feuilles:?} descripteurs={descripteurs} bornes={bornes:?} issue={issue:?}"
    );
    assert_eq!(issue, attendu);
    assert_eq!(releves, cible + usize::from(!historique));
    let mut controles = [0; 4];
    controles[..cible].fill(4);
    controles[cible] = nombre;
    assert_eq!(feuilles, controles);
    let veto = usize::from(matches!(cas, Ecart::Feuille(_)));
    assert_eq!(descripteurs, controles.iter().sum::<usize>() - veto);
    let mut succes = [0; 4];
    succes[..cible + usize::from(attendu.is_ok())].fill(1);
    assert_eq!(bornes, succes);
    // Le relais contrôle aussi l'absence de pages, route et engagement
    // avant sa première étape, et l'intégrité de la projection ensuite.
    if e.preparations != 0 {
        verifier_nvme_apres_relais();
    }
}

#[test]
fn refus_avant_la_premiere_feuille() {
    use Ecart::*;
    for (cas, nom) in [
        (Largeur, "vues Plage"),
        (BaseStockage, "vues Pages"),
        (Parent, "vues Affectation"),
        (AutreFonction, "vues Identite"),
        (Index, "vues Indice"),
        (Provenance, "vues Provenance"),
        (PageEnTrop, "vues Pages"),
        (PageManquante, "vues Pages"),
        (Suffixe, "vues Pages"),
        (Translation, "vues Pages"),
        (Decalage, "vues Pages"),
        (AliasVirtuel, "vues ConflitVirtuel"),
    ] {
        controler(cas, 0, Err(nom), 0);
    }
}

#[test]
fn les_memes_vues_du_premier_controle_au_retour() {
    use Ecart::*;
    controler(Conforme, 3, Ok(()), 4);
    for borne in 0..4 {
        controler(Absence, borne, Err("vues absentes"), 0);
    }
    for k in 0..4 {
        let motif = if k < 2 {
            "feuille Ethernet discordante"
        } else {
            "feuille NVMe discordante"
        };
        controler(Feuille(k), 0, Err(motif), k + 1);
    }
    controler(DescripteurTgp, 0, Err("feuille Ethernet discordante"), 2);
    for cas in [DescripteurPa, DescripteurDroit] {
        controler(cas, 0, Err("feuille NVMe discordante"), 4);
    }
    controler(PerteFeuille, 3, Err("feuille Ethernet discordante"), 2);
    controler(Registre, 3, Err("registre remplace"), 0);
    controler(Provenance, 3, Err("vues Provenance"), 0);
    controler(ChangementVa, 3, Err("bases virtuelles remplacees"), 0);
    controler(Suffixe, 3, Err("vues Pages"), 0);
    controler(Feuille(3), 3, Err("feuille NVMe discordante"), 4);
}

#[test]
fn vetos_historiques_avant_les_vues() {
    use Ecart::*;
    controler(SansReference, 0, Err("reference NVMe absente"), 0);
    controler(Trou, 0, Err("detention NVMe discordante"), 0);
    controler(RetourRoute, 3, Err("detention NVMe discordante"), 0);
    controler(SendRetour, 3, Err("Child ou SEND indisponible"), 0);
}
