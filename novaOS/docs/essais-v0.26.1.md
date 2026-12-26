# Essais de la version 0.26.1

[English](essais-v0.26.1.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.26.0](essais-v0.26.0.md)

État au 26 décembre 2026. QEMU ne remplace pas un essai sur une machine réelle.

## Essayé sur PC

Rien encore. L'image d'essai est prête.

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
