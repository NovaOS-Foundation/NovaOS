// SPDX-License-Identifier: MIT
//! Témoins indépendants du banc Q35. Inventaires UEFI OpenProtocolInformation
//! avant et après les consultations du pont et de l'enfant. Aucune durée
//! intermédiaire, identité Driver Binding, exclusivité ou autorité déduite.
#[cfg(not(any(
    test,
    all(
        target_arch = "x86_64",
        target_os = "none",
        feature = "ethernet-oem-amont-ram"
    )
)))]
compile_error!("constat des ouvertures réservé au laboratoire fermé Q35");

use crate::liaison::{
    dxe::ObservationDxe,
    ouvertures::{Ligne, MAX, Ouverts},
};

// Dictionnaire interne du même relevé. Après les trois identités réservées,
// deux références par ligne et deux par segment GCD constituent le maximum.
const OBSERVATEUR: u32 = 1;
const PCI: u32 = 2;
const PONT: u32 = 3;
const DERNIER: usize = 3 + 2 * MAX + 2 * 4;

// r-efi 6.0.0, system.rs, OPEN_PROTOCOL_*.
const PAR_HANDLE: u32 = 1;
const PAR_ENFANT: u32 = 8;
const PAR_PILOTE: u32 = 16;
const EXCLUSIF: u32 = 32;
const PILOTE_EXCLUSIF: u32 = PAR_PILOTE | EXCLUSIF;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub(crate) struct Constat {
    pub motif: &'static str,
    pub bus: u32,
    pub utilisateur: u32,
    pub image: &'static str,
    pub appareil: &'static str,
    // Pont, PCI, pont, PCI. La seconde somme isole l'agent PE connu.
    pub comptes: [u64; 4],
    pub observateur: [u64; 4],
    // Variations compatibles avec une consultation par protocole.
    pub delta: [u64; 2],
}

impl Constat {
    fn vide(motif: &'static str) -> Self {
        Self {
            motif,
            bus: 0,
            utilisateur: 0,
            image: "inconnu",
            appareil: "inconnu",
            comptes: [0; 4],
            observateur: [0; 4],
            delta: [0; 2],
        }
    }

    fn relation(&self, ids: &[u32]) -> &'static str {
        let Some(&id) = ids.first() else {
            return "inconnu";
        };
        if ids.iter().any(|&v| v != id) {
            return "multiples";
        }
        match id {
            0 => "absent",
            OBSERVATEUR => "observateur",
            PCI => "enfant",
            PONT => "pont",
            _ if id == self.bus => "bus",
            _ if id == self.utilisateur => "utilisateur",
            _ => "autre",
        }
    }
}

// Projection grossière v4, bien distincte de l'égalité d'agents.
fn role(id: u32) -> u64 {
    match id {
        0 => 0,
        PCI => 1,
        PONT => 2,
        _ => 3,
    }
}

fn meme_cle(a: &Ligne, b: &Ligne) -> bool {
    a.agent == b.agent && a.controleur == b.controleur && a.attributs == b.attributs
}

fn controler(liste: &[Ligne], source: u32) -> Result<(u64, u64), &'static str> {
    let (mut tous, mut observateur) = (0u64, 0u64);
    for (i, l) in liste.iter().enumerate() {
        let a = l.agent;
        let c = l.controleur;
        if a == 0 || a.max(c) as usize > DERNIER {
            return Err("identite");
        }
        if l.compte == 0 {
            return Err("compte");
        }
        match l.attributs {
            PAR_HANDLE | 2 | 4 => {} // BY_HANDLE_PROTOCOL, GET_PROTOCOL, TEST_PROTOCOL
            EXCLUSIF => return Err("exclusif"),
            PILOTE_EXCLUSIF => return Err("pilote-exclusif"),
            PAR_PILOTE if a > PONT && c == source => {}
            // Garder les enfants frères, sans les confondre avec la cible.
            PAR_ENFANT if a > PONT && a != c && (c > PONT || (source == PONT && c == PCI)) => {}
            PAR_ENFANT | PAR_PILOTE => return Err("controleur"),
            _ => return Err("attribut"),
        }
        if liste[..i].iter().any(|p| meme_cle(p, l)) {
            return Err("doublon");
        }
        // Au plus MAX comptes de 32 bits, calcul en 64 bits.
        tous += u64::from(l.compte);
        if a == OBSERVATEUR {
            observateur += u64::from(l.compte);
        }
    }
    Ok((tous, observateur))
}

