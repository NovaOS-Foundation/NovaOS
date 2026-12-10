# Rejouer le lot 4 / Replaying lot 4

[FR](README.md) · [EN](README.en.md) · [Outils / Tools](outils.sha256) · [Recette / Recipe](rejouer.zsh) · [Lecteur / Reader](preuves.py)

## Vérification sans démarrage / Review without booting

Depuis la racine de revue, vérifier les sommes et recalculer les soldes sur les résultats partageables. Les sommes locales ne sont pas signées. Seuls les journaux privés ou une nouvelle exécution permettent de contrôler les événements originaux.

From the review root, verify checksums and recompute balances on shareable results. Local hashes are unsigned. Checking original events requires the private journals or a fresh run.

```sh
D=novaOS/docs/validation/v025-net4
(cd "$D" && shasum -a 256 -c SHA256SUMS)
python3 -B "$D/bilan.py" "$D/resultats.json"
(cd "$D/../v025-net3" && shasum -a 256 -c SHA256SUMS)
(cd novaOS/docs/audit-architecture-030 && shasum -a 256 -c remise.sha256)
```

Dans le JSON, `pages` donne les pages libres avant, en charge et après. `tas` donne les paires avant/après de pages du tas, blocs vivants et octets occupés, puis le coût attendu des deux blocs conservés et la paire de pages libres. `contre` et `negatifs` comptent des altérations de copies refusées par les lecteurs réseau et BAIL. `serial` et `image` sont les SHA-256 de la trace privée et du support virtuel de cette exécution. Les chiffres du premier témoin BAIL sont indépendants du solde net4.

In JSON, `pages` records free pages before, under load and afterwards. `tas` lists before/after pairs for heap pages, live blocks and occupied bytes, then expected cost of both retained allocations and the free-page pair. `contre` and `negatifs` count rejected edits of copies in the network and BAIL readers. `serial` and `image` identify this run's private trace and virtual media by SHA-256. Earlier BAIL counts are separate.

Le lot 3 mesurait NovaOS `7cc8486bdf154082b4d52b957ef48a25220454aa` avec orchestration `cc27f877f2225554071d83df7829aab853067a22`. La remise française des 45 domaines conserve le SHA-256 `40e57256b7d752d3bd6e8bb1d83e1764f9490c64f800f48ee20838f295590ad7`. Son inventaire part de `5b9b4f38`, puis distingue `70d6012c`. Les preuves Ethernet ultérieures complètent uniquement les lignes indiquées.

Lot 3 measured NovaOS at the first revision above with host orchestration at the second. The French 45-domain handoff retains the listed digest. Its inventory starts at `5b9b4f38` and distinguishes `70d6012c`. Later Ethernet evidence supplements only the identified rows.

## Campagne privée / Private campaign

Réserver un identifiant neuf et 50 Gio disponibles au départ. Prévoir le cache Cargo hors ligne, Rust 1.99.1 et les cibles Darwin et bare metal des deux ISA. Utiliser uniquement le laboratoire déjà autorisé et les originaux inactifs identifiés par les recettes Q35 et ArmVirt GICv2. Fournir les neuf magasins locaux complets, les objets auxiliaires et les entrées privées du [lot 3](../v025-net3/reproduire.md). Respecter les emplacements du banc, le verrou partagé, les copies uniques et les contrôles de variables protégées à chaque démarrage. Aucun accès aux supports physiques. La recette s'arrête sur écart. Vérifier le retrait et les contrôles même en échec avant toute reprise. Ne jamais substituer un autre magasin.

Use a fresh ID with 50 GiB initially free, an offline Cargo cache, Rust 1.99.1 and Darwin and bare metal targets for both ISAs in the previously authorised lab only. Supply the inactive originals pinned by the Q35 and ArmVirt GICv2 recipes, nine complete local stores, auxiliary objects and [lot 3](../v025-net3/reproduire.md) private inputs. Keep the lab layout, shared lock, single copies and per-boot protected-variable checks. No physical media access. Stop on mismatch. Verify removal and checks even on failure before resuming. Never substitute another store.

| Variable exportée / Export | Valeur / Value |
|---|---|
| TOP | Parent physique de OS-build et OS-worktrees / physical project parent |
| ID | Nom neuf sous OS-build/NovaOS / fresh name |
| LAB | Python du banc virt-firmware / lab Python |
| LIM | Archive locale Limine 10.8.5 / local archive |
| OEM | Archives ACPI privées / private ACPI inventory |
| RAPPORTS | Rapports passifs archivés / archived passive reports |

