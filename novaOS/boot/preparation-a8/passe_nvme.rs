// SPDX-License-Identifier: MIT
//! Bus hôte synthétique. Le parcours et les retraits utilisent Observation.
//! Aucune donnée de l'archive R05 n'entre dans ce test.
use super::*;
use mmio::{ClePasse, PasseNvme, Traces};
use rapport::natives::Adresse;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) enum Essai {
    Conforme,
    SansStockage,
    Etrangere,
    Abandon,
    Tardif,
    Retrait,
    Incertain,
    Epuise,
    Veto,
    Absente,
    Manquante,
    Aval,
    Instable,
    Reentree,
}

const NVME: Adresse = (0, 0, 24);
const SUITE: Adresse = (0, 0, 32);

#[cfg(passe_double)]
fn deux_fois(passe: PasseNvme<'_>) {
    drop(passe);
    drop(passe);
}

#[cfg(passe_echappee)]
fn retenir(obs: &mmio::Observation<'_>, h: &mmio::Pont) {
    let mut slot = None;
    let _ = obs.recenser_nvme(h, NVME, |_, passe| slot = Some(passe));
    drop(slot);
}

pub(crate) struct Mesure {
    visites: (usize, usize, usize, usize),
    cible: Option<mmio::VisiteNvme>,
    lectures: usize,
    retraits: usize,
    presente: bool,
    doute: bool,
    refus: bool,
    veto: bool,
    retabli: bool,
    reprise: usize,
    rappels: usize,
}

impl Mesure {
    fn relever(t: &Traces, cible: Adresse, rappels: usize) -> Self {
        let (lectures, presente) =
            heap::M.with_borrow(|m| (m.space.lectures.len(), m.space.presente.is_some()));
        assert_eq!(lectures, t.retraits.get() + usize::from(presente));
        Self {
            visites: t.visites_nvme(),
            cible: t.visite_nvme(cible),
            lectures,
            retraits: t.retraits.get(),
            presente,
            doute: t.doute.get(),
            refus: t.refus_pci.get().is_some(),
            veto: t.veto_materiel().is_some(),
            retabli: false,
            reprise: 0,
            rappels,
        }
    }

    pub(crate) fn tracer(
        &self,
        cas: Essai,
        consommations: usize,
        emprunts: usize,
        bornes: [usize; 4],
        motif: &str,
    ) {
        let (p, a, i, e) = self.visites;
        let cible = self
            .cible
            .as_ref()
            .map_or_else(|| "Manque".to_owned(), |v| format!("{v:?}"));
        println!(
            "passe NVMe cas={cas:?} presents={p} absents={a} incertains={i} erreurs={e} cible={cible} lectures={} retraits={} presente={} doute={} refus={} veto={} retabli={} reprise={} rappels={} consommations={consommations} emprunts={emprunts} bornes={bornes:?} motif={motif}",
            self.lectures,
            self.retraits,
            self.presente,
            self.doute,
            self.refus,
            self.veto,
            self.retabli,
            self.reprise,
            self.rappels
        );
    }
}

// La fenêtre de page est commune aux tests. Restituer le bus antérieur
// avant que le banc de remise MAC n'emprunte à son tour la fenêtre.
struct Fenetre {
    _garde: std::sync::MutexGuard<'static, ()>,
    ancien: Bus,
}
impl Drop for Fenetre {
    fn drop(&mut self) {
        heap::M.with_borrow_mut(|m| std::mem::swap(&mut self.ancien, &mut m.space));
    }
}

// Les BAR du bus sont construits indépendamment du domaine de stockage.
// Le premier profil conserve le bus historique, y compris son pont aval.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Fabric {
    Historique,
    Stockage,
    Identite,
    Taille,
    MotHaut,
}

