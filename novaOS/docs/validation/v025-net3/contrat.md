# Ethernet v0.25.0 · lot 3 · contrat privé du banc

[English](contrat.en.md) · [Résultats](README.md)

## Frontière

Le profil explicite `ethernet-net3-ram` conserve le témoin BAIL historique, puis lance quatre groupes station, pilote et pair. Chaque groupe reçoit trois espaces distincts, des canaux directionnels et une capacité d'appel par rôle. Le noyau rattache le rôle au processus, au nœud et au droit SEND. Il contrôle la génération à chaque appel et interdit les appels après clôture ou décès. Les capacités du banc ne donnent aucun accès Live. Aucune adresse de descripteur du modèle n'est déréférencée.

L'intégrateur contient le [dialogue invité](../../../tests/ethernet_pci/net2/courtier.rs), la station et le pair. Le pilote utilise le Port NovaDrivers et les appels contrôlés de son acteur. La station exécute les modules NovaNet verrouillés. Le noyau réutilise le bail du domaine IPC, son contrôle d'accès PORTAL, son événement de départ, son allocateur de cadres privés et le contrôle de plan d'anneaux. Les états des trames variables sont propres à ce profil. Les parcours physiques et les contrats publics restent fermés à cette extension.

## Passage d'une trame

1. La station dépose le contenu attendu sous sa propre autorité. Elle envoie au pilote les octets par IPC. Le pilote propose une émission après filtrage local.
2. Le noyau exige concordance avec le dépôt, génération, numéro absolu, fragment attendu, géométrie et descripteur exact. Il conserve les octets et le descripteur dans son cadre. Le canal du pair sert au rendez-vous et aux longueurs. Le pair doit retirer les octets par le courtier.
3. Le pair lit la proposition, vérifie le descripteur, représente DD Intel ou le consommateur ALX et indique la taille du retour. Le courtier recalcule les champs. Le pilote consomme la complétion, vérifie son crédit local, puis acquitte ce crédit auprès du noyau. Zéro octet de retour est possible après complétion.
4. Si une réponse existe, le pilote offre un prêt RX. Le noyau vérifie la position et conserve le descripteur. Le pair vérifie l'offre puis dépose retour et octets. Le pilote les retire, vérifie le retour par le Port, acquitte le prêt et envoie les octets à la station.
5. Le noyau compare la livraison confirmée par la station au retour du pair avant de passer au numéro suivant. L'empreinte de charge calculée par le noyau doit rejoindre celles des trois rôles et du lecteur Python. Les 46 premières trames sont aussi comparées individuellement aux trois points utilisateur.

Le pair est un processus du banc, chargé de représenter les événements de la carte. Il ne prouve aucune observation matérielle. L'IRQ passée au décodeur du pilote reste synthétique. Le dialogue exerce les modules réseau et les appels du port, sans démarrer toute la suite de démons réseau.

## Bornes et refus

Le message privé de 128 octets réserve 80 octets de données par fragment. Une seule transaction ordonnée tient dans un cadre de 4 Kio, avec deux zones distinctes, les descripteurs et le repère de génération. Le contrôle refuse longueur hors profil (60 à 1 514 octets sans FCS pour une trame), dépassement, trou, répétition, confusion de rôle et divergence des champs attendus. Les 256 indices d'anneau bouclent sans réutiliser le numéro absolu. La fenêtre unitaire, les adresses de laboratoire, les deux places de conservation et les séries de charge sont des choix d'essai fixes. Pour augmenter le parallélisme, dimensionner le registre de prêts selon les ressources admises et qualifier chaque ordre de complétion avant emploi. Les tests ne définissent aucun plafond serveur.

Les assertions invitées exercent le refus d'une ancienne génération, d'une fermeture par la station, d'un descripteur et d'un contenu divergents, d'une fermeture prématurée et d'un second acquittement TX. Une erreur de copie de sortie après transition rend le bail incertain. La fin de vie du groupe interdit la restitution si le pilote n'a pas terminé le chemin nominal.

Avant l'émission 27, le pair signale la coupure sur une fenêtre sans prêt en vol. Le Port constate le lien coupé et refuse la soumission. Une proposition au courtier est aussi refusée. Après signal de reprise, nouvel échantillon de lien actif et émission réussie dans la même génération. Cette transition tombe dans la première série chronométrée à 16 octets. Une coupure physique avec transactions en vol, une renégociation PHY réelle ou un basculement multi-interface restent à démontrer.

## Retrait

- Générations 10 TGP et 11 ALX. Les 410 crédits TX et 404 prêts RX sont soldés. Le port se retire, le courtier ferme, les appels ultérieurs échouent. Après sortie et contrôle des droits, le cadre est effacé puis rendu.
- Générations 12 TGP et 13 ALX. Même parcours puis une 411e proposition, lue par le pair sans complétion, et un prêt RX sans retour. Une réception expire réellement après deux ticks. Le pilote quitte volontairement avec code 8 après la barrière de mesure, sans retrait du port. Il ne produit aucun certificat de drainage. Cette 411e proposition reste hors des comptes soldés.
- Dans les quatre cas, après collecte de la sortie du pilote, station et pair tentent réellement le portail et leur ancienne réception IPC. Le noyau exige REVOKED et DENIED respectivement. Pour les deux sorties incertaines, il compare tout le cadre à une copie prise avant la mort, garde le cadre et le registre de bail jusqu'à la fin de la VM et contrôle les exclusions de mappage lors du lancement suivant. Les sept rétentions historiques demeurent distinctes.

La rétention observée concerne de vrais cadres noyau dans l'invité. Le cadre représente les deux ressources logiques. Sa conservation ne prouve ni le confinement d'une carte physique ni l'arrêt d'une transaction PCIe. Aucun redémarrage matériel, réemploi des cadres incertains ou arrêt brutal asynchrone du pilote n'a été exercé.