fn variation(avant: &[Ligne], apres: &[Ligne]) -> Result<u64, &'static str> {
    // L'ordre du tableau ne fait pas partie de la clé. Une somme inchangée
    // ne suffit pas en cas de substitution ou d'ouverture disparue.
    if avant.iter().any(|a| !apres.iter().any(|p| meme_cle(a, p))) {
        return Err("changement");
    }
    let mut hausse = 0;
    for p in apres {
        let ancien = avant
            .iter()
            .find(|a| meme_cle(a, p))
            .map_or(0, |a| a.compte);
        if p.compte != ancien {
            // Le PE fait un HandleProtocol par interface. L'agent consigné
            // peut être le cœur DXE. Le delta ne l'identifie pas.
            if hausse != 0
                || p.attributs != PAR_HANDLE
                || p.controleur != 0
                || p.compte.checked_sub(ancien) != Some(1)
            {
                return Err("changement");
            }
            hausse = 1;
        }
    }
    Ok(hausse)
}

fn candidat(liste: &[Ligne], attributs: u32, controleur: u32) -> Result<Option<u32>, &'static str> {
    let mut agent = None;
    for l in liste {
        if (l.attributs, l.controleur) == (attributs, controleur) {
            if agent.is_some() || l.compte != 1 {
                return Err("ambigu");
            }
            agent = Some(l.agent);
        }
    }
    Ok(agent)
}

type Listes<'a> = [&'a [Ligne]; 4];

fn relever<'a>(
    d: &ObservationDxe,
    o: &'a Ouverts,
    dxe: &str,
) -> Result<(Constat, Listes<'a>), &'static str> {
    match (o.etape, o.statut) {
        (100, 0) => {}
        (1..=7, 1..)
            if o.nombres == [0; 4]
                && o.images == [0; 4]
                && o.appareils == [0; 4]
                && o.lignes.iter().all(|l| *l == Ligne::default()) =>
        {
            return Err("indisponible");
        }
        _ => return Err("statut"),
    }
    if !matches!(dxe, "enfant" | "parent" | "inconnu") {
        return Err("dxe");
    }
    let mut listes: Listes<'_> = [&[]; 4];
    let mut reste = &o.lignes[..];
    for (liste, &n) in listes.iter_mut().zip(&o.nombres) {
        let n = usize::try_from(n).map_err(|_| "capacite")?;
        (*liste, reste) = reste.split_at_checked(n).ok_or("capacite")?;
    }
    // Le contrôle DXE exige entre un et quatre segments continus.
    let n = usize::try_from(d.nombre).map_err(|_| "dxe")?;
    let (images, fin_images) = o.images.split_at_checked(n).ok_or("dxe")?;
    let (appareils, fin_appareils) = o.appareils.split_at_checked(n).ok_or("dxe")?;
    if reste.iter().any(|l| *l != Ligne::default())
        || fin_images.iter().chain(fin_appareils).any(|&id| id != 0)
    {
        return Err("queue");
    }
    for ((&i, &a), g) in images.iter().zip(appareils).zip(&d.gcd) {
        if i.max(a) as usize > DERNIER {
            return Err("identite");
        }
        if (role(i), role(a)) != (g.image, g.appareil) {
            return Err("role");
        }
    }

    let mut c = Constat::vide("incomplet");
    for (i, liste) in listes.iter().enumerate() {
        let source = if i % 2 == 0 { PONT } else { PCI };
        (c.comptes[i], c.observateur[i]) = controler(liste, source)?;
    }
    let [pont, pci, pont_apres, pci_apres] = listes;
    c.delta = [variation(pont, pont_apres)?, variation(pci, pci_apres)?];

    // Les relations ciblées concordent aux deux bornes. La continuité entre
    // elles est inconnue. BY_CHILD seul n'établit pas la gestion du pont.
    let pilote = candidat(pont, PAR_PILOTE, PONT)?;
    let enfant = candidat(pont, PAR_ENFANT, PCI)?;
    if let (Some(a), Some(b)) = (pilote, enfant) {
        if a != b {
            return Err("ambigu");
        }
        c.bus = a;
    }
    c.utilisateur = candidat(pci, PAR_PILOTE, PCI)?.unwrap_or(0);
    if c.bus != 0 && c.utilisateur != 0 {
        if c.bus == c.utilisateur {
            return Err("ambigu");
        }
        c.motif = "ok";
    }
    c.image = c.relation(images);
    c.appareil = c.relation(appareils);
    Ok((c, listes))
}

pub(crate) fn examiner(d: &ObservationDxe, o: &Ouverts) -> Constat {
    relever(d, o, super::constat_dxe::examiner(d))
        .map(|(c, _)| c)
        .unwrap_or_else(Constat::vide)
}

// Rendre les quatre vues empruntées à l'examen du graphe seulement après
// validation du BAR0 82574L, des relations et des variations par clé.
pub(super) fn reseau<'a>(
    d: &ObservationDxe,
    o: &'a Ouverts,
) -> (&'static str, Constat, Listes<'a>) {
    let dxe = super::constat_dxe::reseau(d);
    match relever(d, o, dxe) {
        Ok((c, v)) => (dxe, c, v),
        Err(m) => (dxe, Constat::vide(m), [&[]; 4]),
    }
}

