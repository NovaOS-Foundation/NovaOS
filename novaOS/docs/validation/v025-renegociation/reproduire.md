# Recette contrôlée / Controlled reproduction

12 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Résultats / Results](resultats.json)

## Révisions / Revisions

| Dépôt / Repository | Base | Mesure / Measured |
|---|---|---|
| NovaOS | `8848a2666bce3294823adcdce8491fd4e1c7f920` | `20e9675d8c7a280d316ea837eddb4e9ab3c8d9c3` |
| NovaKernel | `664fb8ee108b780905a99d8bcbb3c2f364945758` | `85489a8933ca5cfac275fbc17e5eaae7636bb584` |
| NovaDrivers | `e032981af92942db9e5025da02def6293ef44282` | `502eb355bd705beff6cd2f15ecfe7626af1fe7e9` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | `49ce100194e023f55b8c1f25c69ec48801125ae6` |
| NovaOS · lecteurs / readers | `20e9675d8c7a280d316ea837eddb4e9ab3c8d9c3` | `ff95e5f2f2b1fa46836076da7ed8f8c9c50a0d72` |

| Agent · branche / branch | Contribution | Reprise locale / Local integration |
|---|---|---|
| NovaDrivers · `codex/v025-renego-renegociation-1212` | `520ae355c89a61ec6ab107b23d30bc09433ee7a5` | `502eb355bd705beff6cd2f15ecfe7626af1fe7e9` |
| NovaNet · `codex/v025-renego-service-1212` | `f9956f9993479367b30543fc8083c491e5035b98` | `49ce100194e023f55b8c1f25c69ec48801125ae6` |
| NovaOS · `codex/v025-renego-reception-1212` | `22ecc4bcc29207dd346e82a257be32bb5248c450` | `f59a36e8fc8cf34b19e0eb221a82cd3cee7ea040` |

Pour chaque paire, parent commun et arbres identiques à la reprise. La branche de chantier est `codex/ethernet-pcie-v025`. L'intégrateur a raccordé le courtier et le contrôle de cause TX dans NovaKernel (`629feb5ffc256f28b03d873e26d52c33a2b0e079`, puis révision mesurée), la station, le service, la construction et trois verrous dans NovaOS. NovaNet conserve la projection de 71 fichiers et l'ancre 07A. La décision `cec5392de0f4d9f8e2fce2cf439a0edfd13dcb88` est restée sur sa branche documentaire. Comparaison avec le lot [vitesses](../v025-vitesses/reproduire.md) mesuré à `23bcfd45949e8f838961c32e245f7acb9f067b7d`, relu à `0eed5586def7cca97c280102f3ff041c6b83e571`.

Each pair shares a parent and identical trees at integration. The coordinator wired the broker and stale TX cause check in NovaKernel, then connected station, service, build and three supplier pins in NovaOS. NovaNet retains its 71-file projection and 07A anchor. The independent decision branch is unchanged. The previous speeds run has separate measured and reader revisions above.

## Relecture hors ligne / Offline verification

`PREUVES` désigne l'archive privée vérifiée `OS-archives/v025-renego-1212`. `LAB` est le Python 3.12 du laboratoire qualifié. Depuis la racine NovaOS remise, sans démarrage ni écriture dans les preuves, vérifier le manifeste, les contrôles des 31 VM, les refus, la chronologie, les compteurs et les empreintes des fichiers. Les recettes et exécutables exacts sont conservés dans cette archive. Le rapport public ne contient aucune image QEMU.

Use the verified private evidence directory and pinned lab Python 3.12. Run from the delivered NovaOS root. The following commands replay the checks without booting a guest or modifying the evidence. Exact scripts and binaries stay in that archive. The repository holds no QEMU image.

