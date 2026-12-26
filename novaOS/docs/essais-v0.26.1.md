# Essais de la version 0.26.1

[English](essais-v0.26.1.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.26.0](essais-v0.26.0.md)

État au 26 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

## Essayé sur PC

Une image d'essai, une seule clé USB de 8 Go, d'abord sur le MSI puis sur le Dynabook :

| Partie | Dynabook | MSI GE62 |
|---|---|---|
| Noyau ordinaire, protection DMA, tous les processeurs | réussi | réussi |
| Clé bloquée, puis ouverte par `Ctrl+O` au clavier interne | réussi | réussi |
| Journal écrit et relu, protocole BOT | réussi, BOOT0002 | réussi, BOOT0001 |
| Journal relu ensuite sous macOS, empreintes justes | réussi | réussi |
| Refus des autres appareils | trois appareils internes | trois appareils internes |

Les emplacements BOOT0003 à BOOT0008 sont restés vierges. Cette clé refuse la commande qui force l'enregistrement de ses écritures : NovaOS l'a annoncé à l'écran, et le journal a survécu au débranchement.

L'image d'essai contenait l'option `etapes-ecran`, absente du noyau ordinaire.

## Non essayé sur PC

- UAS et les disques USB 3 ;
- le retrait de la clé pendant l'écriture ;
- le refus par `Ctrl+N`, une autre clé que celle du démarrage, les huit emplacements pris ;
- le noyau ordinaire publié, sans option d'essai.

## Essayé sous QEMU

Le PC simulé démarre sur la clé, puis NovaOS prend le contrôleur USB. Après chaque scénario, la clé est comparée secteur par secteur : seul l'emplacement annoncé a changé.

| Partie | Scénarios |
|---|---|
| Accord, refus, clé sans clavier autorisé, session verrouillée | s1, s2, s3, s9 |
| Autre clé, clé protégée, table abîmée, lecteur de CD, secteurs de 4096 octets | s4, s7, s8, s11, s12 |
| Huit emplacements remplis, sans effacement | s5 |
| Clé plus grande que l'image, avec les fichiers que macOS et Windows ajoutent | s13 |
| Quatre retraits pendant l'écriture en BOT, un en UAS | s6, u1 |
| Clés simulées qui mentent sur leur taille, leurs réponses ou leur contenu | m1, m2, m3 |
| Clé qui est aussi un clavier, clé très lente | m4, m5 |
| UAS en USB 3 avec flux, puis boîtiers menteurs en USB 2 | u1, u2 |
| Pilote hostile qui demande le journal sans accord | h11 |

Les 18 scénarios de la 0.26.0, claviers, hubs et attaques, réussissent aussi.

## Limites des essais

Un vrai boîtier UAS et une vraie clé malveillante n'ont pas été essayés. Les flux d'un boîtier menteur en USB 3 n'ont pas été simulés. ARM n'a pas de pile USB.
