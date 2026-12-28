# Essais de la version 0.26.10

[English](essais-v0.26.10.en.md) · [Journal des versions](../../CHANGELOG.md) · [Écran de connexion et ports USB](securite-v0.26.10.md) · [Essais de la 0.26.9](essais-v0.26.9.md)

État au 28 décembre 2026.

## Essayé sur PC

Image d'essai n° 1, le 28 décembre 2026, sur le Dynabook. **Essai concluant** pour Théo.

Ports bloqués, une clé USB branchée ensuite a bien été refusée.

Relevé dans le journal gardé sur la clé, pour un démarrage :

- clé de démarrage ouverte seule et comptes lus ;
- un support USB refusé, puis un autre laissé en attente d'un accord, ce qui correspond au blocage puis au déblocage des ports ;
- mot de passe vérifié en 0,2 s environ, registre des comptes écrit en 20 ms, aucune erreur USB pendant la session.

La clé de sécurité ne figure pas dans ce journal.

### Avec une YubiKey : trois défauts

Même image, même jour, même PC, ports bloqués, avec une YubiKey et une seconde clé USB. **Essai non concluant** : il a fallu débrancher et rebrancher plusieurs fois pour se connecter.

| Constat | Cause | Correction |
|---|---|---|
| Deux clés USB au démarrage : connexion impossible tant que la seconde reste branchée | **prouvée par le journal** : NovaOS attendait un choix et n'ouvrait pas la clé de démarrage, donc pas les comptes | chaque clé présente au démarrage est vérifiée, et les autres sont écartées |
| « Clé de démarrage absente », alors qu'elle attendait un accord | lue dans le code | l'écran dit « Clé de démarrage à confirmer » |
| YubiKey non reconnue au démarrage, puis « retirée, ou pas touchée à temps » | **probable** : reproduite avec une clé simulée qui répond mal, mais absente du seul journal gardé, qui montre trois connexions réussies | une lecture en erreur n'arrête plus tout l'USB pendant 5 s ; une clé mal lue n'est plus prise pour un clavier jusqu'au rebranchement ; une clé dont un échange échoue est reprise seule |

### Après corrections

Image d'essai n° 2, le 28 décembre 2026, sur le Dynabook. **Essai concluant** pour Théo : connexion possible avec la clé de démarrage, une autre clé USB et la YubiKey branchées ensemble ; `usb --block lea` bloque les ports pour lea, et pas pour theo.

Relevé dans le journal gardé sur la clé, pour un démarrage :

- les deux clés USB et la YubiKey présentes dès le début ; clé de démarrage reconnue, l'autre écartée, puis comptes lus ;
- YubiKey inscrite, puis utilisée pour deux connexions et un déverrouillage, sans un échange manqué ;
- YubiKey retirée pendant la session : écran verrouillé, puis rouvert avec elle.

La YubiKey n'a pas mal répondu pendant cet essai : la reprise d'une clé qui répond mal n'est donc vérifiée que sous QEMU.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe. Les clés de sécurité sont simulées.

| Partie | Résultat |
|---|---|
| Clé neuve : seul l'administrateur peut être créé | réussi |
| Éteindre et redémarrer depuis l'écran de connexion | réussi |
| Clé de démarrage retirée puis rebranchée sur l'écran de connexion | réussi |
| Les deux copies du registre abîmées : aucune connexion, aucun nouvel administrateur | refusé |
| Ports bloqués pour un compte, rouverts quand il part | réussi |
| Ports bloqués pour le serveur, écran de connexion et redémarrage compris | réussi |
| Clavier, disque et souris USB branchés pendant le blocage | refusés |
| Clé de sécurité, clé de démarrage rebranchée et clavier USB présent au démarrage pendant le blocage | admis |
| Seconde clé USB au démarrage, branchée avant ou après la clé de démarrage : comptes ouverts sans geste, connexion avec la clé de sécurité | réussi |
| Clé de sécurité qui répond mal au démarrage ou pendant la connexion : connexion sans la rebrancher | réussi |
| Copie de la clé de démarrage branchée en même temps qu'elle : aucune ne s'ouvre sans accord | réussi |
| Déblocage avec un mot de passe faux, ou par un compte ordinaire | refusé |
| Mots de passe faux, puis coupure : l'attente recommence au démarrage | réussi |
| Écran verrouillé après 15 minutes sans frappe | réussi |
| Mot de passe commencé, puis oublié après 15 minutes | réussi |
| Comptes, fichiers, chiffrement, tâches, clés de sécurité, codes et carte PIV | réussi |

`novaOS/tests/securite_pc.py` rejoue les lignes propres à cette version.

## Non essayé

- le MSI, indisponible le jour des essais ;
- sur PC, un clavier branché pendant le blocage ;
- sans relevé précis sur PC : extinction, redémarrage, verrouillage après 15 minutes, attente après des mots de passe faux, codes ou carte ;
- les bancs du port série, non rejoués pour cette version ;
- ARM, sans comptes ni écran de connexion.
