# `nsh` 0.26.4 : régler l'invite avec `PROMPT`

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.4.md)

L'invite est le texte affiché avant la saisie. La variable `PROMPT` la définit, avec une partie des [codes de zsh](https://zsh.sourceforge.io/Doc/Release/Prompt-Expansion.html).

## Invite de départ

À l'écran d'un PC, `nsh` démarre avec :

```text
[14:05:09] [/documents]
-> % 
```

L'heure est en bleu et en gras, le dossier en blanc, la seconde ligne en bleu. `echo $PROMPT` montre la valeur. Au port série, `PROMPT` n'existe pas au départ et l'invite reste `nsh> `.

## Changer l'invite

```sh
PROMPT='%F{green}%~%f %# '
```

Pour une invite sur deux lignes, appuyer sur Entrée au milieu du texte. `nsh` affiche `...> ` et attend l'apostrophe finale :

```sh
PROMPT='%B%F{blue}[%*]%b %F{white}[%~]%f
%F{blue}->%B %#%b%f '
```

`unset PROMPT` rend l'invite simple `nsh> `.

| Code | Affichage |
|---|---|
| `%*` | heure, `14:05:09` |
| `%D{…}` | date ou heure au choix : `%H` `%M` `%S` `%T` `%X` `%R` `%Y` `%y` `%m` `%d` `%F` `%%` |
| `%~` | dossier courant, en entier |
| `%#` | `%` ; depuis la 0.26.5, `#` pour un administrateur |
| `%F{…}` et `%f` | début et fin d'une couleur : `black`, `red`, `green`, `yellow`, `blue`, `magenta`, `cyan`, `white`, `default` ou un chiffre de 0 à 7 |
| `%B` et `%b` | début et fin du gras |
| `%%` | un signe `%` |
| `%n` et `%m` | rien en 0.26.4 ; depuis la [0.26.5](comptes-v0.26.5.md), le compte connecté ou `anonyme`, et `novaos` |

## Règles

- **L'invite n'exécute rien.** `$(…)` et tout code inconnu s'affichent tels quels.
- Les variables écrites entre apostrophes ne sont pas remplacées. Entre guillemets, elles le sont une seule fois, au moment du réglage.
- Un nom de dossier n'est jamais relu comme un code. Ses signes interdits deviennent `?`.
- Une valeur illisible n'empêche pas de saisir : `?` pour le dossier, `--:--:--` pour l'heure.
- Seul `nsh` peut écrire en couleur par le port `STYLE` du terminal. Un programme qu'il lance reçoit un refus et ne peut pas imiter l'invite.

## Limites

- L'heure est celle de l'horloge de la machine, sans fuseau : souvent l'heure universelle, ou l'heure locale si Windows l'a réglée ainsi.
- `PROMPT` disparaît à la fin de la session. Il n'y a pas encore de fichier de réglages. Un script ne la reçoit pas.
- Les couleurs d'Oh My Zsh (`$fg_bold[…]`, `$reset_color`) et l'état de Git (`$(git_prompt_info)`) ne sont pas repris. Utiliser `%F{…}`, `%B`, `%b` et `%f`.
- Si la dernière ligne dépasse 60 octets, la saisie commence sur la ligne suivante.
- Une invite affiche 16 Kio au plus.
