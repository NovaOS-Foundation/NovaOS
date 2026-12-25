# Couverture du BAR NVMe dès l’emprunt

13 décembre 2026 · [English](README.en.md) · [Recette et preuves](reproduire.md) · [Lecteur](relire.py)

**Dynabook I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

Les essais passifs rapportés sur `7fde4fa2` ne comportaient aucune tentative de prise. Leur image et leur recette sont inchangées.

## Résultat logiciel

Le défaut reproduit sur l’assemblage d’entrée concernait la formation d’une référence intermédiaire. Depuis NovaKernel `ef70e4e4ce7614cf43fd6e49e8433cf14bc1a556`, `Attribution::reference` demandait d’abord la route puis se contentait de titres non vides. Une route manquante masquait le défaut de couverture. Avec route et origine fournies, [la même sonde](../../../tests/vtd_natif/avant_titres.rs) obtenait six références sur six en exécution ARM64, dont cinq indûment. Le contrôle final rejetait déjà ces anomalies. Aucune admission indue observée.

Sur le candidat, seule la couverture correcte donne une référence sur les deux ISA. Le préfixe seul, le trou, le conflit, la substitution du détenteur de la dernière page et son changement de génération bloquent dès l’emprunt. La référence complète reste soumise à tous les contrôles du relais.

| Borne dans NovaKernel `928ee657` | Faits et limites |
|---|---|
| `hardware/nvme_domain.rs::Emprunt` et `hardware/vtd_lab.rs::Engine::emprunter_nvme` | Le domaine de laboratoire conserve l’identité PCI et l’étendue admise. Le préfixe CPU couvre deux pages de 4 Kio. Le bail donne propriétaire et époque, le moteur conserve le DID publié. La MSI de faute du DRHD ne donne aucune route du contrôleur. |
| `hardware/physical_dma.rs::relais_froid::Attribution::du_domaine` | La projection hôte lit la vue du domaine. Les titres et la provenance de la période restent absents. Aucune fabrication depuis le bail. Le BAR de 16 Kio provient du profil PCI Q35, jamais de la longueur CPU de 8 Kio. |
| `Attribution::examiner` puis `reference` | Après le DID, la fonction examine les titres sur toute la plage PCI avant la route et l’origine. Le diagnostic local distingue l’absence, la couverture invalide et l’absence de route. La sortie historique reste une option. Le relais reçoit « reference NVMe absente » si la référence manque. |
| `boot/diagnostic-5u/remise_plateforme.rs::partage::voisin::couverture_bar` | Une passe sur les titres ordonnés empruntés, sans allocation ni nombre maximal fixé. Comparaison du segment et du RID, DID, propriétaire et génération. Bornes inclusives contrôlées, pages de 4 Kio du contrat, BAR aligné de taille puissance de deux. Une plage disjointe adjacente est admise. Tout trou, conflit, titre traversant la limite ou dépassement invalide la liste. |
| `PeriodeSuivie::couvrir` puis `Detention::confronter` | Nouvel emprunt à l’entrée, au passage, à la décision et au retour. Même règle, avec périmètre, identité, origine, continuité, mapping et exclusions indépendantes. Les injections de trou, chevauchement et génération sont aussi appliquées après formation d’une référence pour continuer à tester cette seconde vérification. La rupture mémorisée reste bloquante. |

La règle descriptive est compilée sur hôte macOS. Le raccord de l’emprunt à la décision est réservé aux tests du relais froid. Aucune source native de titres ajoutée. Les titres favorables des [contre-épreuves](../../../tests/vtd_natif/titres_nvme.rs) proviennent uniquement d’un jeu indépendant du banc. Le résultat ne prouve ni l’exhaustivité réelle du producteur ni sa garde continue.

## Ce qui reste à établir pour le premier essai sans trame

| Priorité Dynabook | Producteur et fait manquant |
|---|---|
| Avant la première exposition | Plateforme ou moniteur authentifié déjà responsable. Origine et continuité de la garde, protection sans lacune, périmètre de l’unité partagée avec NVMe et tous ses SID, alias, sources DMA et IRQ, vidage et maintien jusqu’au retour. Le dossier hôte s’arrête à « source de perimetre absente ». |
| Délégation de l’enfant I219 | Gestionnaire PI/GCD et responsables de plateforme. Transfert exclusif des 32 pages de BAR0, attributs et décodeurs, exclusivité de route et cache, sortie des services, fin des usages Boot dont A117 sur H61 et exclusion des agents persistants ME/SMM. Une fenêtre parente ne suffit pas. |
| Maintien du NVMe | Gestionnaire indépendant des ressources et superviseur de stockage. Affectation intégrale, titres par plages, identité du propriétaire et génération, même démarrage et période, lien réel au domaine et à l’unité, contexte SID/DID, mappings et route vérifiée avec index, vecteur et destination. Il faut corroborer leur maintien jusqu’au retour. Le moteur Q35 ne fournit aucun rattachement au registre natif. |
| Décision sans trame | Le noyau doit revalider le titulaire et SEND, le domaine Ethernet vide, l’absence d’engagement et les confirmations de retrait. Le stockage déjà détenu reste distinct d’une installation nouvelle. Les classes 010802h et 010601h ne sont pas assimilées à 010000h. La racine neuve derrière ponts reste exclue. |

**Prochain changement local proposé.** Avant la formation de la référence, rapprocher les mots PCI conservés du gestionnaire, l’affectation du BAR0 NVMe et les fenêtres de décodage indépendantes. Réutiliser `RegistresBar::bases` et la vérification de `Exclusions::confronter` de 5U pour lier précisément l’index, les deux mots d’un BAR 64 bits, la fonction destinataire de l’affectation et toute son étendue. Aujourd’hui le [superviseur du test](../../../tests/vtd_natif/nvme_froid.rs) relit la base et `Source::verifier_barres` sépare deux plages déclarées. Critère de sortie sur le chemin appelé, une moitié haute discordante, un BAR à un autre index ou un décodeur qui omet la dernière page bloque avant le gel et au retour même si les titres sont cohérents. Une source absente reste inconnue. Ce développement ne peut fournir la garde antérieure ni créer le registre des titres.

Sur MSI le veto GM107 reste actif. Aucune nouvelle preuve d’alias, des deux sens DMI/PEG, de masquage INTx ou de continuité du voisin AHCI. Aucun essai PC autorisé. Voir [garde Dynabook](../v025-garde-dynabook/README.md), [relais](../v025-relais-dynabook/README.md) et [titulaire NVMe](../v025-titulaire-nvme/README.md).
