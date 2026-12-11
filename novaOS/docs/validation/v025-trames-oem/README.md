# Trames IPv4 de longueur variable sous bail OEM

**11 décembre 2026 · Réception partielle.** Les contrôles de longueur du noyau et les descripteurs des deux familles passent sur Darwin ARM64 et sur x86_64 sous Rosetta. L’encodeur NovaNet fournit exactement les octets attendus dans les deux sens. Le candidat Q35 et son acteur Ring 3 ont compilé. Aucun des dix scénarios Q35 n’a démarré sur ce candidat. L’acceptation du trajet complet, des soldes et du rendu reste ouverte. [English](README.en.md) · [Recette](reproduire.md)

## Format privé

Le superviseur choisit la variante avant l’admission du titulaire dans `ethernet-oem-ram`. Les anciens modes gardent leur enveloppe de 128 octets avec données de 64 octets dans l’en-tête. Le nouveau profil conserve l’alignement de huit octets de l’adresse de l’enveloppe. Les longueurs sont en octets, sans arrondi de copie. Au plus un engagement par sens reste ouvert.

| Opération | Octets 4..6 et 6..8 de l’en-tête (u16 LE) | Corps et contrôles |
|---|---|---|
| Dépôt TX (1) | Longueur utile de 14 à 1514, puis zéro | Exactement 128 + utile. Le noyau contrôle la plage utilisateur et copie les octets utiles une fois sous la garde du processus. Le dépôt consomme cette copie stable. La longueur déposée est le maximum de 60 et de la longueur utile. Le bourrage est initialisé à zéro. |
| Prêt RX (1) | Zéro, zéro | 128 octets. L’étendue et les permissions du slot du lot déterminent le prêt. |
| Observer TX/RX (3) | Zéro, capacité de sortie de 1 à 1514 | Exactement 128 + capacité. Après observation contrôlée, le noyau renseigne les longueurs utile et observée et livre seulement les octets observés. La valeur de retour inclut les 128 octets d’en-tête. La capacité de sortie ne modifie pas le prêt. |
| Autres opérations admises (2, 4, 5, 8) | Zéro, zéro | Enveloppe de 128 octets. L’avis, la récolte et le solde demeurent des opérations distinctes. |

Sur le modèle TGP la longueur RX du descripteur est hors FCS. Sur le modèle ALX le RRD compte les quatre octets de FCS, exclus de la copie utilisateur. Le pas mémoire du RFD ALX demeure de huit octets. Le journal et le registre conservent le rang par sens ainsi que la longueur au réemploi d’une case. Une lecture ou une copie incertaine après exposition entraîne la conservation. Le retour vérifie de nouveau le titulaire et le titre. Aucun emprunt utilisateur ne traverse la section protégée par UNITES.

## Preuves

| Contrôle | Observation |
|---|---|
| Chemin hôte de réservation et de dépôt | 46/46 sur ARM64 et 46/46 sous Rosetta. La régression contrôle 14, 47, 60, 64, 129, 157, 256, 1501 et 1514 octets, les refus à 13 et 1515, le bourrage, la queue et les longueurs des deux formats de descripteurs. |
| Encodeur NovaNet | Deux requêtes et deux réponses Ethernet/IPv4/ICMP unicast, comparées octet par octet à un calcul Python indépendant sur chaque ISA. La première requête a 47 octets utiles et 13 de bourrage. La seconde a 157 octets utiles. Les réponses occupent respectivement 60 et 157 octets sur le fil représenté. Lecture de retour et octet suivant vérifiés sur hôte. |
| Lecteur historique | Deux tests de sélection réussis. Relecture hors ligne des douze séries archivées antérieures, avec égalité de chaque verdict original. |
| Q35 du candidat | 0/10. Les cas `trames`, `capacite`, `longueur`, `mort-trames` et le témoin historique `avis` de 64 octets sont préparés pour TGP et ALX. L’IPC, les bords du tampon utilisateur, le solde séparé TX/RX, la mort avec dette et le retrait sur le nouveau binaire restent à observer. |
| ABI et protections | Les suites de registre (9 et 5 tests) passent avec la chaîne Apple prévue par la recette. 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires FR/EN. Le registre historique conserve 40 refus Dynabook et 30 MSI. |

