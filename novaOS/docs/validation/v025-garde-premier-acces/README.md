# D5 · La garde du premier accès I219 jusqu’au retour

13 décembre 2026 · [English](README.en.md) · [Recette FR/EN](reproduire.md) · [Lecteur](relire.py) · [Critères D1 à D5](../v025-garanties-admission/README.md)

**Le courtier sait désormais refuser avant sa première lecture MAC et conserver le domaine si le détenteur révoque ses faits avant la décision finale.** Ce parcours a été exécuté sur RAM Darwin. Le Live x86_64 compile le contrôle et ne l’appelle pas. Aucun détenteur habilité à construire cette garde sur PC n’a été identifié. Aucun essai physique n’est ouvert.

- **Dynabook TECRA A50-J I219-V13, prise physique non testée.** Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.
- **MSI GE62 E2400, prise physique non testée.** Même statut. La garde TGP ne s’applique pas au profil ALX. Les relevés passifs ne sont pas des tentatives de prise.

## Ce qui a changé

Le [cycle précédent](../v025-cycle-i219/README.md) exigeait déjà l’exclusion dans le contrat `unsafe`. `Port::lier` lisait FWSM et MANC avant le premier des sept rappels. Cet ordre ne démontre ni faute passée ni lecture physique sans garde. Il manquait au courtier une entrée pour confronter la période du détenteur **avant** ces lectures et mémoriser sa perte.

Sources NovaKernel à `f9591d7c5e3cbd6f89192380a088a116da606844`, dans `novaOS/kernel/src/hardware/physical_dma/`. Le raccord est privé. Aucun ajout à l’ABI ou au chemin d’installation.

| Borne | Contrôle effectivement appelé | Responsabilité restante du détenteur |
|---|---|---|
| Avant `UNITES` | `natif.rs:6012–6098`. Emprunt de `GardeTgp` déjà constitué et consommation unique de la période. Une veille révoquée ou réutilisée donne `Denied` avant engagement. | Établir la garde avant la première exposition, maintenir l’exclusion et signaler toute rupture irréversiblement. Le noyau ne crée aucune attestation. |
| Avant liaison | `verifier_etat_oem_vide` à 5345 contrôle le jeton, le démarrage courant, l’unité disponible, le groupe, le SID et son alias, le titulaire, l’incarnation, l’époque, le DID non nul et l’absence de dette, traduction et route. Le courtier arme la quarantaine puis `GardeTgp::confronter` rapproche jeton, DID et `RemiseFermee::rapprocher_enfant` à 4707 pour le même enfant, PCI et BAR entier. | Le titre PI/GCD sur toutes les pages et le domaine drainé restent indispensables. La concordance d’identité ne vérifie pas à elle seule le processus et son SEND sous Core. |
| Avant première lecture MAC | Les faits fournis doivent indiquer D0, commande PCI concordante avec MSE, BME coupé et INTx masqué sans attente, gestion non suspecte, SWFLAG libre, IMS nul, RX/TX arrêtés, indices de vidange, deux identités PHY égales et plausibles. `ReposActif::conforme` à 1269 vérifie uniquement les bits MDIC et PCI E4 du témoin. `u.verifier` contrôle le profil, les identités PCI et les tables. `Mac::vue` vérifie les deux feuilles 0 et 0x5000. `Port::lier_surveille` à 391 vérifie ECAM, PMCSR et capacités IRQ avant FWSM puis MANC. | Assurer le stepping applicable et l’historique de puissance, l’absence de reset ou de sortie de D3 en cours, la maîtrise du PHY et des agents, les écritures achevées et le silence IRQ. D0 observé et la révision PCI 20h ne prouvent aucun de ces antécédents. |
| Avant écriture | `port_oem.rs:480–647,744`. Nouvelle vérification avant chaque accès du Port TGP, comparaison de la gestion au détenteur et au premier couple, double contrôle du repos et de la valeur initiale. Le courtier revalide l’unité, le domaine, les feuilles et l’emprunt aux rappels du cycle. | Maintenir la couverture entre contrôle et geste. Le signal atomique ne bloque pas un agent matériel concurrent. |
| Restitution | Relecture après restauration du mot initial, septième rappel et échange atomique final sous `UNITES`. La quarantaine n’est levée qu’en cas de succès complet. Toute perte constatée interrompt la suite. Aucune compensation, même si SWFLAG peut rester posé. | Rester responsable après un refus. Le retour des registres à leur valeur précédente ne restaure aucune période. |

La garde fournit des faits épinglés et un signal de perte à sens unique. La revalidation contrôle leur concordance et leur validité signalée. Elle ne refait aucune mesure PHY, MDIC ou E4. Aucun rappel externe, prise de Core ou attente IPC sous `UNITES`. Le constructeur de veille du témoin existe seulement dans les tests Darwin. L’absence de pièce TGP avec domaine déjà engagé conserve celui-ci sans accès du Port.

### Limite du contrôle D5

