# Décision MOE · TECRA A50-J, BIOS de référence 2.90

[Rapport](README.md) · [English](decision.en.md)

**Clore la préparation amovible en laboratoire. Aucun feu vert physique.** Fichier de référence x86_64 sans certificat intégré, 37 888 octets, SHA-256 `6adc8ad9fd10c121cea8777977a5e41490bf75464f22e529836e33131dd97b8b`.

| Question | Ce que permet la preuve |
|---|---|
| Le chemin amovible fonctionne-t-il ? | Oui sur Q35 et OVMF 5M inactif. Démarrage USB émulé, saisie volontaire, refus hors cible et retour observés. |
| Le firmware actuel du TECRA admet-il ce fichier ? | Inconnu. La décision sur ce fichier et ce chemin, révocations comprises, manque. L’[ancien essai](../v025-passif-cible/resultats/README.md) rapporte Secure Boot désactivé puis réactivé. L’empreinte du fichier ne confère aucune confiance. |
| Le diagnostic est-il réalisable sur ce PC ? | Non établi. Après D puis V, le programme vérifie l’image et sa carte avant le diagnostic. Produit et BIOS exacts précèdent la sélection PCI. L’admission du fichier seule ne prédit aucun de ces résultats. |

## Décider du chargement seul

La MOA pourrait réserver un essai à l’observation de l’invitation **LAB 6** si les pièces disponibles ne permettent pas déjà de trancher. Au préalable, revue [du périmètre](../v025-passif-cible/operateur.md) et [du retour](../v025-passif-cible/recuperation.md), autorisations distinctes pour le support et pour une tentative sur la machine, avec version, empreintes et chemin identifiés. Le firmware peut initialiser des périphériques, réinvoquer l’application ou passer au disque suivant. Reporter si ce risque, l’absence d’activation réseau exigée, ou le retour ne sont pas maîtrisés. Un refus connu exclut l’essai. Aucun changement de politique.

Si cette seule observation est autorisée ultérieurement, l’objectif s’arrête à l’invitation. Aucune saisie D ou V. L’expiration rend la main au firmware. Une invitation attribuable au fichier vérifié établirait l’entrée dans le programme, sans certifier sa carte mémoire. Un écran absent ou ambigu ne prouve pas un rejet par Secure Boot. Refus, anomalie ou réinvocation mettent fin à l’observation sans nouvelle tentative. Le [diagnostic manuel](../v025-unique-dynabook/decision.md) reste une décision MOA séparée. Ni prise I219 ni trafic.

## Prochain développement indépendant

Confronter hors matériel chaque descripteur retenu par [pages_boot](../../../boot/dynabook-remise/pages_boot.h) aux exigences de la branche MMIO de `NovaKernel 1125e002, novaOS/kernel/src/hardware/physical_dma/lecture.rs::decrire` avant tout futur emprunt dans [inventaire.h](../../../boot/dynabook-remise/inventaire.h). Aujourd’hui le filtre compte les pages avec capacité UC et sans interdiction de lecture. La voie native exige UC seul et, pour Runtime, notamment un titre exact et des attributs restreints. Critère de sortie sur une édition distincte, aucune page à cache ambigu ou Runtime sans titre parmi les candidates à l’accès natif, avec motif par unité. Garder le PE qualifié intact. Cela ne fournit ni décodage indépendant, ni méthode UC effective sous le détenteur Boot, ni garde DMA/IRQ continue à la reprise. Ces obligations du [fournisseur](../v025-etat-boot/README.md) subsistent avant une prise.