Le contrôle automatique a refusé la campagne Q35, puis sa nouvelle soumission accompagnée de la clarification budgétaire de la MOE. Il exige un accord direct de Thierry après le refus. Ni copie firmware, ni acquisition du verrou, ni image de campagne n’a été nécessaire. Cette réserve porte sur la réception en invité. DHCP requiert un comportement broadcast hors du filtre unicast de ce profil. ArmVirt, 82574L, stockage et la matrice mémoire supérieure ne sont pas repris ici. Les preuves historiques conservent leurs révisions et leur portée. MSI 3/4 et les deux fenêtres tardives demeurent ouverts. Le titre actif et la garde initiale applicables aux PC restent à établir.

## Révisions, incidents et conservation

| Pièce | Révision mesurée |
|---|---|
| NovaOS, composition du noyau et de l’acteur Q35 | `3afeaf64265f7a1a2004d08d5a347b1a18cde6d9` |
| NovaOS, suite hôte corrigée | `7e61612fe6fa73e8042128ff8fe96c042a6d1ec7` |
| NovaOS, sélection historique du lecteur | `032800d68925f9a86ac7d6747b639fd70781ef47` |
| NovaKernel | `ba45f157fb7da7302505d59d39ea0185dd992b8f` |
| NovaDrivers | `8db2c1e5fca721203515f8e5ac5c0508bd87a806` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

À la première révision NovaOS, le témoin hôte conservait un emprunt de la charge TX après la fin de vie du tampon. Rust a refusé de le compiler (E0597). Le correctif conserve les identifiants nécessaires aux opérations ultérieures. Cette même première révision inscrivait huit nouveaux scénarios dans la sélection historique par défaut. Le lecteur corrigé garde douze scénarios par défaut et accepte les huit autres sur sélection explicite.

Le premier appel au contrôle ABI a sélectionné clang++ Homebrew et a échoué sur la compilation des en-têtes C++. L’appel conforme à la recette versionnée utilise la priorité `/usr/bin` et valide les deux suites, sans changement des sources ni de la configuration du Mac.

Le noyau x86 de laboratoire et l’acteur ont compilé en release. La passe automatique rust-objcopy a signalé SIGABRT. Le dérivé explicite llvm-objcopy a été produit et vérifié. Le noyau et l’acteur incorporé diffèrent de leurs prédécesseurs dans les segments chargés ; aucune équivalence d’exécution n’est acquise. L’archive privée `OS-archives/v025-trames-oem-1211` conserve les compositions, neuf verrous, exécutables mesurés, empreintes, journaux de construction et de test, verdicts hôtes et comparaison des segments. Seuls les verrous NovaKernel et NovaDrivers ont évolué.

## Bilan de la tranche

Environ 108 minutes actives cumulées sur 120, dont environ 28 pour ce complément et sa remise. Les quatre dépôts canoniques ont un worktree chacun. NovaOS, NovaKernel et NovaDrivers comptent chacun deux branches locales, NovaNet une. Les références distantes déjà suivies sont respectivement au nombre de 1, 1, 1 et 0 ; GitHub n’a pas été interrogé. Un seul chantier a travaillé sur ce complément.

L’espace libre mesuré est passé de 305,3 Gio à environ 304,1 Gio. Le point bas relevé est supérieur à 303 Gio. Le lot de construction occupait 1,69 Gio avant le nettoyage. Après vérification des preuves, lecteurs et dépendances, quatre intermédiaires hôtes ont été retirés. Il reste 0,88 Gio pour une éventuelle reprise de la réception avec les entrées exactes. Cette conservation couvre l’assemblage candidat, les produits du profil et le cache utilisé par la recette des notices. Leur retrait dépend de la réception de ce candidat ou de son abandon explicite. L’archive de preuves occupe environ 18 Mio. Le banc QEMU et le verrou sont libres.
