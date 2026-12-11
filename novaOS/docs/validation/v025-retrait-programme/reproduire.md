# Reproduction hors matériel / Offline replay

11 décembre 2026 · [FR](README.md) · [EN](README.en.md) · [Résultats / Results](resultats.json)

| Dépôt / Repository | Témoin / Baseline | Mesuré / Measured |
|---|---|---|
| NovaOS | `fe476f1cccd750fce596a0189ff0181ee98112b8` | `da99d7621338da503b9499a040ac71e704ca00d0` |
| NovaKernel | `a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3` | `94768b06a992f1ad3d3f16d9659a90aa1d41c20b` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` | inchangé / unchanged |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` | inchangé / unchanged |

Depuis NovaOS au commit documentaire, sur Darwin ARM64 avec Rosetta, neuf fournisseurs locaux et [outils contrôlés](../v025-pcie-autonome/outils.sha256). TOP désigne le parent de OS-build. ARCHIVE doit être un nouveau chemin privé, LOT un nom simple inédit. LAB et LIM désignent l'interpréteur du banc et l'archive Limine, OEM et RAPPORTS les relevés privés existants DMAR et trajets. HIST désigne l'archive privée de la [réception précédente](../v025-reception-elf/README.md), en lecture seule. Les deux références NovaOS du témoin ont le même verrou Kernel. La comparaison emploie les ELF déjà mesurés à a47a420a4d7cd8193698f2c46e7ee809c5c16466. Aucun téléchargement.

