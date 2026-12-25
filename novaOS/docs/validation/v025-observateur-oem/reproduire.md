# Recette de réception · Acceptance recipe

12 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [JSON](resultats.json)

## Révisions · Revisions

| Dépôt / Repository | Base | Produit qualifié / Tested product |
|---|---|---|
| NovaOS | `cb407e395467f86b6f9ce164a72c0cb58e7ba980` | `21443698556778b8805226a1acd4763e6f636de7` |
| NovaKernel | `70274da658523e82e1bc1bd2e4d3d20782985655` | `4efb8463ea67d2aa363840ee2202a8664c144d96` |
| NovaDrivers | `da31bbafbe14391ada6b1535e6b58ec424b2bd8f` | `3ccb5f0c3de6202dc599861cb7264b2215062b93` |
| NovaNet | `ebe41e8d218c8ae55eb164e582340d5e70cf8ad3` | `f821372f76c44f89a065c9a6647e17bbfa3eb38b` |

- Agents. NovaKernel IRQ `9e2fa206ce79933d5583e361c4903a878ede3674`. NovaOS repos / idle `9adb43cf1266b135bcafa36d397e18fc4dda11ef`. NovaOS pair / peer `e74e9d7f027712bfdbfe83c4711df0fc4ff2e9e6` → `8f8d3f4e51f67c75c78aebdefc7ee794a00c6e2f` → `2179ad9843b0ae5c3edd1a7fc1ce17103fe50469`.
- C1. NovaOS `f759df8596a7ce7df3003ecf2eb555dd021314cc`, NovaDrivers `fe33e1967ed57e481573dd837e19ccf969d67f86`. Même noyau et NovaNet que C2 / same kernel source and NovaNet as C2. Première série incomplète / incomplete first run `obs-absent-tgp`, SHA-256 `aacc45387af252e69dcfc866b5be8155ae9f96df75c49f2d589c046a9b6ad791`.
- C2. Mesure / measurement `21443698`. Lecteurs 82574L uniquement / readers only `d67180806d4a87f6b340142b158d153e073e5ff0`. Remise / report revision via `git log -1 --format=%H -- novaOS/docs/validation/v025-observateur-oem`. Aucun changement de produit après mesure / measured products unchanged.
- OEM observé / observed OEM. Acteur / actor `ce134ba7486ef15b33ba9db8b92fef0028fa8ea9f45d8739ca92b9b439172c00`. Noyau brut / raw kernel `af124b5a2a999c282cee6565469198cc8dffee06aba04a836581561f446b907f`. ELF chargé / boot ELF `b948e86d4e71c1f155a797cffa2e122cbb1e337992b358502bc9cebd4cca6245`.
- Registre ABI / ABI registry. 917 chemins / paths, 257 fonctions / functions, 17 domaines / domains, 48 sélecteurs / selectors, 9 + 5 tests. Trois verrous fournisseurs actualisés sur neuf / three updated locks out of nine. Contrôle de filiation / successor checks `chaine-1.log`, 3 tests. Le faux changement rejeté appartient à la contre-épreuve / the deliberately altered input is a negative test.

## Relecture hors ligne · Offline verification

Depuis cette remise NovaOS Foundation, sur le banc Darwin d'origine. Les archives privées se trouvent dans le répertoire frère `OS-archives`. Les scripts exécutés ci-dessous proviennent du dépôt. Les versions et outils sont fixés par [le manifeste des outils](../v025-pcie-autonome/outils.sha256). Utiliser Python sans optimisation. Garder les anciennes archives et leurs lecteurs à leurs révisions.

