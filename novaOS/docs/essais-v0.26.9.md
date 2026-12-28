# Essais de la version 0.26.9

[English](essais-v0.26.9.en.md) · [Journal des versions](../../CHANGELOG.md) · [Connexion renforcée](connexion-v0.26.9.md) · [Essais de la 0.26.8](essais-v0.26.8.md)

État au 28 décembre 2026.

## Essayé sur PC

Image d'essai n° 4, celle de cette version, le 28 décembre 2026. **Essai concluant** pour Théo, sur le Dynabook puis sur le MSI avec la même clé USB.

- Dynabook : connexion renforcée, avec les corrections ci-dessous.
- MSI : connexion des deux comptes créés sur le Dynabook, `theo` avec la YubiKey et `lea` avec les codes à 6 chiffres.
- Remarque de Théo : de petites lenteurs à la lecture de la YubiKey et des codes. Durées non mesurées sur PC. NovaOS écrit le registre des comptes sur la clé USB avant d'ouvrir la session, et le relit en entier.
- Deux YubiKey branchées ensemble : pas essayé, les ports sont trop proches.

Image d'essai n° 1, Dynabook, le même jour : **deux méthodes sur trois à corriger**.

- YubiKey 5 NFC, FIDO2 : inscription et connexion réussies, puis la clé n'a plus été reconnue à une connexion suivante, après la création d'un second compte. Le PC redémarré, la même clé a de nouveau ouvert le compte. Cause non établie.
- Codes à 6 chiffres : une dizaine de tentatives avant de réussir. NovaOS exigeait deux codes qui se suivent exactement, et refusait le second dès qu'un code avait passé entre les deux.
- Carte à puce PIV de la YubiKey : essai réussi.

Corrigé avant l'image n° 4 : un seul code suffit, et NovaOS cherche de nouveau la clé à chaque connexion.

## Essayé sous QEMU

x86_64, image de clé complète, écran relu signe par signe. Les clés de sécurité sont simulées, clavier et carte à puce compris.

| Partie | Résultat |
|---|---|
| FIDO2 : ajout, connexion, seconde clé, retrait | réussi |
| Clé retirée pendant la session : écran verrouillé, puis rouvert avec le mot de passe et la clé | réussi |
| Clé perdue : code de secours, puis libération par un administrateur | réussi |
| Fausses clés : signature fausse, compteur en arrière, trames fausses, clé muette | refusé |
| Clavier d'une clé de sécurité | jamais ouvert |
| TOTP : QR code relu par un décodeur, code juste, faux et déjà servi | réussi |
| TOTP : heure du PC changée, téléphone perdu | réussi |
| PIV : clé neuve préparée, code PIN et code de déblocage d'usine remplacés | réussi |
| PIV : code PIN faux, carte bloquée, code de secours | réussi |
| PIV : carte déjà administrée, secret nul | refusé |
| Clé USB de démarrage ouverte seule ; deux clés au démarrage : aucune ouverte sans accord | réussi |
| Méthode exigée à la création et après coup, passage d'une méthode à une autre | réussi |
| Secrets et codes PIN absents du port série et de la clé USB | réussi |
| Comptes, fichiers, chiffrement, tâches et session à l'écran | réussi |

`novaOS/tests/fido_pc.py`, `totp_pc.py` et `piv_pc.py` rejouent les lignes sur la connexion.

## Non essayé

- sur PC : deux clés de sécurité branchées ensemble, et les fausses clés ;
- une clé de sécurité d'une autre marque que Yubico ;
- une carte à puce qui demande plus de temps que prévu pour fabriquer sa clé ;
- les bancs du port série, non rejoués pour cette version ;
- ARM, sans comptes ni clé de sécurité.
