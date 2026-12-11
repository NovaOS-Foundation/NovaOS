# Provenance · 10–11 décembre 2026 / 10–11 December 2026

[FR](README.md) · [EN](README.en.md) · [Recette / Recipe](reproduire.md)

## Préparation · Preflight

Objets provisoires locaux. L’archive privée conserve les en-têtes Git, les différences et les résultats de reconstruction des arbres depuis leurs parents. Les cinq lignes ci-dessous sont exclues des décomptes de la révision mesurée.

Local provisional objects. The private evidence includes Git commit data, patches and tree reconstruction checks against each parent. These five rows are excluded from measured revision counts.

| Étape / Step | NovaOS | NovaKernel | Portée / Scope |
|---|---|---|---|
| 1 | `f24cca8e49fd5f9165e8f8b96a246b88d9960247` | `13c34031363a02d09f8afadc9aa2b5ca245e4325` | Construction seule / Build only |
| 2 | `4c22f541691e0dcd9c035afc58c117e17ac2f3e8` | `05761237c19158e9f503c3a7a996a45502e0c8ea` | NET4 Q35 + Arm |
| 3 | `cb77535066a24f08b2a24a4593a63ef8e8e79498` | `98830dbbb7a6340b22e04e2a90a22751debd6ab3` | NET3 Q35, échec / failure g16 |
| 4 | `192d88e3c21d5878272a77a94074d9c255dc0962` | `16ae6496714b300887a2c272630cd08d2c640a8d` | NET3 Q35 + Arm |
| 5 | `b66ecb3693eea7b13f4f17d744a292f086a4bd3a` | `5b70d31599a33df3b31884b10bcf1faf6ff00529` | NET4 Q35 + Arm |

## Candidat · Candidate

Les pointes techniques et le reçu sont inscrits dans [les résultats](resultats.json). `LANCEMENT` fixe le lanceur, `TEMOINS` les lecteurs des voisins et `PAIRE` le passage apparié. Les profils NET4, NET3, grand et paire utilisent chacun deux VM successives. Les deux tailles initiales avaient des noyaux différents. Conserver cette différence et exiger la paire binaire en plus. La première relecture globale de la paire a précédé la fin des contre-épreuves, d’où un refus sur `contre`. Relecture complète après sortie du lanceur, sans modifier les traces ni les seuils. Les exécutions privées conservent les entrées, sorties série, rejets, contrôles firmware, lectures de stockage et captures du 82574L. Les journaux ne sont pas publiés.

[Results](resultats.json) identify measured commits and the receipt. `LANCEMENT` pins the launcher, `TEMOINS` the neighbor readers and `PAIRE` the paired run. Each of NET4, NET3, grand and paire uses two sequential VMs. The first two memory sizes had different kernels. Keep that difference and require an additional binary pair. The initial combined read of the pair began before negative testing ended and failed at `contre`. A full read followed launcher exit with unchanged traces and thresholds. Private evidence covers inputs, serial output, failures, firmware checks, storage reads and 82574L captures. Logs remain private.

| Contrôles / Checks | Démarrages / Boots | Copies retirées / Copies removed |
|---|---:|---:|
| Préparation / Preflight | 7 | 7 |
| TGP et ALX / TGP and ALX | 8 | 8 |
| 82574L | 12 | 1 |
| NVMe + AHCI | 16 | 2 |
| Total | 43 | 18 |

Les contrôles couvrent l’échec du préessai 3, les bases PK/KEK/db/dbx, les empreintes des originaux inactifs, le retrait et la libération du verrou. Aucun démarrage simultané. Les recettes et captures concernent uniquement le laboratoire.

Checks cover the preflight 3 failure, PK/KEK/db/dbx, inactive original hashes, cleanup and lock release. No concurrent boots. Recipes and captures apply only to the lab.