pub(crate) fn sur_stockage(
    cas: Essai,
    fabric: Fabric,
    verifier: impl FnOnce(&mmio::Observation<'_>, &mmio::Pont),
) {
    sur_bus(cas, fabric, |obs, h, _, _garde, _| verifier(&obs, &h));
}

fn sur_bus<T>(
    cas: Essai,
    fabric: Fabric,
    exercer: impl FnOnce(mmio::Observation<'_>, mmio::Pont, Adresse, Fenetre, u64) -> T,
) -> T {
    let stockage = fabric != Fabric::Historique;
    use Essai::*;
    let ecam = 0xc000_0000u64;
    let pci = ecam | 1;
    let mch = 0xfedc_0001;
    let mut fs = [
        fonction(0, 0x9a14_8086, 0x0600_0001),
        fonction(8, 0x15fc_8086, 0x0200_0020),
        fonction(16, 0x15fc_8086, 0x0200_0020),
        fonction(24, 0x0001_1e0f, 0x0108_0200),
    ];
    if stockage {
        assert_ne!(cas, Aval);
        let id = if fabric == Fabric::Identite { 0x0011_1b36 } else { 0x0010_1b36 };
        fs[3] = fonction(48, id, 0x0108_0200);
    }
    if cas == Aval {
        fs[2] = fonction(16, 0x1111_8086, 0x0604_0000);
        fs[2].pont = Some((1, 1));
        fs[3].bus = 1;
        fs[3].devfn = 0;
    }
    if cas == Incertain {
        fs[3].pcie = Some(rapport::ObservationPcie {
            etat: 2,
            commande: 0,
            type_port: 0,
            acs: None,
            disponibles: 0,
            actifs: 0,
        });
    }
    let mut bus = Bus {
        ecam,
        ..Default::default()
    };
    for f in &fs {
        let p = ecam + (u64::from(f.bus) << 20) + (u64::from(f.devfn) << 12);
        bus.mot(p, f.ident.into());
        bus.mot(p + 8, f.classe.into());
    }
    for (off, v) in [
        (0x40, 0xfeda1001),
        (0x48, mch),
        (0x60, pci),
        (0x68, 0xfeda0001),
        (0xe0, 0xf2006410 << 32),
        (0xb8, 0x60000001 << 32),
    ] {
        bus.mot(ecam + off, v);
    }
    bus.mot(ecam + (8 << 12) + 16, 0x8000_0000);
    let (page, enfant) = if cas == Aval {
        // Pont et fenêtre indépendants du registre du stockage.
        bus.secondaires.push(1);
        let port = ecam + (16 << 12);
        bus.mot(port + 8, 0x0604_0000 | (1 << 48));
        bus.mot(port + 24, 0x0001_0100);
        bus.mot(port + 32, 0x9000_9000 | (0xfff0 << 32));
        (ecam + (1 << 20), [0, 0, 1, 0, 1, 1, 16, 0])
    } else if stockage {
        (ecam + (48 << 12), [0, 0, 0, 48, 1, 1, 16, 0])
    } else {
        (ecam + (24 << 12), [0, 0, 0, 24, 1, 1, 16, 0])
    };
    let base_nvme = if stockage { 0xc0_0000_0000u64 } else { 0x9000_0000 };
    let taille = if fabric == Fabric::Taille { 0x2000 } else { 0x4000 };
    let mot = match fabric {
        Fabric::Historique => 0x9000_0000,
        Fabric::MotHaut => 0xc1_0000_0004,
        _ => 0xc0_0000_0004,
    };
    bus.mot(page + 16, mot);
    let mut origines = Vec::new();
    let mut plages = Vec::new();
    for (base, n, champs) in [
        (0x8000_0000u64, 0x2000_0000u64, [0, 0, 0, 0, 0, 4, 0, 0]),
        (0x8000_0000, 0x20000, [0, 0, 0, 8, 1, 1, 16, 0]),
        (base_nvme, taille, enfant),
    ]
    .into_iter()
    .chain(stockage.then_some((0xc0_0000_0000, 0x100000, [0, 0, 0, 0, 0, 4, 0, 0])))
    .chain((cas == Aval).then_some((0x9000_0000, 0x100000, [0, 0, 0, 16, 4, 4, 32, 0])))
    {
        for v in [base, base, n] {
            origines.extend(v.to_le_bytes());
        }
        origines.extend(champs);
        for v in [base, n] {
            plages.extend(v.to_le_bytes());
        }
    }
    let r = Registre::lire(&origines, &plages, &[], &fs).unwrap();
    let ressources = Ressources {
        faits_pi: Some(&[]),
        pci: &plages,
        fixes: &[],
        plateforme: &[],
        interdits: &[],
        pi_complet: false,
        ecam_reserve: false,
        pont: Some((pci, mch)),
    };
    let mut carte = [0u8; 40];
    carte[0] = 11;
    carte[8..16].copy_from_slice(&ecam.to_le_bytes());
    carte[24..32].copy_from_slice(&(0x1000_0000u64 / 4096).to_le_bytes());
    carte[32] = 1;
    carte[39] = 128;
    let mcfg = [hardware::acpi::Ecam {
        base: ecam,
        segment: 0,
        first_bus: 0,
        last_bus: 255,
    }];
    let traces = Traces::default();
    let obs = mmio::Observation {
        traces: &traces,
        carte: &carte,
        pas: 40,
        unites: &CouvertureDeclaree {
            unites: vec![],
            reservations: vec![],
        },
        ecam: &mcfg,
        ressources: Some(ressources),
        exclusions: &[],
        pairs: None,
        natif: Some(r),
        fonctions: &fs,
    };
    let cible = match cas {
        Aval => (0, 1, 0),
        Absente => SUITE,
        Manquante => (0, 0, 25), // sœur non visitée d'une fonction zéro monofonction
        _ if stockage => (0, 0, 48),
        _ => NVME,
    };
    match cas {
        Tardif => bus.mutation = Some((ecam + (255 << 12), ecam + 0x60, ecam)),
        Retrait if stockage => bus.retrait_cible = Some(ecam + (56 << 12)),
        Retrait => bus.retrait_cible = Some(ecam + (32 << 12)),
        Epuise => traces.epuiser_nvme(SUITE),
        Veto => traces.imposer_veto_nvme(),
        _ => {}
    }
    let fenetre = Fenetre {
        _garde: SERIE.lock().unwrap(),
        ancien: heap::M.with_borrow_mut(|m| std::mem::replace(&mut m.space, bus)),
    };
    let h = obs.pont(&fs).unwrap();
    exercer(obs, h, cible, fenetre, page)
}

pub(crate) fn soumettre(
    cas: Essai,
    consommer: impl FnOnce(ClePasse<'_>, PasseNvme<'_>),
) -> (Mesure, Result<(), &'static str>) {
    sur_bus(cas, Fabric::Historique, |obs, h, cible, garde, page| {
        historique(cas, obs, h, cible, garde, page, consommer)
    })
}

fn historique(
    cas: Essai,
    obs: mmio::Observation<'_>,
    h: mmio::Pont,
    cible: Adresse,
    garde: Fenetre,
    page: u64,
    consommer: impl FnOnce(ClePasse<'_>, PasseNvme<'_>),
) -> (Mesure, Result<(), &'static str>) {
    use Essai::*;
    let traces = obs.traces;
    let ecam = obs.ecam[0].base;
    let pci = ecam | 1;
    let mut fenetre = Some(garde);
    if cas == Instable {
        // Un inventaire de référence distinct, jamais réutilisé pour
        // constituer la passe. Un bit de commande diffère sur la copie.
        obs.recenser(&h).unwrap();
        heap::M.with_borrow_mut(|m| m.space.mot(page, 0x0001_1e0f | (0x400 << 32)));
    }
    let mut mesure = None;
    let resultat = obs.recenser_nvme(&h, cible, |cle, passe| {
        let m = Mesure::relever(traces, cible, 1);
        assert!(!m.presente && !m.refus && !m.veto && !m.doute);
        mesure = Some(m);
        if cas == Aval {
            assert_eq!(passe.ponts(), &[(0, 0, 16)]);
        }
        if cas == Reentree {
            assert!(passe.correspond(&cle));
            assert_eq!(
                obs.recenser(&h).err(),
                Some("reentree pendant la passe NVMe")
            );
            assert!(!passe.correspond(&cle));
            assert_eq!(traces.retraits.get(), mesure.as_ref().unwrap().retraits);
        }
        if cas == Etrangere {
            // Deux invocations distinctes, mêmes mots et même topologie.
            // Seule la première figure dans les compteurs du scénario.
            let autre = mmio::Observation {
                traces: &Traces::default(),
                ..obs
            };
            autre
                .recenser_nvme(&h, cible, |_, seconde| {
                    drop(fenetre.take());
                    consommer(cle, seconde);
                })
                .unwrap();
        } else if cas != Abandon {
            drop(fenetre.take());
            consommer(cle, passe);
        }
    });
    let mut m = mesure.unwrap_or_else(|| Mesure::relever(traces, cible, 0));
    if cas == Abandon {
        let suite = obs.recenser_nvme(&h, cible, |_, _| panic!("rappel déjà abandonné"));
        assert_eq!(suite, Err("passe NVMe consommee"));
        m.reprise = heap::M.with_borrow(|memoire| memoire.space.lectures.len() - m.lectures);
        assert_eq!(m.reprise, 0);
    }
    if cas == Tardif {
        assert_eq!(resultat, Err("decodeur PCI perime"));
        assert!(m.refus);
        heap::M.with_borrow_mut(|m| {
            assert!(m.space.mutation.is_none());
            m.space.mot(ecam + 0x60, pci);
        });
        let reprise = obs.recenser_nvme(&h, cible, |_, _| panic!("réhabilitation du relevé"));
        assert!(reprise.is_err());
        m.reprise = heap::M.with_borrow(|memoire| memoire.space.lectures.len() - m.lectures);
        assert_eq!(m.reprise, 0);
        assert_eq!(traces.visites_nvme(), m.visites);
        m.retabli = true;
    }
    (m, resultat)
}
