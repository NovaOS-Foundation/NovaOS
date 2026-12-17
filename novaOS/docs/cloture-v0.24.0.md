# NovaOS v0.24.0 — Clôture de NovaAuth sous QEMU

[English](cloture-v0.24.0.en.md)

**Dossier proposé à la MOA/MOE le 17 décembre 2026.** NovaAuth v0.24.0 a été qualifié sous QEMU le 21 novembre 2026 puis intégré dans `main` le même jour. Aucun dossier de clôture ni tag n’a suivi, car la priorité est passée au socle réseau de v0.25.0 le 30 novembre. Ce dossier propose de clore v0.24.0 sur ce périmètre, en maintenant explicitement les réserves ci-dessous. La publication du tag annoté `v0.24.0` reste soumise à l’approbation de ses références exactes.

## Références proposées

| Objet | Révision |
|---|---|
| Commit d’intégration dans `main` | `5c7f1bfa313a3859ccc0830660438e76d598acb1`, arbre `fbcd1cd99f5861f35d1b261b08912729797032b3` |
| Parents | `a3efdbb70d652f2687e7bbf31e27872fbe05c3a1` (`main` avant intégration) et `6469b03a403b06fbe0db35e6256d8a21d46766b7` (rapport de qualification) |
| Candidat qualifié | `aa489ca4eb61dfa05749c36191389559419c0934`, arbre `557b8f2d748b15a96d51d87c2417d4adb03b1f2f`, ancêtre du commit d’intégration |

Les sources NovaAuth ont ensuite été extraites dans le dépôt NovaOS-Foundation/NovaAuth (lots 08A à 08C). Ces travaux de migration relèvent de v0.25.0 et ne modifient pas le périmètre qualifié ici.

## Périmètre qualifié

| Domaine | Résultat retenu | Pièces |
|---|---|---|
| Registre d’identités et enrôlement initial | Le registre publie comptes, groupes et références de justificatifs. 23 scénarios réussis sur chacun des quatre profils QEMU. | [Phase 2](novaauth-v0.24.0-phase2.md) |
| Facteur de possession et sessions | Deux comptes authentifiés dans de vrais processus NovaOS. | [Phase 3](novaauth-v0.24.0-phase3.md) · [Dossier](novaauth-dossier-v0.24.0-phase3.md) |
| Révocation, concurrence et opérations incertaines | 32 scénarios à deux VM sur 32, dont 24 exécutés le 21 novembre sur AArch64 et x86_64, P9 en secteurs de 512 et 4 096 octets. Ticket révoqué refusé sans recours à l’expiration, consommation concurrente unique, pertes de réponse rapprochées, autorité injoignable refusée. | [Qualification globale](novaauth-qualification-globale-v0.24.0.md) |
| Anti-rollback, VFS et récupération 2-sur-2 | Le VFS invité refuse l’ancien droit après restauration des disques locaux. Après récupération 2-sur-2, le dossier toujours autorisé reste lisible et le dossier révoqué est refusé sans octet privé. | [Récupération 2-sur-2](novaauth-recuperation-2-sur-2-v0.24.0.md) · [Raccord VFS](novaauth-recuperation-vfs-raccord-v0.24.0.md) |

## Réserves maintenues

- **Mémoire AArch64.** La réserve instrumentée de 301 cadres reste ouverte, pour un plafond inchangé de 2 048 cadres. Le coût CPU du polling plus fréquent et l’absence d’expiration sous charge arbitraire ne sont pas démontrés.
- **Reproductibilité.** La reconstruction dans un autre contexte diffère des anciens fichiers, notamment dans `.rodata`. Seule la comparaison appariée base/candidat est identique.
- **Autorités de laboratoire.** L’autorité indépendante, les gardiens et le signataire de laboratoire ne sont pas des solutions de production. Le raccord à un authentificateur réel reste à qualifier.
- **NovaAuth R2.** Le chantier reste suspendu selon son mandat. Ses sources, résultats, archives privées et fichiers de reprise sont conservés.
- **Critères du jalon restant à statuer.** La feuille de route demande aussi l’enrôlement du premier compte sur un banc d’installation, le verrouillage et l’audit après redémarrage, et la spécification de FIDO2, PIV, TOTP et des procédures de perte et de secours. La phase 1 les spécifie. La MOE statue sur leur report ou sur une qualification complémentaire. [Jalons](reconciliation-v0300/proposition.md) · [Phase 1](novaauth-v0.24.0-phase1.md)
- **Profils.** UTM et matériel physique non testés. L’image UTM distribuée reste en v0.17.0. Le noyau et les commandes affichent 0.20.0, l’ABI native v1 compte 48 sélecteurs et NovaFS reste en v0.9.13 P9.

## Preuves

Les archives privées et de preuves du 21 novembre sont décrites, avec leurs SHA-256, dans la [qualification globale](novaauth-qualification-globale-v0.24.0.md#preuves-et-réserves) et le [reçu des archives](validation/novaauth-qualification-globale-archives.json). Elles restent hors Git. Aucune clé ni aucun secret n’est publié.