#[cfg(test)]
mod tests_ouvertures {
    use super::*;
    use crate::liaison::dxe::Gcd;

    // Identités fictives d'un seul inventaire. Pas de handle réutilisable.
    fn temoin() -> (ObservationDxe, Ouverts) {
        let mut d = ObservationDxe {
            etape: 100,
            chemin: 1,
            racine: 1,
            devfn: 40,
            ident: 0x1001_1af4,
            classe: 0x0100_0000,
            bar0: 0xc001,
            index: 1,
            registre: 20,
            brut: 0x9000_0000,
            hote: 0x9000_0000,
            octets: 4096,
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
            ..Default::default()
        };
        let mut o = Ouverts {
            etape: 100,
            images: [4, 0, 0, 0],
            nombres: [3, 2, 3, 2],
            ..Default::default()
        };
        // Le même pont a deux enfants. L'ordre des lignes varie, la
        // consultation PCI s'ajoute à la ligne d'un autre agent que le PE.
        o.lignes[..10].copy_from_slice(&[
            ligne(4, 3, 16, 1),
            ligne(4, 2, 8, 1),
            ligne(4, 5, 8, 1),
            ligne(6, 2, 16, 1),
            ligne(7, 0, 1, 3),
            ligne(4, 2, 8, 1),
            ligne(4, 5, 8, 1),
            ligne(4, 3, 16, 1),
            ligne(7, 0, 1, 4),
            ligne(6, 2, 16, 1),
        ]);
        (d, o)
    }

    fn ligne(agent: u32, controleur: u32, attributs: u32, compte: u32) -> Ligne {
        Ligne {
            agent,
            controleur,
            attributs,
            compte,
        }
    }

    #[track_caller]
    fn refus(motif: &'static str, modifier: impl FnOnce(&mut ObservationDxe, &mut Ouverts)) {
        let (mut d, mut o) = temoin();
        modifier(&mut d, &mut o);
        assert_eq!(examiner(&d, &o), Constat::vide(motif));
    }

    #[test]
    fn agent_commun_au_pont_et_a_son_enfant_distinct_de_l_utilisateur() {
        let (d, o) = temoin();
        assert_eq!(
            examiner(&d, &o),
            Constat {
                motif: "ok",
                bus: 4,
                utilisateur: 6,
                image: "bus",
                appareil: "absent",
                comptes: [3, 4, 3, 5],
                observateur: [0; 4],
                delta: [0, 1]
            }
        );
    }

    #[test]
    fn consultation_sans_attribution_automatique_et_sans_dependance_a_l_ordre() {
        let (d, mut o) = temoin();
        o.lignes[2] = ligne(1, 0, 1, 1);
        o.lignes[6] = ligne(1, 0, 1, 2);
        let c = examiner(&d, &o);
        assert_eq!(
            (c.motif, c.observateur, c.delta),
            ("ok", [1, 0, 2, 0], [1, 1])
        );
        o.lignes[3] = ligne(1, 2, 2, 2);
        o.lignes[9] = o.lignes[3];
        let c = examiner(&d, &o);
        assert_eq!(
            (c.motif, c.bus, c.utilisateur, c.observateur),
            ("incomplet", 4, 0, [1, 2, 2, 2])
        );
        o.nombres = [0, 0, 1, 0];
        o.lignes.fill(Ligne::default());
        o.lignes[0] = ligne(7, 0, 1, 1);
        let c = examiner(&d, &o);
        assert_eq!(
            (c.motif, c.delta, c.observateur),
            ("incomplet", [1, 0], [0; 4])
        );
    }