```zsh
set -eu
set -o pipefail
: ${PREUVES:?} ${LAB:?}
D=novaOS/docs/validation/v025-renegociation
V=novaOS/tests/vtd_natif
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES" && shasum -a 256 -c MANIFESTE >/dev/null)
"$LAB" -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
"$LAB" -B "$PREUVES/lire-82574.py" "$PREUVES" | cmp - "$PREUVES/temoin82574/resultats.json"
for cible in q35 arm; do
  niveau=Ring3
  [[ "$cible" != arm ]] || niveau=EL0
  r="$PREUVES/renegociation-1/$cible"
  "$LAB" -B "$V/tester_renegociation.py" "$r/serie.log" "$niveau" | cmp - "$r/lecture/refus-renegociation.json"
done
```

| Produit / Product | SHA-256 |
|---|---|
| Q35 · noyau / kernel | `ad901e135ceb5e8ce02dc96bc1cc9721aaa4e59717bddd18756e4ac9278ff047` |
| Q35 · acteur / actor | `edba29722f6fd2c1ee44822a51c50abfc62c586376acdcb76220dc07031dc72a` |
| ArmVirt · noyau / kernel | `e1cbf836143b8aeabe8742993c964269e872dc463c21120cd0b8112508072225` |
| ArmVirt · acteur / actor | `7714bcc57d79c135c7085ac64b9fff63b10c6f48e14e253d098969955cc269a3` |

## Reconstruction / Rebuild

Employer les quatre points mesurés dans des dépôts Foundation propres, hors des travaux en cours. `LOT` nomme un espace neuf sous `OS-build/NovaOS`, `ARCHIVE` un répertoire neuf de preuves, `LIM` l'archive Limine et `PRECEDENT` les preuves `v025-vitesses-1212` vérifiées. `PREUVES` reste en lecture seule. La recette vérifie les outils fixés dans [outils.sha256](../v025-pcie-autonome/outils.sha256). Prévoir 23 Gio supplémentaires hors réserve permanente de 30 Gio. Construire hors ligne sans installer d'outil. Les répertoires, chemins de compilation et versions influencent les empreintes. Toute nouvelle construction exige sa propre identification.

Use clean Foundation checkouts of the four measured commits outside work in progress. Choose new build and evidence directories. Set LIM to the pinned Limine archive and PRECEDENT to verified prior evidence. Keep PREUVES read-only. Allow 23 GiB in addition to the 30 GiB reserve. Build offline with the pinned tools. Record each new build separately since paths and versions affect hashes.

```zsh
set -eu
set -o pipefail
umask 077
: ${LOT:?} ${PREUVES:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?} ${PRECEDENT:?}
export LOT PREUVES ARCHIVE LAB LIM PRECEDENT
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
mesure=20e9675d8c7a280d316ea837eddb4e9ab3c8d9c3
lecture=ff95e5f2f2b1fa46836076da7ed8f8c9c50a0d72
[[ $(git rev-parse HEAD) = "$mesure" && -z $(git status --porcelain) ]]
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
(cd "$PREUVES" && shasum -a 256 -c MANIFESTE >/dev/null)
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
cp "$PREUVES"/*.zsh "$PREUVES"/*.py "$PREUVES/lanceurs-82574.sha256" "$a/"
(cd "$a" && shasum -a 256 -c lanceurs-82574.sha256)
zsh "$a/construire.zsh" "$mesure" 1 renegociation
zsh "$a/hotes.zsh" 1
zsh "$a/filiations.zsh" 1
zsh "$a/isolement.zsh" 1
zsh "$a/communs.zsh" 1
zsh "$a/prive.zsh"
zsh "$a/invites.zsh" 1 renegociation
zsh "$a/relire.zsh" 1 renegociation lecture
controle
```

Avant chaque changement de profil, contrôler la fin des lecteurs, les montages, les dépendances des images et le retrait des copies inactives. Libérer les chemins temporaires sans écraser un profil. Le banc initial a isolé sous `$b/termine-N` les sorties propres à chaque essai N, dont `iso-cargo`, `iso-x86_64-unknown-none`, `iso-aarch64-unknown-none-softfloat`, les chemins QEMU `$Q`, `$b/OS-build/iso-arm` et `$b/auxiliaires` quand présents. Conserver `$S`, `$b/cargo` et `$b/products`. Chaque ligne de campagne ci-dessous suppose les chemins libérés. `memoire.zsh` reprend les trois premiers répertoires du profil 1, avec les mêmes empreintes.

