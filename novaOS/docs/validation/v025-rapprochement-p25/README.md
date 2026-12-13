# v0.25.0 · Remise Ethernet sur les relevés P25 · 13 décembre 2026

**Aucun obstacle à la prise n’est levé.** Les trois relations EFI de base et les deux déclarations de liaison concordent dans trois sélections. Sur les deux PC, les archives ne justifient ni la fin des usages ni une délégation exclusive. Deux relevés ne fournissent que des comptes. Une sélection reste tronquée. A8 fermé, aucun geste PC admissible dans ce mandat.

[English](README.en.md) · [Résultats par relation](resultats.json) · [Recette et preuves](reproduire.md)

## Ce que le code consomme

Le [lecteur antérieur](../../../tests/vtd_natif/plateformes_remise.py) validait les empreintes, les comptes et des lignes repères. Il signalait déjà les usages MSI et des partages Dynabook. Le [raccord](../../../tests/vtd_natif/p25_remise.py) conserve maintenant toutes les lignes exploitables par relevé, rapproche les ouvertures des déclarations et des images et exécute la [sonde Rust](../../../tests/vtd_natif/p25_relations.rs). Celle-ci appelle `cooperation::verifier_relations` de NovaKernel, exactement comme [AGT001](../../../tests/vtd_natif/constat_agents.rs). Aucun passage par une structure EFI v6 inventée.

| PC | Avant | Après · premier arrêt du dossier | Premier prérequis matériel absent |
|---|---|---|---|
| Dynabook I219, 00:1f.6 | 43 ouvertures PCI, repères du graphe, STOP et résumé 2B | 1-D sans identifiants. 2-D arrêté au STOP. 2B-D passe la forme puis bute sur trois usages PCI supplémentaires. H61 n’est pas une feuille du graphe étendu. | Garde initiale de tous les maîtres de l’unité partagée avec NVMe, alias compris, avant exposition. |
| MSI E2400, 03:00.0 | 15 ouvertures PCI, repères GET et BY_HANDLE, 13 marqueurs stockage | 1-M sans identifiants. 2-M passe la forme puis bute sur deux usages PCI supplémentaires. Les dépendances de chemin sont dénombrées séparément. | Même garde initiale, avec preuve des trajets locaux et DMI/PEG aller et retour et de la non-interférence GM107. |

`commun` est le booléen Rust sur la **seule projection**. `null` signifie aucun appel. `premier` est le premier veto de l’adaptateur sur le dossier. Aucun des trois appels n’a rendu faux sur les données intactes. Les mutations qui font échouer Rust sont distinctes. Les archives ne reproduisent pas les deux inventaires encadrants et ne contiennent aucune mesure authentifiée des images. Aucun `Agent` mesuré, `Cible`, gel ou titre construit. `transfert=false` décrit la limite du programme hors ligne. Les 40 + 30 refus historiques pour alias non établis et le veto GM107 restent distincts de ce résultat.

## Cinq périmètres séparés

Les rôles H (handle), A (agent d’une ouverture), B (liaison), D (liaison déclarée) et I (image) sont locaux au relevé. Chaque appel transmet racine → fonction, gestion de la fonction et fonction → enfant PCI, chacune à 1, plus les deux couples liaison/image. La gestion du pont est vérifiée séparément. Les déclarations des rappels ne mesurent aucun octet d’image. Une correspondance numérique A/I sans liaison, comme A335 ou A578, ne suffit pas à attribuer un rôle de gestion.

| Source | Enregistrements détaillés / somme des comptes N | Forme et limite |
|---|---|---|
| P25-1-D | aucun détail / total PCI 43 | Gestion 1, enfant 1, reste 41. Racine vers carte 1. Aucun handle attribuable. |
| P25-2-D | 49 / 98 | H406 → H82 → H61, B172=D172 → I175 et B117=D117 → I117. Deux entrées PCI visibles. Diagnostic du préfixe uniquement, jamais complété par 2B. |
| P25-2B-D | 179 / 643 | Même suite numérique retrouvée indépendamment. Cinq entrées PCI pour 43 ouvertures, dont GET A139 vers H61, GET A141 vers H82 et BY_HANDLE A578 sans contrôleur, N39. |
| P25-1-M | aucun détail / total PCI 15 | Gestion 1, enfant 1, reste 13. Racine vers carte 1. INTx non masqué à ce relevé seulement. |
| P25-2-M | 53 / 164 | H219 → H32 → H6, B72=D72 → I73 et B51=D51 → I51. Quatre entrées PCI pour 15 ouvertures. GET A234 vers H32, N1, B234=D234 → I227. BY_HANDLE A335 sans contrôleur, N12. I335 visible sans liaison démontrée. |

