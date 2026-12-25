# Deux pages réseau NVS · Recette FR/EN · 13 décembre 2026

[FR](README.md) · [EN](README.en.md) · [Lecteur / Reader](verifier.py) · [Tests](test_verifier.py) · [Mesures / Measurements](resultats.json)

## Révisions / Revisions

| Dépôt / Repository | Entrée / Baseline | Produit exécuté / Exercised build |
|---|---|---|
| NovaOS | `89c92c4a1537f59bc1c3d8fea8e68203b0365811` | `65d469ee05567dc50a3c759dafcb6d7b8e7fc1ac` |
| NovaKernel | `9bbee6fc05cde665cb81b31f49d293b807cad5b6` | `75d5d12952c92c6310bb616e0deab56ecb2922e0` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` | inchangé / unchanged |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` | inchangé / unchanged |

| Apport / Contribution | Révision locale / Local revision |
|---|---|
| projection_invitee · émission EFI / EFI producer | `66b0f57351be43035ec4f32cfa51e6e17860f8e3` |
| depot_invite · import BSP / BSP import | `584c657d0c4bb36c58c2f9546334d00b889e2483` |
| preuves_invitees · scénarios et lecteurs / scenarios and readers | `7a8c008c811d8cf81fe00396b44517d5b94c0511` |
| NovaOS · lecteur consolidé et résultats / consolidated reader and results | `fe1d72ce4d8591cdf9ca93b3db70a2b676814728` |

**FR.** Branche `codex/ethernet-pcie-v025`. Reprise contrôlée des trois apports sans fusion de branches. Seul le verrou NovaKernel a changé parmi les neuf. Les ajouts après mesure sont limités à ce dossier. Obtenir la révision de remise avec `git log -1 --format=%H -- novaOS/docs/validation/v025-continuite-nvs/README.md`. Les indices 2 et 3 désignent les produits amont et BSP seul issus de la même révision.

**EN.** The three contributions were checked and applied locally without a branch merge. Only the NovaKernel lock changed. The command above identifies the final documentation commit. Changes since measurement are confined to this directory. Build indices 2 and 3 denote the upstream and BSP-only products from one revision.

| Pièce / Artifact | SHA-256 |
|---|---|
| PE réseau / network PE | `9d88d5c1b400eeb831364402fc95b8298a1860a66e695e9420c57f304753ef20` |
| Noyau amont / unstripped upstream kernel | `2956a504a8ba6031bbe096614c1c8bed4e45328e42007965ea6cc31ec016c771` |
| NOVAOS.ELF amont / loaded upstream kernel | `27688584005bc8290522677597be5ab8741a54b41ca25c2cbb1344adda02aa56` |
| Acteur Ring 3 / embedded actor | `ac40facbdcd6a07defbdfec837ffbf6f64e6e0a2ebec8e98d0766c8c5da814c3` |
| NOVAOS.ELF BSP seul / loaded BSP-only control | `ddaeed43708338c92145f1432f5c4d5825ee44e1d9b319ff7e2041ef3ecaed73` |
| EDU / loaded EDU kernel | `e1608a6b89dd22a9e65311c54782516a298572b8e5ae9ef10e1afe969a93c90a` |
| resultats.json | `dcb25c37724f84af3bb78191dca36217eec29540f054b8a6cd877cc7e5b0371c` |

## Relecture hors ligne / Offline verification

**FR.** Depuis NovaOS à la remise, sous zsh. Conserver les archives privées voisines `v025-amont-efi-1213` pour la référence v1, `v025-remise-fermee-1212` pour les produits et dossiers, `v025-remise-invite-1212` pour l’acteur, `v025-observateur-suite-1212` pour le modèle Limine et `v025-courtier-passif/physique/rapports` pour les anciens relevés. Aucun binaire archivé n’est lancé. Relecture vérifiée après retrait des temporaires, 629 entrées et mêmes résultats sur les deux ISA.

**EN.** Run under zsh in the delivery checkout. Keep the private sibling directories named above for the previous network edition, products and platform files, actor, Limine template and archived platform reports. No archived executable runs. After cleanup the manifest verified all 629 entries and both host ISAs reproduced the same results.

