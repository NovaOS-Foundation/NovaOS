// SPDX-License-Identifier: MIT
//! Observation AGT001 du 82574L Q35 avant transfert. Les étiquettes ne
//! sortent pas du démarrage. Aucun appel de protocole ou droit restitué.
//! Une image chargée reste une déclaration, sans mesure de provenance.
#[cfg(not(any(
    test,
    all(
        target_arch = "x86_64",
        target_os = "none",
        feature = "ethernet-oem-amont-ram"
    )
)))]
compile_error!("constat des agents réservé au laboratoire fermé Q35");

use crate::liaison::{
    agents::{Agent, Agents, MAX_AGENTS},
    dxe::ObservationDxe,
    ouvertures::{Ligne, MAX, Ouverts},
};
use novaos_vtd_multi::remise_plateforme::partage::cooperation::{Ouverture, verifier_relations};

// Dictionnaire v5, puis trois références au plus par sonde v6.
const FIN_OUV: usize = 3 + 2 * MAX + 2 * 4;
const FIN_AGT: usize = FIN_OUV + 3 * MAX_AGENTS;
const OBSERVATEUR: u32 = 1;
const PCI: u32 = 2;
const PONT: u32 = 3;
const PAR_ENFANT: u32 = 8;
const PAR_PILOTE: u32 = 16;
const NON_PRIS_EN_CHARGE: u64 = (1 << 63) | 3;

pub(crate) struct Constat {
    pub motif: &'static str,
    dxe: &'static str,
    ouvertures: &'static str,
    inventaire: &'static str,
    bus: u32,
    pilote: u32,
    enfant: u32,
    lignes: usize,
    autres: usize,
    inconnus: usize,
    liaisons: usize,
    commun: bool,
    image: u32,
    appareil: u32,
    image_bus: bool,
    image_pilote: bool,
}