    #[test]
    fn relations_partielles_et_listes_vides() {
        for (i, j) in [(0, 7), (1, 5)] {
            let (d, mut o) = temoin();
            o.lignes[i] = ligne(1, 0, 4, 2);
            o.lignes[j] = o.lignes[i];
            let c = examiner(&d, &o);
            assert_eq!(
                (c.motif, c.bus, c.utilisateur, c.image),
                ("incomplet", 0, 6, "autre")
            );
            o.lignes[3].agent = 4;
            o.lignes[9].agent = 4;
            let c = examiner(&d, &o);
            assert_eq!(
                (c.motif, c.bus, c.utilisateur, c.image),
                ("incomplet", 0, 4, "utilisateur")
            );
        }
        let (d, mut o) = temoin();
        o.nombres = [0; 4];
        o.lignes.fill(Ligne::default());
        let c = examiner(&d, &o);
        assert_eq!(
            (c.motif, c.bus, c.utilisateur, c.comptes),
            ("incomplet", 0, 0, [0; 4])
        );
    }

    #[test]
    fn images_et_appareils_sur_tous_les_segments() {
        let (mut d, mut o) = temoin();
        d.nombre = 2;
        d.gcd[0].octets = 2048;
        d.gcd[0].appareil = 1;
        d.gcd[1] = d.gcd[0];
        d.gcd[1].base += 2048;
        o.images[1] = 4;
        o.appareils[..2].fill(2);
        for (id, nom) in [
            (4, "bus"),
            (6, "utilisateur"),
            (1, "observateur"),
            (139, "autre"),
        ] {
            o.images[..2].fill(id);
            let c = examiner(&d, &o);
            assert_eq!((c.image, c.appareil), (nom, "enfant"));
        }
        o.images[1] = 4;
        let c = examiner(&d, &o);
        assert_eq!((c.motif, c.image), ("ok", "multiples"));
        o.appareils[1] = 0;
        assert_eq!(examiner(&d, &o), Constat::vide("role"));
        d.gcd[1].appareil = 0;
        assert_eq!(examiner(&d, &o).appareil, "multiples");
        d.gcd[0].appareil = 2;
        o.appareils[0] = 3;
        assert_eq!(examiner(&d, &o).appareil, "multiples");
        d.gcd[1].appareil = 2;
        o.appareils[1] = 3;
        assert_eq!(examiner(&d, &o).appareil, "pont");
    }

    #[test]
    fn refus_structurels_et_perimetre_du_constat_dxe() {
        refus("dxe", |d, _| d.devfn ^= 1);
        refus("dxe", |d, _| d.nombre = u64::MAX);
        refus("capacite", |_, o| o.nombres = [64, 0, 0, 1]);
        refus("capacite", |_, o| o.nombres[1] = u32::MAX);
        refus("queue", |_, o| o.lignes[MAX - 1].compte = 1);
        refus("queue", |_, o| o.images[1] = 4);
        refus("queue", |_, o| o.appareils[3] = 4);
        refus("role", |_, o| o.images[0] = 2);
        refus("role", |_, o| o.appareils[0] = 1);
        refus("identite", |_, o| o.images[0] = 140);
        refus("identite", |_, o| o.appareils[0] = u32::MAX);
        refus("identite", |_, o| o.lignes[0].agent = 0);
        refus("identite", |_, o| o.lignes[1].agent = 140);
        refus("identite", |_, o| o.lignes[8].controleur = u32::MAX);
    }

    #[test]
    fn indisponibilite_sans_prefixe_trompeur() {
        let (d, _) = temoin();
        for etape in 1..=7 {
            let mut o = Ouverts {
                etape,
                statut: u64::MAX,
                ..Default::default()
            };
            assert_eq!(examiner(&d, &o), Constat::vide("indisponible"));
            o.nombres[0] = 1;
            assert_eq!(examiner(&d, &o), Constat::vide("statut"));
            o.nombres[0] = 0;
            o.statut = 0;
            assert_eq!(examiner(&d, &o), Constat::vide("statut"));
        }
        refus("statut", |_, o| o.statut = 1);
        refus("statut", |_, o| o.etape = 8);
        refus("statut", |_, o| {
            o.etape = 6;
            o.statut = 1;
        });
    }

