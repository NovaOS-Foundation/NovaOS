// SPDX-License-Identifier: MIT
// Témoins de la voie NVMe Q35. Les identifiants attendus restent ceux
// de ce moteur, distincts de ceux du voisin du relais synthétique.
#[test]
fn emprunt_nvme_partiel_refuse_avant_preparation() {
    use self::EcartEmprunt::*;

    // PCI 00:06.0, BAR0 de quatre pages. Les deux premières ont un alias
    // CPU à partir du slot 324. Ni cet alias ni le DID du contexte ne
    // décrivent les titres de la plage ou une route IRQ du contrôleur.
    let courant = |actif| {
        Some(FaitsEmprunt {
            bail: (83, 7),
            pci: (0xc0_0000_0000, 16_384),
            mapping: (0xffff_c900_0014_4000, 8192),
            identite: (0, 48, 0x0010_1b36, 0x010802),
            unite: (0xfed9_0000, 48),
            did: Some(1),
            route: None,
            actif,
            titres: false,
        })
    };
    for (cas, attendu) in [
        (Prepare, courant(false)),
        (Actif, courant(true)),
        (Retire, None),
        // Le moteur peut garder le dernier bail en mémoire après retrait.
        // L'égalité des deux copies ne suffit alors plus.
        (Vide, None),
        (Quarantaine, None),
        (Fermeture, None),
        (EnFile, None),
        (Proprietaire, None),
        (Epoque, None),
        (Memoire, None),
        (Longueur, None),
        (Partiel, None),
        (SansBail, None),
        (SansMemoire, None),
        (SansContexte, None),
        (MauvaisSid, None),
        (SansUnite, None),
        (PublicationAncienne, None),
        (MauvaiseAdresse, None),
    ] {
        let (faits, reference, issue, preparations) = exercer_emprunt(cas);
        println!(
            "emprunt NVMe cas={cas:?} faits={faits:?} reference={reference} issue={issue:?} preparations={preparations}"
        );
        assert_eq!(faits, attendu, "{cas:?}");
        assert!(!reference, "référence complète inattendue pour {cas:?}");
        assert_eq!(issue, Err("reference NVMe absente"), "{cas:?}");
        assert_eq!(preparations, 0, "{cas:?}");
        assert!(UNITES.lock().is_empty(), "registre engagé pour {cas:?}");
    }
}