From this Foundation checkout on the original Darwin host. Private evidence lives under the sibling `OS-archives` directory. The commands below run repository code with assertions enabled. Keep earlier archives and their readers at their original revisions.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
t=$(cd ../../.. && pwd -P)
d=novaOS/docs/validation/v025-observateur-oem
A=$t/OS-archives/v025-observateur-1212
a=$t/OS-archives/v025-observateur-suite-1212
py=/opt/homebrew/bin/python3
(cd "$A"
 echo '5a3f7a7f5c90c4953d6eb4bc8b54fd19b2e1bd83ae4bbd61e57b3ed18da604f6  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
(cd "$a"
 echo 'e4b5398421c1743c343c8916a3f72ce3c110c4eb96265dc0d0b3f75ff1b231da  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/locks-1"
"$py" -B "$d/points_82574.py" "$a" | cmp - "$a/points-82574.json"
"$py" -B "$d/test_verifier.py" "$a"
"$py" -B "$d/verifier.py" "$a" "$A" | cmp - "$d/resultats.json"
```

Le bilan final ajoute deux champs par cycle (`irq_au_dd`, `icr`) au bilan intermédiaire `relecture.json`. Les seules sources acceptées pour ces champs sont la ligne DD de la bonne incarnation et sa confrontation à `temoin82574/msi.json`. Le lecteur rejette le remplacement par le compteur du jalon actif. SHA-256 de `resultats.json`, `57a8fc8e59472145f6fc9f9cc33747f8e703781ba0451ea289e3a5c6aa4fe230`.

The only differences from the intermediate `relecture.json` are the per-cycle `irq_au_dd` and `icr` fields. The reader matches the DD line within each incarnation against `temoin82574/msi.json` and rejects substitution of the active milestone count. Six aggregate tests passed.

## Produits et exécution · Products and execution

| Série C2 / C2 run | Démarrages / Boots | Critère contrôlé / Check |
|---|---:|---|
| `observe-1` | 20 Q35 | 10 cas × 2 familles, volume variable / variable workload |
| `autonome-2` | 8 Q35 | [RX libre](../v025-rx-libre/README.md), 513/514, interruptions IPC TX et RX, dette / both IPC interruptions and debt |
| `novanet-3` | 10 Q35 | [NovaNet](../v025-novanet-oem/README.md), 10/100/1 000, 26 TX et 20 RX, reprise et perte avec dette / renewal and debt |
| `net4-4`, `renegociation-5` | 2 Q35 + 2 ArmVirt/GICv2 | NET4 et [NET4SVC1](../v025-renegociation/README.md), 9 cycles par démarrage / per boot, profils distincts / separate profiles |
| `fixe-6` | 4 Q35 | `trames` 2/2 rendu / released, `tx-tardif` TX 2/1/1 RX 1/1/1 retenu / retained |
| `hybride/nvme`, `hybride/ahci` | 2 Q35 | [Voisin autonome](../v025-voisin-autonome/README.md), 3 × 512 octets par contrôleur émulé / bytes per emulated controller, 2 rendus réseau / network releases |
| `temoin82574` | 5 Q35 | MSI, MSI-X, `multi-reprise`, `multi-neuf`, `retard` |

**FR.** 53 démarrages du candidat corrigé à 384 Mio, dont 51 Q35 et 2 ArmVirt. Les 13 démarrages C1 (12 complets) restent séparés. Les 7 images C1 préparées sans démarrage ne sont pas comptées. Deux modes d’exécution sur le même Mac, Darwin ARM64 et x86_64 sous Rosetta, 113 tests chacun. Contrôles agents séparés et partiellement recouvrants par ISA, 59 tests de réservation et 14 refus de compilation, 25 de fin, suites pair 10 + 8 + 5. Les 6 combinaisons incompatibles de l'observateur ont échoué à la construction comme prévu (Arm, Live, photo, VT-d natif, hybride et NET4). Le contrôle statique couvre 24 fonctions et le module de fin, avec 9 mutations refusées. Sa portée est directe. La relecture des 20 séries refuse 4 672 altérations, dont 1 112 d'attribution, 628 de fin, 282 de contenu, 1 776 d'ordre, 94 de retrait et 780 de soldes.

**EN.** The corrected product ran 53 boots at 384 MiB, 51 Q35 and 2 ArmVirt. C1 ran 13 separate boots, 12 complete. Seven staged C1 images never booted. The same Mac ran 113 tests per ISA on Darwin ARM64 and x86_64 under Rosetta. Partly overlapping agent checks per ISA covered 59 reservation tests, 14 compile refusals, 25 end checks and 10 + 8 + 5 peer cases. All six incompatible builds failed as intended (Arm, Live, photo, native VT-d, hybrid, NET4). The static separation check covers direct references in 24 functions and the termination module with nine rejected mutations. The 20 series reject 4,672 changes in attribution, completion, content, ordering, withdrawal and settlement.

**FR.** Les témoins 4 à 128 Gio, le menu complet, les variantes de panne hybrides et les campagnes physiques n'ont pas été rejoués. La géométrie, le quota d'un encours par sens, le menu et l'allocation par lot restent inchangés. Le point 384 Mio exerce le petit profil et les retours de cases. Aucun résultat de capacité maximale, de SMP général ou de réception sur PC. Pour l'hybride, l'acteur épinglé reste celui de `f81e2080ec302504aa7c81ccf00f80c838494735` (SHA-256 `61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497`). Le contrôle QMP associe le bon nœud aux lectures avant, pendant et après la borne de retrait. Les baux réseau et stockage restent distincts. Les canaris `sata.raw` montés sur VirtIO-blk ne qualifient pas AHCI.

**EN.** Larger memory points (4–128 GiB), the full menu, hybrid fault matrix and physical campaigns were omitted. The ring geometry, one outstanding operation per direction, menu and per-lease resource allocation are unchanged. The small profile covers slot reuse. No capacity, general SMP or physical qualification follows. The hybrid runs keep the pinned actor above. QMP identifies the node for reads before, during and after the withdrawal boundary. Storage and network leases remain distinct. A `sata.raw` canary attached via VirtIO-blk cannot qualify AHCI.

## 82574L

**FR.** Sélection explicite `NOVA_PROFIL_RETRAIT_Q35=irq82574-observation` et `NOVA_MESURE_MSI=1`. Le refus initial de `irq82574-renegociation` demeure dans `implantations-irq-final`. Le contrôle préalable a relu les traces de `23c82150309614760671b023f932e6b7d4e52f2e` avec leur sélection et rejeté les profils croisés, les pièces étrangères et un reçu altéré. `lancer.py` vérifie la provenance et le confinement AF_UNIX. Après cinq démarrages, l'auxiliaire `lire-82574.py` réimposait l'ancien profil. Échec conservé dans `refus-lecteur`. [Le lecteur corrigé](lire_observation.py) exige la sélection explicite et a relu les mêmes fichiers. Aucune VM supplémentaire.

**EN.** The private profile and measurement flag above are both mandatory. The initial rejection of the new binary under the old selection stands. Preflight replayed the historical product using its original selection and rejected crossed profiles, foreign inputs and a modified receipt. The launcher checks provenance and local AF_UNIX isolation. An auxiliary reader forced the former selection after all five boots. Its rejection is preserved. The corrected offline reader processed the same five traces with explicit selection and no further boots.

| Pièce / Item | SHA-256 |
|---|---|
| Reçu de construction / Build receipt | `76260091df8c63098843523b46c23bd9e0ab49916c907986f73f81b498595ecb` |
| Pilote précédent / Previous actor | `8f8333da59ddc493f79b73bfff907b7790a2d02cdec305b20074a4ffe85ab692` |
| Pilote testé / Measured actor | `ed49a68891716faeaa46d1760b66e423d5895b64c55945b7deaee27483f1fdc7` |
| Fermeture / Closure `[0x1001662,0x100174f)`, 237 octets / bytes | `83fc3527b6abcbbe9f3783aa7c640a24873c20a388a967eeae3104e0ffe4b814` |
| Noyau brut / Raw kernel | `c22ea17129763e6a8e0eed3023038060707dfdc0436a43de5a44bbb61557d772` |
| Noyau chargé / Loaded kernel | `061d4490e7c87e02850573a24ae34f67980aa19af87ce12a887f8de5a287d8d0` |

[Le contrôle des points](points_82574.py) retrouve dans chaque noyau brut et dépouillé une seule occurrence du bon acteur dans un segment R et les mêmes PT_LOAD pour ces deux formes. Les adresses de `nova_start`, des quatre jalons `nova_vtd_*`, de `NOVA_VTD_ETAPE`, du compteur IRQ et de `Port::fermer` concordent entre révisions. `NOVA6A_JOURNAL` est absent. Le lecteur rapproche les tables, les préfixes des traces, le SID 56, index 6, vecteur 86, destination 0 et le voisin 64/5/81. Les origines des deux cycles restent distinctes.

The site check finds one exact embedded actor in a read-only segment per kernel, identical load segments before and after stripping each build, and the same eight symbol addresses between builds. The reader correlates tables and trace prefixes with source, route, vector and neighbour above for each separate incarnation. The binary comparison and serialized instruction observations are in `delta-82574.json` and `points-82574.json`.

**Offsets hexadécimaux depuis 0x1000000 / Hex offsets from 0x1000000**

| Point | Interprétation et contrôle / Interpretation and check |
|---|---|
| `005c,1fae → 1571` | RECEIVE 10025, attente / wait `15d2→15d4` à RSP, ancien / stale `173e→1740` à RSP+128. 184 octets / bytes, délais / timeouts 2500 et 1, bit de progression puis ancien titre refusé / progress bit then stale root rejected |
| `0a31,1d0c → 1662` | PORTAL 10040, opération 4, 128 octets / bytes. Appel / first `1699→169b`, rappel / repeat `16cc→16ce`. Réussite puis refus 10 / success then refusal 10 |
| `1644,167e` | Indirections via `9980,9970` vers / to `7760,79a0`. Contrôle du mot de configuration à / configuration word at `0x401020`, racine / root at `0x401058` |
| `0862,1b9b → 1d1a`, `1bb8 → 1d16` | Appels et branche de faute UD2 / direct calls and UD2 fault branch. Le scénario `retard` vérifie le PC de faute réel / actual fault PC checked in `retard` |

**FR.** Les 11 142 octets exécutables différents se répartissent ainsi, bornes hautes exclues. Dans `0000–1500`, `1770–1c20` et `1d1a–3f00`, les 62, 18 et 88 octets changés appartiennent aux déplacements de 47, 17 et 77 appels directs. Les 141 destinations restent décodables (111 déplacements de −2, 23 de +219, 7 de +221). L'appel d'entrée va de `4d71` à `4d6f`. Les plages `1500–1770`, `1c20–1d1a` et `6c65–79e5` sont identiques. Dans `3f00–6c65`, 10 974 différences, dont des fenêtres uniques de 32 octets retrouvées à −2, +219, +221 et −2 188. Ces fenêtres peuvent se recouvrir. L'effet complet des corps déplacés et de 90 autres octets R du pilote reste indéterminé. Les points du lecteur sont attribuables sur ce produit directement exercé.

**EN.** Of 11,142 differing executable bytes, 62, 18 and 88 belong to 47, 17 and 77 direct call displacements in the first three ranges listed above. All 141 targets still decode. The three unchanged ranges include the closure and measurement sites. The remaining 10,974 differences in `3f00–6c65` include shifted, possibly overlapping 32-byte matches. Full effects of the moved code and 90 read-only data differences remain unknown. Qualification is limited to the exact exercised product.

| Par cycle / Per cycle | Annonces / Notices | Rappels / Retriggers | Remappages / Remaps | IRQ actif / active | IRQ RECEIVE | IRQ DD | IRQ appel, gel, retour, sortie / call, freeze, return, exit |
|---|---:|---:|---:|---:|---:|---:|---:|
| MSI × 2 | 1 | 1 | 2 | 2 | 2 | 2 | 2 |
| MSI-X × 2 | 2 | 2 | 4 | 2 | 2 | 4 | 4 |

Écarts au compteur d'admission / deltas from admission. Un avis et un solde par échange / one notification and one settlement per exchange. Les quatre doubles parcours rendent huit cadres par bail. `retard` purge l'avis après faute Ring 3, conserve les huit cadres et laisse zéro solde. The four two-cycle runs return eight frames per lease. The fault run purges the notification and retains eight frames with no settlement. 80 mutations refusées / rejected. Aucun transfert au [cas historique 3/4](../v025-tardif/README.md) / no inference about the historical 3/4 case.

## Reproduction du banc · Lab reproduction

**FR.** Employer des sorties neuves et les scripts privés vérifiés par `MANIFESTE`. Garder les archives en lecture seule. Définir `ARCHIVE` sur le nouveau répertoire privé, `LOT` sur le nom de construction correspondant et `LAB`, `LIM` sur les outils locaux épinglés par [env.zsh](../v025-anneaux-invites/env.zsh). Chaque révision doit être propre dans une arborescence Foundation dédiée. Le SHA mesuré est celui de C2. Les sorties de compilation appartiennent uniquement à `OS-build/NovaOS/$LOT`. Reproduire aux chemins initiaux libres pour comparer les empreintes. En cas d'écart, conserver le produit comme nouveau et arrêter la sélection épinglée.

**EN.** Use fresh outputs and the verified private scripts, keeping the evidence read-only. Point `ARCHIVE` to the fresh private output, `LOT` to the corresponding build name, and `LAB` and `LIM` to the pinned local tools. Use a clean Foundation checkout per revision. Build only under `OS-build/NovaOS/$LOT`. Original paths must be free to compare exact hashes. A mismatch requires a new product identity and stops the pinned selection.

1. `obs-suite-v025-1212` puis / then `obs-suite-rN-v025-1212` for N=2…7. Pour 1 à 6, créer les sous-répertoires `tmp` et `OS-build` sous le lot neuf / create these two directories under the new build root. From the C2 checkout run `zsh "$ARCHIVE/construire.zsh" 21443698556778b8805226a1acd4763e6f636de7 N PROFIL`. Profils par ordre / profiles in order `oem-observe`, `oem-autonome`, `oem-novanet`, `net4`, `renegociation`, `oem`.
2. Lot 1. `zsh "$ARCHIVE/hotes.zsh" 1`, `zsh "$ARCHIVE/isolement.zsh" 1`, `zsh "$ARCHIVE/filiations.zsh" 1`. Depuis la racine intégrateur / from the integration root, `python3 -B novaOS/tests/vtd_natif/test_separation_oem.py "$S"` avec / with `S` set to the verified `system` directory. Conserver le JSON / save JSON as `separation-1.json`.
3. `comparer.py "$ARCHIVE"` avec Python 3, sortie / output `comparaisons.json`. Contrôler les archives / verify `v025-rx-libre-1212` and `v025-tardif-1212`. Pour chaque lot / for each build 1…6, `zsh "$ARCHIVE/series.zsh" N` selects only the named cases. `zsh "$ARCHIVE/hybride.zsh" 6` après la série 6 / after series 6. `limine-verifier.py` takes the new archive and build 1 before temporary files are removed. Comparer les signatures de configuration et les images réellement montées / compare configuration signatures and mounted images.
4. Lot 7. `preparer-82574.zsh` crée ce lot et reproduit le refus de sélection historique avant VM / creates this build and reproduces the initial selection refusal before any VM. Vérifier le motif exact / require the exact rejection `Pilote ou implantation différente, revoir les points avant campagne`. Au commit lecteurs / at the reader commit `d6718080`, `zsh "$ARCHIVE/prevol-82574.zsh"` avec la sortie complète / with full output in `prevol-1`, then `figer-mesure.zsh`. `recevoir-observation.zsh` runs the five cases once. Its historical auxiliary reader fails **after** saving the evidence. Vérifier `Pilote ou campagne` et la fermeture du banc puis lancer `relire-mesure.zsh` hors ligne / verify that precise failure and safe shutdown before using the explicit offline reader on the saved files. Never ignore a different failure.
5. `localiser.py "$ARCHIVE" "$A"`, sortie / output `localisations.json`. Comparer sans modifier les binaires / compare untouched binaries. Les 16 ELF comparés à leurs références ont des segments chargés différents / all 16 ELF pairs differ. NET4 et NET4SVC1 gardent les segments exécutables identiques sur les deux ISA. Les différences R se situent dans les objets incorporés ou des localisations Rust rapprochées des lignes Git. The NET4 and NET4SVC1 executable segments match on both ISAs. Read-only differences lie in embedded objects or Rust source locations matched to Git lines. OEM entry points and code can differ. The exact products were exercised without claiming equivalence. No automatic attribution to LLVM.
6. QEMU séquentiel sous verrou partagé, une copie inactive temporaire par campagne et profil. Vérifier les originaux et PK/KEK/db/dbx avant et après chaque démarrage, y compris les échecs. Retirer les copies sous verrou. Sequential QEMU, shared lock, inactive temporary copies only. Check originals and PK/KEK/db/dbx around every boot including failures. Remove the copies under lock. Stop on any unexpected change.

## Conservation · Retention

- `v025-observateur-1212`, 311 pièces / items. `v025-observateur-suite-1212`, 650. Les scripts de nettoyage sont liés à ce lot et à ses chemins précis. Ne pas les rejouer sur une autre campagne. The cleanup scripts are specific to this run and its exact paths.
- Empreintes, exécutables mesurés, séries et échecs conservés pour réexamen des révisions tant que ces preuves font référence. Retrait après remplacement vérifié. Keep measured binaries, hashes, traces and failures until superseded by verified evidence. No permanent VM image. `controle-series`, `derives-avant`, `retrait-derives`, `inventaire-assemblages` et `retrait-assemblages` documentent 87 images retirées, 13 répertoires et 14 projections contrôlées / 87 images removed, 13 build roots and 14 checked projections.
- Espace disponible relevé / sampled free space in KiB 260 519 152 → 255 372 756. Pic prévu / estimated peak 25 GiB. `OS-build` 10 470 932 → 25 340 708 → 10 470 932 KiB. `OS-archives` 141 350 824 → 141 648 956 KiB. Le budget indicatif de 100 Gio d'archives était déjà dépassé. Revoir la rétention lors du prochain remplacement de preuves. The archive target was already exceeded at entry. Review retention on evidence replacement. Space changes on the shared volume cannot be attributed to this run alone.
- Branches locales / worktrees NovaOS 18/17, NovaKernel 7/6, NovaDrivers 8/7, NovaNet 5/4. Références distantes en cache / locally cached remote entries 1/1/1/0. Aucun accès distant. Un chantier actif, trois espaces d'agents conservés en attente de vérification de publication. Les travaux suspendus et les lignées antérieures restent en place. One active workstream. Three agent checkouts retained pending publication checks. Earlier work and suspended branches preserved.
