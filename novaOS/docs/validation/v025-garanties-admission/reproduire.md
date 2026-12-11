# Reproduire / Reproduce · 2026-12-11

[Décision](README.md) · [Decision](README.en.md)

| Dépôt / Repository | Témoin / Baseline | Mesuré / Measured |
|---|---|---|
| NovaOS | `65e89a1e2964c135c8567cebcc115e0951273b9c` | `2c90698f385383a210e3fade719d8cc6a8ada5aa` |
| NovaKernel | `a419c3b953520d7e4a10a2dd74a0ae15193342de` | `18b002f5c47e360c0d339bd86f56fa379e785a79` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | = |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | = |

Seul le verrou Kernel évolue. Deux remplacements sur 252 entrées de source. L’assembleur vérifie les neuf fournisseurs. Le commit de documentation ajoute ce répertoire sans changer les entrées mesurées.

Only the Kernel lock changes. Two replacements among 252 source entries. Assembly verifies all nine providers. The documentation commit adds this directory without changing the measured inputs.

## Prérequis / Requirements

Depuis la racine physique de NovaOS à la pointe documentaire, utiliser les magasins locaux Foundation, les objets historiques et les outils déjà installés. macOS 27.2.1 (26B131), Darwin arm64 et Rosetta, rustc 1.99.1 (58cf8f9c3), Python 3.15.3. Reprendre [les empreintes des outils](../v025-pcie-autonome/outils.sha256). Exporter `LOT` neuf, `ARCHIVE` privé neuf hors compilation et les chemins absolus `LAB` (Python du laboratoire), `LIM` (archive Limine 10.8.5), `OEM` (inventaires DMAR), `RAPPORTS` (rapports passifs). Conserver le seuil de précaution du lanceur de 50 Gio et une réserve de 30 Gio. Figer les scripts pendant l’exécution.

