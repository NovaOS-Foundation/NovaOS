# Connexion renforcée : clé de sécurité, codes et carte à puce

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.9.md) · [Comptes](comptes-v0.26.5.md) · [Fichiers chiffrés](chiffrement-v0.26.7.md)

Depuis la 0.26.9, un compte peut demander une seconde preuve après son mot de passe. Il y en a trois, et un compte n'en utilise qu'une à la fois.

| Méthode | Ce qu'il faut | Commande | Protège aussi les fichiers chiffrés | Verrou au retrait |
|---|---|---|---|---|
| Clé de sécurité FIDO2 | la clé, et un toucher | `fido` | oui | oui |
| Carte à puce PIV de la clé | la clé et son code PIN | `piv` | oui | oui |
| Codes à 6 chiffres (TOTP) | une application de téléphone | `totp` | non | non |

FIDO2 est le choix conseillé : ce qui passe sur le câble USB est chiffré, et rien n'est à retenir.

## Se servir d'une clé de sécurité

1. Connecté, tape `fido --add bureau`, puis ton mot de passe.
2. Branche la clé quand l'écran le demande, et touche-la deux fois.
3. Note le nouveau code de secours. L'ancien ne vaut plus rien.

À la connexion et sur l'écran verrouillé, NovaOS demande ensuite le mot de passe, puis un toucher. Retirer la clé qui tient la session verrouille l'écran aussitôt.

Inscris une seconde clé et garde-la ailleurs : `fido --add reserve`. La première clé est touchée d'abord, pour prouver que c'est bien toi.

## Se servir de codes à 6 chiffres

`totp --add` montre un QR code, que seul le noyau dessine. Scanne-le avec une application de double authentification, puis tape le code affiché. Le même secret est écrit à côté, pour une application sans appareil photo. Si tu abandonnes, le QR code suivant est différent : supprime l'ancienne entrée NovaOS de ton application.

Un code ne sert qu'une fois. NovaOS mesure l'écart entre l'heure du PC et celle du téléphone : une horloge mise à l'heure locale par Windows ne gêne pas. Si l'écart est inhabituel, ou si l'heure du PC change, il demande un second code, à donner dans les cinq minutes.

## Se servir de la carte à puce PIV

`piv --add bureau` demande le code PIN de la carte. Sur une clé neuve ou réinitialisée, NovaOS fait choisir un code PIN de 6 à 8 chiffres. Il devient aussi le code de déblocage (PUK) : celui de l'usine, connu de tous, permettrait à un voleur de choisir un autre PIN. NovaOS crée ensuite une clé P-256 dans l'emplacement 9D, qui demande le code PIN et un toucher.

Une clé déjà présente dans cet emplacement sert telle quelle, et n'est jamais remplacée.

## Exiger une méthode

Un administrateur choisit la méthode à la création du compte, ou après coup :

```
useradd lea --force yubikey
useradd lea --force totp
usermod --force piv theo
usermod --force none theo
```

Le premier compte se crée sur l'[écran de connexion](securite-v0.26.10.md) depuis la 0.26.10 : il s'impose une méthode avec `usermod --force`.

À sa connexion suivante, le compte inscrit la méthode avant toute autre chose. S'il abandonne, la connexion est refusée. Il ne peut pas la retirer ensuite. `users` montre la méthode exigée.

## Clé ou téléphone perdus

À la connexion, appuie sur Entrée au lieu de donner la seconde preuve, puis tape ton code de secours. Il sert une seule fois, et un autre est montré. Retire ensuite la clé perdue avec `fido --remove bureau`, `piv --remove bureau` ou `totp --remove`.

Sans code de secours, un administrateur tape `fido --release theo`. Pour un compte qui avait une clé ou une carte, les fichiers chiffrés demandent toujours le mot de passe et le code de secours.

## Comment c'est fait

- **Deux preuves sur trois ouvrent les fichiers chiffrés** : le mot de passe, la clé, le code de secours. Chaque paire ouvre la clé maîtresse du compte, une preuve seule n'ouvre rien. Copier la clé USB et connaître le mot de passe ne suffit donc pas.
- **FIDO2.** La clé signe un défi neuf, et rend un secret après un toucher (extension `hmac-secret`). Une signature fausse, un compteur en arrière ou une réponse mal formée sont refusés.
- **PIV.** La carte prouve sa présence sur un point tiré au hasard à chaque fois, puis rend un secret à partir d'un point gardé par le registre.
- **TOTP.** Norme RFC 6238, HMAC-SHA1, 30 secondes. Le secret se déduit de la clé maîtresse du compte et n'est gardé nulle part.
- Le clavier d'une clé de sécurité n'est jamais ouvert : elle ne peut rien taper. C'est pourquoi elle ne demande pas `Ctrl+O`.
- Écran verrouillé, NovaOS n'accepte aucun appareil nouveau, sauf une clé de sécurité quand il en attend une.
- `audit` note chaque ajout, retrait, exigence et connexion avec le code de secours.

## La clé USB de démarrage s'ouvre seule

NovaOS ouvre au démarrage la clé dont il vient de démarrer, sans `Ctrl+O`. Il compare l'identité de son disque à celle que le chargeur a lue. Toute autre clé est écartée, et rien n'y est écrit.

`Ctrl+O` reste demandé pour une clé rebranchée, ou quand plusieurs clés USB sont branchées au démarrage : une copie a la même identité, à toi de choisir. Il sert aussi à écrire le journal de démarrage sur la clé.

L'identité du disque n'est pas un secret. Elle évite une erreur de clé, elle ne prouve pas que la clé n'a pas été copiée.

## Limites

- **Une clé de la 0.26.8 n'est pas convertie : ses comptes et leurs fichiers sont à recréer.**
- Une seule clé de sécurité est utilisée à la fois. Une seconde est ignorée tant que la première est branchée, puis prend sa place.
- Une clé qui exige son code PIN pour FIDO2 est refusée.
- **Le code de secours ne rouvre pas un écran verrouillé.** Clé ou téléphone perdus pendant une session, il faut éteindre le PC puis se connecter avec le code.
- Les codes à 6 chiffres protègent la connexion. Qui copie la clé USB peut essayer des mots de passe sur la copie, comme sans eux.
- Le code PIN et le secret d'une carte PIV passent en clair sur le câble USB.
- PIV ne marche qu'avec une clé qui a aussi FIDO2, comme une YubiKey 5. Un lecteur de cartes séparé n'est pas ouvert. Une carte bloquée se débloque sur un autre ordinateur.
- Une méthode exigée s'inscrit avec le seul mot de passe : le premier qui connaît un mot de passe provisoire inscrit la sienne.
- Les codes demandent une horloge, à moins de 14 heures de l'heure exacte.
- La connexion à distance (SSH) n'existe pas encore dans NovaOS.
