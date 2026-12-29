# Essais de la version 0.26.12

[English](essais-v0.26.12.en.md) · [Journal des versions](../../CHANGELOG.md) · [Clôture de la 0.24](cloture-v0.24.0.md) · [Essais de la 0.26.11](essais-v0.26.11.md)

Vérification de la 0.24 avant sa clôture. Quatre défauts trouvés sur le code de la 0.26.11, corrigés ici.

## Essayé sur PC

Essais de Théo, le 29 décembre 2026, un démarrage par PC. À chaque tour : `logout`, retrait de la clé USB de démarrage, retour de la clé, reconnexion avec une clé FIDO2, puis `ls`.

| PC | Retraits | Reconnexions après un retrait | Journal |
|---|---|---|---|
| Dynabook | 7 | 7 | aucune erreur |
| MSI | 8 | 8 | aucune erreur |

Avant la correction, plus aucun programme ne se lançait après cinq retraits environ. Théo a jugé l'essai concluant. Windows démarre toujours sur le Dynabook.

Après le retour de la clé, il faut taper `logout` et se reconnecter. Sans cela, `ls` répond « erreur d'E/S » : c'est voulu, car l'ancienne session ne peut plus lire les fichiers.

## Défauts corrigés

| Défaut | Conséquence | Essai permanent |
|---|---|---|
| `protect` coupé, ou refusé faute de place, laissait des droits à un numéro de fichier pas encore donné | le fichier créé ensuite, même par un autre compte, en héritait et devenait illisible | `volume/chiffrement.rs`, 59 points de coupure |
| Volume plein : la date d'accès ne pouvait plus s'écrire | `ls` et `cat` échouaient, et rien ne disait quoi retirer | NovaFS, `p9_temps.rs` ; `pannes_pc.py plein` |
| `protect` arrêté faute de place, sur un volume plein | la session suivante ne s'ouvrait plus | `volume/chiffrement.rs`, chaque niveau proche du plein |
| Clé retirée cinq fois environ sans redémarrer | plus aucun programme ne se lançait : « limite atteinte » jusqu'au redémarrage | `tmp_prive_stockage.rs`, 40 retraits ; `pannes_pc.py retrait`, six retraits |

## Pannes provoquées sous QEMU

x86_64, image de clé complète, `novaOS/tests/pannes_pc.py`.

| Panne | Résultat |
|---|---|
| Volume rempli jusqu'au refus : `mkdir`, `cp` et `vi` | refusés avec « espace insuffisant », rien d'abîmé |
| Volume plein : lire, lister, se reconnecter, retirer, puis écrire de nouveau | réussi |
| Clé retirée pendant une suite de copies, trois fois | les copies finies sont entières, les anciens fichiers sont là |
| Clé retirée pendant `protect`, deux fois | session fermée ou à fermer, dossier intact |
| Clé retirée pendant une tâche planifiée | la tâche repart après le retour de la clé |
| Tâche de plus de dix minutes d'un compte, tâche d'un autre qui attend | la première est arrêtée et notée `STOPPED`, la seconde passe |

## Essais rejoués sous QEMU

| Partie | Code | Résultat |
|---|---|---|
| Démarrage, stockage, IPC, processus, ELF, service bloc, `nsh` et ses scripts, `vi`, commandes, fichiers, noms, en secteurs de 512 octets | 0.26.11 avec les trois premières corrections | réussi, sauf la mémoire au repos ci-dessous |
| Commandes, noms, dates et `vi` jusqu'à 4 Mio, en secteurs de 4 096 octets | le même et 0.26.12 | réussi |
| Comptes, fichiers, chiffrement, tâches, clés de sécurité, codes, cartes PIV, écran de connexion, ports USB, verrouillage après 15 minutes | 0.26.12 | 23 essais sur 23 |
| NovaFS, sur l'ordinateur de compilation | 0.26.12 | 197 essais réussis |

Dix bancs attendaient encore le comportement d'une version précédente. Ils sont corrigés, sans retirer de vérification. Le banc `securite_pc.py accueil` rebranchait parfois la clé trop tôt : il attend maintenant.

## Limites constatées

- **Clé tout à fait pleine, première connexion d'un compte neuf.** NovaOS ne peut pas créer son dossier. Il ouvre une session en mémoire et annonce des fichiers illisibles, alors qu'il manque seulement de la place. Les comptes qui ont déjà un dossier se connectent.
- **Mémoire au repos.** Le banc `ipc.py test` relève 2 576 cadres gardés, soit 10 Mio, pour 2 048 prévus. Le seuil n'est pas changé : le choix entre réduire et relever reste à faire.
- **`vi` et les grands fichiers.** Au-delà d'une certaine taille, `G` va sur une ligne vide après la dernière. Le fichier enregistré est juste.
- **Un script de `nsh` s'arrête après 1 024 pas.** Une boucle sans fin de commandes courtes finit donc seule.

## Non essayé

- sur PC : le volume plein, `protect` interrompu et la clé retirée pendant une écriture ou une tâche ;
- le banc `ram-test` à 64 et 128 Mio : le micrologiciel du banc utilisé ne démarre pas avec si peu de mémoire ;
- deux essais de NovaFS et le scénario P7 de `fichiers.py`, qui demandent macOS ;
- `RANDOM_DELAY` et `6~15` sous QEMU, vérifiés dans la comparaison avec cronie ;
- ARM, sans comptes ni fichiers sur la clé.
