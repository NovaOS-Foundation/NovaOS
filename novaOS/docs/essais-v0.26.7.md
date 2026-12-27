# Essais de la version 0.26.7

[English](essais-v0.26.7.en.md) · [Journal des versions](../../CHANGELOG.md) · [Fichiers chiffrés](chiffrement-v0.26.7.md) · [Essais de la 0.26.6](essais-v0.26.6.md)

État au 27 décembre 2026.

## Essayé sur PC

Le 27 décembre 2026, Théo a essayé l'image de cette version sur le Dynabook. **Essai concluant.**

- `protect` surprotège le fichier `journal` de `lea`.
- Sa copie dans `/commun` reste surprotégée.
- Après `unprotect` et `chmod 666` sur la copie, `theo` la lit.
- `theo` ne peut pas surprotéger cette copie, qui est à `lea`. Il surprotège la copie qu'il en fait, qui est à lui.
- Les fichiers sont retrouvés au second démarrage.

Le même jour, l'image a aussi été essayée sur le MSI. **Essai concluant** : les fichiers écrits sur le Dynabook y sont retrouvés.

Après ces essais, Windows démarre et fonctionne comme avant.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe. La même copie de la clé sert à tous les démarrages, et chacun finit comme une prise arrachée. Toute la clé est ensuite fouillée.

| Partie | Résultat |
|---|---|
| Dossier personnel chiffré : fichier, dossier, déplacement, copie dans `/commun`, retrouvé après une coupure | réussi |
| Ni les textes, ni les noms, ni les mots de passe, ni les codes de secours sur la clé ou dans le journal | réussi |
| Administrateur : lire, lister, retirer, changer les droits ou le propriétaire d'une donnée surprotégée d'un autre | refusé |
| Question du noyau pour chaque programme : une fois, 15 minutes, non, mot de passe faux | réussi |
| Accord donné à `cat` : `head`, une autre donnée ou un `\|` ne s'en servent pas | réussi |
| Donnée surprotégée dans un dossier chiffré | réussi |
| Copie et enregistrement sous un autre nom : toujours surprotégés, puis copie libérée par `unprotect` | réussi |
| Copie surprotégée dans `/commun`, en 666 : un autre compte ne la lit ni ne la copie. Après `unprotect` et `chmod`, il la lit | réussi |
| Accords retirés par le verrou de l'écran | réussi |
| Durée réglée, écoulée au bout d'une minute, refusée au-delà de 60, remise à 15 minutes | réussi |
| Mot de passe oublié : fichiers retrouvés avec le code de secours, nouveau code, ancien refusé | réussi |
| `passwd --secours` | réussi |
| Coffre abandonné : l'ancien contenu reste fermé | réussi |
| `man protect`, `man unprotect` et `man passwd`, en français et en anglais | réussi |
| Comptes et verrou (`comptes_pc.py`), fichiers et droits (`fichiers_pc.py`) | réussi |
| Session à l'écran (`session_pc.py`) | réussi |
| Démarrage ordinaire et écran de référence (`demarrage.py --banniere`) | réussi |

`novaOS/tests/chiffrement_pc.py` rejoue les quatorze premières lignes.

Sur l'ordinateur de compilation : 29 essais des comptes, dont le coffre et le code de secours, et 18 essais des droits et du chiffrement, avec une coupure à chaque écriture d'une conversion.

## Non essayé

- sur ces deux PC, sans retour précis : code de secours, durée réglée, verrou de l'écran ;
- un volume presque plein pendant `protect` ;
- la clé retirée pendant `protect`, hors de l'ordinateur de compilation ;
- les bancs du port série, non rejoués pour cette version ;
- ARM, sans comptes ni fichiers sur la clé.