Before switching profiles check readers, mounts, image dependencies and temporary firmware removal. Free temporary names without overwriting outputs. The run kept the above per-test outputs in separate termine-N directories and retained the common assembly, cargo and products. Each campaign below requires the relevant paths to be free. The memory check takes the three iso directories back from termine-1 with identical hashes.

```zsh
zsh "$a/construire.zsh" "$mesure" 2 net4
zsh "$a/invites.zsh" 2 net4
zsh "$a/relire.zsh" 2 net4 lecture
# Isoler les sorties du profil 2 / set profile 2 outputs aside
zsh "$a/construire.zsh" "$mesure" 3 vitesses
zsh "$a/invites.zsh" 3 vitesses
zsh "$a/relire.zsh" 3 vitesses lecture
# Isoler les sorties du profil 3 / set profile 3 outputs aside
zsh "$a/construire.zsh" "$mesure" 4 oem
zsh "$a/temoins-oem.zsh"
# Isoler les sorties du profil 4 / set profile 4 outputs aside
zsh "$a/memoire.zsh"
```

Pour les témoins 82574L, utiliser les sources du lecteur à la révision `lecture` dans un espace distinct et les produits mesurés conservés. Après vérification des consommateurs, préserver séparément l'assemblage mesuré, puis reconstruire uniquement l'assemblage des lecteurs à l'emplacement libéré. Ne pas réutiliser les points d'observation si les binaires changent. Confirmer l'implantation et soumettre tout écart avant exécution.

For 82574L use the reader revision in a separate checkout with the retained measured products. After checking users of the paths, retain the original assembly separately and only assemble the readers at the freed path. Revalidate observation sites if binaries change. Stop for review on any mismatch.

```zsh
controle
[[ ! -e "$S" && ! -L "$S" && ! -e "$Q" && ! -e "$b/auxiliaires" ]]
assemble "$lecture" "$S"
cp "$S/components/.novacoreutils.json" "$a/provenance-lecture.json"
zsh "$a/verifier-points.zsh"
zsh "$a/rejeu-82574.zsh"
"$py" -B "$a/comparer.py" "$PRECEDENT" "$a" >"$a/comparaisons.json" 2>"$a/comparaisons.log"
controle
```

<a id="reception"></a>
## Réception et incidents / Acceptance and incidents

| Portée / Scope | Résultat / Result |
|---|---|
| Darwin ARM64 et x86_64 Rosetta, par ISA / per ISA | Pilote / driver fixe 4, automatique 6, renégociation 10. NovaNet 3, formats 3. Validation 67 réussis / passed, 2 ignorés / skipped. DMAR privé 1 / private DMAR 1. |
| Registre et protections / Registry and protections | Balayage de 912 chemins / 912 paths. 9 + 5 tests, 257 fonctions / functions, 17 domaines / domains, 48 sélecteurs / selectors. 3 filiations / ancestry checks, 4 exclusions. 40 refus Dynabook, 30 MSI, veto GM107 conservé / retained. |
| Q35 et / and ArmVirt | Renégociation 2 × 2, fixe 2, vitesses 2. |
| Q35 OEM | 18 séries / runs. `trames incomplet cent proposition relecture retour fermeture perte-active perte-due` × TGP, ALX. |
| Q35 82574L | 5 séries / runs. `multi-msi multi-msix multi-reprise multi-neuf retard` (`retard` → `multi-piloteperdu`). 2 contrôles d'implantation et 10 de retrait / 2 layout and 10 release checks. |
| Total | 27 Q35 + 4 ArmVirt. 29 × 384 Mio / MiB, 2 × 4 Gio / GiB. |

Les deux tests hôtes ignorés demandent des pièces privées. `prive.zsh` utilise les entrées historiques autorisées pour vérifier DMAR et retrouver les 70 refus à l'octet près. Aucune nouvelle observation physique. La pile réservée de l'acteur passe de 64 à 256 Kio dans ce seul profil, pour l'Endpoint et les tampons. Le même noyau à 4 Gio contrôle le passage de la frontière 32 bits de taille mémoire. L'adressage haut, les plafonds de ressources et le démarrage générique n'ont pas changé. Les points 16, 32, 64 et 128 Gio, le menu complet, l'application UTM et la pression mémoire ne sont pas qualifiés ici.

