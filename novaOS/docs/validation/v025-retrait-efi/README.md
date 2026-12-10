# Retrait coopératif UEFI et conservation des tampons

10 décembre 2026 · [English](README.en.md) · [Qualification et commandes](reproduire.md) · [Mesures](mesures.json) · [Sources](sources.md)

**Deux retraits fermés sur modèle, treize quarantaines.** Dans les quinze démarrages Q35 x64 à 384 Mio, Limine a lancé un ELF NovaKernel autonome. Le noyau a retrouvé les deux pages réservées après la sortie EFI, y compris lors des refus. Aucune page du lot n’a été rendue à l’allocateur. Aucune carte Ethernet présente dans ce banc.

## Ce qui s’exécute

1. L’application alloue deux pages ACPI NVS contiguës à 96 Mio avant de charger le pilote de test. L’une porte le dossier de remise. L’autre contient un motif contrôlé sur les 4 096 octets. L’adresse imposée et la génération 17 appartiennent à cette VM neuve à bail unique.
2. OVMF charge une image avec deux DriverBinding. Deux contrôleurs privés distincts ouvrent le même enfant. Le premier binding possède aussi une ouverture annexe. L’application vérifie les plages des rappels et relève les ouvertures Block I/O. Elle cible le premier couple parent/enfant avec DisconnectController. Le second binding et son lien doivent survivre. Aucun déchargement d’image.
3. Aux quatre bornes (avant, Stop enfant, Stop parent, retour), une nouvelle allocation EFI à l’adresse de la page doit échouer. Le banc relit le contenu, le parent conservé et les ouvertures du stockage. Une cinquième allocation doit encore échouer après calcul des soldes. Les trois handles Block I/O observés correspondent à des interfaces. Le disque virtuel est en lecture seule et son empreinte est vérifiée avant et après chaque démarrage.
4. Le pilote lit réellement la page prêtée et demande sa restitution à la garde privée, qui répond NOT_READY. FreePool libère effectivement la fiche CPU contenant adresse et génération dans 14 scénarios. Le cas 14 conserve aussi cette fiche. Le cas 3 anticipe la demande et la libération de la fiche dès le premier Stop. La garde conserve la page de données. Le banc ne détourne aucun service firmware.
5. Le relais mesure son dossier de 32 mots, conserve un témoin tardif séparé et lance Limine. Une notification ExitBootServices contrôle le motif. Le profil noyau dédié exige la réponse Keep IOMMU et le scénario du banc. Après initialisation mémoire, il lit les deux pages via des mappings temporaires RO/NX, sous couverture NVS exclusive dans la carte Limine. Il vérifie la notification unique, le contenu, la somme et les comptes. Le lecteur hors VM reconstitue le dossier depuis debugcon et le compare aux 32 mots émis sur la série du noyau.

## Verdicts sur le chemin autonome

| Cas | Observation | Décision |
|---|---|---|
| 0, 3 | Retrait complet de la cible, demande normale ou anticipée différée, deux soldes RAM clos | Fermé sur modèle, pages retenues |
| 1 | Enfant détaché, Stop parent DEVICE_ERROR, répartiteur NOT_FOUND, deux ouvertures restantes | Quarantaine |
| 2, 11 | Succès avec deux ouvertures restantes ou les trois intactes | Quarantaine |
| 4, 5 | Transaction DMA ou notification IRQ non soldée dans le modèle | Quarantaine |
| 6, 12 | Route du voisin ou génération DMA momentanément changée puis restaurée dans le modèle | Quarantaine persistante |
| 7 | Somme volontairement altérée en mémoire | Refus du noyau |
| 8 | Ouverture annexe maintenue malgré succès | Quarantaine |
| 9, 10 | Ancienne génération ou double demande | Quarantaine |
| 13 | Demande tardive injectée par le banc après scellement, dossier initial intact | Refus du noyau |
| 14 | Aucune demande de retour ni libération de fiche | Quarantaine |

Le cas 3 a aussi réussi à 4, 16, 32, 64 et 128 Gio, avec exactement la même image. La matrice vérifie la réservation basse lors du démarrage. Elle ne sature pas la RAM.

## Limites de sécurité

