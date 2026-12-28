# Essais de la version 0.26.8

[English](essais-v0.26.8.en.md) · [Journal des versions](../../CHANGELOG.md) · [Tâches planifiées](taches-v0.26.8.md) · [Essais de la 0.26.7](essais-v0.26.7.md)

État au 27 décembre 2026.

## Essayé sur PC

Le 27 décembre 2026, Théo a essayé l'image de cette version sur le MSI, puis sur le Dynabook avec la même clé. **Essai concluant sur les deux PC.** Ses photos montrent :

- une tâche tapée avec `crontab -e` passe à chaque minute sur le MSI, et sa sortie est dans `/var/log/cron/theo` ;
- après un redémarrage, elle passe encore ;
- sur le Dynabook, le journal écrit sur le MSI est retrouvé ;
- `crontab -l` ne montre plus aucune table après sa suppression. Une nouvelle table tapée sur le Dynabook passe à son tour, puis une autre.

Sur ces journaux, une tâche démarre en général à la seconde 0 ou 1. Deux fois, elle a démarré 5 et 11 secondes après la minute.

Windows démarre normalement après l'essai.

La présentation des pages de manuel avait été validée avant, sur des images de QEMU.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe.

| Partie | Résultat |
|---|---|
| Options et messages de `crontab` et `crond` | réussi |
| Table tapée, vérifiée, installée, affichée, supprimée avec confirmation, copie de l'ancienne | réussi |
| `crontab -e` : sans changement, faute corrigée, abandon, éditeur absent | réussi |
| `%`, variables, `HOME`, code de retour, dossier absent, ligne muette | réussi |
| Deux comptes : créer deux tâches, en modifier une, supprimer l'autre (CRON-01 à CRON-03) | réussi |
| Table et journal du voisin | refusé, dans les deux sens |
| Après un redémarrage, sans connexion : chaque tâche gardée passe avec l'identité de son compte, aucune tâche supprimée ne passe | réussi |
| `@reboot` à l'ouverture de la clé, `CRON_TZ=UTC` | réussi |
| Fichier privé du voisin, droit de groupe retiré, compte suspendu | refusé et noté au journal |
| Dossier chiffré : ouvert pendant la session, fermé sans elle | réussi |
| Donnée surprotégée, comptes et `crontab` depuis une tâche | refusé |
| Commande sans fin, sans personne de connecté : l'invite revient | réussi |
| Session et tâche qui écrivent en même temps | réussi |
| Compte supprimé : ses tâches ne passent plus | réussi |
| Windows+L, Ctrl+Alt+L et Ctrl+L | réussi |
| Pages de manuel en français au départ, puis en anglais | réussi |
| Comptes, fichiers, chiffrement et session à l'écran, clavier USB compris | réussi |

`novaOS/tests/taches_pc.py` rejoue les lignes sur les tâches.

Sur l'ordinateur de compilation, le moteur a été comparé au cronie 1.7.1 d'origine : 90 000 tables et 7 500 suites d'horloge au hasard, sans différence.

## Non essayé

- sur PC, sans retour précis : deux comptes, droits refusés, dossier chiffré et donnée surprotégée face à une tâche, `@reboot`, `CRON_TZ`, raccourcis clavier ;
- sous QEMU : `RANDOM_DELAY` et `6~15`, vérifiés seulement dans la comparaison avec cronie ;
- l'arrêt d'une tâche après dix minutes au profit d'un autre compte ;
- la clé retirée pendant une tâche ;
- les bancs du port série, non rejoués pour cette version ;
- ARM, sans comptes ni tâches.