impl Constat {
    pub(crate) fn tracer(&self, mut ligne: impl FnMut(core::fmt::Arguments<'_>)) {
        ligne(format_args!(
            "AGT bsp graphe dxe={} ouvertures={} inventaire={} bus={} pilote={} enfant={} lignes={} autres={} inconnus={} liaisons={} commun={}",
            self.dxe,
            self.ouvertures,
            self.inventaire,
            self.bus,
            self.pilote,
            self.enfant,
            self.lignes,
            self.autres,
            self.inconnus,
            self.liaisons,
            u8::from(self.commun)
        ));
        ligne(format_args!(
            "AGT bsp remise motif={} image={} appareil={} affectation={} image_bus={} image_pilote={} mesures=0 exhaustif=0 gel=0 fin=0 transfert=0 droit=aucun",
            self.motif,
            self.image,
            self.appareil,
            u8::from(self.appareil == PCI),
            u8::from(self.image_bus),
            u8::from(self.image_pilote)
        ));
    }
}

// Un échec de consultation est un résultat brut recevable, jamais une
// liaison. Le seul repli admis est LoadedImage sur l'agent lui-même si
// Driver Binding n'est pas pris en charge. Zéro peut aussi accompagner un
// retour EFI sans pointeur utilisable (étapes 1 et 4).
fn coherente(a: &Agent) -> bool {
    if a.direct > 1 || (a.direct == 1) != (a.statut == NON_PRIS_EN_CHARGE) {
        return false;
    }
    let vide = (a.parent, a.octets, a.code) == (0, 0, 0);
    if a.etape <= 3 {
        return a.direct == 0
            && vide
            && a.statut_image == u64::MAX
            && match a.etape {
                1 | 2 => {
                    (a.etape == 1 || a.statut == 0) && (a.binding, a.image, a.version) == (0, 0, 0)
                }
                3 => a.statut == 0 && (a.binding != a.agent || a.image == 0),
                _ => false,
            };
    }
    if a.direct == 1 {
        if (a.binding, a.version, a.code) != (0, 0, 0)
            || a.image != if a.etape == 4 { 0 } else { a.agent }
        {
            return false;
        }
    } else if a.statut != 0 || a.binding != a.agent || a.image == 0 {
        return false;
    }
    (a.etape == 4 || a.statut_image == 0)
        && match a.etape {
            4 | 5 => vide,
            6 => a.code == 0,
            // Le masque concerne Supported, Start, Stop. Aucun n'est invoqué.
            7 => a.direct == 0 && a.octets != 0 && a.code < 7,
            100 => {
                a.octets != 0
                    && a.parent != a.image
                    && (a.direct == 1 || (a.code == 7 && a.image != OBSERVATEUR))
            }
            _ => false,
        }
}

// Le budget porte sur les étiquettes distinctes. Les quatre listes
// originales, leurs comptes et leurs doublons sont contrôlés en amont.
// Vérifier ici les deux inclusions, sans recoder les identités.
fn inventaire<'a>(
    a: &'a Agents,
    ouvertures: bool,
    listes: [&[Ligne]; 4],
    images: &[u32],
) -> Result<&'a [Agent], &'static str> {
    match (a.etape, a.statut) {
        (100, 0) => {}
        (5..=7, u64::MAX) if a.nombre == 0 && a.lignes.iter().all(|l| *l == Agent::default()) => {
            return Err("indisponible");
        }
        _ => return Err("statut"),
    }
    if !ouvertures {
        return Err("ouvertures");
    }
    let n = usize::try_from(a.nombre).map_err(|_| "capacite")?;
    let (agents, reste) = a.lignes.split_at_checked(n).ok_or("capacite")?;
    if reste.iter().any(|l| *l != Agent::default()) {
        return Err("queue");
    }
    for (i, x) in agents.iter().enumerate() {
        if x.agent == 0
            || x.agent as usize > FIN_OUV
            || x.binding.max(x.image).max(x.parent) as usize > FIN_AGT
        {
            return Err("identite");
        }
        let avant = &agents[..i];
        if avant.iter().any(|y| y.agent == x.agent) {
            return Err("doublon");
        }
        if !coherente(x) {
            return Err("relation");
        }
        if x.etape == 100
            && avant.iter().any(|y| {
                y.etape == 100 && y.image == x.image && (y.parent, y.octets) != (x.parent, x.octets)
            })
        {
            return Err("contradiction");
        }
    }
    let cibles = || {
        listes
            .iter()
            .copied()
            .flatten()
            .map(|l| l.agent)
            .chain(images.iter().copied().filter(|&i| i != 0))
    };
    if cibles().any(|id| !agents.iter().any(|l| l.agent == id))
        || agents.iter().any(|x| !cibles().any(|id| id == x.agent))
    {
        return Err("cibles");
    }
    Ok(agents)
}

fn uniforme(ids: &[u32]) -> u32 {
    ids.first()
        .copied()
        .filter(|&id| ids.iter().all(|&x| x == id))
        .unwrap_or(0)
}

// L'enfant terminal n'est ni la NIC ni l'un de ses frères PCI. L'inventaire
// n'établit pas à lui seul l'absence d'autres relations sur d'autres protocoles.
fn terminal(pont: &[Ligne], pci: &[Ligne], bus: u32, pilote: u32) -> u32 {
    let mut enfants = pci.iter().filter(|x| x.attributs == PAR_ENFANT);
    let Some(x) = enfants.next() else {
        return 0;
    };
    if enfants.next().is_some()
        || x.agent != pilote
        || x.compte != 1
        || x.controleur == bus
        || pont
            .iter()
            .any(|y| y.attributs == PAR_ENFANT && x.controleur == y.controleur)
    {
        return 0;
    }
    x.controleur
}