Le producteur et le pilote coopèrent dans le même environnement EFI privilégié. Le noyau est un exécutable distinct. Le lecteur dépend des observations enregistrées. Les sommes ne signent ni le producteur ni le firmware. Les ouvertures sont comparées autour de Stop, sans surveillance exhaustive pendant Limine. L’intégrité du motif est échantillonnée. Le compteur tardif couvre les rappels instrumentés. La génération constante ne fournit aucune fraîcheur entre démarrages.

Les traductions, routes, réservations du voisin, transactions, interruptions et acquittements sont **modélisés en RAM**. La perte observée reste mémorisée même après retour à la valeur attendue. Aucune programmation VT-d ni réception MSI physique démontrée. La réponse de Limine ne certifie pas l’isolation. Aucun transfert vers un pilote actif, aucune remise en circulation de page, aucun appel physique FreeBuffer. Un gestionnaire OEM pouvant libérer directement des pages hors du pool privé demeure inadmissible. Sans maîtrise de cet allocateur dès l’origine, refuser avant Stop.

Le chemin historique à clé EFI périmée est rejoué séparément. Le transfert autonome ne revendique aucune visibilité sur les tentatives internes de Limine. Les chemins froid et dormant, les critères Live et l’ABI publique restent inchangés.

## Conséquences pour les deux pilotes

Les acteurs TGP et ALX contrôlent désormais les séries absolues avant de proposer un solde. Dans ce profil IPC RAM, pour N séries terminées, TX doit valoir [N,N], RX [N,N+1] et le dernier numéro livré N. Une demande d’arrêt du bon bail reste possible si le rapprochement échoue. Aucun solde n’est alors proposé. Le prêt RX restant appartient toujours au registre du courtier. Cette règle privée ne fixe aucune bijection MSI sur le silicium. Les parcours Ring 3 et EL0 restent séparés de la remise EFI.

## Décisions par machine

**Dynabook Tecra A50-J, I219-V13.** Les [neuf pages](../v025-p25-2b/resultats/README.md) justifient le cas de deux bindings partageant une image et d’un enfant à plusieurs parents. Le banc en reproduit le motif minimal. Résoudre les ouvertures extérieures de B117 et des autres agents, protéger H72/NVMe et la racine H406. Établir le titre PI/GCD et l’exclusivité BAR, les décodeurs, alias, agents persistants et la garde DMA/IRQ depuis les premières pages. Identifier les allocateurs SNP/PXE réels et démontrer la retenue avant leurs rappels, puis le repos MAC/PHY, SWFLAG et les invalidations terminales. Les 40 directions restent refusées.

**MSI GE62 6QC, E2400.** La MOA attribue au MSI la [dixième photographie](msi.txt). Le lancement P25-2B sur ce PC est un écart au protocole Dynabook. Le refus attendu STOP HORS CIBLE DYNABOOK est confirmé, page 1/1 et somme vérifiée. Le message seul ne désigne pas le modèle. La demande d’extinction affichée ne certifie pas l’extinction. Image effectivement écrite, contrôles du support, menu, BIOS, Secure Boot, câble, délai, incidents et retour restent sans confirmation individuelle. Aucune nouvelle observation de gestionnaire. Conserver les [résultats P25-2](../v025-p25-2/resultats/README.md), H219/B72, H23 et SATA. Résoudre les dépendances de B51, les alias, décodeurs et la séparation bidirectionnelle ACS/P2P, y compris GM107. Exiger une livraison MSI contrôlée avec INTx masqué, garde continue et drainage. Les 30 directions et le veto GM107 restent en vigueur.

**Arbitrage proposé.** Priorité à un producteur qui contrôle réellement l’allocation avant le premier prêt et en interdit le recyclage à travers Stop et les reprises EFI. Vérifier en laboratoire le registre de pages du courtier contre les traductions et invalidations réellement installées, en préservant le stockage. Si le propriétaire initial ou son allocateur échappent à la garde, exiger une autre chaîne de remise démontrable. Ensuite seulement qualifier la prise et le retrait propres à chaque puce, puis soumettre séparément un premier échange borné avec rapprochement du pair et restitution. Aucun nouvel essai physique proposé ici.

A8 fermé. v0.25.0 ouverte. Gel 33bfa7c6 maintenu. Aucune publication ou fusion.
