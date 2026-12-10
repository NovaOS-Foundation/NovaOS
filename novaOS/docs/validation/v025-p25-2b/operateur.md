# P25-2B · Dynabook uniquement · proposition soumise à arbitrage

**Aucune intervention autorisée par cette fiche.** L’objectif est de déterminer quels agents et enfants doivent rester protégés lors de l’étude d’une éventuelle remise. Aucun retrait, essai de liaison ou changement matériel. Le MSI a déjà fourni sa sélection complète.

## Avant toute décision

1. Faire valider séparément par la MOE l’image de [référence](identite.json), le chemin d’amorçage existant, le risque de repli sur le disque suivant, la personne disponible en cas d’incident et la récupération. Obtenir l’accord de la MOA pour une seule tentative. Sans solution de récupération convenue, reporter.
2. La préparation, l’identification et la vérification du support sont exclusivement réservées à la MOA suivant les commandes fournies par la MOE. Seul P25-2B.img.gz décompressé est proposé. Comparer les deux sommes et la taille brute. Les cinq images du banc incluent quatre lanceurs de test interdits sur PC. Ne jamais utiliser un lanceur.
3. Le PE x64 est **non signé**. Si la politique actuelle ne l’autorise pas, reporter. En cas de refus Secure Boot, conserver le message et arrêter la tentative. Ne toucher ni aux clés, ni au mode, ni au BIOS. Une signature nouvelle exige une nouvelle identité et une revue.
4. Si et seulement si autorisé, confirmer le Tecra A50-J et la version de firmware, Ethernet débranché, alimentation stable, appareil photo prêt. Écarter toute activité de stockage en cours. Utiliser uniquement le choix ponctuel de démarrage déjà approuvé, sans changer l’ordre permanent. Aucun enchaînement automatique vers un autre essai.

## Observation et arrêt

Attendre NOVAOS P25-2B. Photographier chaque écran entier dès PHOTO i/n PRETE. Conserver numéro, total, ID commun, première et dernière lignes, SHA final entier et FIN. Aucun clavier requis pendant la collecte. La cible attendue est D, 00:1F.6, 15FC8086, révision 20 et SS 3100/0001. Les numéros, comptes et images peuvent changer. Ne jamais compléter des pages avec les identifiants d’un autre démarrage.

La collecte garde le délai coopératif de 45 s. Chaque page reste environ 18 s, au plus 11 pages, puis demande d’extinction EFI même sur refus affichable. Au maximum 243 s de budgets cumulés, hors appels et rendu. L’arrêt limite l’attente sans opérateur et le risque de retour au chargeur. Firmware bloqué, watchdog, panne de console, retour inattendu de ResetSystem ou arrêt incomplet restent possibles. Aucune garantie de délai absolu.

* STOP, profil inattendu, écran manquant, incohérence, redémarrage ou refus rendent la tentative inutilisable pour une décision positive. Photographier ce qui reste visible. Aucun nouvel essai. Si le PC progresse normalement, attendre son arrêt.
* Sans premier écran au délai convenu, après 60 s sur le titre, 35 s sur une page ou 35 s après la dernière photo sans arrêt, signaler un incident. Ces délais ne permettent aucune coupure. Suivre le témoin Power du Dynabook, distinct de DC IN/Battery. Écran noir, clignotement ou veille ne suffisent pas.
* En cas de doute ou de démarrage de repli, garder alimentation et support en place sous surveillance, noter heure, écran et voyants, puis saisir la MOE. Aucun arrêt forcé, débranchement, reset EC ou retrait de batterie. Appliquer seulement une récupération distinctement autorisée. [Indicateurs historiques](../v025-passif-cible/recuperation.md).
* Après extinction certaine et durable seulement, la MOA retire le support et laisse la machine éteinte. Aucun redémarrage imposé. Conserver en privé les originaux, empreintes, identité du PC et de l’image, conditions connues et incidents. Une absence d’incident ne certifie pas un contrôle individuel.

## Lecture

Dans NovaOS, donner la transcription ASCII des seules pages, titres et pieds compris, à `python3 -B novaOS/boot/passif-gestion/complement.py < pages.txt`. Un succès vérifie le texte et sa pagination. Lire ensuite [la portée des relations](README.md). Conserver toute inconnue. Aucun résultat n’accorde un droit matériel.
