# Live x86_64 et détenteur NVMe déjà protégé

13 décembre 2026 · [English](README.en.md) · [Recette et empreintes](reproduire.md) · [Lecteur](controle.py) · [Régressions](test_controle.py)

**Dynabook TECRA A50-J I219-V13 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.**

Le contrat permet de préserver le responsable du stockage déjà en place. **Le Live étudié ne peut pas lui emprunter son état.** Il contient le registre `UNITES` et du code d’annulation. Aucun chemin de peuplement par le propriétaire du démarrage courant n’a été identifié. Aucun de ces constats ne décide si un tel responsable existe sur la machine. Le présent lot fournit un contrôle reproductible du logiciel livré et le contrat à décider. Il n’ajoute ni interface de production sans appelant, ni constructeur, ni modèle favorable.

## Du BSP à la première limite

Révisions mesurées sur `codex/ethernet-pcie-v025` dans les dépôts Foundation. Les chemins du noyau partent de `novaOS/kernel/src`, ceux de 5U de `novaOS/boot/diagnostic-5u`.

| Dépôt | Révision |
|---|---|
| NovaOS | `bdfeb865fc8a99a65846bf6450360a090c8e26f6` |
| NovaKernel | `ae396dff56ba9bb69fea199a77187011b7dcf70e` |
| NovaDrivers | `af5747080584ada2f88130b2bdcec0f74b793dea` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Le [périmètre historique](../v025-relais-dynabook/README.md) et le [dossier du voisin](../v025-voisin-froid/README.md) situent l’I219 `00:1f.6` et le NVMe `58:00.0` sur l’unité `0xfed91000`. Le NVMe se trouve derrière `00:1d.0`. Les ponts `00:1c.0` et `00:1d.0` concernent cette unité. Ces références décrivent la cible. Aucun relevé ancien ne renseigne le démarrage courant.

| Borne | Ce que le code permet d’établir | Ce qui reste inconnu |
|---|---|---|
| `main.rs` 170–180 et 216–218, `admission_a8.rs` 278–342 | En Live, `main_thread` appelle `capturer`, puis `capturer_avec_gel(None)`. Chaque fonction PCI reçoit `titulaire: None`. `decrire_localise` peut décrire une couverture DMAR. | Le titulaire d’alias attendu ici est une adresse PCI. Le propriétaire du domaine, les titres et la garde ont des sources distinctes. La liste locale des unités décrites ne remplit pas `UNITES`. |
| `admission_a8.rs` 407–419, `hardware/pci_inventory.rs` 1003–1046 | Si le pont et les origines sont établis, `recenser_sans_stockage` passe `None` à `constater_passe`. La comparaison géométrique peut aboutir. | Il manque déjà un emprunt de réservation avant la passe. `recenser_avec_stockage` n’a aucun appelant Live. La clé de la passe et la preuve d’affectation ne sortent pas du rappel. |
| `admission_a8.rs` 469–497, `memory/mac_passif.rs` 563 | Si les contrôles antérieurs permettent la sonde, `delegation exclusive absente` arrête la branche avant lecture MAC. Une racine héritée est signalée sans en suivre les tables. | Aucune remise exclusive de l’enfant PI/GCD et de ses pages. Aucun essai d’installation ou de prise sur PC. |

La garde initiale manque chronologiquement avant ces bornes. Le refus conditionnel de la sonde, le défaut d’appelant et les refus sur dossiers sont trois résultats distincts.

## Qui remplit et qui lit le registre

