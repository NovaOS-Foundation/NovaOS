# Identification PHY sous détention OEM · 11 décembre 2026

**Le noyau lit les deux mots d’identité sur le même port programmé pour les profils I219-TGP et ALX.** Le code de production a exécuté le dialogue sur Darwin ARM64 et x86_64 sous Rosetta. Le fournisseur hôte intercepte chaque accès dans la RAM du port. Une prise réelle sur le Dynabook ou le MSI attend toujours une autorité de plateforme. [English](README.en.md) · [Recette](reproduire.md) · [Mesures](resultats.json)

## Raccord et droits

Le superviseur choisit `Detention::avec_identification` avant la publication. Après la programmation canonique des dix mots et ses relectures, `identifier_phy_oem` retrouve le lot par le titre du titulaire. La clé de l’autorité, le canal IPC et l’incarnation conservent leurs rôles distincts. `Port::registre_identification` vérifie la prise, l’identité PCI, le BAR et la fin du mot de 32 bits. Le courtier revalide le lot, les traductions, le port, la garde continue et la fermeture avant les effets et au retour. `IdentificationPhy` exige séparément l’exclusivité du moteur, la maîtrise des agents et la page standard attribuée. Un compilateur refuse l’entrée avec le seul droit de programmation (`E0599` sur les deux ISA).

| Profil du banc | Mot BAR et sélection | Commandes imposées par le noyau | Observation fictive |
|---|---|---|---|
| I219-TGP, 8086:15fc rév. 20h | MDIC +0x20, PHY HV à l’adresse 2 | 08420000, 08430000 | 1234a5bc |
| E2400 ALX, 1969:e0a1 rév. 10h | MDIO +0x1414, PHY intégré | 07a20000, 07a30000 | 3456789b |

`identifier_phy` réutilise `lire_phy` pour les registres Clause 22 2 puis 3. Le transport vérifie la dernière transaction remise, lit l’état du moteur et dépose dans le même BAR RAM. Il consomme la commande et publie le résultat associé. Le numéro de transaction appartient au modèle. Le courtier vérifie sa concordance, les bits de fin ou d’erreur et le registre concerné. Le second dépôt exige la fin certaine du premier. La borne de quatre relectures par commande est un choix de laboratoire. L’état occupé, un mot ancien et une simple répétition de la commande échouent aux contrôles. Les deux mots constituent un dialogue à usage unique.

Les accès MAC existants restent chez `port_oem::Port` pour la prise et la restitution de SWFLAG TGP, ainsi que l’arrêt ALX avec INTx masqué. Le programmateur de dix mots vérifie les pages TGP +0x2000/+0x3000 et exige l’observation distincte d’image chargée pour ALX. Le droit PHY a son propre filtre. Les listes passives et le pilote du 82574L gardent leur portée. [Références e1000e et alx aux révisions étudiées](../v025-producteur/sources.md)

## Qualification

- Chaque ISA a passé 45 tests de réservation. Parmi eux, une régression exerce 15 scénarios sur chacune des deux familles, soit 60 observations de scénario sur les deux ISA. Au nominal, deux dépôts et quatre relectures au total produisent l’identité. Le port reste pris. Une deuxième demande est refusée.
- Titre ou page incorrects, moteur occupé, exclusivité ou fin initiale inconnue donnent zéro dépôt PHY. Une absence de fin donne un dépôt et quatre relectures. Une ancienne transaction, un écho discordant, une erreur du moteur, une rupture entre les mots ou une dernière fin incohérente interdisent la suite. Une identité vide ou la fermeture ordonnée au retour des deux mots interdisent la livraison de l’identité. Les ressources déjà exposées restent comptabilisées. Au contrôle terminal, les 258 pages TGP ou 259 pages ALX et les cinq tables sont retenues, avec le voisin intact.
- Le premier candidat `d22b463b` a comparé, dans la sonde, le canal 43 à la clé 71. Le nominal ARM64 a conservé le lot avant tout dépôt. `923d58aa` appelle le vérificateur de lot qui contrôle ces identifiants séparément. `ba00dc03` ajoute deux refus indépendants de l’état apparent du moteur. La trace d’échec et son exécutable sont archivés.
- Les régressions MAC comptent 55 réussites et deux cas ignorés par ISA sur le premier candidat. La seule entrée modifiée ensuite est le nouveau test de réservation, extérieur à cette suite. Le registre final retrouve 48 sélecteurs, 257 fonctions et douze paires de fiches FR/EN.
- Quatre démarrages Q35 de `ethernet-oem-ram` à 384 Mio ont exercé le dépôt commun sur l’ELF final. Pour chaque famille, le nominal donne quatre avis, quatre récoltes, un réveil et un rendu unique. La fermeture pendant RECEIVE donne TX 1/1/1, RX 1/0/0, purge et conservation. Le processus et l’IPC sont réels dans cet invité. L’unique fournisseur du dialogue PHY se trouve dans le test hôte.
- L’acteur Ring 3 est identique octet pour octet au témoin `45244a61`. Le noyau brut et le chargeable diffèrent dans trois segments chargés. La passe automatique de `rust-objcopy` a signalé SIGABRT. La compilation et le retrait des symboles par `llvm-objcopy` ont réussi. L’empreinte du chargeable a été vérifiée sur chacun des quatre démarrages. La comparaison par segment est archivée. L’équivalence générale reste indéterminée.
- Les 257 et 513 échanges et les témoins NET4 Q35/ArmVirt restent acquis aux révisions de la réception précédente. Ce changement n’introduit aucun appelant Arm ni variation d’allocation selon la RAM. Les points 4, 16, 32, 64 et 128 Gio ainsi que les produits ordinaires et diagnostics restent hors de cette réception. Les canaris de ces quatre démarrages sont VirtIO-blk. Les preuves 82574L, NVMe et AHCI gardent leurs propres entrées. [Portée de la campagne précédente](../v025-avis-oem-invite/README.md)