~~~zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1
d=novaOS/docs/validation/v025-continuite-nvs
t=$(cd ../../.. && pwd -P)
a=$t/OS-archives/v025-continuite-nvs-1213
(cd "$a"
 echo '27e78472a5b2a366539684df44e423c39dff947d33b0cf709d34e5f10a28eafe  MANIFESTE' | shasum -a 256 -c -
 test "$(wc -l <MANIFESTE)" -eq 629
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$a/locks-2"
for cpu in arm64 x86_64;do
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/test_verifier.py" "$a"
 /usr/bin/arch "-$cpu" /usr/bin/python3 -B "$d/verifier.py" "$a" | cmp - "$d/resultats.json"
done
shasum -a 256 "$d/resultats.json"
~~~

## Reconstruction / Rebuild

**FR.** Pour un nouveau banc autorisé, travailler hors ligne dans une projection propre du candidat mesuré, avec les neuf fournisseurs Foundation, les dépendances préinstallées, les pièces privées et la source Limine déjà conservée et les relevés privés `inventaires-vtd-20261201`. Choisir un identifiant de lot neuf. Le script d’environnement vérifie les outils. Le seuil de lancement de 50 Gio laisse la réserve de 30 Gio et une marge de construction. Au premier écart de produit, arrêter la reproduction à l’identique et examiner les différences. Le lecteur ci-dessus est lié à l’archive datée. Les repères et empreintes d’images changent à chaque campagne.

**EN.** For a newly authorized run use a separate clean checkout at the measured revision, nine Foundation providers, existing offline dependencies, private inputs retained Limine source and `inventaires-vtd-20261201` records. Select a fresh lot name. The environment script checks tool hashes. The 50 GiB start threshold covers the 30 GiB reserve and build headroom. Stop on product mismatch and review differences before qualification. The reader above pins the original archive. New challenges and boot image digests are expected.

~~~zsh
set -eu
set -o pipefail
umask 077
t=$(cd ../../.. && pwd -P)
ref=$t/OS-archives/v025-continuite-nvs-1213
mesure=65d469ee05567dc50a3c759dafcb6d7b8e7fc1ac
[[ "$(git rev-parse HEAD)" = "$mesure" && -z "$(git status --porcelain)" ]]
[[ "$(git -C ../NovaKernel rev-parse HEAD)" = 75d5d12952c92c6310bb616e0deab56ecb2922e0 ]]
[[ "$(git -C ../NovaDrivers rev-parse HEAD)" = 7929b2b5ab7454f6ccdde8e34993b20811839247 ]]
[[ "$(git -C ../NovaNet rev-parse HEAD)" = bf3f5920e43b8e17a1a4924e844ef6739a362742 ]]
(cd "$ref"
 echo '27e78472a5b2a366539684df44e423c39dff947d33b0cf709d34e5f10a28eafe  MANIFESTE' | shasum -a 256 -c -
 shasum -a 256 -c MANIFESTE >/dev/null)
shasum -a 256 -c "$ref/locks-2"
export LOT=continuite-nvs-reproduction-01
export ARCHIVE=$t/OS-archives/$LOT
export LAB=$t/OS-worktrees/tmp/ovmf-net-outils-20261125/venv12/bin/python
export LIM=$t/OS-archives/historique-worktrees-20261207/preuves-lancement-generique-elf/selection-privee-v_5rasw6/limine-10.8.5.tar.xz
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
[[ ! -e "$b" && ! -L "$b" && ! -e "$a" && ! -L "$a" ]]
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
for f in construire.zsh hotes.zsh filiations.zsh cold.zsh relais.zsh exclusions.zsh \
         campagne.zsh verifier-serie.zsh verifier-serie.py mutations.zsh \
         historique.zsh selection-efi.py separer-amont.zsh preparer-ferme.zsh usage.zsh;do
 cp "$ref/$f" "$a/"
 cmp "$ref/$f" "$a/$f"
done
mkdir -p "$a/agents/import"
for f in recette_b.sh verifier_b.py banc_b.rs Cargo.lock;do
 cp "$ref/agents/import/$f" "$a/agents/import/"
 cmp "$ref/agents/import/$f" "$a/agents/import/$f"
done
zsh "$a/construire.zsh" "$mesure" 2 oem-amont
for f in relais-2.efi elf-2/acteur.elf elf-2/novaos;do cmp "$a/$f" "$ref/$f";done
zsh "$a/relais.zsh" 2
sh "$a/agents/import/recette_b.sh" "$P/NovaKernel" "$O" "$b/interception-2" >"$a/interception-2" 2>&1
cmp "$a/agents/import/Cargo.lock" "$b/interception-2/Cargo.lock"
zsh "$a/exclusions.zsh" 2
zsh "$a/hotes.zsh" 2
zsh "$a/filiations.zsh" 2
zsh "$a/cold.zsh"
controle
espace
~~~

**FR.** Poursuivre dans le même shell après examen de l’assemblage, des exclusions et des produits. La sélection ordonnée commence par les nominaux utilisés pour les repères étrangers. Séries séquentielles, verrou commun et une copie du seul magasin OVMF inactif par série. Contrôler les originaux et PK, KEK, db, dbx avant et après chaque démarrage, y compris en échec. Seules les variations ordinaires admises et les deux initialisations `certdb=04000000` et `VendorKeysNv=01` sont permises. Arrêter au premier écart, conserver la trace et vérifier le retrait de la copie sous verrou.

**EN.** Continue in the same shell after reviewing assembly, exclusions and products. Nominal runs supply the foreign challenges used later. Use the shared lock and one temporary copy of the inactive OVMF store per sequential series. Check originals and PK, KEK, db, dbx before and after each boot including failures. Only qualified ordinary changes and the two initializations above are allowed. Stop on any mismatch, preserve the trace and check removal of the copy under lock.

~~~zsh
serie_amont_efi() {
 local id=$1 nom=$2
 shift 2
 controle
 espace
 print -l -- "$@" >"$a/cas-$nom"
 cmp "$a/cas-$nom" "$ref/cas-$nom"
 zsh "$a/campagne.zsh" "$id" "$nom" "$@"
 zsh "$a/verifier-serie.zsh" "$id" "$nom" "$@" >"$a/verification-$nom"
 llvm-objcopy --strip-all "$a/elf-$id/novaos" "$b/noyau-$nom.elf"
 cmp "$b/noyau-$nom.elf" "$a/$nom/NOVAOS.ELF"
 zsh "$a/mutations.zsh" "$nom"
 controle
}
serie_amont_efi 2 amont amont-{ok,sans,incomplete,autre,generation,carte,usage,domaine,titulaire,retrait-avant,retrait-retour,signal,sans-carte,attribut-temoin,type-temoin,trou-temoin}-{tgp,alx}
zsh "$a/historique.zsh" construire
zsh "$a/separer-amont.zsh"
serie_amont_efi 2 amont-4096 amont-{ok,sans-carte,attribut-temoin,type-temoin,trou-temoin}-{tgp,alx}
cmp "$a/retrait-efi/kernel" "$ref/retrait-efi/kernel"
zsh "$a/historique.zsh" executer
zsh "$a/usage.zsh" >"$a/usage" 2>&1
zsh "$a/preparer-ferme.zsh"
for f in acteur.elf novaos;do cmp "$a/elf-3/$f" "$ref/elf-3/$f";done
serie_amont_efi 3 ferme ferme-{ok,prefixe,sans,enfant,epoque,titre,garde,emission,incomplete,sortie-avant,retrait-avant,sortie-retour,retrait-retour}-{tgp,alx}
controle
espace
~~~

**FR.** Vérifier les journaux, les images mesurées et les contrôles du magasin de chaque série. Archiver les entrées, produits, incidents et contre-exemples utiles. Vérifier les dépendances, lecteurs et copies avant tout retrait des seules sorties de ce rejeu. Les outils de retrait de la campagne initiale ne sont pas réutilisables en l’état.

**EN.** Check logs, measured images and store controls for each series. Retain the required inputs, products, incidents and counterexamples. Review dependencies, consumers and copies before removing only this replay’s outputs. The original cleanup scripts were specific to that run.

## Contrôles / Checks

| Par ISA hôte / Per host ISA | Résultat / Result |
|---|---|
| EFI | 16 tests, dont 4 de format / including 4 format tests |
| Import sur copies isolées / import on isolated copies | 14 tests et 110 cas, 6 acceptations et 49 refus par famille, toute seconde tentative refusée / 14 tests and 110 cases, 6 imports and 49 refusals per family, all second attempts rejected |
| Pages et consommation / pages and consumption | 3 tests de pages, 7 tests de consommation dont les 4 de format / 3 page tests, 7 consumption tests including the same 4 format checks |
| Continuité et propriété / continuity and ownership | 76 cas sur deux familles, refus de compilation E0382 et E0451 / 76 cases across both families and two compile-time refusals |
| Réservation, unité, parcours, à froid / reservation, unit, path, cold | 62, 51, 33, 69 tests. Deux cas privés ignorés dans la passe générique, DMAR et trajets relus séparément / two private inputs skipped in the generic run, DMAR and routes checked separately |
| Dossiers, lecteurs NVS, amont v1 et BSP seul, lanceur, consolidation / platform files, NVS, v1 and BSP-only readers, launcher, consolidation | 9, 7, 6, 4, 3, 11 tests |
| Traces altérées / altered traces | 9 102 + 2 966 + 4 640 = 16 708 rejets / rejections on 384 MiB, 4 GiB and BSP-only runs |

**FR.** Contrôles distincts des comptes par ISA. Six exclusions de construction du PE, 13 pour chacun des deux profils noyau, neuf mutations de séparation, trois tests de filiation, 9 + 5 contrôles du registre ABI. Les 48 sélecteurs et les 257 fonctions contrôlées restent inchangés. Pour la v1, les 577 entrées du manifeste et les traces des 57 démarrages ont été relues à la référence `89c92c4a`. Le nouveau lecteur a été confronté aux anciennes pièces. Les 896 refus sur les données croisées par ISA et les trois substitutions de produits rejetées avant lancement ne sont pas des démarrages.

**EN.** Additional checks outside the per-ISA table covered six PE exclusions, 13 exclusions for each kernel profile, nine separation mutations, three ancestry tests and 9 + 5 ABI checks. The 48 selectors and 257 checked functions remain unchanged. The v1 manifest with 577 entries and traces of 57 historical boots were checked at `89c92c4a`. Cross-checks against older inputs produced 896 refusals per host ISA. Three product substitutions were rejected before launch. These checks add no guest runs.

## Incidents et régressions / Findings and regressions

| Observation | Correction et preuve / Fix and evidence |
|---|---|
| Dans le brouillon de l’import, l’injection XP par XOR annulait une différence déjà présente sur la seconde page (16 399 contre 15). / The draft XP injection could cancel an existing difference on the second page. | Comparer les couvertures brutes avant la copie altérée, puis contrôler cette copie. / Compare raw coverage before injecting into a copy, then check the copy. `agents/import/candidat3.log`, `correction.patch`, `candidat4.log`, cas 17 et régression dans `firmware.rs`. Défaut antérieur au premier commit de cette variante / pre-commit defect. |
| Le premier extrait hôte remplaçait aussi SCRATCH dans un import. / The host projection replaced SCRATCH inside an import. | Isoler l’adaptation de la fenêtre interceptée. / Restrict replacement to the intercepted window. `agents/import/candidat1.log`, `verifier_b.py`. |
| Espaces de `wc -l` sur macOS avant lancement. / Leading spaces in the macOS count stopped preflight. | Comparaison numérique des 13 exclusions. Aucun démarrage au refus / numeric comparison, no boot on refusal. |
| Lecture de la v1 refusée avec le lanceur v2. / v1 verification failed with the v2 launcher. | Revenir aux sources exactes pour la relecture v1 et conserver les rejets croisés. / Use original sources to verify v1 and retain cross-version rejections. `refus-version`, `temoin-v1-*`. |
| Relecture Python 3.9 après fermeture d’une archive, chemin Cargo présumé et reçu EDU vérifié à une autre révision. / Reused closed ZIP on Python 3.9, assumed Cargo directory and wrong revision for the EDU receipt. | Lecture par membre, contrôle du chemin et du contenu mesuré sous `OS-build/cargo`, contrôles EDU épinglés au produit. / Read individual members, verify the actual Cargo path and content, pin EDU checks to the measured product. `echecs-relecture/`, [régressions / regressions](test_verifier.py). |

**FR.** Les avertissements libLLVM de l’ancien outil et de dépréciation Python sont conservés. Comparaison des noyaux chargés avec `llvm-objcopy --strip-all` contrôlé. Aucun démarrage répété pour changer un verdict. Les modifications de traces et les contrôles de géométrie sur copies ne constituent pas des altérations du chargeur ou du firmware.

**EN.** Logs retain the older tool’s libLLVM warning and the Python deprecation warning. The loaded kernels were checked with the pinned `llvm-objcopy --strip-all`. No boot was repeated to change a verdict. Mutations of traces and geometry checks on copies leave firmware and loader data untouched.

## Portée des produits / Binary scope

**FR.** Comparaison par position avec le produit de `37985aa68d0add70d5b0ce263f86b4f5664ed91e`, détails dans le champ `elf` des mesures. L’amont gagne une requête de 48 octets. L’entrée change et le segment exécutable diffère sur 1 245 554 octets, dont 58 880 supplémentaires. Le segment en lecture seule diffère sur 4 380 216 octets. Le BSP seul diffère sur 12 354 octets exécutables, 2 875 643 en lecture seule et sept en écriture. EDU conserve le code principal et diffère sur 41 600 octets en lecture seule. Les trois produits sont exercés séparément. La présence d’une seule requête est vérifiée dans l’amont, Arm, A8 et photo, son absence dans le BSP seul, x86 et Q35 ordinaires.

**EN.** The `elf` field compares positions against the prior build above. The upstream image adds one 48-byte request. Its entry point changed. The executable segment differs at 1,245,554 bytes including 58,880 new bytes and the read-only segment at 4,380,216 bytes. BSP-only differs at 12,354 executable, 2,875,643 read-only and seven writable bytes. EDU retains the main code and differs at 41,600 read-only bytes. All three builds were exercised separately. One request was found in the upstream, Arm, A8 and photo builds and none in the BSP-only, ordinary x86 and ordinary Q35 products.

**FR.** Les cinq produits à froid conservent leur segment exécutable principal. Les segments en lecture seule diffèrent de 475 627 octets chacun pour x86 et Q35, 287 310 pour Arm, 588 151 et 588 153 pour A8 et photo. Les comparaisons des exécutables incorporés, sensibles au placement, diffèrent respectivement pour 12/30, 12/34, 13/29, 13/35 et 13/35 éléments. Leur équivalence fonctionnelle n’est pas établie. Ces produits n’emploient pas l’import privé. Ils sont inspectés sans nouveau démarrage. Aucun rejeu général du menu, d’ArmVirt, NET4, de l’OEM actif ou des hybrides. Aucun essai physique. Les essais à 384 Mio et 4 Gio ciblent la petite configuration et le passage de cadres au-delà de 32 bits. Les points 16, 32, 64 et 128 Gio ne sont pas rejoués, sans nouvelle géométrie d’anneau ou d’allocation à qualifier sur ce chemin. Le placement NVS haut n’est pas démontré.

**EN.** Main executable segments matched in five cold builds. Read-only differences cover 475,627 bytes each for x86 and Q35, 287,310 for Arm, 588,151 and 588,153 for A8 and photo. Placement-sensitive comparisons of embedded executables differ for 12/30, 12/34, 13/29, 13/35 and 13/35 entries respectively. Functional equivalence is unproven. These builds do not use the private import and were inspected without new boots. No full menu, ArmVirt, NET4, active OEM, hybrid or physical runs. The 384 MiB and 4 GiB runs target small memory and frames beyond 32 bits. No new ring or allocation geometry on this path called for 16, 32, 64 or 128 GiB runs. High NVS placement remains untested.

## Clôture / Close-out

- **FR.** Quatre séries Q35, quatre copies inactives successives retirées sous verrou, originaux inchangés, verrou libéré. Après vérification des empreintes des 71 images, contrôle de 934 liens, 337 QCOW et 300 321 fichiers de configuration et recettes de proximité jusqu’à 1 Mio. Les 38 sorties dérivées incluant ces images ont été retirées, puis deux assemblages temporaires contrôlés sur 9 186 et 9 184 entrées. Aucun retrait d’un chantier précédent.
- **EN.** Four sequential Q35 series, four temporary inactive copies removed under lock, originals unchanged and lock released. All 71 images matched their digests. The dependency review covered 934 links, 337 QCOW files and 300,321 nearby configuration files and recipes up to 1 MiB. The 38 derived outputs including these images were removed, followed by two temporary assemblies checked against 9,186 and 9,184 entries. No earlier work was removed.
- **FR/EN.** Observation du lot / observed lot 3,72 Gio/GiB. Minimum libre relevé / sampled free minimum 232,51 Gio/GiB. Après retrait / after cleanup 236,08 Gio/GiB. `OS-build` 10 470 932 Kio/KiB avant et après / before and after. Archives 141 959 656 → 142 030 964 Kio/KiB, delta +71 308 Kio/KiB. Quatre références réutilisées sur 21 produits, 55 pièces de sondes pour 35 contenus / four of 21 products referenced by digest, 55 probe files covering 35 contents. Total 135,45 Gio/GiB au-delà de la cible 100 pour préserver les preuves et dépendances / above the 100 GiB target to retain evidence and dependencies. Revue des doublons à la prochaine revue d’archives / review duplicates at the next retention review.
- **FR/EN.** NovaOS, NovaKernel, NovaDrivers, NovaNet dans cet ordre / in order. Branches locales / local branches 27, 14, 8, 5. Worktrees 17, 6, 7, 4. Références de suivi locales / local remote-tracking refs 1, 1, 1, 0. GitHub non consulté / not contacted. Un chantier coordonné avec trois contributions terminées en parallèle / one coordinated workstream with three completed parallel contributions. Trois espaces existants réutilisés, aucun nouveau. Branches et espaces des agents maintenus en attente de preuve de publication et d’ascendance, travaux suspendus et assemblages protégés inchangés / three existing worktrees reused, none created. Agent branches and worktrees retained pending publication and ancestry evidence. Suspended work and protected assemblies untouched.