* `hardware/physical_dma.rs` 4–9 et `hardware/physical_dma/natif.rs` 131, 657, 739–797. Le registre démarre vide. Le chemin ordinaire de construction est `installer`, qui lie le domaine au titulaire du transfert. Son contrat 480–488 exige une autorité exclusive déjà établie, des vues épinglées et, sur une unité détenue, des voisins sous la même autorité. Aucune reprise de table firmware.
* Les deux appels directs trouvés dans le noyau sont dans `banc_q35.rs` 656 et 688, hors Live. Ce banc refuse le NVMe non remis (427) et traite séparément le stockage VirtIO `1af4:1042`. Le constructeur RAM de `novaOS/tests/vtd_natif/invite_oem.rs` 200–221 et 293–299 reste hors produit. `hardware/mod.rs` 65 et `hardware/physical_dma.rs` 676 réservent `nvme_domain` et `superviseur_nvme` à `nvme-lab`. La réservation de `hardware/nvme_domain.rs` 297 et le moteur `vtd_lab` de ce profil ne peuplent pas le registre Live. `hardware/pci_inventory.rs` 465–491, 836–875 exige un jeton et une réservation liée pour recevoir une délégation. Le constructeur de test n’est pas une source native.
* `sched/process.rs` 522–529 et `sched/process/ipc/mod.rs` 420–446, 948–966, 1023. Le dépôt OEM est initialement absent. Seul l’appel de banc dans `ipc/thread_probe.rs` 1233 confie ce reçu. À la sortie, `Child::join` peut appeler `solder_oem`. Un reçu du bon processus et l’état IRQ requis conditionnent l’annulation après libération de Core. `reservation::Recu::annuler_pour` puis `annuler` (`natif.rs` 4427–4428 et 4812–4830) recherchent et revalident l’existant sous `UNITES`. Cette branche de retrait ne crée ni unité ni propriétaire.
* `natif.rs` 320, 825–870 et 993. Chercher exige un groupe présent. Vérifier les tables suppose déjà les ressources détenues et des contrôles matériels. Ouvrir change l’état du jeton. Aucun de ces appels ne fournit un observateur passif de l’état hérité.

## Ordre exact de l’installation, hors trajet Live

1. `installer` 480–573 appelle `groupe_avec_ponts`. `groupes.rs` 12–83 passe par `valider_titulaires` (`lib.rs` 215–225) puis vérifie notamment les parents et leurs preuves ACS. Appliqué à des titulaires inconnus, ce contrôle échouerait sur `Refus::Alias`. Ce raisonnement ne constitue pas un appel observé en machine.
2. Viennent la lecture de la classe dans l’inventaire, les identités fermées, les contrôles du transfert et des conflits sous `UNITES`, puis `Region::map`. La sélection du vecteur après mapping admet `020000h` et `010000h`. Ni NVMe `010802h` ni AHCI `010601h` n’y entrent. Appeler cette fonction pour sonder serait déjà sortir du cadre de lecture seule.
3. Après l’identité de démarrage, `perimetre_froid` (570) exige les titulaires et `racine_neuve_possible` (`garde.rs` 49–52, `groupes.rs` 86–100). Une réservation concernée ou un pont sur la même unité peut interdire la racine neuve, même si le groupe avait ses preuves ACS.
4. Seulement ensuite vient la recherche par base (573). Une unité trouvée exige notamment `Origine::Froide` et le même périmètre. Les voies vierge et dormante gardent leurs conditions. La présence d’un registre, même peuplé, ne court-circuite aucune borne.

## Décision nécessaire avant un raccord

Les [garanties D1 à D4](../v025-garanties-admission/README.md) et le [jalon sans trame](../v025-affectation-stockage/parcours.md) demandent la conservation du voisin. Aucun second pilote n’est imposé. **Identifier l’autorité déjà responsable et décider du contrat de remise d’un état partagé protégé.** Sans elle, maintenir le refus. Proposition sans modification des droits ni de la politique du Live.

