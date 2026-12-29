# NovaOS v0.24 — Dossier de clôture

[English](cloture-v0.24.0.en.md) · [Journal des versions](../../CHANGELOG.md) · [Essais de la 0.26.12](essais-v0.26.12.md) · [Feuille de route](feuille-de-route.md)

**La 0.24 est close le 29 décembre 2026, avec l'accord de Théo.**

La 0.24 couvre les comptes, les fichiers de chacun, leur chiffrement et les tâches planifiées. Elle a été livrée après la 0.26.0, dans les versions 0.26.5 à 0.26.10. Ce dossier dit ce qui est fait, ce qui a été essayé, et ce qui est reporté.

## Ce qui est livré

| Phase | Contenu | Version | Essai sur PC | Détail |
|---|---|---|---|---|
| 0.24.0 | NovaAuth : registre, révocation, récupération à deux gardiens | dans `main` depuis le 21 novembre 2026 | aucun : laboratoire QEMU | [Qualification](novaauth-qualification-globale-v0.24.0.md) |
| 0.24.0 | Comptes, groupes, mots de passe, verrouillage, journal de sécurité | 0.26.5 | Dynabook | [Comptes](comptes-v0.26.5.md) |
| 0.24.1 | Fichiers séparés, droits et groupes | 0.26.6 | Dynabook, MSI | [Fichiers](fichiers-v0.26.6.md) |
| 0.24.2 | Dossier chiffré, données surprotégées, code de secours | 0.26.7 | Dynabook, MSI | [Chiffrement](chiffrement-v0.26.7.md) |
| 0.24.3 | `crontab` et `cron` pour chaque compte | 0.26.8 | MSI, Dynabook | [Tâches](taches-v0.26.8.md) |
| Ajouts demandés | Clé FIDO2, codes à 6 chiffres, carte à puce PIV | 0.26.9 | Dynabook, MSI | [Connexion](connexion-v0.26.9.md) |
| Ajouts demandés | Écran de connexion, ports USB bloqués, verrouillage automatique | 0.26.10 | Dynabook ; MSI en partie, avec la 0.26.11 | [Sécurité](securite-v0.26.10.md) |

## Vérification avant la clôture

Les essais généraux ont été rejoués sous QEMU sur le code de la 0.26.11, puis des pannes ont été provoquées : volume presque plein, clé retirée pendant une écriture, `protect` ou une tâche, tâche sans fin. **Quatre défauts ont été trouvés et corrigés dans la 0.26.12**, chacun avec un essai permanent. [Résultats et essais non faits](essais-v0.26.12.md)

Comptes, fichiers, chiffrement, tâches et connexion renforcée passent leurs 23 essais sous QEMU sur la 0.26.12. Sur le Dynabook et le MSI, la clé USB de démarrage a été retirée sept et huit fois dans un même démarrage, sans blocage.

## Reporté, avec sa place dans la feuille de route

| Sujet | État actuel | Prévu |
|---|---|---|
| Sauvegarde et restauration des comptes et fichiers | aucune : une clé perdue emporte tout | avant la 0.27 |
| Comptes gardés d'une version à l'autre | écrire une image efface les comptes et les fichiers | avant la 0.27 |
| Plusieurs sessions en même temps | un seul compte connecté | 0.27.1, avec SSH |
| Garde des clés par NovaKeyStore | documents seulement | 0.27.1 |
| ACL, droit d'exécution | lecture et écriture, par compte et par groupe | 0.29.0 |
| Comptes, chiffrement et tâches sur ARM | PC x86_64 seulement | avant la 0.32 |
| Réserve de mémoire sur ARM | 2 349 cadres gardés pour 2 048 permis | avant la 0.32 |
| Quota par compte | un compte peut remplir la place des autres | avant la 0.32 |
| Ancienne copie de la clé remise en place | non détectée | avec le chiffrement du SSD |
| Autorité distante de NovaAuth | laboratoire QEMU, inutile à un PC seul | sans version fixée |
| Tâches en parallèle, redirection `>` | une tâche à la fois | sans version fixée |

## Réserves de NovaAuth

- L'autorité, les gardiens et le signataire de laboratoire ne conviennent pas à un usage réel. Un PC ne s'en sert pas.
- Une reconstruction dans un autre contexte ne redonne pas les mêmes fichiers. Seule la comparaison entre deux constructions appariées est identique.
- NovaAuth R2 reste suspendu, et ses preuves sont conservées.

Ce dossier remplace la proposition du 17 décembre 2026, limitée à NovaAuth et restée dans la branche `codex/cloture-v0240`.