pub(crate) fn examiner(d: &ObservationDxe, o: &Ouverts, a: &Agents) -> Constat {
    let (dxe, c, listes) = super::constat_ouvertures::reseau(d, o);
    let ouvre = matches!(c.motif, "ok" | "incomplet");
    let (image, appareil) = if ouvre {
        // Les deux queues vides sont imposées par le contrôle des ouvertures.
        let n = d.nombre as usize;
        (uniforme(&o.images[..n]), uniforme(&o.appareils[..n]))
    } else {
        (0, 0)
    };
    let (inventaire, agents) = match inventaire(a, ouvre, listes, &o.images) {
        Ok(v) => ("ok", v),
        Err(e) => (e, &[][..]),
    };
    let resolu = |id| agents.iter().find(|x| x.agent == id && x.etape == 100);
    let (bus, pilote) = (c.bus, c.utilisateur);
    let [_, _, pont, pci] = listes;
    let enfant = terminal(pont, pci, bus, pilote);
    // Projection des trois relations de la cible à la seconde borne. Ne
    // transmettre que les entrées effectivement présentes et leur compte.
    // Les consultations supplémentaires sont comptées et bloquent la remise.
    let mut lignes = [(
        Ouverture::Gestion {
            controleur: 0,
            agent: 0,
        },
        0,
    ); 3];
    let (mut n, mut autres, mut inconnus) = (0, 0, 0);
    for l in pont {
        if l.attributs == PAR_ENFANT && l.agent == bus && l.controleur == PCI {
            lignes[n] = (
                Ouverture::Enfant {
                    controleur: PONT.into(),
                    agent: l.agent.into(),
                    enfant: l.controleur.into(),
                },
                l.compte,
            );
            n += 1;
        } else if l.controleur == PCI
            || (enfant != 0 && l.controleur == enfant)
            || l.agent == pilote
        {
            // Le pont a d'autres enfants. Retenir les usages de cette
            // cible seulement, y compris les usages auxiliaires du pilote.
            autres += 1;
            inconnus += usize::from(resolu(l.agent).is_none());
        }
    }
    for l in pci {
        let lien = match l.attributs {
            PAR_PILOTE if l.agent == pilote => Ouverture::Gestion {
                controleur: l.controleur.into(),
                agent: l.agent.into(),
            },
            PAR_ENFANT if l.controleur == enfant => Ouverture::Enfant {
                controleur: PCI.into(),
                agent: l.agent.into(),
                enfant: l.controleur.into(),
            },
            _ => {
                autres += 1;
                inconnus += usize::from(resolu(l.agent).is_none());
                continue;
            }
        };
        // Au plus un BY_DRIVER et un BY_CHILD retenus par la validation
        // précédente, indépendamment de l'ordre des entrées.
        lignes[n] = (lien, l.compte);
        n += 1;
    }
    let mut liaisons = [(0, 0); 2];
    let mut k = 0;
    let mut lier = |agent| {
        let Some(x) = resolu(agent).filter(|x| x.direct == 0) else {
            return (u64::from(agent), 0);
        };
        let lien = (u64::from(x.binding), u64::from(x.image));
        liaisons[k] = lien;
        k += 1;
        lien
    };
    let b = lier(bus);
    let p = lier(pilote);
    // Appel systématique, même sans les deux preuves. Une étiquette nulle
    // désigne un fait absent. Aucun c::Agent mesuré n'est construit ici.
    let commun = verifier_relations(
        PONT.into(),
        PCI.into(),
        enfant.into(),
        b,
        p,
        &lignes[..n],
        &liaisons[..k],
    );
    let motif = if !matches!(dxe, "enfant" | "parent" | "inconnu") {
        "dxe"
    } else if !ouvre {
        "ouvertures"
    } else if inventaire != "ok" {
        "inventaire"
    } else if bus == 0 {
        "bus"
    } else if pilote == 0 {
        "pilote"
    } else if enfant == 0 {
        "enfant"
    } else if inconnus != 0 {
        "inconnus"
    } else if k != 2 {
        "liaisons"
    } else if autres != 0 {
        "autres"
    } else if !commun {
        "graphe"
    } else if appareil != PCI {
        "affectation"
    } else {
        // Même dans ce cas, les deux images n'ont pas de provenance
        // vérifiée. Le gel et la fin des usages restent inconnus.
        "provenance"
    };
    Constat {
        motif,
        dxe,
        ouvertures: c.motif,
        inventaire,
        bus,
        pilote,
        enfant,
        lignes: n,
        autres,
        inconnus,
        liaisons: k,
        commun,
        image,
        appareil,
        image_bus: image != 0 && b.1 == u64::from(image),
        image_pilote: image != 0 && p.1 == u64::from(image),
    }
}