    #[test]
    fn multiplicite_et_portee_des_attributs() {
        refus("compte", |_, o| o.lignes[9].compte = 0);
        for attr in [0, 3, 5, 6, 9, 24, 33, 40, 49, u32::MAX] {
            refus("attribut", |_, o| o.lignes[0].attributs = attr);
        }
        refus("exclusif", |_, o| o.lignes[0].attributs = 32);
        refus("pilote-exclusif", |_, o| o.lignes[0].attributs = 48);
        refus("controleur", |_, o| o.lignes[0].controleur = PCI);
        refus("controleur", |_, o| o.lignes[1].controleur = PONT);
        refus("controleur", |_, o| o.lignes[2].controleur = 4);
        refus("controleur", |_, o| o.lignes[3].agent = 1);
        refus("controleur", |_, o| o.lignes[3].attributs = PAR_ENFANT);
        refus("doublon", |_, o| o.lignes[2] = o.lignes[1]);
        refus("doublon", |_, o| o.lignes[8] = o.lignes[9]);
        for (i, j) in [(0, 7), (1, 5), (3, 9)] {
            refus("ambigu", |_, o| {
                o.lignes[i].compte = 2;
                o.lignes[j].compte = 2;
            });
        }
        for l in [ligne(8, 3, 16, 1), ligne(8, 2, 8, 1)] {
            refus("ambigu", |_, o| {
                o.lignes[2] = l;
                o.lignes[6] = l;
            });
        }
        refus("ambigu", |_, o| {
            o.lignes[1].agent = 8;
            o.lignes[5].agent = 8;
        });
        refus("ambigu", |_, o| {
            o.lignes[3].agent = 4;
            o.lignes[9].agent = 4;
        });
    }

    #[test]
    fn substitutions_a_total_constant_et_hausses_non_justifiees() {
        refus("changement", |_, o| o.lignes[9].agent = 8);
        refus("changement", |_, o| o.lignes[7].compte = 2);
        refus("changement", |_, o| o.lignes[8].compte = 2);
        refus("changement", |_, o| o.lignes[8].compte = 5);
        refus("changement", |_, o| {
            o.lignes[4].controleur = 2;
            o.lignes[8].controleur = 2;
        });
        refus("changement", |_, o| {
            o.lignes[3] = ligne(8, 0, 1, 1);
            o.lignes[9] = ligne(8, 0, 1, 2);
        });
    }

    #[test]
    fn capacite_allouee_et_somme_large() {
        let (d, mut o) = temoin();
        o.nombres = [32, 0, 32, 0];
        for i in 0..32 {
            o.lignes[i] = ligne(1, i as u32, 2, u32::MAX);
            o.lignes[i + 32] = o.lignes[i];
        }
        let c = examiner(&d, &o);
        let n = 32 * u64::from(u32::MAX);
        assert_eq!(
            (c.motif, c.comptes, c.observateur),
            ("incomplet", [n, 0, n, 0], [n, 0, n, 0])
        );
        o.lignes[63].compte -= 1;
        assert_eq!(examiner(&d, &o), Constat::vide("changement"));
    }

    #[test]
    fn le_transport_intact_ne_garantit_pas_la_coherence_des_relations() {
        use crate::liaison::{self, Carte, Demande, TAILLE};
        let carte = Carte {
            cle: 5,
            taille: 96,
            pas: 48,
            version: 1,
            empreinte: [3; 32],
        };
        for famille in [1, 2] {
            let demande = Demande {
                defi: [17; 16],
                generation: 201,
                famille,
                variante: 0,
                dxe: true,
                ouvertures: true,
                agents: false,
            };
            let (d, o) = temoin();
            let mut incoherent = o;
            incoherent.lignes[9].agent = 8;
            for (usages, motif) in [(o, "ok"), (incoherent, "changement")] {
                let (mut p, mut t) = ([0; TAILLE], [0; TAILLE]);
                liaison::emettre(&mut p, &demande, &carte);
                liaison::temoin(&mut t, &demande, &carte);
                assert!(d.joindre(&mut p, &demande));
                assert!(usages.joindre(&mut p, &demande));
                liaison::signaler(&mut t);
                let mut recu = liaison::verifier(&demande, &p, &t).unwrap();
                let dx = recu.retirer_dxe().unwrap();
                let lu = recu.retirer_ouvertures().unwrap();
                assert_eq!(examiner(&dx, &lu).motif, motif);
                assert_eq!(lu, usages);
                assert!(recu.correspond(&demande));
                assert!(recu.retirer_ouvertures().is_none());
            }
        }
    }
}
