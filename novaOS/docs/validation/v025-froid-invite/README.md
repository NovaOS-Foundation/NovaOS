# Ethernet v0.25.0 · Contrôle à froid avec le titulaire invité

13 décembre 2026 · [English](README.en.md) · [Recette, révisions et preuves](reproduire.md)

**Dynabook TECRA A50-J prioritaire, prise et restitution sans trame toujours refusées.** Même décision sur le MSI GE62. Il manque la garde attestée avant la première exposition, puis la délégation exclusive de l’enfant. La disponibilité d’un tel service sur ces machines reste indéterminée.

Le candidat NovaOS `4bca060d` avec NovaKernel `4dec9206` exerce le [précontrôle à froid](../v025-prise-froide/README.md) dans l’invité avec un vrai processus. Il vérifie une pièce antérieure au titulaire sans réserver de ressources réseau pour un processus futur. Le résultat est une décision interne consommée. Aucune autorisation n’en sort.

## Jusqu’où remonte la preuve

| Borne | Observé et contrôlé | Limite |
|---|---|---|
| Avant la première exposition | Aucun producteur exploitable identifié dans les sources et pièces disponibles | La plateforme ou un moniteur authentifié déjà responsable doit empêcher les effets non autorisés, couvrir toutes les voies, enregistrer les ruptures, maintenir la garde jusqu’au transfert et au retour. |
| Avant `StartImage` | Le programme EFI de laboratoire transmet l’édition v3. Les deux relevés du producteur, la carte EFI transportée par Limine et la vue du BSP couvrent les deux pages NVS. Deux usages distincts, même démarrage, copie noyau en lecture seule et non exécutable. | La désignation de l’enfant reste fictive. Ni la dernière clé acceptée par `ExitBootServices` ni l’histoire entre deux lectures ne sont connues. |
| BSP avant le Child | [Passage::retirer_froid](../../../tests/vtd_natif/amont_bsp.rs) retire une seule fois la demande, la pièce liée et la paire 16/32. Le canal contrôle le défi, la génération, les identités, le profil, l’usage et les ressources. | `Fournisseur::laboratoire` naît ici. Le producteur PI, sa carte, sa clé 40, les agents et la continuité sont représentés. L’intégrité du transport, le préfixe et les identifiants locaux n’authentifient aucune plateforme. |
| Titulaire et domaine | [Superviseur](../../../tests/vtd_natif/titulaire_froid.rs), vrai Child Ring 3, droit SEND puis contrôle du domaine vide du registre commun. PID 1 puis 2, canaux distincts, RECEIVE refusé, sorties ordinaires au PC `0x100017a`. | SID 8, DID 1, incarnation et époque 1 dans la VM. L’acteur est le témoin de processus. Les deux profils de famille sont représentés sans NIC. |

Dans NovaKernel, `novaOS/kernel/src/hardware/physical_dma.rs`, `remise_froide` possède le canal. `Periode::emettre` précède la création du titulaire, puis `prendre` retire la pièce avant confrontation. La machine d’états exige l’ordre, vérifie le canal à chaque franchissement et mémorise toute rupture. La période occupe au plus 512 octets par assertion de compilation. Cette borne de pile concerne l’objet seul. Les six compteurs de trace proviennent des étapes franchies.

Après la création du Child et du domaine, [la projection PI/GCD](../../../tests/vtd_natif/projection_fermee.rs) rapproche l’enfant et le titre des 32 pages BAR avec l’état du gestionnaire représenté. Les cinq protections restent distinctes. Le transfert de test est interne à la projection. `Observation::avec_titre_froid` maintient l’emprunt sans poser de mapping ni lire le MAC. `natif::precontroler_oem_ferme` réemploie `verifier_domaine_oem_vide` sous `UNITES`. Le rappel ne prend aucun autre verrou et ne fait aucune E/S. Après libération, `controler_froid` dans `sched/process/ipc/mod.rs` compare le Child, la racine SEND, son nœud et l’endpoint dans Core à la décision et au retour. L’événement intercalé est hors des deux gardes. La validation finale ferme le canal, y compris au refus. Le successeur ne récupère ni le titre ni la pièce. Aucun reçu `Domain.oem` de la voie réservée.

## Résultats Q35 x86_64, un vCPU

