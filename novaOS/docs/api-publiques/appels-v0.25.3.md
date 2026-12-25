# Aléa et restriction des appels dans le registre public

[English](appels-v0.25.3.en.md) · [Registre courant](registre.csv)

La MOA a décidé le 25 décembre 2026 d’inscrire ces deux appels au stade `design`. Ils sont publics, mais leur forme peut encore changer avant la v0.30.0.

| Appel | Fonction du registre | Droit demandé | Contrat |
|---|---|---|---|
| `RANDOM_FILL` (`0x1007d`) | `services.entropy` | aucun | [Aléa](../alea-v0.25.1.md) |
| `SYSCALL_FILTER` (`0x1007e`) | `process.restrict` | aucun, l’appel ne peut que restreindre | [Filtrage](../filtrage-v0.25.2.md) |

## Aléa ouvert à tous les programmes

La ligne `services.entropy` prévoyait un service IPC soumis au droit `crypto.random`. L’appel livré n’en demande aucun, par décision de la MOA. Refuser l’aléa à un programme le pousserait vers un générateur local plus faible.

Sans générateur matériel en état, l’appel répond `REFUSED` et n’écrit rien. L’implémentation reste `partial` : aucun appel ne publie l’état des sources.

## Restriction des appels

`process.restrict` est une fonction nouvelle. Une restriction est définitive, elle s’étend aux programmes lancés ensuite et aucun appel ne la lève.

## Portée des preuves

La qualification reste `not-run` : aucune campagne de qualification publique n’a eu lieu. Les refus des deux appels ont été essayés sous QEMU, sur x86_64 et AArch64, et jamais sur une machine physique.

Les instantanés du catalogue, dont `audit-cc4f800`, conservent la proposition d’origine. `process.restrict` est placée en fin de registre, car les fiches réseau citent des numéros de ligne figés.
