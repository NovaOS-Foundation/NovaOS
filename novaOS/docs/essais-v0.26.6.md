# Essais de la version 0.26.6

[English](essais-v0.26.6.en.md) · [Journal des versions](../../CHANGELOG.md) · [Fichiers de chaque utilisateur](fichiers-v0.26.6.md) · [Essais de la 0.26.5](essais-v0.26.5.md)

État au 27 décembre 2026.

## Essayé sur PC

Le 27 décembre 2026, l'image de cette version a été essayée sur le Dynabook, en deux démarrages. **Essai concluant.**

- Sans compte, `/home` est introuvable.
- `lea` voit les noms dans `/home`, et le dossier de `theo` lui est refusé.
- `theo`, administrateur, se voit aussi refuser le dossier de `lea`.
- Le fichier écrit par `theo` est retrouvé au second démarrage.
- L'écran de 211 × 57 et l'invite en couleur de `PROMPT` s'affichent.

Le même jour, la même clé a démarré une fois sur le MSI. **Essai concluant** : les comptes créés sur le Dynabook y sont présents.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe. La même copie de la clé sert à tous les démarrages, et chacun finit comme une prise arrachée.

| Partie | Résultat |
|---|---|
| Dossier privé créé à la première session, fichier écrit avec `vi` et retrouvé après une coupure | réussi |
| Autre compte : lire, lister, entrer, copier, déplacer, créer, retirer ou changer les droits chez le premier | refusé |
| Dossier de groupe : lecture et écriture partagées, propriétaire gardé quand un autre membre enregistre | réussi |
| Fichier privé déplacé dans `/commun` : toujours privé, même pour un administrateur | réussi |
| Session sans compte : aucun fichier ni nom de la clé | réussi |
| Écran effacé à la déconnexion | réussi |
| Clé ralentie à 25 accès par seconde | réussi |
| Clé retirée pendant une session : erreur annoncée, puis fichiers retrouvés une fois la clé rebranchée | réussi |
| Volume abîmé : fichiers fermés, session en mémoire, volume laissé tel quel | réussi |
| Comptes, verrou, journal et mots de passe de la 0.26.5 (`comptes_pc.py`) | réussi |
| Session complète à l'écran de 211 × 57, `vi`, `PROMPT` et mémoire de cinq sessions (`session_pc.py`) | réussi |
| Démarrage ordinaire et écran de référence (`demarrage.py --banniere`) | réussi |
| `nsh` et ses commandes au port série (`cli.py --sector 512`, `nsh_scripts.py`) | réussi |

`novaOS/tests/fichiers_pc.py` rejoue les neuf premières lignes.

Sur l'ordinateur de compilation : neuf essais des droits (`novaOS/boot/novalogs/volume`), dont une coupure à chaque écriture et chaque octet du catalogue abîmé, et 17 essais de la clé USB.

Sous QEMU très chargé, le clavier émulé perd parfois une touche tapée d'avance pendant que `vi` se ferme. La 0.26.5 le fait aussi. Le banc attend donc l'invite.

## Non essayé

- sur un PC réel : dossier de groupe, `chmod`, `chgrp`, `chown`, valeur de `PROMPT` changée, clé retirée ou abîmée ;
- une clé retirée pendant une écriture, hors de l'ordinateur de compilation ;
- un volume presque plein ;
- les bancs du port série autres que ceux ci-dessus, non rejoués pour cette version ;
- ARM, sans comptes ni fichiers sur la clé.
