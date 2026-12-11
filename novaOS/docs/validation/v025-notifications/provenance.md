# Provenance · 11 décembre 2026 / 11 December 2026

[FR](README.md) · [EN](README.en.md) · [Recette / Recipe](reproduire.md)

## Précontrôles / Preflights

Objets provisoires locaux. L’archive privée conserve les en-têtes Git, les différences et la vérification des six arbres reconstruits depuis leurs parents. Les résultats retenus dans les deux rapports viennent uniquement des campagnes suivantes sur les commits de branche.

Local provisional objects. The private archive holds Git commit data, patches and checks of all six reconstructed trees against their parents. Both reports count only the subsequent campaigns at the branch revisions.

| Étape / Step | NovaOS | NovaKernel | Portée / Scope |
|---|---|---|---|
| 1 | `2874bcb6ebe36620955bac97c16250cc2d5e0ee8` | `941d782e9433133126dae2047c626630d32e6b0c` | Échec de compilation avant VM / Build failed before boot |
| 2 | `da62e17923683898cb8546c5aac42f73106adf3b` | `575eb76d15b36b6dc836e6f0e67a52efbd7b6a54` | NET4, Q35 et ArmVirt, 384 Mio / MiB |
| 3 | `2e43caf76ee4687f8b7cec775c9fd6ef69ad85df` | `b05b1af8f442b20fcc801619f4d91a1f5d927d1e` | NET3, Q35 et ArmVirt, 384 Mio / MiB |

## Écarts et corrections

1. Au précontrôle 1, le parent ne voyait pas le champ interne de livraison et l’emprunt mutable du bail couvrait aussi la consultation du domaine (E0616, E0502 et E0499). Visibilité limitée au parent et emprunts séparés. Régression par construction des deux profils sur les deux ISA. L’appel PORTAL vide les réveils de l’IPC sous exclusion et vérifie le changement d’état du fil concerné.
2. Le précontrôle 2 journalisait les retours RX au numéro de dialogue TX. Les échanges sans réponse décalent ces indices. La version suivante utilise le rang de chaque sens pour le rapprochement des cases 255/256/257. Le lecteur rejette une ancienne position RX. Les résultats de cette étape ne sont pas repris pour prouver les rangs de la campagne finale.
3. Sur les traces du précontrôle 3, la première mutation générique de `intx=masque` touchait une ligne BAIL historique. Le lecteur NTF ne vérifiait donc pas la mutation voulue. Le ciblage exige désormais une ligne NTF et la cause ALX. Les 20 contre-épreuves ont été relues sur les deux originaux inchangés. Le noyau final a le même arbre que le précontrôle 3 et l’acteur est identique. Les premières occurrences de ces problèmes se limitent aux objets ou brouillons de ce mandat. Aucun premier commit fautif sur la branche antérieure n’est établi.
4. L’avertissement historique de suppression des symboles par rust-objcopy reste présent (SIGABRT, libLLVM.dylib introuvable par dyld). Les constructions Cargo ont abouti et les empreintes des fichiers réellement démarrés sont contrôlées. Ni réparation de l’outillage ni identité générale des reconstructions revendiquée. Les messages git cat-file sur objet absent sont attendus par les essais négatifs de chaîne des verrous.

## Differences and corrections

1. Preflight 1 exposed a field inaccessible to the parent module and overlapping borrows of the lease and domain (E0616, E0502 and E0499). Parent-only visibility and distinct borrow scopes fixed the build. Both profiles build for both ISAs in the recipe. PORTAL flushes IPC wakeups under exclusion and checks the thread transition.
2. Preflight 2 logged RX events by TX dialogue number. Unanswered requests shift these ranks. The next revision logs by direction to correlate slots 255/256/257. The reader rejects a stale RX position. No preflight 2 rank evidence is carried over to the final campaign.
3. On preflight 3 traces the first generic `intx=masque` mutation altered a historical BAIL line outside the NTF reader. Mutations now require an NTF line and the ALX cause for this check. All 20 counterchecks were rerun on each unchanged original. The final kernel tree and actor match preflight 3. The first occurrences were provisional objects or drafts in this mandate. No earlier faulty branch commit was established.
4. The historical rust-objcopy stripping warning remains (SIGABRT, dyld cannot find libLLVM.dylib). Cargo builds succeeded and the binaries actually booted were checked by hash. No toolchain change or general rebuild identity is claimed. Missing Git objects are expected in the negative successor chain tests.