#[cfg(test)]
mod tests_agents {
    use super::*;
    use crate::liaison::dxe::Gcd;

    fn pilote(agent: u32, image: u32) -> Agent {
        Agent {
            agent,
            binding: agent,
            image,
            version: 12,
            etape: 100,
            code: 7,
            octets: 16384,
            ..Default::default()
        }
    }

    fn image(agent: u32) -> Agent {
        Agent {
            agent,
            image: agent,
            direct: 1,
            statut: NON_PRIS_EN_CHARGE,
            etape: 100,
            octets: 16384,
            ..Default::default()
        }
    }

    fn ligne(agent: u32, controleur: u32, attributs: u32) -> Ligne {
        Ligne {
            agent,
            controleur,
            attributs,
            compte: 1,
        }
    }

    // Le seul cas géométriquement complet est également fermé. Les images
    // et les relations ici sont des données de test, sans contenu exécutable.
    fn temoin() -> (ObservationDxe, Ouverts, Agents) {
        let mut d = ObservationDxe {
            etape: 100,
            chemin: 1,
            racine: 1,
            devfn: 56,
            ident: 0x10d3_8086,
            classe: 0x0200_0001,
            bar0: 0x9000_0000,
            registre: 16,
            brut: 0x9000_0000,
            hote: 0x9000_0000,
            octets: 0x20000,
            granularite: 32,
            nombre: 1,
            ..Default::default()
        };
        d.gcd[0] = Gcd {
            base: d.hote,
            octets: d.octets,
            genre: 3,
            capacites: 1,
            image: 3,
            appareil: 1,
            ..Default::default()
        };
        let mut o = Ouverts {
            etape: 100,
            images: [8, 0, 0, 0],
            appareils: [2, 0, 0, 0],
            nombres: [3, 2, 3, 2],
            ..Default::default()
        };
        let (r, b, f, p, t) = (
            ligne(4, 3, 16),
            ligne(4, 2, 8),
            ligne(4, 7, 8),
            ligne(5, 2, 16),
            ligne(5, 6, 8),
        );
        o.lignes[..10].copy_from_slice(&[r, b, f, p, t, f, r, b, t, p]);
        let mut a = Agents {
            etape: 100,
            nombre: 3,
            ..Default::default()
        };
        a.lignes[..3].copy_from_slice(&[pilote(4, 8), pilote(5, 9), image(8)]);
        (d, o, a)
    }

    #[test]
    fn meme_graphe_aux_deux_bornes_sans_mesure_ni_autorite() {
        let (d, o, mut a) = temoin();
        a.lignes.swap(0, 2);
        let c = examiner(&d, &o, &a);
        let mut sorties = std::vec::Vec::new();
        c.tracer(|args| sorties.push(std::format!("{args}")));
        assert_eq!(
            sorties,
            [
                "AGT bsp graphe dxe=enfant ouvertures=ok inventaire=ok bus=4 pilote=5 enfant=6 lignes=3 autres=0 inconnus=0 liaisons=2 commun=1",
                "AGT bsp remise motif=provenance image=8 appareil=2 affectation=1 image_bus=1 image_pilote=0 mesures=0 exhaustif=0 gel=0 fin=0 transfert=0 droit=aucun"
            ]
        );
    }

    #[test]
    fn liaison_des_images_sur_la_totalite_du_bar() {
        let (mut d, mut o, mut a) = temoin();
        d.gcd[0].appareil = 2;
        o.appareils[0] = 3;
        let c = examiner(&d, &o, &a);
        assert!(c.commun && c.image_bus && !c.image_pilote);
        assert_eq!(c.motif, "affectation");
        d.nombre = 2;
        d.gcd[0].octets /= 2;
        d.gcd[1] = d.gcd[0];
        d.gcd[1].base += d.gcd[1].octets;
        d.gcd[1].appareil = 0;
        o.images[1] = 9;
        a.nombre = 4;
        a.lignes[3] = image(9);
        let c = examiner(&d, &o, &a);
        assert_eq!((c.image, c.appareil, c.motif), (0, 0, "affectation"));
        o.images[0] = 9;
        a.lignes[2] = image(9);
        a.lignes[3] = Agent::default();
        a.nombre = 3;
        let c = examiner(&d, &o, &a);
        assert!(c.image_pilote && !c.image_bus);
        d.gcd[1].base += 1;
        let c = examiner(&d, &o, &a);
        assert_eq!(
            (c.motif, c.dxe, c.ouvertures, c.commun),
            ("dxe", "trou", "dxe", false)
        );
    }

