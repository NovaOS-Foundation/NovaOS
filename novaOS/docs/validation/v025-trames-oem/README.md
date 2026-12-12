# Trames IPv4 de longueur variable sous bail OEM

**12 décembre 2026 · Dix essais sur dix conformes sous Q35 à 384 Mio.** TGP et ALX ont transmis les deux trames IPv4 unicast sur un même bail, effectué les soldes TX/RX indépendamment et rendu le lot une seule fois au nominal. Une dette RX ou une longueur incohérente entraîne la conservation. [English](README.en.md) · [Recette](reproduire.md)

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
| Q35 du candidat | Dix arrêts normaux. Quatre rendus uniques et six conservations attendues, avec refus de réadmission. |
| ABI et protections | Les suites de registre (9 et 5 tests) passent avec la chaîne Apple prévue par la recette. 257 fonctions, 17 domaines, 48 sélecteurs et 12 paires FR/EN. Le registre historique conserve 40 refus Dynabook et 30 MSI. |

La remise du 11 décembre avait recensé zéro démarrage après deux refus du contrôle automatique. Le 12 décembre, l’accord de Thierry a été vérifié dans son message d’origine et la soumission au contrôle normal a abouti. DHCP requiert un comportement broadcast hors du filtre unicast de ce profil. ArmVirt, 82574L, stockage et la matrice mémoire supérieure ne sont pas repris ici. Les preuves historiques conservent leurs révisions et leur portée. MSI 3/4 et les deux fenêtres tardives demeurent ouverts. Le titre actif et la garde initiale applicables aux PC restent à établir.

## Réception Q35 du 12 décembre

| Cas exécuté en TGP et en ALX | Observation dans l’invité |
|---|---|
| Deux échanges sur le même bail | Le pilote Ring 3, le pair RAM et le destinataire vérifient les octets. La première requête a 47 octets utiles et 13 octets nuls de bourrage. La seconde a 157 octets utiles. Les réponses livrées ont 60 et 157 octets. Les sentinelles DMA et la queue du tampon utilisateur restent intactes. Deux dépôts, deux observations et deux soldes par sens, puis un seul rendu. |
| Capacité de sortie de 59 pour 60 octets RX observés | TX soldé. La récolte RX refuse la copie et laisse le tampon utilisateur intact. Une observation RX, zéro solde RX. |
| Longueur RX discordante | Le modèle inscrit une longueur supérieure d’un octet. Le courtier refuse à la vérification de l’avis, avant la récolte. TX reste soldé et le prêt RX reste ouvert. |
| Mort du titulaire avec RX dû | Le superviseur arrête le vrai processus après la notification RX. La sortie 125 et la purge du bit en attente sont observées. TX reste soldé, RX reste dû. |
| Deux échanges historiques de 64 octets | Quatre récoltes, un réveil depuis une attente bloquée et un seul rendu par famille. |

Dans chacun des six cas de conservation, le bilan retrouve cinq tables et 258 pages TGP ou 259 pages ALX. La réadmission est refusée et le voisin reste intact. Dans les quatre cas nominaux, le bilan revient à zéro page et zéro table. Les huit cas variables refusent également une annonce TX de 2049 octets avant le premier dépôt. Le seuil de 384 Mio vise le transport privé et la copie sur ce profil x86. Les points 4 à 128 Gio ne sont pas nécessaires pour revendiquer ces dix observations.

La relecture hors ligne retrouve les dix verdicts enregistrés pendant la campagne, les mêmes ELF dans les dix images, la configuration Q35 mono-vCPU sans carte réseau émulée, et la continuité des contrôles PK, KEK, db et dbx à chaque démarrage. La source Ethernet, la garde et les acquittements sont représentés en RAM. Le processus et l’IPC ont été exécutés en invité. Le support de démarrage présenté par QEMU est VirtIO-blk. Les preuves NVMe/AHCI restent à leurs révisions antérieures. [Résultats et empreintes](resultats.json)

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

## Bilan du 11 décembre

Environ 108 minutes actives cumulées sur 120, dont environ 28 pour ce complément et sa remise. Les quatre dépôts canoniques ont un worktree chacun. NovaOS, NovaKernel et NovaDrivers comptent chacun deux branches locales, NovaNet une. Les références distantes déjà suivies sont respectivement au nombre de 1, 1, 1 et 0 ; GitHub n’a pas été interrogé. Un seul chantier a travaillé sur ce complément.

L’espace libre mesuré est passé de 305,3 Gio à environ 304,1 Gio. Le point bas relevé est supérieur à 303 Gio. Le lot de construction occupait 1,69 Gio avant le nettoyage. Après vérification des preuves, lecteurs et dépendances, quatre intermédiaires hôtes ont été retirés. À cette date, 0,88 Gio étaient réservés à la reprise. La conservation couvrait l’assemblage candidat, les produits du profil et le cache utilisé par la recette des notices. Leur retrait a été effectué le 12 décembre après réception. L’archive de preuves occupe environ 18 Mio. Le banc QEMU et le verrou sont libres.

## Bilan de la réception du 12 décembre

La campagne s’est déroulée de 04 h 00 min 41 s à 04 h 01 min 08 s, heure de Paris. La réception avec ses contrôles et la remise représente environ sept minutes actives supplémentaires. Le bilan antérieur reste d’environ 108 minutes. Les dix reçus et les sorties finales du magasin sont conservés dans `OS-archives/v025-trames-oem-reception-1212`. Les ELF restent dans l’archive du 11 décembre. Le lecteur hors ligne reproduit ces verdicts avec les deux archives.

Les mesures d’espace libre avant et après réception sont de 303,6 et 304,4 Gio. Le lot occupait 1,04 Gio avant son retrait. Les dix images, les copies de travail et les intermédiaires du lot ont été retirés après contrôle des dépendances et des empreintes. Le verrou partagé et le banc sont libres. Les neuf verrous et les pointes des fournisseurs sont inchangés. La v0.25 reste ouverte.