```sh
D=novaOS/docs/validation/v025-net4
zsh "$D/rejouer.zsh"
Z="$TOP/OS-build/NovaOS/$ID/evidence"
"$LAB" -B "$D/preuves.py" "$Z" | cmp - "$Z/resultats.json"
python3 -B "$D/bilan.py" "$Z/resultats.json"
```

La recette assemble la révision mesurée, compile avec Cargo verrouillé hors ligne et rejoue les contrôles par profil. Le test de compilation des deux ISA avec `--net2` est obligatoire même si `--net4` passe. Pour 4 Gio, reprendre les binaires de 384 Mio, y compris le fichier de dépendances contrôlant GICv2. Le script regroupe les commandes exécutées en phases séparées lors de la qualification. Son orchestration complète en un appel n'a pas été rejouée. Les traces, minutages et empreintes des supports peuvent varier. Comparer les invariants et les entrées plutôt que figer les durées. Archiver les preuves minimales vérifiées hors des temporaires avant leur nettoyage contrôlé. Maintenir 30 Gio libres.

The recipe assembles the measured revision, builds with locked offline Cargo and replays checks per profile. Both ISA builds with `--net2` are mandatory even when `--net4` passes. The 4 GiB run reuses the 384 MiB binaries and GICv2 dependency record. The script consolidates commands run in separate stages during qualification. The complete single invocation was not rerun. Trace, timing and media hashes may vary. Compare invariants and inputs. Preserve verified minimal evidence outside temporary directories before controlled cleanup. Keep 30 GiB free.

## Écarts conservés / Preserved counterexamples

| Révision / Revision | Constat et correction / Finding and fix |
|---|---|
| NovaKernel `86d8e868` dans NovaOS `52d29e4d` | E0382 x86_64. Le banc lisait les identifiants après déplacement des objets enfants. `62e88744` les conserve avant déplacement. / The probe used moved child values. Save IDs before moving. |
| NovaOS `fe7eecf0` Q35 | Sortie pilote 255 au test de pression. Le port fictif introduit dans `52d29e4d` changeait l'identité de démarrage exigée. `94d33d3c` garde le refus en régression et distingue le port par son numéro. / Driver exit 255. Wrong boot identity is now a required refusal. Use port number to distinguish the pressure case. |
| NovaOS `94d33d3c` Q35 | Arrêt invité normal mais refus du lecteur introduit dans `52d29e4d` exigeant les mêmes pages libres après fermeture normale. Deux pages manquaient au premier cycle. Cette trace ne mesure pas le tas. Sur le rejeu instrumenté `e0d35106`, le tas prend deux pages sans bloc vivant supplémentaire. NovaKernel `09686ab5` et le lecteur exigent désormais le solde complet et `ce2e6f1b` contrôle aussi les intervalles entre baux. / Normal guest stop, reader rejected a two-page drop. No heap breakdown in that trace. The instrumented replay shows two heap pages with no new live block. Check both balances and continuity. |
| NovaOS `ce2e6f1b` | Six démarrages net4 et net3 réussis, puis E0425 x86_64 en reconstruisant net2 seul. Depuis NovaKernel `86d8e868`, une branche conditionnelle à l'exécution référençait `verifier_retenu` absent de ce profil. `9cc9c692` réserve la séquence à la compilation du profil net4. Nouveau verrou et huit démarrages à `199cbd43`. / Six net4 and net3 boots passed, then net2 alone failed to build. A runtime branch referenced a missing helper. Compile the forced-stop sequence only for net4. Updated lock and eight fresh boots. |

Le banc avertit aussi que le retrait facultatif des symboles par rust-objcopy échoue faute de bibliothèque LLVM chargeable. Le conditionnement Q35 vérifie séparément le noyau avec llvm-objcopy. Aucun outil global modifié. Les sommes identifient les binaires effectivement utilisés. Les neuf séries historiques « direct » attendent une sortie pilote 0. Le lecteur plus récent attend 8 pour net2. Leur refus par les lecteurs des lots 3 et 4 est conservé. Relire le format direct à `3be0fee9` et net2 historique à `70d6012c`. Les 30 traces du lot 3 concordent dans leur format respectif. Les 21 compatibles concordent également avec le lecteur courant.

Optional stripping with rust-objcopy warns about a missing loadable LLVM library. Q35 packaging uses llvm-objcopy separately. No global tool changes. Digests identify the binaries actually used. Nine historical direct runs expect driver exit 0. Newer readers expect 8 for net2 and reject that earlier format. Keep those refusals. Use `3be0fee9` for direct and `70d6012c` for historical net2. All 30 lot 3 traces agree under their respective formats, including 21 also accepted unchanged by the current reader.