    #[test]
    fn tous_les_agents_et_seulement_eux_sans_troncature() {
        let (d, o, base) = temoin();
        let rejet = |motif: &str, a: Agents| {
            let c = examiner(&d, &o, &a);
            assert_eq!(c.inventaire, motif);
            assert_eq!(
                (c.motif, c.commun, c.lignes, c.liaisons),
                ("inventaire", false, 3, 0)
            );
        };
        for etape in 5..=7 {
            let mut a = Agents {
                etape,
                statut: u64::MAX,
                ..Default::default()
            };
            rejet("indisponible", a);
            a.nombre = 1;
            rejet("statut", a);
        }
        let mut a = base;
        a.nombre = 33;
        rejet("capacite", a);
        a.nombre = 2;
        rejet("queue", a);
        a.lignes[2] = Agent::default();
        rejet("cibles", a);
        a = base;
        a.lignes[2] = image(139);
        rejet("cibles", a);
        a.lignes[2] = image(140);
        rejet("identite", a);
        a.lignes[2] = a.lignes[0];
        rejet("doublon", a);
        a = base;
        a.lignes[2].parent = 235;
        rejet("contradiction", a);
        a.lignes[0].parent = 235;
        assert!(examiner(&d, &o, &a).commun);
        a.lignes[0].parent = 236;
        rejet("identite", a);
    }

    #[test]
    fn pilote_consulte_sans_liaison_valide() {
        let (d, o, mut a) = temoin();
        let direct = image(5);
        let p = pilote(5, 9);
        for l in [
            direct,
            Agent {
                etape: 1,
                agent: 5,
                statut: 1,
                statut_image: u64::MAX,
                ..Default::default()
            },
            Agent {
                etape: 2,
                agent: 5,
                statut_image: u64::MAX,
                ..Default::default()
            },
            Agent {
                etape: 3,
                binding: 4,
                code: 0,
                octets: 0,
                statut_image: u64::MAX,
                ..p
            },
            Agent {
                etape: 4,
                image: 0,
                octets: 0,
                statut_image: NON_PRIS_EN_CHARGE,
                ..direct
            },
            Agent {
                etape: 5,
                octets: 0,
                ..direct
            },
            Agent {
                etape: 6,
                octets: 0,
                ..direct
            },
            Agent {
                etape: 7,
                code: 6,
                ..p
            },
        ] {
            a.lignes[1] = l;
            let c = examiner(&d, &o, &a);
            assert_eq!(
                (c.motif, c.liaisons, c.commun),
                ("liaisons", 1, false),
                "{l:?}"
            );
        }
        for l in [
            Agent {
                direct: 2,
                ..direct
            },
            Agent {
                statut: 0,
                ..direct
            },
            Agent { code: 7, ..direct },
            Agent { binding: 9, ..p },
            Agent { image: 0, ..p },
            Agent { image: 1, ..p },
            Agent { code: 3, ..p },
            Agent { code: 8, ..p },
            Agent { parent: 9, ..p },
            Agent { octets: 0, ..p },
            Agent {
                statut_image: 1,
                ..p
            },
            Agent { etape: 7, ..p },
            Agent { etape: 8, ..p },
        ] {
            a.lignes[1] = l;
            let c = examiner(&d, &o, &a);
            assert_eq!((c.inventaire, c.commun), ("relation", false), "{l:?}");
        }
    }