**Dynabook.** Les [neuf pages 2B](../v025-p25-2b/resultats/README.md) distinguent GET A117 sur H61/G18, N6, et une ligne GET extérieure N1 sans cible ni protocole connus. Sept arcs enfant partent de H61. Quatorze enfants ont plusieurs parents. Quatre images sont partagées, dont I162 par B137 et B162. Les 94 groupes récapitulent 1 153 lignes et 263 877 ouvertures. Ils recouvrent le détail et laissent 129 lignes hors comptes sur 1 282. Ne pas additionner ces vues. H72 et sept marqueurs de stockage sous la racine ne prouvent aucune continuité NVMe.

**MSI.** Les [133 lignes affichées](../v025-p25-2/resultats/README.md) sélectionnent une partie des 584 lignes globales. Sur les 13 handles marqués stockage, A51 a 13 enregistrements TEST sur PATH, N29 dont 3 sur H23 de démarrage. Aucun accès aux données ou maintien du bail AHCI ne s’en déduit. Une consultation n’identifie ni son initiateur ultime, ni sa durée, ni sa fin.

**Capacité.** Les quatre listes v6 se partagent 64 entrées et les agents disposent de 32 places. Les plafonds locaux 139 puis 235 du dictionnaire ne sont pas des nombres de handles P25. Les 179 entrées détaillées de 2B, tous protocoles confondus, font intervenir 26 agents et 82 identifiants d’ouverture distincts, dont 23 au-dessus de 139 et 3 au-dessus de 235. Ce périmètre diffère des quatre listes. Aucun écrêtage, aucune conclusion de saturation du collecteur sur cible. Le lecteur conserve les compléments à côté de la projection 3 + 2. Les zéros sans détail comptent les lignes fournies, jamais une absence d’activité.

## Chemin le plus court vers une prise et une restitution sans trafic

1. **Développement local possible maintenant.** Dans `novaOS/boot/diagnostic-5u/remise_plateforme.rs` de NovaKernel, avant la réduction à `Graphe::exact` de `cooperation::produire`, instruire un veto commun à partir des usages bruts. Le contrat actuel reçoit déjà `complet` et `dependance_demarrage` du producteur. Faire vérifier les dépendances transitives de l’enfant, les parents multiples, les liaisons partageant une image et les consultations non résolues avant `detacher`. Garder la preuve indépendante de complétude obligatoire. Pour valider ce contrôle, vérifier que toute permutation conserve son motif, qu’aucune suppression d’usage ne permet un détachement et que l’ancien cas cohérent garde son résultat. Aucun droit supplémentaire.
2. **Ce qu’une collecte distinctement autorisée pourrait documenter.** Pour D, la cible du GET extérieur, les lignes omises, les consommateurs de H61 et leurs parents. Pour M, l’origine de A335, les usages de A234 et les dépendances de H23. Pour les deux, l’identité et les mesures des images, les détenteurs PI/GCD page par page, la durée et les changements d’usage sous garde. Un instantané tardif ne reconstitue jamais la garde initiale.
3. **Préalable extérieur avant exposition.** L’intégrateur du firmware et la régie de plateforme doivent établir, pour le même démarrage, garde DMA/IRQ continue, alias, routes et agents persistants. D exige en outre couverture ME/SMM et NVMe 58:00.0. M exige les garanties du silicium sur les deux sens DMI/PEG, GM107 toujours sous veto et AHCI 00:17.0 distinct. Le gestionnaire PI/GCD doit déléguer l’enfant sans concurrence. La fenêtre parente ne suffit pas.
4. **Raccord sous preuve et autorisation ultérieures.** Le Live appelle encore `admission_a8.rs::capturer_avec_gel(None)`. Raccorder le producteur légitime à `Etat::transferer`, `Observation::avec_remise_mac`, puis `verifier_remise_fermee` sur la même réservation. Une pièce étrangère ou expirée doit arrêter avant le premier effet. Pour `prendre_et_rendre_oem_ferme`, exiger un domaine drainé, la maîtrise SWFLAG sur TGP ou le repos ALX et INTx masqué, zéro émission, voisin préservé, un seul rendu confirmé et conservation sur doute. Aucun de ces essais matériels n’est engagé.

[Garanties par plateforme](../v025-garanties-admission/README.md) · [Domaine fermé](../v025-remise-fermee/README.md) · [Limites du 82574L](../v025-agents-efi/README.md)