Le [contrat de retrait](../v025-net6/contrats.md) distingue masque, causes et fin d’usage. Sur ce trajet, le prédicat déjà disponible exige MDIC prêt, sans erreur, et le mot E4 lisible, sans demande de vidange. Le cas MDIC jamais sollicité sans constat concluant reste soumis à arbitrage et ne passe pas par défaut. La plausibilité du PHY ne démontre ni la variante exacte ni son exclusivité. Les indices STATUS et FFLT_DBG ne démontrent pas le drainage physique.

Les contrôles de bail de `NovaDrivers/novaOS/user/ethernet-pci/producteur.rs:110–145` et `prise.rs:233–274` et les fonctions cuivre de `phy.rs:193,237` ont leur propre périmètre. Aucun appel de négociation, commande MDIO, exigence de lien établi, création d’anneaux de trafic ou ouverture TX/RX ici. Le scénario est sans câble, sans reset ni réveil. Sa réussite comporte cinq écritures dans la RAM du MAC.

## Exécution et preuves

Base NovaOS `db322cba556cd9bfe0e114b08cda67ab9a73fcc2` avec NovaKernel `077c711a174af8ef24edaa1efee7f6e1a7e712fa`. Candidat `67ac2ecc39b002f083aeded5746f92db9db05ede`. Seul le verrou NovaKernel change parmi neuf. NovaDrivers `af574708`, NovaNet `bf3f5920`. Le [banc existant](../../../tests/vtd_natif/reservation.py) appelle la fonction native dans son module privé avec [ces six tests](../../../tests/vtd_natif/garde_premier_acces.rs). Les registres, le voisin AHCI et le contrôle de correspondance des feuilles sont en RAM. La vérification des tables CPU matérielles et la provenance physique n’y sont pas exécutées.

| Interruption | Lectures PCI du Port | Lectures MAC | Écritures | Contrôles de feuille | Sort |
|---|---:|---:|---:|---:|---|
| Juste avant FWSM | 8 | 0 | 0 | 2 | Conservé |
| Avant / après pose de SWFLAG | 64 | 35 | 0 / 1 | 6 | Conservé |
| Avant / après restauration | 256 | 138 | 4 / 5 | 14 | Conservé |
| Après dernier geste, avant rappel final | 288 | 164 | 5 | 14 | Conservé |
| Après les sept rappels, avant décision | 288 | 164 | 5 | 16 | Conservé |
| Aucune | 288 | 164 | 5 | 16 | Succès unique |

Les compteurs excluent les lectures propres à `u.verifier`. Les cinq ordres sont SWFLAG, IMC, RCTL, TCTL puis restauration SWFLAG. Les [régressions](../../../tests/vtd_natif/garde_premier_acces.rs) contrôlent chaque préfixe de 0 à 457 gestes, une révocation finale distincte, l’absence de pièce, la péremption, 25 altérations en amont et quatre divergences sur pages. Le voisin reste intact. ALX conserve son cycle à quatre écritures et refuse une garde TGP. Six mutations du journal sont rejetées hors ligne.

Sur **chaque ISA** Darwin ARM64 et x86_64 sous Rosetta, 73 tests de réservation, 75 Ethernet dont TGP, ALX et 82574L, 20 de prise froide et 2 témoins amont réussissent. Les suites se recoupent. Les erreurs de compilation attendues E0616 et E0599 protègent la veille. Deux entrées Ethernet privées sont ignorées par la suite générale, dont le contrôle des décodeurs rejoué par `trajets.py`. Les déclarations privées et l’épreuve froide à table Dynabook privée ne sont pas rejouées. **40 + 30 refus sur dossiers**, veto GM107, 48 sélecteurs et 13 exclusions maintenus.

Le MIR x86_64 présente les cinq appels ciblés dans les corps du courtier, sans appelant Live. Les ELF `live-admission-a8` et `photo-decodeurs` restent passifs à la relecture. Leurs empreintes et celle de l’acteur d’inventaire changent par rapport au lot précédent. Les paquets e1000e et ALX restent identiques. Typage seul des profils OEM froid RAM, OEM RAM et VT-d natif Q35. Aucun démarrage ni point mémoire invité, aucune image ni opération PC, USB ou EFI. A8 fermé et e61efb0e intact.

Preuves privées `OS-archives/v025-garde-premier-acces-1312`, 39 pièces. SHA-256 du manifeste `fb166191b5a5cc1093a521d4a4df5fb9aee36bf6f81a80c61a44b0b5e784133c`. Les journaux `sonde*` sont préparatoires. Les deux relectures du candidat concordent. Les deux assemblages ont été confrontés à 9 429 et 9 430 fichiers attendus puis retirés après contrôle des dépendances.

**Décision utile pour la suite.** Avant tout constructeur natif, identifier auprès de l’autorité de plateforme un canal de période révocable couvrant l’exposition initiale jusqu’au retour et la justification du repos, y compris MDIC. Son absence interdit de franchir D5. D1 à D4 demeurent indépendants, avec la garde de l’unité partagée, la délégation des 32 pages par PI/GCD, la clôture des usages DXE, la continuité NVMe et l’exclusion des agents persistants. Toute sollicitation de l’intégrateur et toute prise physique restent réservées.
