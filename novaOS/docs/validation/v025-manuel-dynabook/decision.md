# Fiche de décision · Premier diagnostic passif Dynabook

[Rapport](README.md) · [English](decision.en.md)

**Décision proposée — différer le support PC jusqu’à confirmation de la chaîne de chargement.** Le laboratoire a validé le geste et la photo. Aucune opération physique autorisée. Le CD Q35 a été supprimé.

## Conditions à lever avant autorisation

- Cible exacte TECRA A50-J, BIOS 2.90, I219-V13. Prévoir une console texte EFI d’au moins 80 × 25 et un clavier reconnu par le firmware.
- Le firmware devrait accepter l’appelant puis son `LoadImage` depuis la mémoire, sans chemin de fichier pour l’enfant. Les deux PE testés n’ont aucun certificat intégré. Vérifier l’existence d’une chaîne déjà admise pour **les deux** ou qualifier séparément une édition signée par une autorité déjà reconnue, enfant avant parent. Recalculer les empreintes et requalifier le produit exact. En cas d’inconnu ou de rejet, arrêt. Ne modifier ni les clés ni Secure Boot.
- Faire valider le retour vers le gestionnaire de démarrage et le risque de repli automatique sur un autre système. Faire autoriser séparément le support, son empreinte et l’essai. Aucun lancement depuis ce document.

## Geste prévu uniquement après autorisation

1. Vérifier la bannière du produit approuvé. Relâcher toutes les touches. **Échap** annule avant validation. Une entrée résiduelle peut provoquer un refus immédiat.
2. À la première invitation, presser brièvement **D**, puis relâcher. Attendre la seconde invitation avant de presser et relâcher **V**. Ne pas utiliser Entrée. Chaque invitation dure environ 12 s au maximum sur le banc.
3. Ne plus toucher au clavier. Photographier l’écran entier pendant les 15 s demandées dès que la ligne `Retour au parent / EFI_ABORTED` apparaît. Inclure le titre, le premier refus et la dernière ligne. Ne transmettre aucun écran étranger au diagnostic.
4. Si le firmware affiche une nouvelle invitation, ne pas confirmer à nouveau. Laisser expirer. Signaler séparément tout repli ou changement d’écran.

**Arrêt immédiat de l’essai** en cas de réglage demandé, rejet de sécurité, produit inattendu, console trop petite, erreur, défilement, écran incomplet ou sortie inhabituelle. Ne pas modifier le firmware, répéter le geste ou tenter de passer outre.

**Lecture attendue.** Un refus avant toute tentative de sortie EFI est normal. Selon la progression, l’écran indique le premier écart de cible ou les observations PCI et DMAR de cette passe. `DRHD UC?` compte des pages candidates. `abs`, `typ`, `acc` et `con` désignent respectivement absence, type, accès et conflit. Aucune preuve de garde, de pouvoir sur le NVMe ou de prise Ethernet. Une concordance ne permet aucune activation.
