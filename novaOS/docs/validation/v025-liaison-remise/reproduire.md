# Recette / Reproduction · 11 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Journal filtré commun aux deux ISA / Matched host log](prise.txt) · [ELF](produits.json)

| État / State | NovaOS | NovaKernel |
|---|---|---|
| Témoin / Baseline | `d0100074e7b6240e1e6a7e60b2e6fc02887cb4ad` | `18b002f5c47e360c0d339bd86f56fa379e785a79` |
| Prise / Take | `8e3e68077de3fdf9148062ab2b97613cd33781e0` | `59258734af49881158d058530e39a4de3a8d2665` |
| Suivi / IRQ tracker | `7d78a9107718cfdfea18eb4331b6975024f6a605` | `199454df5cc770ea83e9d0816c4175b95c74f094` |
| Retrait mesuré / Measured retirement | `2a6ab9e7f052cb6dae93fe3cb847f0cacc41572b` | `10ddef3f222e9a4aa59dbff2a86c4ca17123eb09` |

NovaDrivers `e166f119f2294446e3767ccb8ce14d7d8847be97`, NovaNet `2ec802c3eac30bafda509eaa32a383b2714567de`. Neuf fournisseurs contrôlés. Les reçus Drivers, Auth, KeyStore ou Net incorporent aussi des éléments propres à la révision NovaOS. Sur les quatre états, les commits et arbres inclus ont été comparés aux objets Git correspondants et les identifiants intégrateur vérifiés avant de comparer les huit voisins. Une comparaison brute de ces reçus signalait donc des écarts légitimes. Seul le verrou Kernel évolue, trois étapes de 3, 2 et 1 remplacements, quatre sources distinctes sur 252. L’ultime commit de documentation ajoute ce dossier et ses recettes.

Nine checked providers. Embedded integrator identifiers, commit and tree bytes were checked against Git for all four receipts before comparing the eight unchanged neighbors. Raw receipt equality would reject legitimate history changes. Only Kernel advances, with 3, 2 and 1 replacements across four distinct sources out of 252. The final documentation commit only adds this directory.

## Lancer / Run

Depuis la racine physique de NovaOS à la pointe documentaire, avec les magasins Foundation locaux complets. Darwin ARM64 et Rosetta, macOS 27.2.1 (26B131), rustc 1.99.1 (58cf8f9c3), Python 3.15.3. [Outils contrôlés](../v025-pcie-autonome/outils.sha256). Exporter un nom `LOT` neuf, une destination `ARCHIVE` privée neuve hors compilation et les chemins absolus `LAB` (Python du laboratoire), `LIM` (archive Limine 10.8.5), `OEM` (inventaires DMAR), `RAPPORTS` (rapports passifs). Conserver le seuil de départ 50 Gio et 30 Gio libres. Les entrées privées sont indispensables aux deux relectures correspondantes. Les clones ci-dessous permettent de lire les anciens verrous à leur révision sans modifier la branche courante.

