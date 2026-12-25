# Dynabook TECRA A50-J · I219-V13 · État VT-d avant reprise · Lot 3

[English](README.en.md) · [Recette](reproduire.md) · [Lecteur indépendant](relire.py) · [Plan antérieur](../v025-plan-dynabook/README.md)

**Le diagnostic sait maintenant qualifier les pages des unités DRHD de sa propre passe. La reprise reste fermée.** Lorsqu’une page manque ou est incompatible, l’écran en donne la catégorie. Même pour des pages candidates, aucun canal identifié dans les entrées de ce PE ne fournit l’état de leurs registres sous la responsabilité du détenteur Boot. La disponibilité d’un tel service sur le PC reste indéterminée. Aucune prise physique testée sur Dynabook ou MSI.

## Du PE à la décision

Dans le [PE privé](../../../boot/dynabook-remise/prequalification.c), après sélection, identité et unicité, la ligne 287 appelle `relever_plan` avant libération des handles. Dans [construire](../../../boot/dynabook-remise/inventaire.h), lignes 79–157, la double résolution ACPI et la comparaison de la carte encadrent la collecte PCI déjà accordée. Aucun appel de contrôleur ajouté. Les [pages](../../../boot/dynabook-remise/pages_boot.h) sont examinées avant `nova_preparer`, avant retour des emprunts et avant affichage. Le PE appelle effectivement `nova_preparer(&instant,NULL)`. Il ne contient aucun lecteur MMIO VT-d. Retour `EFI_ABORTED` sans EBS, relance, chaînage, programmation ou désarmement du watchdog. Le noyau séparé s’arrête toujours avant initialisation.

| Indice disponible | Ce que le code peut décider | Ce qui manque encore |
|---|---|---|
| DMAR et chemins EFI de la passe | Unités, exceptions, résolution des portées, fonction demandée et voisin de classe NVMe. L’ambiguïté arrête l’emprunt | Exhaustivité des maîtres, alias et identité du détenteur |
| Carte EFI revérifiée | Page entière de 4 Kio alignée, fin calculable, couverture unique dans la carte indexée, hors PE et RMRR, type MMIO, capacité UC et absence de RP. Compteurs d’absence, type, accès et conflit | Décodage matériel attribué à cette unité, propriété, UC effectif, méthode de lecture et durée. Une page candidate peut aussi annoncer d’autres capacités de cache ou Runtime |
| [GCD de préparation A8](../../../boot/preparation-a8/ressources_mmio.h), lignes 639–660 | L’autre collecteur demande la carte ou un descripteur DXE. Il n’est pas appelé par ce PE | Le descripteur seul ne livre ni mandat de lecture VT-d ni observation liée au détenteur |
| État de commande PCI | BME instantané sur la liste obtenue, classe du voisin sur l’unité | Domaines, protections des autres maîtres, activités persistantes et intégrité des lectures sous bail |
| [État historique](../v025-faisabilite-reprise/relecture.txt), lignes 1–8 | Trois unités VER 10h et une 40h, CAP avec PLMR/PHMR, GSTS 40000000h sur les quatre. RTPS seul, TES et IRES nuls lors du relevé | PMEN, limites, granularités et situation actuelle. Le bit IR de DMAR 05h n’active aucune route |

Le noyau verrouillé à `1125e002c50faa0c605ce2cf6ac429963b076989`, `novaOS/kernel/src/hardware/physical_dma/lecture.rs` lignes 70–158, exige pour `lire` une page identifiée et lisible en UC. `decrire` impose UC seul sur MMIO et restreint les ressources Runtime. Les exceptions chipset exigent un décodeur établi. Le filtre descriptif de ce PE ne satisfait pas ce contrat à lui seul. Aucun assouplissement du noyau. Le parcours passif `sonder` contrôle deux fois VER puis la révision. Nous en reprenons l’ordre et la sélection de versions. Appeler tout le parcours ajouterait notamment FSTS, RTADDR, IQA ou IRTA selon capacités, hors mandat. Aucun pointeur de table lu.

## Objet indépendant et portée des essais

Le [lecteur](../../../boot/dynabook-remise/lecteur_boot.c) est compilé en objet x86_64 freestanding séparé, sans import ni fonction de lecture par adresse. Sur Darwin uniquement, [le service inerte](../../../boot/dynabook-remise/essai_boot.h) alimente l’entrée C effective. Le [contrat](../../../boot/dynabook-remise/service_boot.h) emprunte les références indépendantes du détenteur, dans un ordre différent de DMAR. Il vérifie la même période, la clé de carte, le titulaire, sa génération, la bijection des pages et segments, la largeur physique, la méthode et les champs autorisés. Les 32 unités maximales du parseur privé, limite de travail héritée liée ici au masque de correspondance, sont contrôlées avant indexation. Au-delà, abandon intégral. Pour l’étendre, faire évoluer ensemble le budget de travail du parseur et le suivi de correspondance. Aucun écrêtage.

La méthode attendue répond à un sélecteur nommé, renvoie le nombre exact d’octets, garantit la lecture UC alignée non destructive, sans allocation, ni reconfiguration ou réentrée. Son détenteur doit maintenir les références et mémoriser les ruptures entre appels, même après retour aux mêmes valeurs. Une fonction qui ne vérifierait que les valeurs finales ne satisferait pas ce contrat. Les références sont confrontées avant et après chaque demande, puis la carte est comparée de nouveau, clé et contenu, et la garde vérifiée autour de la décision. Tout défaut invalide le lot entier sans deuxième tentative. Même le seul résultat consommable porte `SANS_MANDAT`. La validité des observations s’arrête avec l’emprunt.

