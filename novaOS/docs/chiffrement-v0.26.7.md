# Fichiers chiffrés et données surprotégées

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.7.md) · [Fichiers et droits](fichiers-v0.26.6.md) · [Comptes](comptes-v0.26.5.md)

Deux protections, sur la clé USB de démarrage. Le SSD du PC n’est jamais utilisé.

| Protection | Contre qui | Quand c’est lisible |
|---|---|---|
| **Dossier personnel chiffré** | qui prend ou copie la clé USB | pendant ta session |
| **Donnée surprotégée** | en plus, tes propres programmes | pendant l’accord que tu donnes à un programme |

`ls -l` montre la protection juste après le mode : rien en clair, `c` chiffré, `S` surprotégé.

## Dossier personnel chiffré

À la première connexion d’un compte, NovaOS demande :

1. un mot de passe personnel, si un administrateur en avait donné un provisoire ;
2. s’il faut chiffrer le dossier personnel, oui par défaut ;
3. de noter le code de secours, montré une seule fois.

Le contenu et les noms des fichiers sont alors chiffrés. `chmod 666` n’y change rien, et `nsh` le dit. Pour partager un fichier, copie-le dans `/commun`, qui reste en clair.

## Données surprotégées

```text
protect journal
cat journal
Autoriser cat à ouvrir /home/lea/journal ? [1] une fois  [2] 15 minutes  [n] non :
Mot de passe de lea :
```

- `protect` accepte un fichier ou un dossier, avec tout ce qu’il contient et contiendra. Aucun administrateur n’est nécessaire.
- **La question vient du noyau.** Aucun programme ne peut y répondre, et le témoin « Saisie protégée par NovaOS » s’affiche en haut de l’écran.
- **L’accord vaut pour un seul programme et une seule donnée.** `logout`, `lock` et l’arrêt le retirent.
- Sur un clavier français, `&` et `é` valent `1` et `2` : pas besoin de Maj.
- Une copie faite avec `cp` est surprotégée aussi. `unprotect copie` la rend ordinaire, puis `chmod 644 copie` la donne à lire. L’original reste toujours surprotégé.
- Sans `unprotect`, une copie déposée dans `/commun` reste fermée aux autres, même après `chmod 666`.

| Commande | Effet |
|---|---|
| `protect --duration` | montre la durée des accords |
| `protect --duration 30` | 30 minutes, de 1 à 60 |
| `protect --duration 0` | demande à chaque lancement |
| `protect --duration default` | revient à 15 minutes |

La durée est propre à chaque compte, et la changer demande le mot de passe. `man protect` et `man unprotect` résument ces commandes, en français et en anglais (`export LANG=en`).

## Mot de passe oublié

- **Avec le code de secours** : `login`, puis le code à la place du mot de passe. NovaOS fait choisir un autre mot de passe et donne un nouveau code.
- Un administrateur peut aussi donner un mot de passe provisoire avec `passwd lea`. Il n’ouvre aucun fichier chiffré : `lea` doit ensuite donner son ancien mot de passe ou son code.
- **Sans mot de passe ni code, les fichiers chiffrés sont perdus pour toujours.** Le compte peut repartir à neuf.
- `passwd --recovery` remplace le code. L’ancien ne marche plus. NovaOS ne garde aucun code et ne peut pas en réafficher un.

## Règles de sécurité

- La clé maîtresse d’un compte est tirée au hasard. Elle est gardée sous enveloppe, fermée par le mot de passe (Argon2id) ou par le code de secours.
- Les clés vont du service des comptes au service de fichiers par le noyau. Ni `nsh` ni un programme ne les reçoit. Ce sont les seuls à voir un mot de passe avec le noyau.
- Chaque morceau de fichier est chiffré et contrôlé avec XChaCha20-Poly1305. Un contenu modifié sur la clé est refusé.
- **Le noyau rattache un accord au lancement exact du programme désigné.** Tout autre lancement y met fin.
- Ce qu’un programme autorisé copie ailleurs reste surprotégé.
- `audit` note les coffres, les codes utilisés ou remplacés, et chaque ouverture avec mot de passe, sans secret.

## Limites

**Ce qui reste visible sur la clé**

- Les noms des comptes, la taille et les dates des fichiers, l’arborescence et les droits.
- `/commun`, et le dossier d’un compte qui a refusé le chiffrement.
- D’anciens blocs, si un fichier était en clair avant `protect`. Pour un secret, crée le fichier dans un dossier déjà protégé.

**Ce que la surprotection ne fait pas**

- La durée limite les nouveaux lancements. Un programme déjà ouvert garde son accès jusqu’à sa fin, au verrou ou à `logout`.
- Un programme autorisé lit le texte et peut l’afficher. `nsh` voit passer le texte pendant `vi`, dont il lit et enregistre le fichier.
- **Enregistre avant de verrouiller l’écran** : `vi` ne peut plus enregistrer une donnée surprotégée ensuite.
- Un original et ses copies surprotégées partagent le même accord.
- `cat secret | wc` est refusé. `cd` n’entre pas dans un dossier surprotégé, et ses noms ne se complètent pas.

**Le reste**

- **Remettre une ancienne copie de la clé n’est pas détecté.** Elle accepte aussi l’ancien mot de passe et l’ancien code.
- Un PC ou une clé modifiés par quelqu’un d’autre peuvent voler le mot de passe à la frappe, ou faire écrire en clair la suite d’un fichier. Si tu as perdu ta clé de vue, ne t’en sers plus sans l’avoir réécrite.
- `userdel` rend illisibles pour toujours les fichiers chiffrés du compte. Leur place n’est pas récupérée.
- Un fichier en clair ne se déplace pas dans un dossier chiffré avec `mv` : copie-le, puis retire l’original.
- Un nom de plus de 174 octets est refusé dans un dossier chiffré.
- Un grand enregistrement se fait en plusieurs fois : une coupure peut n’en garder que le début.
- Une clé préparée avec une version plus ancienne n’est pas convertie. Écrire une image efface les comptes et les fichiers.
- PC x86_64 seulement.
