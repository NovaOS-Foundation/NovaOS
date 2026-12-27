# Essais de la version 0.26.4

[English](essais-v0.26.4.en.md) · [Journal des versions](../../CHANGELOG.md) · [Invite de `nsh`](nsh-invite-v0.26.4.md) · [Essais de la 0.26.3](essais-v0.26.3.md)

État au 27 décembre 2026. **Cette version n'a pas été essayée sur PC.** Théo a accepté sa publication après les seuls essais sous QEMU. L'invite sera vérifiée sur le Dynabook et le MSI avec les clés de la 0.24.1 et de la 0.24.2.

## Essayé sous QEMU

x86_64. Les bancs du port série tournent avec des secteurs de 512 et de 4 096 octets.

| Partie | Résultat |
|---|---|
| Invite de départ à l'écran du PC : heure qui avance, dossier suivi, couleurs et gras relus point par point | réussi |
| `PROMPT` tapée au clavier sur deux lignes, invite plus longue qu'une ligne, `unset PROMPT` | réussi |
| Correction d'une commande et historique sous une invite sur deux lignes | réussi |
| Session complète à l'écran du PC, clavier interne puis clavier USB | réussi |
| Mémoire stable après quatre sessions de suite | réussi |
| Codes de l'invite et dates, dont codes inconnus, noms piégés et horloge illisible | réussi |
| Port série sans `PROMPT` : invite `nsh> ` inchangée ; avec `PROMPT` : couleurs et dossier | réussi |
| Un programme lancé par `nsh` demande une couleur | refusé |
| Guillemet ouvert : suite sur la ligne suivante, abandon par Ctrl+C puis Entrée | réussi |
| Essais existants de `nsh`, de ses scripts, de `vi` et des commandes | réussi |

`novaOS/tests/session_pc.py` et `novaOS/tests/invite.rs` rejouent les essais de l'invite.

Un contrôle échoue : le relevé de mémoire des premiers appels du noyau, dans `novaOS/tests/demarrage.py`. Il échoue de la même façon avec la 0.26.3. Les autres démarrages du banc réussissent.

## Non essayé

- cette version sur un PC réel ;
- une horloge de PC réglée sur l'heure locale ;
- ARM.