| Sélecteurs autorisés en essai | Largeur et condition |
|---|---|
| VER 00h, CAP 08h, ECAP 10h, GSTS 1Ch | 32, 64, 64, 32 bits. VER concordant deux fois avant tout autre champ. Versions 1.x, 2.x, 30h, 40h, 50h et 60h uniquement |
| PMEN 64h | 32 bits si CAP annonce PLMR ou PHMR. Désaccord entre EPM et PRS, arrêt |
| PLMBASE 68h, PLMLIMIT 6Ch, PHMBASE 70h, PHMLIMIT 78h | Paire basse 32 bits ou haute 64 bits selon CAP et PMEN actif. Granularité fournie pour chaque paire, limite inclusive, largeur et débordement vérifiés. Aucune écriture de sondage |

Les lectures de vérification se font en sens inverse. Deux observations égales ne prouvent pas la continuité. [Sources Intel et limites](../v025-faisabilite-reprise/sources.md), I5 §11.4 et [règles PMR](../v025-faisabilite-reprise/README.md). Deux quadruplets VER/CAP/ECAP/GSTS documentés alimentent un témoin **synthétique de deux unités**. Toutes les valeurs PMEN et limites sont fictives, y compris zéro. Aucun assemblage de démarrages du PC.

| Résultat sur ces deux unités | Décision du [plan commun](../../../boot/dynabook-remise/preparation.h) |
|---|---|
| RTPS seul, PMEN nul fourni | Étudier deux traductions et deux protections IRQ sous Boot |
| TES actif, IRES nul | Examiner le maintien des deux traductions et préparer les deux protections IRQ |
| TES et IRES actifs et cohérents | Examiner les deux protections existantes. Contenu des tables, validation des sources et continuité toujours inconnus |
| PMR couvrant le PE seul | Deux couvertures du PE, zéro couverture du minimum Boot, Runtime et ACPI. Une PMR ne fournit aucune route IRQ ni traduction |

## Décision pour le premier essai sans trame

1. Au point de `construire` juste après `pages_boot`, rechercher auprès du propriétaire du remappage sous Boot une remise **révocable** des champs nommés sur toutes les unités de la même passe. Il doit fournir la référence indépendante du décodeur par page, sa période, les granularités et les garanties d’accès. Aucun producteur ainsi identifié dans les protocoles utilisés. Cette absence ne démontre aucune impossibilité matérielle.
2. À défaut, l’intégration minimale serait un service en lecture seule détenu par ce propriétaire, avec attribution et méthode vérifiées pour chaque page, contrôle de révocation et refus sans repli. Toute liaison matérielle attend un nouvel arbitrage. Une adresse DMAR, GCD ou une simple capacité UC ne permet pas de lancer cette lecture. Premier critère de sortie, obtenir un état complet de même période que le plan et rejeter tout changement jusqu’au retour.
3. Décider ensuite, sous mandat distinct du propriétaire, du maintien des protections ou de leur préparation *avant* toute responsabilité de reprise, au plus tard avant la première tentative EBS. La confiance antérieure admise ne couvre aucune lacune. Vérifier la couverture des maîtres et interruptions, la continuité du NVMe et les [conditions D2 à D5](../v025-garanties-admission/README.md), dont délégation exclusive, fin des usages Boot, ME/SMM et repos du contrôleur. Aucune activation autorisée.

## Réception du 13 décembre 2026

Base `802d2a81a593e70e3054898a6242cbf3dbbfe80e`, candidat `b8e395454fe55e5caf5f2b61e24ba9968452d173`. Neuf verrous identiques. Les assemblages de 9 452 et 9 458 fichiers ne diffèrent que sur onze fichiers du diagnostic privé.

* Par ISA Darwin ARM64 et Rosetta x86_64, 48 cas d’entrée, 88 du plan, 94 du lecteur, 1 277 consultations inertes. Sept observations sans mandat, 87 écartées dont 38 interruptions à chacun des appels et neuf variations de champ. Zéro EBS, lancement, minuterie ou écriture. Cinq cas BSP séparés par ISA. Traces optimisées et UBSan identiques. Douze mutations refusées par le lecteur indépendant.
* 93 exclusions noyau dont AArch64, deux exclusions de sélection PE et trois exclusions de liaison ou compilation du lecteur. PE x86_64, entrée RVA 15F0h, appel 48FDh vers 1000h. Noyau ELF identique au lot 2. Les 40 + 30 refus, GM107, les 48 sélecteurs et le Live sont des résultats antérieurs relus. Aucun nouvel essai du Live. A8 fermé et 7fde4fa2 préservé.
* Premier échec conservé dans `premier`. Le test cherchait « garde NVMe » sur un écran qui affiche « Garde DMA/IRQ et NVMe ». Correction du seul attendu. Aucun résultat de protection modifié.
* Ni EFI, VM, PC, USB, image amorçable, commande stockage, MAC, transfert, publication DMA/IRQ ou trafic. Les deux prises physiques sont non testées, conditions logicielles non satisfaites et faisabilité matérielle indéterminée.
* Preuves privées `OS-archives/v025-etat-boot-1312`, 29 pièces, SHA-256 du manifeste `7430ff806424f7aae7677e3689a1cd4a83d5e218f46fd4022b3e24f280702300`. Pic mesuré du lot 1,74 Gio, retrait vérifié après examen des dépendances. Ajout du lot 1 124 Kio, archives globales 89,02 Gio. L’écart global ne mesure pas l’ajout de ce seul lot.
