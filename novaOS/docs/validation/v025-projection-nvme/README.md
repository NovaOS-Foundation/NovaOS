# NovaOS v0.25.0 — Géométrie PCI du voisin NVMe au contrôle à froid

13 décembre 2026 · [English](README.en.md) · [Recette et preuves](reproduire.md)

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

**MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

Le contrôle hôte reçoit la fonction, les mots PCI et le chemin des fenêtres du NVMe. Sur le seul R05 Dynabook 5725, la géométrie locale concorde. Le rejeu complet s’arrête au premier emplacement dont la visite individuelle manque. Aucune référence actuelle de stockage ne peut être tirée de cette archive. Les essais passifs de `7fde4fa2` restent distincts de toute tentative de prise.

## Données effectivement vérifiées

| Source | Données transmises ou contrôlées | Limite |
|---|---|---|
| [Lecteur 5725](../../../tests/vtd_natif/projection_r05.py) | Binaire et deux séries optiques vérifiés, une seule acquisition. 21 fonctions EFI et 21 jeux de mots natifs. NVMe `0000:58:00.0`, classe `010802h`, pont `0000:00:1d.0` | L’archive décrit 4 unités et 8 857 retraits sans retrait incertain. Ce total ne remplace aucune visite. |
| [Contexte PI](../../../boot/preparation-a8/collecte_pci.h) et [annexe](../../../boot/preparation-a8/ressources_mmio.h) | Index 0 de l’appel GetBarAttributes. Offset proposé 10h, vérifié par la configuration et le descripteur enfant. Emplacement physique BAR0, six mots 10h à 24h dont le mot haut du BAR 64 bits | L’annexe seule ne transporte pas l’index PI. Le rapprochement facultatif refuse tout autre contexte d’appel. |
| [Registre et projection](../../../boot/preparation-a8/ressources_natives.rs) | Adresses CPU et bus distinctes dans le format, égales sur cette pièce. Étendue enfant 16 Kio. Une des trois fenêtres mémoire racines et la fenêtre de 1 Mio du pont couvrent la plage. L’ordre est vérifié par [arbre_pci::chemin](../../../boot/preparation-a8/arbre_pci.rs) | Les codes de source et de rôle sont une projection ciblée selon la forme des descripteurs. Une fenêtre couvrante ne donne aucun titre par page. |
| [Rejeu hôte](../../../tests/vtd_natif/projection_nvme.rs) | Les mots effectivement présents sont relus sur copie. Le pont et l’enfant satisfont le contrôle local. Le parcours global visite `00:00.0` puis demande `00:01.0` (RID 8) | Aucun résultat individuel de cette visite dans 5725. Le lecteur ne renvoie pas une absence PCI à la place. Refus `Parcours` avant les conditions aval. |

Le relevé historique et le rejeu sont deux résultats différents. La projection ne reconstitue pas l’annexe intégrale, l’état d’isolation manquant, des visites négatives ou une continuité temporelle. Les 14 contre-épreuves de données et les six mutations de texte restent sur copies. Les dossiers des 40 et 30 refus sont contrôlés séparément.

## Chemin exécuté

Le [banc hôte](../../../tests/vtd_natif/remise_fermee.py) compile les sources de l’assemblage. Le module de projection de NovaOS est borné aux tests macOS. Le nouveau contrôle de NovaKernel `9c6c996a` est privé, dans `hardware/physical_dma.rs`, `remise_froide::relais_froid` sous `emprunt_nvme`. Aucune invocation du démarrage, d’un contrôleur ou de l’installateur.

1. `natives::relever_nvme` emprunte la vue déjà lue, les fonctions et le registre. Aucun rappel de lecture dans cette projection. `avec_appel_bar0` conserve séparément l’index observé quand il existe.
2. `Attribution::examiner_parcours` consomme le relevé. `natives::explorer` emploie la vue de la cible à sa seule adresse. Les autres visites, la population et les incertitudes participent à la décision. `natives::corroborer` appelle `Registre::rapprocher`. Une erreur tardive, l’opacité ou `Ok(true)` interdisent la référence. Le champ `Bilan::retour` signale un lien arrière de capacité et n’est pas le retour du relais.
3. Après ce bilan, `projeter_nvme` vérifie les parents et les fenêtres imbriquées. Seule la racine alimente le contrôle plat 5U `verifier_affectation_nvme`. Le diagnostic local imprimé par les tests n’intervient pas dans la décision.
4. [Stockage::instantane](../../../tests/vtd_natif/nvme_froid.rs) lit l’identité du domaine local puis du registre protégé. La confrontation s’effectue après libération de `UNITES`. Identité, affectation indépendante, titres de toute la plage, propriétaire, période et route restent obligatoires. La période est représentée uniquement en test. `E0505` interdit de conserver une projection à travers la consommation.
5. [Le relais existant](../../../tests/vtd_natif/relais_dynabook.rs) exerce quatre bornes sur une maquette séparée à fonction directe. Les 32 parcours par ISA donnent 83 emprunts, deux retours complets du même témoin, 15 refus avant préparation et 15 refus au retour. Ces derniers atteignent préparation, confrontation et décision. Ils ne valident jamais le retour. Les cinq contrôles de filiation avec pont incluent une géométrie valide sans source actuelle, refusée par `SansAffectation`.

L’essai initial visait un motif trop tardif. Le déplacement de la base CPU enfant provoque déjà `titre BAR0 ambigu`. Une seconde injection sur la seule fenêtre de racine atteint `translation PCI incertaine`. L’échec initial ARM64 et les différences de présérie sont conservés. Le générateur des mutations distingue aussi la racine sans BDF de l’enfant. Aucun changement de règle pour obtenir un succès.

## Première donnée absente et suite utile

**Lacune de rejeu.** Dans le parcours ordinaire, `admission_a8.rs:415` appelle `Observation::recenser`. `memory/mmio_passif.rs:675–768` dispose du résultat de chaque lecture après retrait de la page. Pour le prochain raccord local, transmettre sous emprunt le résultat global de `recenser` avec les seules observations du même parcours, une fois vérifiés les vetos de fin et la stabilité entre passes. Consommer cette jonction avant la formation de la référence de stockage. Le critère de sortie est de rejeter l’omission ou l’échec d’une visite tardive même si la géométrie de l’enfant a été conservée dans les traces. Une trace partielle est possible dès la branche d’erreur de `parcourir`. La pièce historique ne peut être complétée rétroactivement.

**Limite d’admission.** Même avec une énumération complète, il manque une détention indépendante du NVMe actuel liée à la même période. `Attribution::du_domaine` du laboratoire laisse les titres, le relevé du gestionnaire et l’origine absents. Seul le superviseur du stockage natif pourrait fournir domaine, titulaire, génération et route. Le gestionnaire de ressources devrait justifier les pages attribuées et l’exclusivité de l’enfant Ethernet. La plateforme ou son moniteur authentifié doit corroborer la garde antérieure à la première exposition, les alias et la continuité de l’unité partagée avec NVMe jusqu’au retour. Aucune telle source n’est établie sur les pièces disponibles. Le MSI garde ses inconnues de routage, d’alias, de non-interférence GM107, de masquage INTx et de continuité AHCI.

Les résultats de [d68d8206](../v025-titres-nvme/README.md) et [80ef5b1d](../v025-affectation-nvme/README.md) gardent leur portée. Aucun démarrage, nouveau relevé, accès matériel, changement d’ABI, activation ou extension de droit.