The two skipped tests require private inputs. The separate private recipe checks historical DMAR data and reproduces all 70 denials byte for byte. There was no new physical observation. The lab actor's stack reservation grows from 64 to 256 KiB for the endpoint and buffers. Running the same kernel at 4 GiB checks the memory-size boundary only. No high-addressing, resource-limit or generic boot change warranted 16, 32, 64 or 128 GiB. Full boot menu, UTM application and memory pressure remain untested here.

- Le premier essai isolé de NovaNet omettait `killer-e2400/profil.rs`. La recette a été corrigée, les deux exécutions suivantes ont abouti. La branche de réception vérifie les événements dérivés des trames et du service. Les entrées artificielles initiales du lecteur n'entrent pas dans le résultat invité. Les trois tests de filiation provoquent intentionnellement des objets manquants dans des dépôts jetables. Une erreur de disponibilité de l'outil d'inspection des processus dans le bac restreint a été traitée via le contrôle autorisé.
- The initial isolated NovaNet checkout omitted `killer-e2400/profil.rs`. The corrected recipe passed on both following attempts. Early synthetic reader inputs are excluded from guest results. The three ancestry tests intentionally exercise missing objects in disposable repositories. Process inspection was repeated under the authorized control after the sandbox restricted it.
- `rust-objcopy` a signalé SIGABRT lors du retrait auxiliaire des symboles, bibliothèque `@rpath/libLLVM.dylib` introuvable. Conservation des ELF bruts, conversion Q35 explicite par `llvm-objcopy` et comparaison aux fichiers chargés. Aucun changement de configuration. Le contrôle final de disponibilité de `communs.zsh` a rencontré le verrou du banc après la construction. `reprise-communs.zsh` a vérifié les produits terminés et les entrées après libération. Aucune VM simultanée.
- Auxiliary symbol stripping by `rust-objcopy` reported SIGABRT due to missing `@rpath/libLLVM.dylib`. Raw ELF files were retained. Q35 files were explicitly converted with `llvm-objcopy` and compared with staged products. No configuration change. The post-build availability check in `communs.zsh` encountered the occupied lab lock. `reprise-communs.zsh` verified existing outputs and inputs after release. Guests ran serially.

### Produits / Products

Les 26 paires de `comparaisons.json` diffèrent dans au moins un segment chargé. L'ancien automatique sert de référence pour le nouveau profil et le témoin automatique. Fixe et OEM sont comparés à leurs homologues. Les exécutables d'acteur incorporés et les noyaux sont vérifiés séparément. Les entrées de trois noyaux changent (nouveau profil sur les deux ISA, automatique Arm). Les cinq produits génériques et de diagnostic avec leurs dérivés gardent leurs segments exécutables identiques et diffèrent en données en lecture seule. `modele.elf` diffère aussi en code. Arm et x86 ordinaires, diagnostics passifs et modèle isolé restent en compilation et analyse, sans réception invitée de ces binaires. Aucune attribution globale à LLVM.

Le pilote 82574L incorporé présente 15 octets différents dans le segment en lecture seule à `0x1008000`, répartis sur 13 numéros de ligne de `acteur.rs` et `port.rs`. Les lignes sources correspondantes sont identiques. Les quatre sites d'appel et les 237 et 69 octets contrôlés sont inchangés. Le profil de lecture distinct `irq82574-renegociation` vérifie les empreintes exactes. Les cinq canaris utilisent `virtio-blk-pci,addr=06.0,drive=interne` dans `banc.py`. Le nom de fichier `sata.raw` n'établit aucun parcours AHCI. Aucun nouveau témoin NVMe ou AHCI.

