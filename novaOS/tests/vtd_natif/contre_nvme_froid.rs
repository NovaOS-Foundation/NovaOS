// SPDX-License-Identifier: MIT
// Projection hôte. Ces variantes sélectionnent uniquement les entrées
// du relais. Les verdicts et les bornes attendus restent ici.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum EcartNvme {
    Conforme,
    BarEtendu,
    Adjacente,
    SansReference,
    DerniereEtrangere,
    GenerationDerniere,
    Trou,
    Recouvrement,
    BarTronque,
    MappingCourt,
    Titulaire,
    Generation,
    Domaine,
    Route,
    Demarrage,
    Producteur,
    BarDebordement,
    MappingDeborde,
    TransitionDerniere,
    DecisionGeneration,
    RetourDerniere,
    RetourTitulaire,
    RetourRoute,
    RetourSansReference,
    RegistreTitulaireRetour,
    RegistreRouteRetour,
}

// Vérification directe des pages RAM figées du banc. Le SID du voisin,
// son propriétaire et son DID sont trois identités distinctes. Le mot
// PCI vérifie la base uniquement, jamais la longueur de l'affectation.
fn verifier_nvme_apres_relais() {
    domaines_apres_relais(Cas::Conforme);
    let slot = UNITES.lock();
    let u = &slot[0];
    let mut voisins = u.domaines.iter().filter(|d| d.sid == 24);
    let d = voisins.next().unwrap();
    assert!(voisins.next().is_none());
    assert_eq!((d.titulaire, d.incarnation), (0x423e, 1));
    assert_eq!(d.alias.as_slice(), &[24]);
    let [id] = d.identites.as_slice() else {
        panic!("identité NVMe absente ou ambiguë");
    };
    assert_eq!((id.rid, id.vue.r32(0)), (24, 0x0001_1e0f));
    assert_eq!(id.vue.r32(8) >> 8, 0x010802);
    assert_eq!(id.vue.r32(16), 0x9000_0000);

    // L'entrée de contexte et les deux mots de routage confirment
    // le maintien des ressources déjà présentes avant la confrontation.
    let (_, contexte) = u.contextes.iter().find(|(bus, _)| *bus == 0).unwrap();
    assert_eq!(contexte.mem.r64(24 * 16), d.arbre[0].pa | 1);
    assert_eq!(contexte.mem.r64(24 * 16 + 8), (3 << 8) | 2);
    let ir = u.service[2].mem;
    assert_eq!(ir.r64(5 * 16), (3 << 40) | (0x51 << 16) | 1);
    assert_eq!(ir.r64(5 * 16 + 8), (1 << 18) | 24);
}

#[test]
fn voisin_nvme_deja_detenu_jusqu_au_retour() {
    use self::EcartNvme::*;
    // Les quatre compteurs ne progressent qu'après réussite de chaque
    // étape. Un refus au retour doit conserver la décision intermédiaire.
    let avant = [0, 0, 0, 0];
    let transition = [1, 0, 0, 0];
    let decision = [1, 1, 0, 0];
    let retour = [1, 1, 1, 0];
    let complet = [1, 1, 1, 1];
    let absent = Err("reference NVMe absente");
    let ecart = Err("detention NVMe discordante");
    let registre = Err("registre protege discordant");
    for (cas, attendu, bornes) in [
        (Conforme, Ok(()), complet),
        (BarEtendu, Ok(()), complet),
        (Adjacente, Ok(()), complet),
        (SansReference, absent, avant),
        (DerniereEtrangere, ecart, avant),
        (GenerationDerniere, ecart, avant),
        (Trou, ecart, avant),
        (Recouvrement, ecart, avant),
        (BarTronque, ecart, avant),
        (MappingCourt, ecart, avant),
        (Titulaire, ecart, avant),
        (Generation, ecart, avant),
        (Domaine, ecart, avant),
        (Route, ecart, avant),
        (Demarrage, ecart, avant),
        (Producteur, ecart, avant),
        (BarDebordement, ecart, avant),
        (MappingDeborde, ecart, avant),
        (TransitionDerniere, ecart, transition),
        (DecisionGeneration, ecart, decision),
        (RetourDerniere, ecart, retour),
        (RetourTitulaire, ecart, retour),
        (RetourRoute, ecart, retour),
        (RetourSansReference, absent, retour),
        (RegistreTitulaireRetour, registre, retour),
        (RegistreRouteRetour, registre, retour),
    ] {
        let (issue, etapes) = exercer_nvme(Cas::Conforme, cas);
        let vues = [
            etapes.preparations,
            etapes.confrontations,
            etapes.decisions,
            etapes.retours,
        ];
        println!("voisin NVMe cas={cas:?} bornes={vues:?} issue={issue:?}");
        assert_eq!((issue, vues), (attendu, bornes), "{cas:?}");
        if etapes.preparations != 0 {
            verifier_nvme_apres_relais();
        }
    }
}