## Jusqu’au premier échange physique

| Fonction | Preuve détenue | Pièce manquante et prochaine décision |
|---|---|---|
| Admission | Le BSP appelle `relever_mac` avec une remise absente et refuse la délégation exclusive. Les grilles historiques comptent 40 refus Dynabook et 30 MSI. | Établir l’origine de la garde DMA/IRQ dès la première exposition, la remise UEFI, le titre PI/GCD du BAR et la liaison authentifiée des identités de démarrage 16/32. |
| Dynabook, I219 | Prise SWFLAG, programmation et lecture MDIC interceptées pour cette variante. | Établir le repos et la remise MAC/PHY, l’exclusion des agents SMM/ME/Runtime et la continuité NVMe au retrait. |
| MSI, ALX | INTx maintenu masqué, contrôle d’image chargée et lecture MDIO interceptée. | Établir les trajets DMI/PEG et locaux dans les deux sens, l’exclusion GM107, la préservation SATA et la purge MSI réelle. |
| Autorité active et réseau | Détention, plan, deux lectures et comptabilité qualifiés dans leurs profils respectifs. | Fournir l’autorité légitime de chaque machine et les observations effectives de lien, de maîtrise des moteurs et de drainage avant d’autoriser le transport physique et son essai. |

Le dialogue délivre uniquement une identité représentée. La négociation, les changements de page, le reset, la lecture ALX 19 et l’armement restent hors de ce droit. Aucun sélecteur public ajouté. Le veto GM107 reste en vigueur. La réserve MSI 3/4 et les deux fenêtres matérielles tardives restent inexpliquées ou non exercées. A8 fermé, v0.25.0 ouverte, mandat physique 3 non engagé. [Garanties D1–D5 et M1–M5](../v025-garanties-admission/README.md)

## Provenance et clôture

| Dépôt | Entrée | Révision mesurée |
|---|---|---|
| NovaOS | `a2941e1b10346228fd52f83a1933d606d1876c29` | `ba00dc035ca21c3e37a5894351b1c150c935054f` |
| NovaKernel | `9220036063b7c05c51b8509900f963bfd0416747` | `928629e51403ef8221568f454d89c07d3b9c5ac6` |
| NovaDrivers | `d4d1337c67f1bef9391eb79dc14abc6b75c081e5` | Même révision |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | Même révision |

Les neuf verrous ont été contrôlés. Le verrou NovaKernel projette trois fichiers modifiés. Le refus automatique initial d’écriture du test a été respecté. La MOE a confirmé le dépôt canonique SynologyDrive. Après vérification du volume et de l’inode, l’écriture a été soumise de nouveau et approuvée. Le premier refus fonctionnel du banc est archivé séparément.

QEMU est arrêté, le verrou commun est libre et la copie OVMF inactive a été retirée. Les quatre contrôles avant/après de PK, KEK, db et dbx concordent avec l’original. Le stockage libre mesuré est passé de 305,29 Gio à un minimum observé de 302,31 Gio, puis à 304,88 Gio après retrait. Le répertoire propre au complément occupait 2,58 Gio avant retrait, au-dessus des 2 Gio prévus initialement. L’archive privée occupe environ 23,3 Mio et contient 80 fichiers dans `MANIFESTE`, plus les reçus de clôture reliés par `FIN.sha256`. L’ensemble de `OS-build` revient à 4,38 Gio.

Un chantier de développement pour les quatre dépôts suivis. NovaOS, NovaKernel et NovaDrivers comptent chacun deux branches locales et un worktree, NovaNet une branche et un worktree. Les nombres de branches distantes connues localement sont respectivement 1/1/1/0. Aucun décompte GitHub en direct. Les quatre dépôts sont propres après remise. Le complément consomme environ 25 minutes actives, soit environ 70/120 minutes cumulées avec la qualification antérieure des notifications, pause exclue.