All 26 pairs in `comparaisons.json` differ within loadable segments. The earlier automatic profile is the baseline for both renegotiation and the automatic regression. Fixed and OEM profiles use their respective counterparts. Embedded actors and kernels are checked separately. Three kernel entry points changed (both new profiles and automatic Arm). The five generic and diagnostic products and their stripped copies have identical executable segments and changed read-only data. `modele.elf` also differs in code. Ordinary Arm and x86, passive diagnostics and the isolated model are build and analysis only. No general equivalence or blanket LLVM attribution.

The embedded 82574L driver has 15 changed read-only bytes at segment base `0x1008000`, covering 13 line locations in `acteur.rs` and `port.rs`. Matching source lines are identical. Four call sites and the checked 237- and 69-byte spans are unchanged. The separate `irq82574-renegociation` reader pins exact hashes. All five canaries use `virtio-blk-pci,addr=06.0,drive=interne` from `banc.py`. The filename `sata.raw` does not establish AHCI coverage. No new NVMe or AHCI witness was run.

### Conservation / Retention

Les contrôles ont vérifié avant et après chaque démarrage les bases PK, KEK, db, dbx et les initialisations Q35 autorisées, les originaux, le retrait des copies temporaires et la libération du verrou. L'archive privée conserve les entrées, ELF, lecteurs, traces, échecs et empreintes nécessaires à la réception. Réexaminer les produits après remplacement des preuves et vérification de leur reproductibilité. Avant retrait de la cible, 577 fichiers contrôlés, 933 liens examinés sans suivre les cibles, 337 QCOW, 41 images de travail et 268 762 configurations ou recettes de proximité examinées dans les limites du script. Aucun consommateur identifié. Les 4 363 112 Kio de la cible ont été retirés. Espace disponible relevé avant travaux, avant nettoyage et après nettoyage en Gio 289,91 / 278,64 / 282,66. OS-build revenu à 4 590 304 Kio. Les variations du disque partagé ne mesurent pas la seule occupation du travail.

Each boot checked PK, KEK, db, dbx and authorized Q35 initializations. Original stores were checked, temporary copies removed and the shared lock released. The private evidence includes inputs, binaries, readers, traces, failures and hashes. Reassess retained products when superseded and reproducibility is established. Before cleanup 577 evidence files were verified. The dependency check examined 933 links without following them, 337 QCOW files, 41 temporary images and 268,762 nearby configurations or recipes within script limits. It identified no consumer. The 4,363,112 KiB build target was removed. Free space in GiB before work, before cleanup and after cleanup was 289.91 / 278.64 / 282.66. OS-build returned to 4,590,304 KiB. Shared filesystem changes do not measure this task alone.

Les quatre dépôts conservent 9/5/5/3 branches locales, 8/4/4/2 arbres de travail et 1/1/1/0 références distantes hors HEAD en cache, dans l'ordre NovaOS, NovaKernel, NovaDrivers, NovaNet. Un chantier actif commun, décision documentaire indépendante, treize espaces d'agents terminés conservés faute de publication et de preuve d'ascendance. Les trois nouveaux arbres propres occupent ensemble 782 852 Kio. Réexaminer après décision d'intégration. Ancien OS préservé avec ses 67 branches et 11 arbres. Aucune consultation distante.

The four repositories retain 9/5/5/3 local branches, 8/4/4/2 worktrees and 1/1/1/0 cached remote references excluding HEAD, in NovaOS, NovaKernel, NovaDrivers, NovaNet order. One joint active project, one independent decision checkout and thirteen completed agent checkouts await publication and ancestry review. The three new clean checkouts total 782,852 KiB. Review after integration approval. Legacy OS retains 67 branches and 11 worktrees. No remote query.

Fenêtre commune commencée à 09 h 05 min 57 s, heure de Paris. Environ 45 minutes écoulées, contrôle final compris, sur 180. Les charges des agents se chevauchent (environ 11, 14 et 11 minutes). Aucun cumul avec le lot précédent.

Shared window started at 09:05:57 Paris time. About 45 elapsed minutes including final checks out of 180. Agents worked concurrently for roughly 11, 14 and 11 minutes. The previous run has separate accounting.
