# Comptes utilisateurs d'un PC

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.5.md)

Les comptes sont gardés sur la clé USB de démarrage, dans la partition `NOVACOMPTES`. Le SSD du PC n'est jamais utilisé.

**Depuis la 0.26.10, un [écran de connexion](securite-v0.26.10.md) remplace la session sans compte.** Le premier compte s'y crée, et `login` n'est plus à taper.

## Créer le premier compte

1. Démarrer le PC sur la clé.
2. Attendre « Clé des comptes ouverte ». Avant la 0.26.9, il faut appuyer sur Ctrl+O.
3. Taper `useradd theo`, puis deux fois le mot de passe, demandé sous la commande.

Ce premier compte est administrateur, et connecté aussitôt :

```text
theo@novaos [14:05:09] [/home/theo]
-> # 
```

Aux démarrages suivants : `login theo`.

## Commandes

| Commande | Effet | Qui |
|---|---|---|
| `login nom`, `logout` | ouvrir et fermer sa session ; `logout` et `exit` ferment aussi `nsh`, qui se rouvre sans compte | tous |
| `lock`, Windows+L ou Ctrl+Alt+L | masquer l'écran jusqu'au mot de passe | tous |
| `whoami`, `id`, `groups` | compte connecté, rôle et groupes | tous |
| `passwd` | changer son mot de passe | tous |
| `users` | liste des comptes | administrateur |
| `useradd nom`, `useradd -a nom` | créer un utilisateur, un administrateur | administrateur |
| `userdel nom` | supprimer un compte | administrateur |
| `usermod -L nom`, `usermod -U nom` | suspendre, rétablir | administrateur |
| `passwd --recovery` | remplacer son [code de secours](chiffrement-v0.26.7.md#mot-de-passe-oublié), depuis la 0.26.7 | tous |
| `passwd nom` | donner un mot de passe, avec le sien d'abord ; provisoire depuis la 0.26.7 | administrateur |
| `groupadd groupe`, `groupdel groupe` | créer, supprimer un groupe | administrateur |
| `usermod -aG groupe nom`, `usermod -rG groupe nom` | mettre dans un groupe, en retirer | administrateur |
| `audit` | journal de sécurité, heure de la machine sans fuseau | administrateur |

Un nom a 32 caractères au plus : minuscules, chiffres et `-`. Un mot de passe a de 8 à 128 octets. Échap abandonne une saisie.

## Règles de sécurité

- **`nsh` et les programmes ne voient jamais un mot de passe.** Le noyau le fait saisir, avec des étoiles, et le remet à un seul service.
- **Pendant une vraie saisie, le haut de l'écran affiche « Saisie protégée par NovaOS ».** Une commande ne peut pas écrire à cet endroit. Sans cette ligne, ne pas taper son mot de passe.
- Ce service tourne sans privilège. Il n'atteint ni les fichiers, ni l'écran, ni le clavier, ni le réseau.
- La clé ne garde que des empreintes Argon2id : 64 Mio, trois passes, un sel par compte.
- Après trois erreurs, l'attente double à chaque essai. Un nom inconnu reçoit la même réponse, après le même calcul.
- Écran verrouillé : les frappes n'arrivent plus à `nsh`, et tout nouvel appareil USB est refusé.
- Le dernier administrateur ne peut être ni supprimé ni suspendu.
- Supprimer ou suspendre un compte, ou changer son mot de passe, ferme ses sessions.
- Chaque écriture va dans le plus ancien de deux emplacements, puis elle est relue. Une coupure laisse l'état d'avant.
- **Une partition vide, effacée ou abîmée est refusée.** Elle ne permet pas de recréer un premier administrateur. Seule une image neuve le permet.
- Clé retirée : la session continue et se déverrouille, mais aucun compte ne change et ses fichiers ne répondent plus.

## Limites

- Un programme en plein écran, comme `vi`, dispose de tout l'écran : il pourrait imiter le témoin. Ne taper son mot de passe que depuis l'invite de `nsh`.
- Sans compte, le disque est en mémoire, commun aux sessions `anonyme`, et perdu à l'arrêt. Depuis la 0.26.6, [chaque compte a ses fichiers sur la clé](fichiers-v0.26.6.md).
- **Écrire une nouvelle image sur la clé efface les comptes et leurs fichiers.**
- Qui prend la clé peut la copier, essayer des mots de passe ailleurs, ou y remettre d'anciens comptes. NovaOS ne le détecte pas.
- L'attente après des erreurs repart de zéro au redémarrage.
- `nsh` s'ouvre sans compte (`anonyme`). Le compte protège les comptes, l'écran et les fichiers, pas encore le lancement des commandes.
- Un seul compte connecté à la fois. Ctrl+L sans compte garde son rôle d'avant : interdire ou permettre les nouveaux appareils USB.
- Le journal garde les 256 derniers évènements. 64 comptes et 64 groupes au plus.
- PC x86_64 seulement.

L'autorité distante de NovaAuth (0.24.0) reste un laboratoire sous QEMU : un PC seul ne s'en sert pas.