Start at the physical NovaOS root at the documentation tip. Use full local Foundation repositories and the tools above. Export a fresh LOT name, a new private absolute ARCHIVE outside the build tree and absolute paths to lab Python, Limine, private DMAR inventories and passive reports respectively. Both private replays require their original inputs. Keep the 50 GiB launcher threshold and 30 GiB reserve. Historical checkouts below reproduce the then-current working locks in isolation.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
D=novaOS/docs/validation/v025-liaison-remise
E=novaOS/docs/validation/v025-garanties-admission
(cd "$D" && shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
espace
base=d0100074e7b6240e1e6a7e60b2e6fc02887cb4ad
git clone --local --no-hardlinks --no-checkout --no-tags --template= "$O" "$b/source"
git -C "$b/source" checkout --detach "$base"
(cd "$b/source" && assemble "$base" "$b/temoin") > "$a/assemblage-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
zsh "$D/construire.zsh" avant
zsh "$D/qualifier.zsh" > "$a/execution" 2>&1
zsh "$D/chaine.zsh"
zsh "$D/passif.zsh"
zsh "$E/efi.zsh" > "$a/efi" 2>&1
zsh "$D/construire.zsh" apres
"$py" -B "$D/extraire.py" "$a" > "$a/prise.txt"
cmp "$a/prise.txt" "$D/prise.txt"
"$py" -B "$D/comparer.py" "$b" > "$a/produits.json"
for d in v025-{irq82574,garanties-admission,notifications,pcie-autonome,trajets,retrait-court}; do
  (cd "novaOS/docs/validation/$d" && shasum -a 256 -c SHA256SUMS)
done
espace
```

Pour chaque contre-exemple, depuis la même racine, exporter séparément des valeurs neuves de `LOT` et `ARCHIVE`. Exécuter `zsh "$D/contre-exemple.zsh" drainage` puis, avec une autre paire, `zsh "$D/contre-exemple.zsh" retrait`. Seul le test de la copie isolée change. Chaque sonde exige un échec Rust 101 et son motif sur les deux ISA. Les échecs ont été obtenus sur les assemblages originaux avec les transformations de test fournies. Le lanceur de reprise réunit ces étapes avec un clone local préalable. Il n’a pas été rejoué intégralement.

For each counterexample export fresh LOT and ARCHIVE values. Run the two commands above separately. Only the test in each isolated copy changes. Expect Rust exit 101 with the specific diagnostic on both ISAs. The supplied test transformations ran against the original assemblies. The combined recovery wrapper with a preliminary local clone was syntax checked only.

## Portée / Scope

* Les scripts de qualification, comparaison et construction ont été figés avant exécution. Le témoin et le candidat ELF ont utilisé le même chemin successivement. `qualifier_froid.py` relance les tests Ethernet, déjà comptés. `chaine.zsh` vérifie les sources et verrous de l’intégrateur contre l’arbre mesuré. Les deux tests de succession passent, y compris les objets absents délibérément dans les copies. ABI 9 + 5 tests, 257 fonctions, 17 domaines, 48 sélecteurs, 12 paires FR/EN. Bibliothèque VT-d compilée pour UEFI x86, x86 nu et Arm nu. BUS, NIC et relevé EFI VT-d (CAS 3) compilés seulement.
* Le témoin et le candidat ont chacun six avertissements de suppression des symboles des scripts de construction par `rust-objcopy` (libLLVM indisponible pour cet outil). `llvm-objcopy` distinct a réussi sur les produits. Cinq couples ont des segments PT_LOAD et fichiers sans symboles identiques. Pour Q35, les seuls octets différents sans symboles sont aux décalages 6 403 448 et 6 403 504. Ils encodent deux lignes de `port_oem.rs` (446→457, 491→502). Le comparateur vérifie le nom, les colonnes, l’entrée et la géométrie. Les empreintes de cette exécution ne promettent pas une reconstruction identique dans un autre environnement.
* Contrôle ciblé à 384 Mio synthétiques. `bilan_par_famille_et_reemploi` rejoue 513 paires et reprise aux hauteurs 384 Mio, 4, 16, 32, 64 et 128 Gio. Ces adresses ne mesurent pas la pression mémoire. Aucune VM à ces six tailles. Aucun changement de gestionnaire IRQ, du transport invité, de l’allocateur ou des chemins NVMe/AHCI et 82574L utilisés. Le chemin natif fermé est sans appelant. Les témoins [Q35](../v025-irq82574/README.md), [NET3/4](../v025-notifications/README.md) et [stockage](../v025-pcie-autonome/README.md) restent historiques, y compris la récolte RX indépendante par PORTAL 6 et l’ordre EOI établi par le code BSP. Aucun rejeu des menus ni de la pile réseau pour ces contrôles hôtes.
* Reçu final mesuré SHA-256 `209f144f70daf8df7710564ef4b8c8bc9c7d96193109ce4a7812f9b64b21fc0d`. Trajets `414d8b4334cc053f7590b1f5943b27896a2f3d941409dedbfd2ee02f10076091`. Conserver hors Git reçus, outils, journaux, contre-exemples, empreintes et reprise vérifiée. Après contrôle des dépendances, ne retirer que les sorties du LOT.

Frozen launchers. Both ELF builds used the same path in sequence. Repeated host tests count once. Both successor suites passed, including expected missing-object cases on copies. ABI results above include both languages. VT-d library built for three targets. Three EFI products compiled only. Six build-script stripping warnings per side due to missing libLLVM for rust-objcopy. The separate llvm-objcopy step succeeded. Five pairs matched in loadable segments and stripped bytes. The two Q35 byte differences above encode only diagnostic line numbers. No cross-environment reproducibility claim.

Focused modeled checks at 384 MiB. The 513-pair and readmission suite uses all six address heights above without applying memory pressure. No VM or boot menu rerun. No handler, guest transport, allocator, NVMe/AHCI or 82574L consumer changed. The closed native function has no caller. Guest, network and storage results retain their historical scope, including independent RX harvesting through PORTAL 6 and the BSP code ordering of EOI. Keep receipts, inputs, logs, counterexamples and verified recovery material private. Check dependencies before removing only the disposable LOT.