1. La plateforme ou son moniteur authentifié doit corroborer la garde avant première exposition, les maîtres, alias et agents persistants ME/SMM, les reprises EFI et le recouvrement jusqu’au retour. Un transport après la sortie des services reste envisageable si cette histoire est vérifiable. Une pièce figée reçue tardivement ne la crée pas.
2. Avant `admission_a8.rs:417`, le détenteur NVMe doit fournir un emprunt révocable du même démarrage et de la même période, lié au superviseur, à la fonction, au jeton et aux titres de toute l’étendue PCI. Les seules vues CPU ne suffisent pas. Comparer pendant le rappel de `recenser_avec_stockage` puis revalider au retour. La [preuve d’affectation](../v025-affectation-stockage/README.md) ne résout ni l’origine ni la route.
3. Il faudrait une représentation autorisée de l’unité déjà protégée et du domaine courant avant la comparaison sous `UNITES`. Vérifier DRHD, SID, ensemble exact des alias, DID, contextes, propriétaire, génération, étendues, titres et routes IRQ avec leurs entrées de remappage. Aucune installation, adoption ou insertion implicite. Épingler les faits avant le verrou. Aucun rappel externe, attente IPC ni verrou Core sous `UNITES`. Libérer le registre avant toute décision Core sur le titulaire et SEND.
4. Exiger séparément l’exclusivité PI/GCD de l’enfant Ethernet, le domaine Ethernet vide et les autres contrôles avant `Port::lier` (`natif.rs` 6006–6060, `port_oem.rs` 263–303). Ce point lirait déjà la MAC. Revalider jusqu’au retour avec preuve continue. Toute perte, substitution, route étrangère, révocation ou réutilisation reste éliminatoire, même si les valeurs redeviennent identiques. La vérification d’intégrité des lectures sous bail réseau et après retrait reste distincte (`remise_plateforme.rs` 764–826 et 1687–1727).

Le critère de sortie d’un futur raccord est une preuve fournie par le responsable effectif, vérifiable aux deux bornes et sur les intervalles, avec refus avant effet en son absence. Un autre inventaire tardif ne changerait pas cette décision.

## Réception

* Assemblage contrôlé de 9 419 fichiers et neuf verrous concordants. Lecteurs NovaOS `a37f422a4307fa80a2655adc8a837ceba2a1bcaf`. Contrôle croisé des sources, dépendances de compilation, représentation intermédiaire Rust (MIR) du Live et désassemblage des deux ELF x86_64 non dépouillés. Un appel de compilation séparé produit le MIR. Les deux ELF montrent le passage de `main_thread` à `capturer` puis à `recenser_sans_stockage`. Chacun comporte cinq références annotées de `UNITES`, toutes dans `annuler_pour`. Ce sont des références statiques. Le contrôle des appels directs ne démontre pas à lui seul l’absence de tout appel indirect. Les optimisations et noms de symboles limitent le lecteur à cette édition.
* ELF `live-admission-a8` SHA-256 `75b9bdffaa661e3df47688710423862aa40c20cc6f140e5d5af04c481f3772ec`, `photo-decodeurs` `80106dfe5a664479aafdbd66752bd1723502f62ab68a7c89175d4b73e4ae7c47`. Graphe de fonctionnalités de `collecte-pci` examiné, sans construction supplémentaire.
* Par ISA Darwin ARM64 et x86_64 sous Rosetta, 61 essais d’emprunt, 70 de coopération et 14 de 5U réussis. Quatre essais à entrées privées ignorés par ISA dans ces suites ciblées. Seize refus de compilation attendus, dont la fuite de l’emprunt, et 19 mutations rejetées par ISA sur des copies en mémoire. Relecture des 40 refus Dynabook et 30 MSI pour alias non établis, résultat identique au précédent, veto GM107 et 48 sélecteurs préservés.
* Aucun démarrage, aucune matrice RAM, aucune commande de stockage, image active, nouvelle collecte, publication DMA/IRQ, prise ou émission. Les contrôles portent sur le code et les dossiers. Live, A8 fermé et produit `7fde4fa2` inchangés. **MSI GE62 E2400 — prise physique non testée. Conditions logicielles d’admission non satisfaites. Faisabilité matérielle indéterminée.** Son voisin AHCI reste distinct.
* Manifeste privé `v025-detenteur-protege-1312/MANIFESTE` SHA-256 `b16e7426870dd53374dc049c1b116e76e4205348952195cec598cbacdbe5b2d9`. 28 pièces, 732 Kio alloués au lot. Les deux extractions du constat concordent. Les 1 218 684 Kio de temporaires ont été retirés après contrôle des dépendances et des empreintes. Aucun changement de verrou ni de source du noyau.
