# Dynabook P25-2B · les neuf pages sont complètes

10 décembre 2026 · [English](README.en.md) · [Calculs](observations.json) · [Qualification et reproduction](reproduire.md) · [Invités](invites.json)

**Décision proposée.** Clore le besoin de retranscription et de nouvelle photo identique. Conserver les deux refus matériels. Tester ensuite en laboratoire le retrait de deux bindings qui partagent une image, avec enfant commun et libération de tampons sous garde. Aucun retrait physique demandé. A8 fermé, v0.25.0 ouverte, gel `33bfa7c6` maintenu.

## Portée de la preuve

Les neuf HEIC originaux du Dynabook, leurs empreintes et le texte intégral restent privés. Chaque page de 1 à 9 porte l’identifiant 3010CC3C8776 et son pied PHOTO. La dernière montre FIN et la demande d’extinction. La relecture agrandie a notamment distingué 8 et B et confirmé la multiplicité **2** de H63 page 4. Le lecteur de la livraison, le nouveau rapprochement et un second calcul OpenSSL concordent.

| Objet | SHA-256 |
|---|---|
| 159 lignes ASCII de données, LF entre lignes | `3010cc3c87765aae65ebe1018a10d4465459c8734c5cfb61b1dcb42d80f38c65` |
| Fichier canonique avec cadres et LF final | `01a57a7f1989887c5b8d873bfab34991b5925845f46901e3f83909bf583f038c` |
| Liste privée ordonnée des neuf empreintes HEIC | `0f4b0810b200a9eca251ac9c735621bfd4df78572b6de02cd293d39d04a66305` |

La correction de troncature est confirmée **pour cet extrait**. Même volume global déclaré que [P25-2](../../v025-p25-2/resultats/README.md), 578 handles et 1 282 lignes. L’ancien rendu s’arrêtait à 159 lignes puis STOP. Ici 8 × 19 + 7 lignes utiles arrivent à la fin, sans STOP. Le nouveau format sélectionne et agrège. Il conserve son refus au-delà de 209 lignes. Les deux lectures concordent selon l’application. Le SHA ne signe ni le firmware, ni les intervalles entre lectures, ni les octets du support. L’ancien STOP reste valable.

[Image de référence](../identite.json) non signée. Aucun incident signalé selon la convention MOA. BIOS, menu, état Secure Boot, câble, vérification du fichier ou du support, extinction effective, délai et retour restent sans confirmation individuelle pour ce passage. L’écran annonce une demande future. Ne pas importer les conditions de P25-1. Les handles sont locaux à chaque démarrage.

## Dynabook Tecra A50-J · I219-V13 / TGP