Start at the physical NovaOS root at the documentation tip. Use the existing Foundation stores with historical objects and the installed tools above. Export a fresh `LOT`, a new private absolute `ARCHIVE` outside build output, and absolute paths to lab Python, Limine archive, DMAR inventories and passive reports respectively. Keep the 50 GiB launcher threshold and 30 GiB reserve. Freeze scripts during the run. The two private checks require the original inputs.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
D=novaOS/docs/validation/v025-garanties-admission
(cd "$D" && shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
espace
assemble 65e89a1e2964c135c8567cebcc115e0951273b9c "$b/temoin" >"$a/assemblage-avant"
D5=novaOS/boot/diagnostic-5u
cp -R "$b/temoin/$D5" "$b/sonde"
mkdir "$b/diagnostic-5e"
cp "$b/temoin/novaOS/boot/diagnostic-5e/topologie5i.rs" "$b/diagnostic-5e/"
patch -s "$b/sonde/tests_groupes.rs" <"$D/avant.patch"
cmp "$b/sonde/remise_plateforme.rs" "$b/temoin/$D5/remise_plateforme.rs"
for cpu in aarch64 x86_64; do
  mode=$cpu
  [[ "$cpu" != aarch64 ]] || mode=arm64
  "$RUSTC" --edition 2024 --test -D warnings --target "$cpu-apple-darwin" "$b/sonde/lib.rs" -o "$b/avant-$cpu"
  /usr/bin/arch "-$mode" "$b/avant-$cpu" --nocapture --test-threads=1 unite_conservee_groupe_strict_voisin_rmrr_et_journal >"$a/avant-$cpu"
  test "$(grep -c 'garde acceptée étapes 11' "$a/avant-$cpu")" -eq 5
done
zsh "$D/qualifier.zsh" >"$a/execution" 2>&1
zsh "$D/efi.zsh" >"$a/efi.log" 2>&1
cp "$S/components/.novacoreutils.json" "$a/recu.json"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-temoin.json"
for d in v025-{passif-cible/resultats,p25-2/resultats,p25-2b/resultats,partage,trajets,garde-efi,cooperation-uefi,producteur,retrait-court,acquittements,efi-reel,retrait-efi}; do
  (cd "novaOS/docs/validation/$d" && shasum -a 256 -c SHA256SUMS)
done >"$a/pieces"
grep -c ': OK$' "$a/pieces"
espace
```

Le patch de sonde reconstitue uniquement le test témoin. Sa sortie a été comparée octet par octet au fichier effectivement compilé. La première copie isolée omettait `diagnostic-5e/topologie5i.rs` et n’a pas compilé. Le fichier relatif a été rétabli depuis le même assemblage avant toute mesure. Vérifier les reçus, garder les entrées et résultats utiles en privé puis retirer uniquement les intermédiaires libres de dépendances.

The probe patch reconstructs the baseline test only. Its output matched the compiled source byte for byte. The first isolated copy omitted `diagnostic-5e/topologie5i.rs` and failed to compile. The relative dependency was restored from the same assembly before measurement. Verify receipts and keep necessary inputs and outcomes private before removing unreferenced intermediates.

## Résultats / Results

Premier consommateur identifié dans NovaKernel / first identified consumer `945ace1f0f90a667f8606e6f95ed0afbca4854ed`. Écart de contrat démontrable lorsque les deux exigences du producteur sont explicites / demonstrable contract mismatch once both producer checks were explicit at `2284992784b5d0b0dea432b44ac44f481da308e1`. Vérification par historique de source, sans exécution de ces deux révisions / source history only, neither revision executed.

| Test de journal / Journal test | Témoin modifié uniquement dans le test / Test-only baseline | Corrigé / Fixed |
|---|---|---|
| 0 · Doublon dans la ligne 1 / Duplicate within row 1 | 11 étapes / steps | Refus, 0 |
| 1 · Rejeu 0 → 4, même lot / Replay in same batch | 11 | Refus, 0 |
| 2 · Carte 1 différente de la sortie 2 / Last map differs from exit | 11 | Refus, 0 |
| 3 · Rejeu 4 → 5 avant réservation / Before reservation | 11 | Refus, 0 |
| 4 · Rejeu 0 → 6 après réservation / After reservation | 11 | Quarantaine, 0 |
| Reprise, carte 0 différente puis carte 1 = sortie 2 / Valid map change on retry | Acceptée / Accepted | Acceptée / Accepted |

Indices à partir de zéro. Dans la sonde, `err() == None` établit le succès. L’isolement constaté après abandon de la garde ne constitue pas un refus initial. Régression permanente dans `tests_groupes.rs`, test filtré ci-dessus, exécuté dans la suite complète du candidat.

Zero-based rows. In the probe, `err() == None` establishes success. Isolation after dropping the guard is not an initial refusal. The permanent regression in `tests_groupes.rs` runs in the full candidate suite under the test name filtered above.

| Contrôle / Check | Résultat observé / Observed outcome |
|---|---|
| Par ISA hôte / Per host ISA | 51/51 VT-d, 54/54 Ethernet courants / routine. Deux cas privés séparés / two private cases separately via `relire_dmar_prive.py` and `trajets.py`. |
| Trajets / Paths | 40 + 30 refus / refusals, GM107 veto. Identique / identical [JSON](../v025-trajets/trajets.json) SHA-256 `414d8b4334cc053f7590b1f5943b27896a2f3d941409dedbfd2ee02f10076091`. |
| ABI, verrous / Locks | 9 + 5 tests, 257 fonctions / functions, 17 domaines / domains, 48 sélecteurs / selectors, 12 paires / pairs FR/EN. 2/2 chaînes / successor chains. |
| Pièces / Records | 101 empreintes vérifiées, 12 manifestes / 101 digests verified, 12 manifests. |
| Compilation seule / Build only | Bibliothèque / library x86_64-unknown-uefi, x86_64-unknown-none, aarch64-unknown-none-softfloat. EFI x86_64 BUS, NIC et / and `releve` CAS=3, SHA-256 de / of `releve.efi` `bdd8a56a8543390c73bcfda4cd5a0f538fc8ed48db5699f58191db106a4f000f`. |

Aucun démarrage, menu, firmware ou matériel testé. Aucun point 384 Mio, 4/16/32/64/128 Gio rejoué. Les changements portent sur les comparaisons d’un journal borné, sans nouvelle allocation, traduction ou route. Les résultats [Q35 82574L](../v025-irq82574/README.md) restent historiques sur leurs entrées, y compris avis portant sur TX et récolte RX distincte par PORTAL 6 dans la suite longue et ordre EOI établi par le code BSP. Aucune attribution des 25 démarrages à ce candidat. Réserves inchangées sur MSI 3/4, décès entre consommation TX et DD, DMA ou IRQ matériel après scellement.

No boot, menu, firmware or hardware test. No memory matrix point replayed. The delta compares a bounded journal with unchanged allocations, translations and routes. The linked 82574L results remain historical on their original inputs, including the TX notice and separate RX via PORTAL 6 in the long suite, and EOI ordering established by BSP code. None of those 25 boots is attributed to this candidate. MSI 3/4, death between TX consumption and DD, and hardware DMA or IRQ after sealing remain unresolved.