Chaque ligne à 384 Mio est exécutée une fois sur TGP puis ALX. Les deux nominaux à 4 Gio emploient exactement le même noyau froid, le même acteur et le même relais. Les colonnes de suivi indiquent émission, liaison, rapprochements, contrôle du domaine, validations sous Core et retour. La décision intermédiaire n’établit pas l’éligibilité finale.

| Scénario | Suivi | Décision intermédiaire | Retour TGP / ALX |
|---|---|---|---|
| Nominal, 384 Mio et 4 Gio | 1 1 2 1 2 1 | oui | oui / oui |
| Origine absente malgré transport valide | 0 0 0 0 0 0 | non | refus / refus |
| Rupture mémorisée avant usage | 1 0 0 0 0 0 | non | refus / refus |
| Époque PI discordante | 1 0 0 0 0 0 | non | refus / refus |
| Sortie réelle avant décision | 1 1 2 1 0 0 | non | refus / refus |
| Fermeture effective de SEND après décision | 1 1 2 1 1 0 | oui | refus / refus |
| Rupture de garde après décision | 1 1 2 1 1 0 | oui | refus / refus |

**16 démarrages froids, 4 éligibilités et 12 refus.** Chaque bilan vérifie zéro page et table du lot, aucun index, contexte, route, IRQ, dépôt, mapping MAC ou mot lu. Le registre conserve le domaine vide. Le voisin RAM actif SID 24/DID 3, ses traductions, sa route, sa page et les cadres de service sont contrôlés, sans sollicitation du NVMe ou du SATA des PC. L’état vide du réseau ne signifie donc pas unité entière inactive. Aucune invocation du cycle physique, de détachement, d’armement, de trafic ou de restitution.

**Deux témoins historiques distincts** à 384 Mio reprennent le profil amont v3 avec un autre noyau, 258 pages TGP et 259 ALX, cinq tables et des lectures interceptées. Les deux restent éligibles dans leur voie réservée avec zéro publication et sans rendu. Le refus du reçu réservé comme entrée froide est exécuté sur hôte. Les 4 516 contre-épreuves par ISA altèrent les traces hors ligne. Elles ne constituent pas des démarrages supplémentaires.

## Première action utile par PC

Les [relevés antérieurs](../v025-gestion-p25/README.md) restent séparés. Le premier instant accessible aux diagnostics est leur entrée sous Boot Services. Le point [A8 du chargeur](../../../boot/preparation-a8/limine.patch) intervient après sélection GOP. Au BSP, après `boot_id`, `admission_a8::capturer` conserve `capturer_avec_gel(None)`. Si les étapes précédentes passent, `relever_avec_titre(None)` refuse avant le premier mot MAC. Le Live n’expose aucun canal de ce fournisseur. L’image passive `e61efb0e` garde sa portée initiale.

1. **Dynabook I219-V13, 00:1f.6.** P25-1-D voit la commande `0x0006`. P25-2-D reste tronqué. P25-2B-D voit GET A117 sur H61, sans preuve de fin. Les 40 trajets restent refusés sur les alias. Demander en premier à l’intégrateur une source vérifiable couvrant l’unité partagée avec NVMe, tous les maîtres et alias, ME/SMM et les reprises, depuis avant exposition. Sous réserve d’un fournisseur identifié et d’un mandat distinct, raccorder son périmètre au contrôle de groupe et au gel PI/GCD avant capture. Refuser toute lacune d’alias, rupture ou changement de garde du NVMe sans réinitialiser l’unité.
2. **MSI E2400, 03:00.0.** P25-1-M voit `0x0007`. P25-2-M garde A234 et A335 sur H32 distincts de H23. Les 30 trajets restent refusés sur les alias et le veto GM107 demeure. Exiger la même antériorité pour tous les trajets locaux et DMI/PEG dans les deux sens. Raccorder d’abord la vérification des décodeurs et alias aux exclusions GM107 et à la continuité du bail AHCI distinct. Un trajet inexpliqué, INTx non masqué ou une interférence possible doit bloquer la prise.

Les deux commandes P25-1 permettaient la maîtrise du bus et laissaient INTx non masqué sur ces relevés seulement. Aucune observation tardive ne reconstitue la garde initiale. Il reste à obtenir de la plateforme un canal indépendant, authentifié, vivant et lié au démarrage, puis du gestionnaire le transfert exclusif des pages, la fin des usages et les cinq protections. La première intégration sur données réelles dépend de cette interface. Il n’existe ici aucune preuve que les machines en soient incapables. Toute prise sans trame, puis tout TX/RX, nécessitent des décisions distinctes.
