# Essais de la version 0.26.5

[English](essais-v0.26.5.en.md) · [Journal des versions](../../CHANGELOG.md) · [Comptes d'un PC](comptes-v0.26.5.md) · [Essais de la 0.26.4](essais-v0.26.4.md)

État au 27 décembre 2026.

## Essayé sur PC

Le 27 décembre 2026, une première image de cette version a été essayée sur le Dynabook : premier compte créé, essai concluant, Windows démarre toujours. Deux remarques ont été corrigées ensuite :

- le mot de passe est demandé sous la commande, et non plus en haut de l'écran ;
- la création d'un compte calcule une empreinte de moins, et une écriture ne touche que les blocs qui changent.

**L'image corrigée a été essayée le même jour sur le Dynabook : essai concluant.** Le mot de passe est bien demandé sous la commande. La durée de la vérification n'a pas été mesurée.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe. La même copie de la clé sert aux deux démarrages.

| Partie | Résultat |
|---|---|
| Premier compte sur une clé neuve : trop court, saisies différentes, puis créé et administrateur | réussi |
| Second compte, groupe, membre, `id`, `users`, changement de mot de passe | réussi |
| Suppression du dernier administrateur | refusée |
| Redémarrage : ancien mot de passe refusé, nouveau accepté, journal de sécurité complet | réussi |
| Verrou par Ctrl+L et par `lock` : écran masqué, mot de passe faux refusé, Ctrl+O et Ctrl+L sans effet | réussi |
| Clé retirée écran verrouillé : déverrouillage possible, changements refusés, puis clé rebranchée et session gardée | réussi |
| Compte suspendu puis rétabli | réussi |
| Compte ordinaire : création, journal et fiche d'un autre refusés | réussi |
| Trois erreurs de suite, puis attente imposée même avec le bon mot de passe | réussi |
| Dépôt du journal de démarrage sur la même clé | réussi |
| Mots de passe absents du port série et de la clé | réussi |
| Session complète à l'écran du PC, `vi` et mémoire de cinq sessions | réussi |
| Démarrage, stockage, processus et protections mémoire (`demarrage.py`) | réussi |
| Commandes et scripts de `nsh` au port série (`cli.py`, secteurs de 512 octets, et `nsh_scripts.py`) | réussi |
| Écran sans 1920 × 1080 : `nsh` s'ouvre en 1280 × 800 | réussi |

`novaOS/tests/comptes_pc.py` et `novaOS/tests/session_pc.py` rejouent ces essais, sauf le dernier.

Sur l'ordinateur de compilation : 19 essais de la bibliothèque des comptes, dont une coupure à chaque étape d'une écriture, chaque octet abîmé et la valeur de référence d'Argon2id.

## Non essayé

- la durée de la vérification sur un PC réel ;
- l'image corrigée sur le MSI ;
- la saisie d'un mot de passe au clavier USB ;
- une clé retirée pendant une écriture : couvert sur l'ordinateur de compilation seulement ;
- les autres bancs du port série, non rejoués pour cette version ;
- ARM, compilé seulement et sans comptes.
