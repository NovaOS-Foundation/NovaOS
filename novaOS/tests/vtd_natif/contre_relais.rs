// SPDX-License-Identifier: MIT
// Projection hôte. Ces choix modifient les entrées du banc. Aucun choix
// de scénario, verdict attendu ou compteur n'est transmis au contrôleur.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Cas {
    Conforme,
    Dormante,
    SansSource,
    SansTitulaire,
    SansProprietaire,
    Perimetre,
    SansContinuite,
    SansRecouvrement,
    Lacune,
    TrouDebut,
    TrouFin,
    ClasseModifiee,
    LienRetour,
    ReemploiRetour,
    MauvaisCouple,
    Reemploi,
    Rupture,
    SubstitutionRegistre,
    Dette,
    Sortie,
    NvmeRetour,
    SendRetour,
}

// Relire les ressources du registre hôte après le retour du parcours.
// Les SID de cette topologie RAM sont distincts des adresses archivées.
fn domaines_apres_relais(cas: Cas) {
    let registre = crate::hardware::physical_dma::natif::UNITES.lock();
    let [u] = registre.as_slice() else {
        panic!("unité du banc absente ou ambiguë");
    };
    assert_eq!((u.segment, u.base), (0, 0xfed9_1000));
    assert_eq!(u.registres.r64(0x20), u.service[0].pa);
    let reseau = u.domaines.iter().find(|d| d.sid == 8).unwrap();
    assert_eq!((reseau.did, reseau.identites[0].id), (1, 0x15fc_8086));
    assert!(!reseau.did_present && !reseau.moteurs);
    assert!(reseau.route.is_none() && reseau.irq.is_none());
    assert!(reseau.pages.is_empty() && reseau.arbre.is_empty());
    assert!(reseau.feuilles.is_empty() && reseau.traductions_attendues.is_empty());
    assert!(reseau.destination_privee.is_none());
    assert_eq!(reseau.emprunt, cas == Cas::Dette);
    let nvme = u.domaines.iter().find(|d| d.sid == 24).unwrap();
    assert_eq!(
        (nvme.did, nvme.identites[0].classe_revision >> 8),
        (3, 0x010802)
    );
    assert!(nvme.did_present && nvme.moteurs && !nvme.quarantaine);
    assert_eq!(nvme.irq, Some((5, 0x51)));
    assert_eq!(nvme.route, Some((0x51, 3)));
    assert_eq!(nvme.pages[0].mem.r64(0), 0xabc123);
}

#[test]
fn relais_jusqu_au_retour_sans_effet() {
    use self::Cas::*;
    // Succès effectivement constatés à chaque borne. Un contrôle du
    // domaine vide réussi ne vaut pas confirmation du retour.
    let avant = [0, 0, 0, 0];
    let transition = [1, 0, 0, 0];
    let decision = [1, 1, 0, 0];
    let retour = [1, 1, 1, 0];
    let complet = [1, 1, 1, 1];
    for (cas, attendu, bornes) in [
        (Conforme, Ok(()), complet),
        (Dormante, Ok(()), complet),
        (SansSource, Err("source de perimetre absente"), avant),
        (
            SansTitulaire,
            Err("titulaires inconnus ou discordants"),
            avant,
        ),
        (
            SansProprietaire,
            Err("couverture de partage incomplete"),
            avant,
        ),
        (Perimetre, Err("couverture de partage incomplete"), avant),
        (
            SansContinuite,
            Err("continuite NVMe inconnue ou discordante"),
            avant,
        ),
        (SansRecouvrement, Err("recouvrement absent"), transition),
        (Lacune, Err("recouvrement absent ou discordant"), transition),
        (
            TrouDebut,
            Err("recouvrement absent ou discordant"),
            transition,
        ),
        (
            TrouFin,
            Err("recouvrement absent ou discordant"),
            transition,
        ),
        (
            ClasseModifiee,
            Err("perimetre froid discordant"),
            transition,
        ),
        (LienRetour, Err("lien protege discordant"), retour),
        (
            ReemploiRetour,
            Err("piece de continuite absente ou reutilisee"),
            retour,
        ),
        (
            MauvaisCouple,
            Err("recouvrement absent ou discordant"),
            transition,
        ),
        (
            Reemploi,
            Err("piece de continuite absente ou reutilisee"),
            transition,
        ),
        (Rupture, Err("continuite froide rompue"), transition),
        (
            SubstitutionRegistre,
            Err("registre protege discordant"),
            decision,
        ),
        (Dette, Err("veto du domaine froid"), decision),
        (Sortie, Err("Child ou SEND indisponible"), decision),
        (
            NvmeRetour,
            Err("continuite NVMe inconnue ou discordante"),
            retour,
        ),
        (SendRetour, Err("Child ou SEND indisponible"), retour),
    ] {
        let (issue, etapes) = exercer_relais(cas);
        let vues = [
            etapes.preparations,
            etapes.confrontations,
            etapes.decisions,
            etapes.retours,
        ];
        println!("relais cas={cas:?} bornes={vues:?} issue={issue:?}");
        assert_eq!((issue, vues), (attendu, bornes), "{cas:?}");
        if etapes.confrontations != 0 {
            domaines_apres_relais(cas);
        }
    }
}
