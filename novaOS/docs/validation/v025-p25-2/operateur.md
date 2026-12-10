# P25-2 · Fiche opérateur et récupération

**Proposition pour arbitrage. Aucun démarrage ni préparation de clé autorisé par cette fiche.** A8 fermé. [Image et identification](README.md) · [Lecture des pages](lecture.md) · [English](README.en.md).

## Décisions préalables

1. La MOE valide séparément l’image exacte, le moyen de démarrage déjà permis, le traitement d’un blocage et le risque d’amorçage du disque suivant. La MOA décide de chaque intervention. Dynabook d’abord, revue avant MSI. Une seule tentative par accord. Prévoir une personne disponible pour décider en cas d’incident.
2. Le PE x64 est **non signé**. Après P25-1, la MOA a signalé Secure Boot réactivé sur les deux PC. Sans chaîne déjà autorisée pour ce fichier précis, **reporter**. Aucun changement de mode, de clé, de politique, de firmware ni d’ordre permanent. Une signature nouvelle changerait l’artefact et demanderait une nouvelle identification et revue.
3. Support réservé à la MOA. Seule la MOE communique les commandes de support. Seule la MOA identifie, confirme, prépare, relit et manipule la clé après décisions séparées. Vérifier le fichier comprimé, puis la longueur et le SHA-256 du brut décompressé dans [identite.json](identite.json). Ne présenter que l’image commune. Le GPT de secours finit au dernier secteur de la géométrie prévue, 7 823 360 secteurs logiques de 512 octets. Exiger la même géométrie, sans agrandissement ni réparation. En cas de différence, suspendre.
4. Consigner séparément l’éventuelle relecture du support, son étendue et son résultat. Si omise sur décision de la MOE, l’indiquer et limiter la preuve au fichier source et à l’observation rapportée. Une somme affichée sur l’écran ne vérifie pas le support. Aucune commande de support dans ce dossier.
5. Le programme ne demande aucune écriture de stockage ou de variable. Le firmware peut néanmoins journaliser un amorçage, connecter ses propres pilotes ou passer au système suivant. Si ces effets doivent être exclus sans réserve, ou si le repli ne peut être maîtrisé, reporter. Ne pas prendre un refus Secure Boot pour une invitation à modifier la configuration.

## Déroulement conditionnel

Préparer hors PC une horloge et un appareil photo avec mise au point lisible, sans flash. Attribuer une référence d’essai indépendante du numéro de série. Noter PC, modèle, version BIOS connue ou inconnue, politique constatée, identités des fichiers, provenance du support, date et heure. Utiliser une alimentation stable. Partir d’un arrêt normal, Ethernet débranché, sans station ni périphérique facultatif. Ne pas autoriser PXE. Ne jamais brancher un câble réseau pour compléter le résultat.

Après accord uniquement, la MOA utilise le menu UEFI ponctuel déjà validé et choisit l’entrée exacte du support. En cas d’ambiguïté, annuler. Ne pas ouvrir les réglages. Si le firmware propose réparation, inscription, autre chargeur ou dérogation, refuser. Photographier le premier message utile. Si le système habituel démarre, appliquer sa procédure normale préalablement approuvée. Il peut écrire sur disque. Ne jamais interrompre un démarrage ou une mise à jour par coupure.

L’écran initial annonce P25-2. Ensuite chaque page reste environ 18 s, sans touche ni défilement manuel. Photographier **toute la console** dès la ligne PHOTO i/n PRETE. Vérifier le haut, les deux bords et le bas. Relever chaque numéro, le total, le même ID sur toutes les pages et les 64 chiffres du SHA final. Photographier aussi STOP ou RESERVE. FIN indique la dernière page avant demande d’arrêt. Noter séparément l’extinction observée et son délai. Rien à enregistrer sur le PC.

* Un STOP, une identité divergente, une ligne illisible, une page absente ou tronquée, un ID différent ou une somme incohérente interdisent toute conclusion positive. Conserver même les photos partielles. Attendre la demande d’arrêt sans intervenir. Aucune nouvelle tentative automatique.
* Une réserve exploitable indique une question à instruire. Même une forme simple ne permet aucune déconnexion. Les chiffres de P25-1 ne sont pas des attentes à imposer.
* Le budget normal après affichage initial est d’environ 45 s au plus de collecte coopérative puis 1 à 10 pages de 18 s, hors appels firmware et affichage. Signaler une absence de progression après 60 s au premier écran, 35 s sur une page, ou une absence d’arrêt 35 s après la dernière photo. Ces repères d’escalade ne donnent jamais le droit de couper. Sans premier écran, traiter le délai convenu au préalable comme incident.

## Arrêt, incident et retour

L’arrêt automatique évite une attente au clavier et un retour volontaire au menu susceptible d’enchaîner le disque interne. La demande EFI Shutdown intervient aussi après un refus lisible. Une erreur de console peut ne laisser que huit secondes, une panique peut demander l’arrêt immédiatement. Un appel bloqué peut empêcher toute demande. Un retour anormal de ResetSystem laisse le programme en attente, sans deuxième méthode. Le watchdog du firmware reste inchangé et un redémarrage reste possible.

| PC | Témoin à contrôler après une dernière page ou un échec |
|---|---|
| Dynabook, BIOS antérieurement rapporté 2.90 | Suivre Power auparavant allumé en blanc. DC IN/Battery peut rester allumé sur secteur. Ne pas confondre les deux. Clignotement ou doute à signaler. |
| MSI, BIOS antérieurement rapporté E16J5IMS.11D | Suivre Power/GPU Mode LED auparavant allumé. Bleu ou ambre signifie encore allumé. Un clignotement peut indiquer la veille. Surveiller l’activité stockage. |

Exiger extinction durable du témoin pertinent, absence d’activité, de veille et de reprise. Un écran noir seul ne suffit pas. En cas de doute, garder alimentation et support en place sous surveillance, noter heure, dernière page, activité et voyants, puis saisir la MOE. Aucun appui forcé, reset EC, retrait de batterie, débranchement ou durée générique. Sans solution de blocage préalablement acceptée, ne pas commencer. Les [sources des indicateurs par machine](../v025-passif-cible/recuperation.md) restent historiques. Aucune option d’arrêt forcé de cette ancienne fiche n’est accordée ici.

Après arrêt certain uniquement, la MOA retire le support et laisse la machine éteinte. Isoler le support après anomalie. Aucun contrôle Windows imposé. Consigner le retour réel ou « non exécuté ». Aucune relance du second PC sans arbitrage. Conserver hors ligne photos originales ordonnées, leurs empreintes, transcription et circonstances. Filtrer les informations privées avant toute diffusion distinctement autorisée.
