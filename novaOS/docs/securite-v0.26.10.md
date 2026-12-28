# Écran de connexion, ports USB et verrouillage automatique

[Journal des versions](../../CHANGELOG.md) · [Essais](essais-v0.26.10.md) · [Comptes](comptes-v0.26.5.md) · [Connexion renforcée](connexion-v0.26.9.md)

## Écran de connexion

Depuis la 0.26.10, il n'y a plus de session sans compte. NovaOS démarre sur un écran dessiné par le noyau, et aucun programme de session ne tourne derrière lui.

| Situation | Ce que l'écran propose |
|---|---|
| Clé neuve | créer l'administrateur, éteindre, redémarrer |
| Comptes présents | se connecter, éteindre, redémarrer |
| Clé de démarrage à confirmer : elle attend un accord, avec une copie ou après avoir été rebranchée | répondre en haut de l'écran, éteindre, redémarrer |
| Clé de démarrage retirée, ou comptes illisibles | éteindre, redémarrer |

Tape ton nom, puis Entrée, et réponds aux questions. Les flèches ou Tab changent de choix. Échap efface le nom.

`logout` et `exit` ramènent à cet écran. Les tâches planifiées passent pendant qu'il est affiché, et laissent leur place dès que quelqu'un se connecte.

**Des comptes illisibles ne rouvrent jamais la création d'un administrateur.** Une panne ou une clé modifiée ne donne donc de droits à personne. L'écran refuse, et rien n'est réparé en silence.

## Bloquer les ports USB

Un administrateur bloque les ports pour un compte, ou pour tout le serveur :

```
usb --block lea
usb --block
usb --unblock lea
usb --unblock
usb
```

- **Pour un compte**, les ports se bloquent quand il se connecte et se rouvrent quand il part.
- **Pour le serveur**, ils restent bloqués pour tout le monde, écran de connexion compris.
- `usb --unblock` affaiblit le PC : il redemande le mot de passe, et la seconde preuve si le compte en a une.
- `usb` seul donne l'état. `users` montre les comptes bloqués, `audit` chaque changement.

Un appareil refusé n'est présenté à aucun programme, et `Ctrl+O` ne le fait pas entrer. Restent admis, pour pouvoir se connecter :

- les claviers branchés au démarrage du PC, avec leur code comme avant ;
- la clé de sécurité, dont le clavier n'est jamais ouvert ;
- la clé USB de démarrage, rebranchée comprise.

## Plusieurs clés USB au démarrage

NovaOS vérifie chaque clé USB présente au démarrage, une à la fois, sans rien lui remettre. Il ouvre celle qui porte l'identité du disque de démarrage et écarte les autres. Si deux clés portent cette identité, l'une est une copie : aucune ne s'ouvre, et l'écran demande laquelle prendre.

## Verrouillage automatique

Sans une seule frappe pendant 15 minutes, l'écran se verrouille comme avec `lock`. Les programmes continuent derrière. Sur l'écran de connexion, un nom ou un mot de passe commencé est oublié au bout du même temps.

## Attente après des mots de passe faux

L'attente commence à la troisième erreur de suite, double à chaque nouvelle erreur, et s'arrête à cinq minutes. Elle est maintenant inscrite sur la clé avant que la réponse s'affiche : éteindre le PC ne remet plus les essais à zéro. L'attente entière recommence au redémarrage. Une connexion réussie efface le compte des erreurs.

## Connexion plus rapide

NovaOS n'écrit et ne relit que ce qui change dans le registre des comptes. Sous QEMU, une écriture passe de 1,6 à 2,2 s à moins de 0,2 s. Sur le Dynabook, elle prend 20 ms.

## Limites

- **Une clé de la 0.26.9 n'est pas convertie : ses comptes et leurs fichiers sont à recréer.** NovaOS la déclare illisible.
- Le blocage est lu avec les comptes, quelques secondes après le démarrage. Avant, un appareil attend un accord, comme d'habitude.
- Ports bloqués, un clavier USB débranché demande de redémarrer le PC.
- Un hub reste admis. Ce qui est branché derrière est refusé.
- Le blocage vaut dans NovaOS : les ports donnent encore du courant, et un autre système démarré sur ce PC ne connaît pas ce réglage.
- Une copie de la clé de démarrage a la même identité qu'elle : la remettre rend l'état qu'elle avait, erreurs comprises. La détection d'une ancienne copie viendra avec le chiffrement du SSD.
- L'heure du PC se change sans NovaOS : c'est pourquoi l'attente recommence entière au redémarrage, au lieu de tenir compte du temps passé.
- L'extinction utilise l'ACPI du PC sans exécuter le code de son micrologiciel. Si un PC ne s'éteint pas seul, l'écran le dit : tout est enregistré, et le bouton suffit.
- Une seconde méthode n'est pas proposée à la création du premier compte : l'ajouter ensuite avec `fido`, `piv` ou `totp`.

## Pour les bancs d'essai

La caractéristique `session-anonyme` du noyau rend l'ancienne session sans compte à `novaOS/tests/session_pc.py`. Elle n'est dans aucune image publiée.