Run from the NovaOS documentation commit on Darwin ARM64 with Rosetta and nine local repositories. TOP is the parent of OS-build, ARCHIVE a new private location, LOT a fresh simple name, LAB and LIM the pinned interpreter and Limine archive. OEM and RAPPORTS point to the existing private DMAR and route reports. HIST is the read-only prior reception archive. Its measured binaries use the same Kernel pin as the baseline. All Git transfers below are local. The isolated index restores the original component definitions for replay after the lock change.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${TOP:?} ${ARCHIVE:?} ${LOT:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?} ${HIST:?}
export TOP ARCHIVE LOT LAB LIM OEM RAPPORTS
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file PYTHONDONTWRITEBYTECODE=1
v=novaOS/docs/validation
I=$v/v025-anneaux-invites
Q7=$v/v025-liaison-remise
Q8=$v/v025-reservation-oem
Q12=$v/v025-programmation-oem
Q13=$v/v025-reception-elf
Q14=$v/v025-retrait-programme
(cd "$Q14"; shasum -a 256 -c SHA256SUMS)
source "$I/env.zsh"
hist=$HIST
base=fe476f1cccd750fce596a0189ff0181ee98112b8
ks=a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3
kc=94768b06a992f1ad3d3f16d9659a90aa1d41c20b
oc=da99d7621338da503b9499a040ac71e704ca00d0
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
git diff --exit-code "$oc" -- components novaOS/tests
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
git init -q "$b/integrateur"
git -C "$b/integrateur" -c protocol.file.allow=always fetch -q --no-tags --depth=1 "$O" "$base"
git -C "$b/integrateur" restore --source="$base" --staged --worktree -- components
git -C "$b/integrateur" diff --exit-code "$base" -- components
(cd "$b/integrateur"; assemble "$base" "$b/temoin") >"$a/assemble-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
(cd "$b/temoin"; "$py" -B components/novacoreutils.py check) >"$a/check-avant" 2>&1
sed -e "s/a47a420a4d7cd8193698f2c46e7ee809c5c16466/$oc/g" -e "s/$ks/$kc/g" "$Q12/qualifier.zsh" >"$a/qualifier.zsh"
sed -e "s/a47a420a4d7cd8193698f2c46e7ee809c5c16466/$oc/g" "$Q12/chaine.zsh" >"$a/chaine.zsh"
shasum -a 256 components/*.lock.json >"$a/verrous-apres"
shasum -a 256 "$a/"{qualifier,chaine}.zsh "$Q7/"{construire,passif}.zsh "$Q13/analyser.py" "$Q8/elf.py" "$I/env.zsh" "$V"/reservation{.py,_cas.rs,_hote.rs,_ipc.rs} >"$a/fige"
zsh "$a/qualifier.zsh" >"$a/qualification" 2>&1 || { tail -12 "$a/qualification"|cut -c1-155;exit 1; }
zsh "$Q7/passif.zsh"
zsh "$a/chaine.zsh"
shasum -a 256 -c "$a/fige" >"$a/fige-hotes"
controle;date;du -sk "$b";df -k .
espace;controle
shasum -a 256 -c "$a/fige" >"$a/fige-avant-build"
(cd "$hist";grep '  ./candidatBuild/' MANIFESTE | shasum -a 256 -c -) >"$a/relecture-elf"
test "$(wc -l <"$a/relecture-elf"|tr -d ' ')" = 11
test ! -e "$b/corrigeBuild"
cp -pR "$hist/candidatBuild" "$b/corrigeBuild"
zsh "$Q7/construire.zsh" apres || { tail -7 "$a/build-apres"|cut -c1-160; exit 1; }
"$py" -B "$Q8/elf.py" "$b" >"$a/produits.json"
"$py" -B "$Q13/analyser.py" "$b/corrigeBuild" "$b/candidatBuild" "$a/produits.json" >"$a/segments.json"
mkdir -p "$a/candidatBuild/"{products,OS-build/passif}
for n in products/{arm,arm.stripped,x86,x86.stripped,q35,q35.stripped,modele.elf} OS-build/passif/{live-admission-a8,photo-decodeurs}{,.stripped};do cp -p "$b/candidatBuild/$n" "$a/candidatBuild/$n";cmp "$b/candidatBuild/$n" "$a/candidatBuild/$n";done
shasum -a 256 -c "$a/fige" >"$a/fige-apres"
controle;date;du -sk "$a" "$b";df -k .
"$py" -B "$Q14/incorpores.py" "$b/corrigeBuild" "$a/candidatBuild" "$a/segments.json" >"$a/incorpores.json"
"$py" -B "$Q14/bilan.py" "$a" >"$a/resultats.json"
```

## Vérification / Verification

L'assemblage témoin initial précède le changement de verrou. Les trois essais préparatoires ont utilisé des index privés. Seules les références mesurées du tableau font foi. La recette régénère les lanceurs historiques avec les deux révisions mesurées et vérifie leur empreinte avant et après qualification. Le test des successeurs enlève délibérément un objet dans chaque copie. Exiger les deux succès après les diagnostics de Git. Conserver les preuves, vérifier la relecture et les dépendances avant de retirer uniquement les temporaires de ce lot. Prévoir moins de 10 Gio et maintenir au moins 30 Gio libres.

The original baseline was assembled before the lock change. Three private-index iterations preceded the measured pair. Replay pins and verifies the launchers. Both successor tests intentionally remove an object from an isolated copy. Require final success after the Git diagnostics. Preserve and verify evidence and check consumers before removing only this run's temporary files. Plan for under 10 GiB and keep 30 GiB free.

- Par ISA / per ISA — 40 réservation / reservation, 51 VT-d, 32 passif / passive, 55 Ethernet + 2 entrées privées séparées / separate private inputs. 177 cycles avec retrait programmé / programmed withdrawals, 190 programmation seule / programming only, 118 immédiats / immediate, 2 anciennes époques / old epochs. E0382 double retour / double return, E0599 droits insuffisants / insufficient rights, E0502 emprunt / borrow, E0405 et E0603 sceau / seal.
- Neuf verrous dont seul NovaKernel change / nine locks, only NovaKernel changed. 48 sélecteurs / selectors, 12 paires FR/EN / pairs, 40 + 30 refus / refusals, veto GM107. Bibliothèque VT-d compilée / VT-d library built for x86_64-unknown-uefi, x86_64-unknown-none, aarch64-unknown-none-softfloat.
- Relecture des archives / archival check — `python3 -B "$Q14/bilan.py" "$a" | cmp - "$Q14/resultats.json"` sur cette mesure / on this run. Les durées, chemins et empreintes d'une reconstruction peuvent varier / times, paths and rebuilt hashes may vary.

## Compilation seule / Build only

[Comparaison PT_LOAD](segments.json) et [intervalles incorporés](incorpores.json). Les drapeaux historiques de l'analyseur vérifient la paire entrée dans la comparaison. Le lecteur vérifie séparément les empreintes antérieures et les onze nouveaux fichiers. Les positions sont comparées sans normalisation. Les deux colonnes centrales comptent des octets différents, pas des instructions.

[PT_LOAD comparison](segments.json) and [embedded ranges](incorpores.json). Analyzer history flags check the input pair. The reader separately checks the baseline hashes and eleven new files. Middle columns count differing bytes at fixed offsets, with no normalization.

| Produit / Product | .text | .rodata | Intervalles ELF64 différents / changed ranges |
|---|---:|---:|---:|
| arm | 0 | 261691 | 12/29 |
| x86 | 0 | 273449 | 10/30 |
| q35 | 0 | 273515 | 10/34 |
| live-admission-a8 | 5224 | 273627 | 10/32 |
| photo-decodeurs | 5018 | 273627 | 10/32 |
| modele.elf | 131 | 1576 | — |

Entrées identiques. La zone en lecture seule de modele.elf augmente de huit octets et contient quatre occurrences du chemin du lot, différent de celui du témoin. Les intervalles ELF64 sont délimités de l'en-tête à la fin de la table des sections, sans compter deux fois une zone imbriquée. La localisation ne suffit pas à attribuer les écarts ou à exclure un effet. Comme sur le témoin, six avertissements de strip rust-objcopy (SIGABRT) dans la construction. Les cinq dérivés llvm-objcopy séparés sont conservés avec les six ELF bruts.

Aucun rejeu QEMU. Le dépôt, les pilotes, le programmateur, NET4 et les consommateurs 82574L et stockage ne changent pas. Le changement de terminaison est commun à Retenue et à la nouvelle branche privée, exercées sur hôte. Aucun fournisseur invité ne construit cette autorité. Les points 384 Mio, 4, 16, 32, 64 et 128 Gio ne permettraient pas de l'exercer. Aucun changement de placement ou de conversion d'adresse, aucune mesure de pression. Aucune équivalence binaire ou exécution des six nouveaux produits revendiquée. Un rejeu des produits exacts reste nécessaire avant d'étendre les verdicts invités. Le canari Ethernet historique était VirtIO-blk. Les lectures autonomes NVMe/AHCI restent celles de PCIe 2.

Entry points match. The read-only area in modele.elf grows by eight bytes and contains four occurrences of this run's different build path. Embedded ELF64 ranges end at the section table boundary, with no nested double counting. Location alone establishes neither cause nor harmlessness. As on the baseline, six rust-objcopy strip warnings (SIGABRT). Five separate llvm-objcopy outputs and six raw ELFs retained.

No QEMU replay. Deposit, drivers, programmer, NET4, 82574L and storage callers remain unchanged. Retenue and the new private branch share termination code exercised on hosts. No guest provider constructs this authority at 384 MiB or 4, 16, 32, 64 or 128 GiB. No new placement or address conversion, no memory pressure measurement. No binary equivalence or execution claim for these builds. Replaying the exact products is required before extending guest conclusions. The historical Ethernet witness was VirtIO-blk. Autonomous NVMe/AHCI reads remain historical PCIe 2 evidence.
