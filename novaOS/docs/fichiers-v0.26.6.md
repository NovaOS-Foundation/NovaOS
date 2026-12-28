# Fichiers de chaque utilisateur d'un PC

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.6.md) · [Comptes](comptes-v0.26.5.md)

Chaque compte a ses fichiers et ses droits, gardés sur la clé USB de démarrage dans la partition `NOVAFICHIERS`, de 64 Mio. Ils se retrouvent au démarrage suivant. Le SSD du PC n'est jamais utilisé.

## Utilisation

1. La clé s'ouvre au démarrage (avec Ctrl+O avant la 0.26.9), puis `login theo` ouvre les fichiers de `theo`.
2. La session commence dans son dossier, `/home/theo`, fermé aux autres comptes. `cd` seul y revient.
3. `logout` ferme les fichiers et efface l'écran.

Sans compte (`anonyme`), `nsh` garde son disque en mémoire. Il ne voit aucun fichier de la clé, pas même les noms.

| Dossier | Usage |
|---|---|
| `/home/nom` | dossier privé du compte, créé à sa première session |
| `/commun` | partage : chacun y crée, et ne retire que ce qui est à lui |

## Droits

`ls -l` montre le mode, le propriétaire et le groupe :

```text
répertoire  rwxrwx---  theo  projet  0  2026-12-27 11:20:17Z  projet
```

| Commande | Effet | Qui |
|---|---|---|
| `chmod 640 fichier`, `chmod u+rw,go-w fichier` | choisir qui lit et écrit | propriétaire |
| `chgrp groupe fichier` | choisir le groupe, parmi les siens | propriétaire |
| `chown nom fichier` | donner à un autre compte | administrateur |

Un dossier partagé par un groupe :

```text
mkdir /commun/projet
chgrp projet /commun/projet
chmod 770 /commun/projet
```

- Un objet sans droits propres suit le dossier qui le contient. Changer un dossier change donc tout ce qui le suit.
- Un fichier déplacé garde ses droits : ce qui sort d'un dossier privé reste privé.
- Un fichier créé chez un autre appartient à son auteur, avec le groupe du dossier.
- `x` permet de traverser un dossier. Un fichier n'en a pas.
- Être ajouté à un groupe compte à la session suivante.

## Règles de sécurité

- **Le noyau dit au service de fichiers quel compte il sert.** Ni `nsh` ni un programme ne peut en annoncer un autre.
- Changer de compte change toujours de session : aucun fichier ouvert ne passe de l'un à l'autre.
- Les droits sont relus à chaque accès. Un retrait vaut aussitôt, même pour un fichier déjà ouvert.
- **Un administrateur ne lit pas les fichiers des autres.** Il peut se donner un dossier avec `chown`, ce que `ls -l` montre ensuite. Il gère `/commun`, où il peut retirer un fichier sans le lire.
- Un compte recréé sous un ancien nom ne retrouve pas les fichiers de l'ancien : un autre dossier lui est ouvert.
- Le catalogue des droits est dans le volume. Absent, abîmé ou incohérent, il ferme tout : la session s'ouvre alors en mémoire et le dit. Rien n'est réparé ni reformaté en silence.
- Un objet neuf reçoit ses droits avant son contenu. Une coupure ne rend donc rien lisible.
- Chaque enregistrement est écrit sur la clé, puis relu, avant d'être annoncé.

## Limites

- **Les fichiers ne sont pas chiffrés.** Qui prend la clé peut les lire, les copier ou en remettre d'anciens. Depuis la 0.26.7, chaque compte peut [chiffrer son dossier](chiffrement-v0.26.7.md).
- **Écrire une nouvelle image sur la clé efface les comptes et leurs fichiers.**
- Les noms des comptes se voient dans `/home`.
- Clé retirée pendant une session : `logout`, la rebrancher, Ctrl+O, puis `login`.
- Un fichier ouvert à l'écriture pour un groupe se modifie avec `vi` si son dossier l'est aussi.
- Une clé préparée avant cette version n'a pas de place pour des fichiers : la session du compte reste en mémoire et le dit.
- Les 64 Mio sont communs à tous les comptes, sans quota : l'un peut remplir la place des autres.
- 8 190 objets avec des droits propres au plus.
- PC x86_64 seulement.
