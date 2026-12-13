# Rôles PCI avant agrégation · NovaOS v0.25.0

13 décembre 2026 · [English](README.en.md) · [Recette et empreintes](reproduire.md) · [Résultats](resultats.json)

**Aucune prise autorisée sur les deux PC.** À agrégats PCI identiques, le chemin passif distingue désormais deux agents différents pour la gestion de la fonction et le rattachement de son enfant. Il sait signaler des usages supplémentaires. La référence indépendante de couverture et la fin des usages restent inconnues.

## Du tampon au diagnostic

Dans [le transport](../../../boot/passif-cible/transport.rs), les appels existants de `Efi::ouverts` et `Efi::racine` alimentent `Releve::traiter`. La liste empruntée expose le protocole, l’hôte, la cible, le collecteur et, pour chaque ligne, l’agent, le contrôleur, les attributs et le compte. Zéro donne une absence explicite. Les identités opaques se comparent dans un relevé seulement. Les répétitions subsistent. La taille, l’alignement et la fin de plage sont vérifiés avant création de la tranche. Le diagnostic précède le cumul historique et la libération. Chaque tampon reçu par le chemin de succès est rendu une fois, y compris si son analyse échoue. Un échec de libération interdit de publier le cumul local. Aucun appel de service supplémentaire.

[Suivi](../../../boot/passif-cible/roles_dependances.rs) applique `pcie::roles::Pli` de NovaKernel à la fonction ciblée et aux listes racine. Le même code classe les rôles et les entrées invalides dans `remise_plateforme::partage::cooperation::Relations::analyser` avant réduction. Ce dernier contrôle aussi le graphe étendu et ses autres contraintes. Le collecteur passif ne dispose que de la vue directe. Il distingue les lignes hors cible, une liste absente, un pont sans ouverture, les rôles manquants, ambigus ou discordants, les usages supplémentaires et la couverture absente. Aucun veto n'accorde de titre. Une consultation n’est ni une prise de gestion ni une preuve de fin.

`observer` contrôle trois contextes. Chaque recherche recommence les compteurs et les identités. Seul le motif prioritaire persiste entre les passages. Le diagnostic privé est évalué puis écarté à la frontière d’affichage de [passif](../../../boot/passif-cible/efi.rs) et du [témoin](../../../boot/passif-cible/temoin.rs). Le texte historique reste disponible. La barrière de compilation ne constitue aucune preuve. Pas de second inventaire indépendant, de détachement, de transfert, de publication ou d’activation. Les entrées Live et A8 restent inchangées.

## Cinq pièces séparées

Une relation est ici un enregistrement avant agrégation. N additionne ses ouvertures. La colonne extérieure compte les autres enregistrements détaillés, sans les confondre avec des relations absentes du dossier.

| Pièce | Racine, lignes / N | PCI cible, lignes / N | Hors projection, lignes / N | Première limite |
|---|---|---|---|---|
| P25-1-D | 1 / 1 agrégé | ? / 43 | inconnu | Comptes seuls, aucun appel de sonde |
| P25-2-D | 2 / 2 | 2 / 2 | 45 / 94 | STOP tronqué, extrait seul, couverture absente |
| P25-2B-D | 2 / 2 | 5 / 43 | 172 / 598 | Trois consultations, un contrôleur nul |
| P25-1-M | 1 / 1 agrégé | ? / 15 | inconnu | Comptes seuls, aucun appel de sonde |
| P25-2-M | 2 / 2 | 4 / 15 | 47 / 147 | Deux consultations, un contrôleur nul |

Sur les trois extraits exploitables pour la lecture partielle, deux listes, deux rappels de restitution simulés et un même agent pour les deux rôles PCI à compte unitaire. Un seul rattachement racine à la cible, N1. L’agrégat PCI est respectivement 2/1/1, 43/1/1, 15/1/1 pour total, gestion et enfant. Les 4, 7 et 6 enregistrements ne forment pas un graphe commun. Le STOP de 2-D reste opposable, sans complément depuis 2B-D. La [vue étendue antérieure](../v025-dependances-p25/README.md) et ses refus ont été rejoués séparément. Ni les groupes statistiques ni les marqueurs de stockage ne sont ajoutés aux lignes ciblées.

| Machine | Première limite des usages détaillés | Première pièce de confiance absente |
|---|---|---|
| Dynabook I219 | Les trois consultations ne sont pas soldées. Dans la vue étendue, GET A117 sur H61/G18 N6, une consultation extérieure sans cible connue et sept arcs descendants de H61. | Garde initiale attestée par le firmware et le gestionnaire de plateforme sur l’unité partagée avec NVMe, alias et autres maîtres compris. Exclusion ME/SMM et continuité du voisin à établir. |
| MSI E2400 | GET A234 N1 et BY_HANDLE A335 N12. Le contrôleur du second est inconnu. B234 → I227 ne résout pas A335. H23 reste une dépendance de démarrage distincte. | Même garde initiale, avec preuve des trajets locaux et DMI/PEG aller-retour et de non-interférence GM107. AHCI distinct et maintien du masque INTx à établir. |

## Raccord local suivant

Dans [passif-gestion](../../../boot/passif-gestion/src/main.rs), à la sortie des contrôles de stabilité de `relever`, exploiter `Base` et `Vue` avant `rapport` et `borner`. Les usages, protocoles, liaisons et images y existent avant sélection pour l’écran. Projeter sous emprunt les dépendances disponibles d’un seul relevé vers `cooperation::analyser_usages`. Garder les inconnues, les alias d’image, les rôles sans contrôleur, les parents multiples et la distinction Boot/stockage. Ne jamais fabriquer `Dependances::reference` depuis `Base` ou son double relu.

Critère proposé sur hôte, sans nouvelle collecte. Une relation omise de l’affichage reste détectable si elle existe dans la base fournie. Une relation absente de la pièce reste inconnue. Vérifier H61 et H23 séparément et maintenir le refus sur la seule lecture. La première prise sans émission dépend encore d’une couverture indépendante sous garde, de la délégation PI/GCD exclusive par page, des cinq protections et d’une autorisation distincte. Aucun essai PC ne découle de ce résultat.