    #[test]
    fn veto_commun_sur_images_confondues_et_alias_de_l_enfant() {
        let (d, o, mut a) = temoin();
        for image in [2, 3, 4, 6, 8] {
            a.lignes[1] = pilote(5, image);
            let c = examiner(&d, &o, &a);
            assert_eq!(
                (c.lignes, c.liaisons, c.commun, c.motif),
                (3, 2, false, "graphe")
            );
        }
        a.lignes[1] = pilote(5, 5);
        assert!(examiner(&d, &o, &a).commun);
    }

    #[test]
    fn enfant_terminal_absent_ou_confondu_avec_un_frere() {
        for remplacement in [
            ligne(4, 6, 8),
            ligne(5, 7, 8),
            ligne(5, 4, 8),
            ligne(5, 0, 2),
        ] {
            let (d, mut o, a) = temoin();
            o.lignes[4] = remplacement;
            o.lignes[8] = remplacement;
            let c = examiner(&d, &o, &a);
            assert_eq!(
                (c.motif, c.enfant, c.autres, c.commun),
                ("enfant", 0, 1, false)
            );
        }
        let (d, mut o, a) = temoin();
        o.lignes[8].compte = 2;
        let c = examiner(&d, &o, &a);
        assert_eq!(
            (c.motif, c.ouvertures, c.commun),
            ("ouvertures", "changement", false)
        );
        o.lignes[4].compte = 2;
        let c = examiner(&d, &o, &a);
        assert_eq!((c.motif, c.lignes, c.autres), ("enfant", 2, 1));
    }

    #[test]
    fn utilisateurs_supplementaires_et_observateur_dans_les_deux_protocoles() {
        let (d, o, mut a) = temoin();
        a.nombre = 4;
        a.lignes[3] = image(1);
        for (i, j) in [(2, 5), (4, 8)] {
            let mut listes = o;
            // Une ligne du pont visant la NIC, puis un usage PCI
            // supplémentaire sans perdre les deux usages de référence.
            if i == 2 {
                listes.lignes[i] = ligne(1, 2, 2);
                listes.lignes[j] = listes.lignes[i];
            } else {
                listes.nombres = [3, 3, 3, 3];
                listes.lignes.copy_within(5..10, 6);
                listes.lignes[5] = ligne(1, 0, 1);
                listes.lignes[11] = ligne(1, 0, 1);
                listes.lignes[11].compte += 1;
            }
            let c = examiner(&d, &listes, &a);
            assert_eq!(
                (c.motif, c.commun, c.autres, c.inconnus),
                ("autres", true, 1, 0)
            );
            let mut autre = a;
            autre.lignes[3] = Agent {
                agent: 1,
                etape: 1,
                statut: u64::MAX,
                statut_image: u64::MAX,
                ..Default::default()
            };
            let c = examiner(&d, &listes, &autre);
            assert_eq!(
                (c.motif, c.commun, c.autres, c.inconnus),
                ("inconnus", true, 1, 1)
            );
        }
    }

    #[test]
    fn aucune_substitution_entre_oem_stockage_et_82574l() {
        use super::super::{constat_dxe, constat_ouvertures};
        let (d, o, a) = temoin();
        assert_eq!(constat_dxe::examiner(&d), "fonction");
        assert_eq!(constat_ouvertures::examiner(&d, &o).motif, "dxe");
        let disque = ObservationDxe {
            devfn: 40,
            ident: 0x1001_1af4,
            classe: 0x0100_0000,
            bar0: 0xc001,
            index: 1,
            registre: 20,
            octets: 4096,
            ..d
        };
        assert_eq!(constat_dxe::examiner(&disque), "enfant");
        assert_eq!(constat_ouvertures::examiner(&disque, &o).motif, "ok");
        for autre in [
            disque,
            ObservationDxe {
                ident: 0x15fc_8086,
                ..d
            },
            ObservationDxe {
                ident: 0xe0a1_1969,
                ..d
            },
            ObservationDxe { devfn: 8, ..d },
            ObservationDxe {
                classe: 0x0100_0001,
                ..d
            },
            ObservationDxe {
                bar0: d.bar0 + 4096,
                ..d
            },
            ObservationDxe { index: 1, ..d },
            ObservationDxe { registre: 20, ..d },
            ObservationDxe { octets: 4096, ..d },
        ] {
            let c = examiner(&autre, &o, &a);
            assert_eq!(
                (c.motif, c.commun, c.lignes, c.liaisons),
                ("dxe", false, 0, 0)
            );
        }
    }

