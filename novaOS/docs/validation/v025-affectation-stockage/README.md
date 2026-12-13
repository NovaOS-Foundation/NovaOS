# Affectation PCI du stockage et première prise I219 sans trame

13 décembre 2026 · [English](README.en.md) · [Parcours du Live](parcours.md) · [Révisions et recette](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

Le superviseur peut désormais vérifier le BAR0 du voisin NVMe contre une passe PCI complète, indépendante de la réservation. Sur hôte, lorsque les titres sont valides et l’affectation concorde, le premier refus passe de `SansAffectation` à `Origine`. Le Live ne dispose toujours pas du détenteur de stockage à présenter au contrôle. Aucune image active produite.

## Le raccord et sa limite

| Point du parcours | Fait établi | Limite |
|---|---|---|
| `Observation::recenser_stockage` | L’inventaire courant conserve les visites après retrait, exige une seule fonction NVMe terminale et attend le bilan, la stabilité et le veto final. | Une visite manquante, un retrait incertain ou une erreur tardive interdit l’emprunt. Aucune deuxième passe. |
| `PasseNvme::projeter` | La clé du rappel lie `corroborer`, `Registre::rapprocher` et `arbre_pci::chemin` aux mêmes visites. Sont contrôlés l’identité, les six mots PCI, BAR0 entier, l’ascendance et les fenêtres de bus et CPU. | Cette voie exige la concordance bus/CPU sans translation. L’emplacement physique 0 ne fournit aucun index PI. |
| `recenser_avec_stockage` et `PreuveBar::confronter` | Réservation empruntée avant la passe. Contrôle du gestionnaire et du suivi par identité, du numéro de réservation, du démarrage, de l’unité, du DID, du propriétaire, de la génération et de l’étendue avec la règle 5U. Nouveau contrôle au retour. | Aucune construction de titre depuis la géométrie. Un rappel vide échoue. Une réentrée ou une substitution révoque la preuve, y compris si les valeurs redeviennent identiques. |
| `observer_avec` → `Constat::dossier` → `examiner` | L’emprunt du domaine fournit les données du bail et les titres éventuels. Le rappel fournit séparément la preuve d’affectation. | L’identifiant court du démarrage ne prouve aucune garde préalable. La route demeure à établir après l’origine. |

La mémoire du journal dépend des visites effectuées et du chemin des ponts. La vue volumineuse est conservée hors de la pile du BSP. Un échec de réservation de mémoire pour ce suivi facultatif ferme la corroboration. Le diagnostic passif historique reste disponible si ses propres contrôles réussissent. Un retrait de page incertain fait échouer le parcours lui-même. Ni nouvelle lecture physique, ni extension de mapping, ni attribution matérielle.

## Ce qui a été exécuté

- **Hôte Darwin ARM64 et x86_64 sous Rosetta.** Les fonctions communes ont été reliées sur le bus de test existant, avec domaine et titres de test distincts. L’essai couvre un BAR 64 bits à `0xc000000000` de 16 Kio pour 8 Kio de vues CPU. Quatre régressions vérifient la passe sans stockage, la priorité des refus, la perte de validité et le contrôle obligatoire au retour. Rust refuse la fuite de l’emprunt avec E0521.
- **Live x86_64 sans OS, construit seulement.** Si les origines de l’inventaire et le pont sont disponibles, `capturer_avec_gel(None)` appelle `recenser_sans_stockage`. Le contrôle géométrique s’arrête dans la passe. Aucune référence de stockage ne sort de ce diagnostic. Le profil ne contient pas `nvme_domain.rs`.
- **Invité Q35, profil existant `nvme-registre-lab`.** Il exerce le domaine, la réservation et `observer` sans passe Live. Le refus reste `TitresAbsents`. Le code natif des deux extrémités compile dans des profils distincts. Aucun appelant natif ne les réunit. Les deux démarrages ci-dessous qualifient le maintien du service de stockage.

| Entrée du contrôle sur hôte | Premier résultat |
|---|---|
| DID absent | `Domaine` |
| Titre absent ou invalide, même si la géométrie diverge aussi | `TitresAbsents` ou `TitresInvalides` |
| Titres valides seuls | `SansAffectation` |
| Taille ou identité discordante au consommateur, substitution ou réentrée pendant le rappel | `AffectationInvalide` et refus de l’emprunt |
| Mot haut incohérent, veto, retrait en échec, épuisement ou erreur tardive avant le rappel | Aucun appel du consommateur |
| Titres et passe concordants | `Origine`, sans transfert |

## Qualification et défaut corrigé

À `a4c325e3`, par ISA, 551 exécutions réussies pour 275 noms distincts, 92 refus attendus à la compilation. Onze occurrences ignorées concernent quatre essais qui exigent des pièces privées distinctes. Les contrôles séparés sur dossiers retrouvent 40 refus Dynabook et 30 MSI, avec veto GM107. Les 48 sélecteurs sont préservés.

À cette révision, le typage strict de `ethernet-oem-froid-ram` a détecté le sélecteur hôte `emprunt_nvme` dans une expression partagée de `ressources_natives.rs`. Le correctif `6f730baa` sélectionne la fonctionnalité déclarée `nvme-lab` sous test Darwin. Le contrôle `-Dunexpected_cfgs` reste actif pour le profil concerné. [Le lecteur](relire.py) exige la première erreur et le succès ultérieur. Sur le correctif, 61 essais et deux points ciblés réussis par ISA, 16 refus de compilation attendus par ISA, huit typages de profils et 68 exclusions. Les deux éditions ont produit les ELF passifs `photo-decodeurs` et `live-admission-a8`. Empreinte SHA-256 du Live dépouillé corrigé `eda86603d0466723bbb9055657bf049f5717aded207f6be1da4a2b4b8e3654b9`.

| Q35 à `a4c325e3`, 256 Mio, deux vCPU, sans NIC | Administratives | READ | Octets lus | Livraisons client | Fin |
|---|---:|---:|---:|---:|---|
| Lecture | 16 | 6 | 10 240 | 6 | Époques 1 et 2 retirées |
| Retrait | 6 | 1 | 512 | 0 | Une complétion, quarantaine sans reprise |

Mêmes quatre acteurs, commandes et données que le [lot précédent](../v025-attribution-stockage/README.md). Zéro WRITE ou FLUSH. Les lecteurs rejettent 90 et 43 mutations hors ligne. Les deux démarrages ont utilisé la copie unique du magasin inactif sous verrou. PK, KEK, db, dbx et les originaux ont été contrôlés avant et après. Copie retirée et verrou libéré.

Le correctif touche un fichier absent du profil NVMe. À chemins différents, 605 677 octets de l’ELF dépouillé différaient dans les données en lecture seule. La comparaison par sections exclut `.bss` sans contenu dans le fichier. Une reconstruction à chemins constants et cible Cargo vide a donné les deux fichiers identiques octet par octet. SHA-256 du noyau `ccc728c8e0f51d3de5204c2f164d15af8e7c32918fb224b0f5e35e78a5a6fc6f`, ELF chargé `2cc40caaff5a385722f3e38f8b4d331e9f26736aa290b22350274f92f1bcf542`. Aucun redémarrage du correctif. Aucune autre taille mémoire ni série de coexistence, le profil invité conserve son plan de ressources et les deux scénarios autorisés.

## Décision pour le Dynabook

La prise sans trame peut en principe conserver le propriétaire NVMe existant si celui-ci démontre la continuité de son domaine, de ses ressources, des IRQ et de l’intégrité des lectures jusqu’au retour. Le contrat ne prescrit pas d’initialiser un second pilote. Le silence du SSD est insuffisant. Les lectures exigées au retrait avec bail réseau restent obligatoires sur ce trajet distinct.

Le [prochain arbitrage](parcours.md) concerne un emprunt révocable du propriétaire déjà protégé, de ses contextes et routes, à confronter à `UNITES` avant `Port::lier` et jusqu’au retour. Refuser avant lecture MAC tout contexte inconnu, route étrangère ou rupture d’époque. Ne pas réinstaller le stockage derrière le pont. La plateforme ou son moniteur doit encore corroborer la garde depuis avant la première exposition, y compris ME/SMM. Le gestionnaire PI/GCD doit déléguer l’enfant I219 et les 32 pages de BAR0. Un transport après la sortie des services EFI ne suffit que si la garantie antérieure existe et se poursuit.

**MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** AHCI, les alias, DMI/PEG, INTx et GM107 restent distincts.

## Traçabilité

Trois assemblages de 9 412 fichiers vérifiés. Seul le verrou NovaKernel change parmi les neuf. Les [révisions et contrôles](reproduire.md) distinguent l’entrée, les produits mesurés et le correctif. L’archive privée `v025-affectation-stockage-1312` conserve 94 pièces, 5 116 Kio, dont les deux bilans de même empreinte et le contre-exemple de compilation. Pic de travail observé de 8 288 580 Kio. Les trois assemblages, cinq préparations et six supports ou ESP ont été contrôlés avant le retrait du seul répertoire du lot. Aucun ancien lot supprimé.