* **Cible.** 00:1f.6, 8086:15fc, révision 20 hex. Gestion PCI et chemin de H82 par B117=D117=I117, version 2900 hex, fichier FV déclaré 493618A1-35EE-47FC-BC7A-76F150BE202A. Enfant PCI H61. Les 43 ouvertures PCI se répartissent en gestion et enfant (une chacune), GET par A139 et A141 (une chacun), BY_HANDLE par A578 (39). La concordance avec P25-1 porte sur le compte.
* **Graphe.** 46 handles dans la zone, 59 arcs enfant internes, 19 feuilles et 14 enfants à deux parents. Par exemple H16 dépend de H17 et H30. Les arcs photographiés sont acycliques. Les seules feuilles ne donnent pas un ordre de retrait sûr. Examiner chaque couple agent/contrôleur et les autres parents, puis relire l’ensemble après chaque transition.
* **Deux exclusivités distinctes.** H19/A137 et H36/A162 portent 30 hex sur SNP. Les deux bindings renvoient à I162, fichier B95E9FDA-26DE-48D2-8807-1F9107AC5E3A. Les usages IPv6 du premier et IPv4 du second concordent avec les deux branches de [UefiPxeBcDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/UefiPxeBcDxe/PxeBcDriver.c#L813). Le GUID G30 relie H61 aux deux enfants. L’exclusivité vaut pour chacune de ces interfaces. Aucun droit sur le BAR ne s’en déduit.
* **Autres consommateurs.** A139 gère NII 3.1 et PATH sur H61. A167 y gère SNP. Leurs fichiers déclarés correspondent aux identifiants de [SnpDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/SnpDxe/SnpDxe.inf) et [MnpDxe](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/MnpDxe/MnpDxe.inf). 28 identités impliquées, 25 bindings, 22 images répertoriées. Quatre images sont partagées entre bindings. R1 situe les rappels dans les plages déclarées. Aucune identité binaire authentifiée ni autorisation de décharger une image entière.
* **Voisins.** Garder B172/I175 et la racine H406 en place. Elle dessert la NIC, vingt autres enfants directs et la branche de démarrage H72. Sept handles portent un protocole de stockage. Les marques S/B couvrent aussi des parents et descendants. Les dix lignes détaillées extérieures de A139 sont des tests PATH (25 ouvertures, dont quatre sur H72). Elles ne démontrent aucune commande de disque.
* **Limite décisive.** 1 153 lignes comptabilisées, dont 203 en zone, 950 extérieures et zéro handle inconnu dans cette sélection. Seules 179 lignes sont détaillées dans les trois rubriques, avec les autres usages sélectionnés agrégés. 129 lignes globales sont hors comptes. A117 conserve une ligne GET extérieure sans cible ni protocole détaillés. A141 a deux lignes GET marquées stockage dont une marquée démarrage. Examiner aussi A185, A430 et A578. L’absence de marque ne garantit aucune indépendance. Ne jamais fermer ces usages à l’aveugle.

### Conséquence pour la remise

Dans la référence EDK II stable202502, [Stop PXE](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/UefiPxeBcDxe/PxeBcDriver.c#L1575) peut rendre succès si la NIC n’est pas retrouvée. [Stop SNP](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/SnpDxe/Snp.c#L793) appelle arrêt et libération de tampons. [Stop MNP](https://github.com/tianocore/edk2/blob/edk2-stable202502/NetworkPkg/MnpDxe/MnpDriver.c#L354) distingue la portée enfants de celle du service. Ce sont des précédents techniques. Leur présence exacte dans ce BIOS reste inconnue.

Le prochain banc doit retenir les pages **avant** toute libération possible, y compris pendant Stop. Vérifier disparition effective des relations visées, survie de l’autre binding et des voisins, absence de réemploi anticipé, fin DMA/IRQ et invalidations par génération. Simuler succès sans changement, retrait partiel et libération prématurée. Refuser si la garde ne peut pas protéger ces pages pendant le rappel. Refaire les identités avant toute décision, invalider une observation périmée après reprise EFI. Voir les [services UEFI 2.11](https://uefi.org/specs/UEFI/2.11/07_Services_Boot_Services.html) et le [modèle de pilotes](https://uefi.org/specs/UEFI/2.11/11_Protocols_UEFI_Driver_Model.html).

Avant une intervention, rechercher dans les pièces existantes puis, seulement si décisif, proposer séparément une observation ciblée des GET agrégés, des allocateurs et du producteur de garde. LGMR inactif aux bornes [P25-1](../../v025-passif-cible/resultats/README.md) écarte ce seul conflit. Restent l’allocation PI enfant, GCD, décodeurs et exclusivité BAR, alias, agents ME/SMM/MAC/PHY, restitution SWFLAG, protection NVMe et continuité depuis les premières pages de confiance jusqu’au drainage. Une photo ultérieure ne peut pas établir cet historique. Les 40 directions restent refusées.

## MSI GE62 6QC · E2400 / ALX

Aucune nouvelle mesure MSI attribuée à ces neuf photos. Relecture de P25-2 complète dans sa sélection (133 lignes). H32, B51/I51 et H6 restent les candidats à résoudre. Conserver H219/B72, le démarrage H23, les autres enfants et le stockage. Examiner A234, A335 et les tests PATH. Les deux objets MSI-X observés hors de la page utile à +1000 ne démontrent ni livraison MSI ni séparation. Préserver leurs pages et INTx masqué, aucun repli sur délai. Les 30 directions restent refusées. Exiger séparation ACS/P2P effective dans les deux sens, alias et décodeurs couverts, protection SATA, garde continue et drainage. Veto GM107 maintenu.

## Pilotes et décision de sortie

Le témoin accepte six propositions TX en mémoire malgré une faute distante sur un des deux états PHY fournis. Le décodeur direct ignorait le bit 4 de BMSR, déjà contrôlé en sondage. Le correctif TGP/ALX neutralise le lien, conserve les comptes TX/RX et place le port en quarantaine. Un échantillon favorable ultérieur ne rouvre pas ce bail. Les chemins 82574L et privilégiés conservent leurs contrats. Aucun paquet physique ni modification du firmware.

Pour chaque PC il faudra encore un producteur privilégié réellement admissible, une prise et une restitution démontrées sous garde, puis une autorisation distincte pour un échange borné avec rapprochement du pair, des crédits et des voisins. Aucune nouvelle collecte générale proposée. Voir les [mesures, limites et commandes](reproduire.md).