    #[test]
    fn piece_v6_intacte_ne_justifie_jamais_un_transfert() {
        use crate::liaison::{self, Carte, Demande, TAILLE};
        let carte = Carte {
            cle: 5,
            taille: 96,
            pas: 48,
            version: 1,
            empreinte: [3; 32],
        };
        let (d, o, a) = temoin();
        for famille in [1, 2] {
            let q = Demande {
                defi: [17; 16],
                generation: 95,
                famille,
                variante: 0,
                dxe: true,
                ouvertures: true,
                agents: true,
            };
            let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
            liaison::emettre(&mut p, &q, &carte);
            liaison::temoin(&mut t, &q, &carte);
            assert!(d.joindre(&mut p, &q));
            assert!(o.joindre(&mut p, &q));
            assert!(a.joindre(&mut p, &q));
            liaison::signaler(&mut t);
            let mut recu = liaison::verifier(&q, &p, &t).unwrap();
            let c = examiner(
                &recu.retirer_dxe().unwrap(),
                &recu.retirer_ouvertures().unwrap(),
                &recu.retirer_agents().unwrap(),
            );
            assert!(c.commun);
            assert_eq!(c.motif, "provenance");
            assert!(recu.retirer_agents().is_none());
        }
    }
    #[test]
    fn absence_de_pilote_et_utilisateur_inexplique_restent_visibles_ensemble() {
        let (mut d, mut o, mut a) = temoin();
        d.gcd[0].appareil = 0;
        o.appareils[0] = 0;
        // La NIC n'a aucun BY_DRIVER. Une consultation demeure visible.
        o.nombres = [3, 1, 3, 1];
        o.lignes[3] = ligne(5, 0, 1);
        o.lignes.copy_within(5..8, 4);
        o.lignes[7] = ligne(5, 0, 1);
        o.lignes[7].compte = 2;
        o.lignes[8..].fill(Ligne::default());
        a.lignes[1] = Agent {
            agent: 5,
            statut: NON_PRIS_EN_CHARGE,
            statut_image: NON_PRIS_EN_CHARGE,
            etape: 4,
            direct: 1,
            ..Default::default()
        };
        let c = examiner(&d, &o, &a);
        assert_eq!(
            (c.motif, c.dxe, c.ouvertures, c.inventaire),
            ("pilote", "inconnu", "incomplet", "ok")
        );
        assert_eq!(
            (c.bus, c.pilote, c.enfant, c.liaisons, c.lignes),
            (4, 0, 0, 1, 1)
        );
        assert_eq!(
            (c.autres, c.inconnus, c.appareil, c.commun),
            (1, 1, 0, false)
        );
        // Une seconde borne absente ne conserve aucune relation déduite.
        o.lignes[7] = Ligne::default();
        o.nombres[3] = 0;
        let c = examiner(&d, &o, &a);
        assert_eq!(
            (c.motif, c.ouvertures, c.lignes, c.liaisons, c.commun),
            ("ouvertures", "changement", 0, 0, false)
        );
    }

    #[test]
    fn aucun_choix_arbitraire_entre_deux_enfants_de_la_meme_fonction() {
        let (d, mut o, a) = temoin();
        o.nombres = [3, 3, 3, 3];
        o.lignes.copy_within(5..10, 6);
        for autre in [ligne(5, 10, 8), ligne(4, 10, 8)] {
            o.lignes[5] = autre;
            o.lignes[11] = autre;
            let c = examiner(&d, &o, &a);
            assert_eq!(
                (c.motif, c.enfant, c.autres, c.commun),
                ("enfant", 0, 2, false)
            );
            assert_eq!((c.inconnus, c.lignes, c.liaisons), (0, 2, 2));
        }
    }
}
