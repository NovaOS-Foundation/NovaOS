# NovaOS v0.25.0 — Affectation PCI du voisin NVMe au contrôle à froid

13 décembre 2026 · [English](README.en.md) · [Recette et preuves](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

Les observations passives rapportées sur `e61efb0e` ne comportaient aucune tentative de prise. Cette tranche reste hors ligne. Aucun changement de Live, d’A8, de l’ABI ou des droits.

## Ce qui change

Dans [19e47e1e](../v025-titres-nvme/README.md), les titres étaient déjà vérifiés jusqu’à la dernière page. Le banc comparait déjà la base complète du BAR0, mot haut inclus, à celle de l’admission. Cette comparaison ne liait pas l’emprunt à une affectation complète et aux fenêtres de décodage du gestionnaire. Une base seule laisse inconnues la longueur et la provenance.

Dans NovaKernel `d6e0c8ec`, `Exclusions::confronter` et le contrôle ciblé `verifier_affectation_nvme` partagent `rapprocher_barres` dans `boot/diagnostic-5u/remise_plateforme.rs`. La voie historique conserve la confrontation de tout l’inventaire. La vue macOS cible une fonction terminale déjà identifiée et une affectation. Elle refuse une autre base mémoire sans affectation correspondante. Six mots de configuration sont requis pour une fonction terminale, deux pour un pont dans la voie historique. Un BAR 64 bits utilise deux mots physiques et un index PI. La règle compare l’emplacement physique zéro, y compris le mot haut, le segment, le RID, la base et la taille entière. L’ordre, l’alignement, le dernier octet inclusif et les bornes du décodeur sont vérifiés sans allocation dans cette règle. Les fenêtres doivent être ordonnées, disjointes, sans translation et l’une d’elles doit contenir toute la plage. Il n’y a pas de taille NVMe imposée.

Dans `kernel/src/hardware/physical_dma.rs`, le relais privé de test vérifie les conditions dans cet ordre.

1. `Attribution::examiner` contrôle le domaine et les titres sur toute la plage PCI. Le préfixe CPU ne détermine pas sa longueur.
2. Il exige séparément le relevé du gestionnaire, une origine disponible, le même démarrage, le même producteur, le propriétaire et la génération. Une égalité entre valeurs fictives ne démontre aucune authenticité.
3. Il applique la règle 5U à la fonction, aux six mots, à l’affectation et aux fenêtres avant de demander la route. Seule une référence complète peut continuer.
4. Le [superviseur du banc](../../../tests/vtd_natif/nvme_froid.rs) relit les six mots de la page PCI du domaine RAM. Le domaine local passe dans le registre protégé. Les lectures suivantes copient les scalaires sous `UNITES` et libèrent le verrou avant comparaison. Le contrôle est répété à l’entrée, au passage, à la décision et au retour. `PeriodeSuivie::couvrir` conserve le contrôle de continuité et `Detention::confronter`. Quatre instantanés ne prouvent pas la continuité d’une garde réelle.

La fonction du relais a le SID de test 24. Le témoin [NVMe de profil Q35](../../../tests/vtd_natif/titres_nvme.rs), exécuté sur hôte, garde le SID 48. Il dispose d’un mapping CPU de 8 Kio pour 16 Kio PCI. Les compléments du gestionnaire et de période proviennent exclusivement du jeu de test. L’emprunt de `nvme_domain::Domain` ne fournit ni titres indépendants, ni preuve du gestionnaire, ni origine de période, ni route NVMe complète. `Attribution::du_domaine` laisse les absences explicites. Aucune valeur issue du témoin ne complète le domaine.

## Résultats par architecture

| Entrée | Observation Darwin ARM64 et x86_64 sous Rosetta |
|---|---|
| [28 parcours du relais](../../../tests/vtd_natif/affectation_nvme.rs) | 79 appels au superviseur. 6 retours complets pour le cas cohérent, le BAR 64 bits sur copie et la fenêtre adjacente. 11 refus avant préparation et 11 au retour, sans reprise. |
| Motifs à chaque borne testée | 1 preuve absente, 7 affectations invalides, 2 périodes discordantes et 1 route manquante. Les deux titres couvrent encore les quatre pages. |
| Effet du refus | À l’entrée, un appel et zéro préparation. Au retour, quatre appels, une préparation, une confrontation, une décision et zéro retour validé. Le voisin reste vérifié après le passage. |
| Contrôles sur copies | Changer producteur, titulaire, taille PCI, translation ou seconde base est refusé. Dernier octet exact accepté sur 32 et 64 bits, dépassement refusé. Déplacer la base de BAR0 à BAR2 conserve sa valeur et provoque le refus. |
| [Titres et provenance](../../../tests/vtd_natif/emprunt_nvme.rs) | Sans gestionnaire puis sans origine, deux motifs distincts. Trois listes complètes atteignent le refus de route. Les 136 partitions de 16 et 32 Kio valides et les 136 omissions de dernière page conservent leurs verdicts. |

Les [lecteurs](relire.py) contrôlent le motif et la borne atteinte, au-delà du refus global. Le registre de test de la séquence principale reste en 32 bits. Les mutations de mots sont effectuées sur copie. Aucun transfert, commande de stockage ou essai physique n’en découle.

## Dynabook prioritaire — producteur réutilisable

Le [lecteur R05](r05.py) vérifie la provenance du relevé 5725 et rapproche, dans ce seul relevé, les mots PCI EFI et les mots du constat natif. Le descripteur enfant `GetBarAttributes` à l’index PI 0 correspond à l’offset PCI 16. Le BAR0 64 bits du NVMe mesure 16 Kio. [Le code 5U compilé](r05.rs) retrouve la base et la couverture par une des trois fenêtres mémoire racines et par la fenêtre du pont. Retirer sur copie la fenêtre couvrante de chaque niveau entraîne deux refus. Le calcul utilise le format entier 64 bits sans attribuer une largeur à l’unité. L’indication `admission=absente` décrit la pièce d’entrée. Aucune référence de stockage ou autorité n’est constituée avec le relevé. La vérification distincte R05/DMAR conserve `source de perimetre absente`. Les époques des deux acquisitions restent séparées.

| Borne | Entrée disponible et sortie possible |
|---|---|
| Premier producteur local | [nova_inventaire](../../../boot/preparation-a8/inventaire.h) appelle [nova_ressources puis nova_barres](../../../boot/preparation-a8/ressources_mmio.h). Les mots PCI, le chemin du parent, la réponse PI et les fenêtres de pont et de racine permettent de décrire l’affectation. L’annexe complète garde CPU, bus, taille, fonction, source, rôle et offset. |
| Premier rapprochement indépendant réutilisable | [rapport::lire](../../../boot/preparation-a8/rapport.rs) remet les entrées à [natives::Registre::lire](../../../boot/preparation-a8/ressources_natives.rs). Dans NovaKernel, `admission_a8.rs` appelle `Observation::recenser` puis `parcourir` dans `memory/mmio_passif.rs`. Après lecture de la fonction et retrait de la page, `natives::corroborer` appelle `Registre::rapprocher`. La vue possède les mots et le registre possède les étendues. Le bilan ne livre pas cet ensemble au superviseur. |
| Premier développement utile | Au succès de cette confrontation, projeter sous emprunt privé les mots, la fonction, le BAR et les fenêtres avec leur provenance, en réutilisant la filiation d’[arbre_pci::chemin](../../../boot/preparation-a8/arbre_pci.rs). Garder la projection inutilisable tant que le parcours global, le voisin et l’époque ne sont pas corroborés. Tester hors ligne l’accord géométrique de R05 et le refus d’une omission ou d’un changement de parent. L’absence de pièce actuelle de stockage doit encore bloquer la référence. |

Ce prochain raccord est à développer hors Live. Une projection descriptive peut être produite localement. `nvme_domain::Bar::admitted` reste propre à Q35. Il n’existe dans ces pièces aucune source utilisable de garde antérieure à l’exposition. La plateforme ou son moniteur authentifié doit corroborer le même démarrage, le périmètre et les alias de l’unité partagée, l’absence d’interférence d’agents persistants et le maintien du NVMe jusqu’au retour. Le gestionnaire doit établir le transfert exclusif des pages de l’enfant. Le superviseur natif doit fournir propriétaire, génération, domaine, titres et route actuels. Aucune nouvelle observation passive ne remplace cet historique.

Sur MSI, les alias, les trajets DMI/PEG, la non-interférence GM107, le masquage INTx et la continuité AHCI ne sont pas établis. Les 40 et 30 refus sont ceux du logiciel sur dossiers.
