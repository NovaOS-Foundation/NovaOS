# Qualification et reproduction / Qualification and replay

[FR](README.md) · [EN](README.en.md) · [Photographies transcrites / derived counts](observations.json) · [Invités / guests](invites.json) · [Empreintes des sources / source hashes](references.sha256)

## Révisions locales / Local revisions

| Rôle / role | Commit |
|---|---|
| NovaOS départ / baseline | `e968b5163416f2807bc6665d77199411070afbb9` |
| NovaOS test seul / failing witness | `273ebdbb1d016f64becf1958f1d5d4b18b0dfc93` |
| NovaDrivers avant / before | `430d042a9008cf6283e6d68d035dbc8d2bc6ea2b` |
| NovaDrivers corrigé / fix | `16341b839b10859e6d8778e13ea8354c943c44a2` |
| NovaKernel inchangé / unchanged | `ccd2d20b7d363c9298a47f24ea80fe9200d0226b` |
| NovaOS mesuré / executed | `2e5d683a747ba21e8e3e983ccec16b7c82b28f9c` |

La revue suivante ajoute uniquement ce dossier. Le seul verrou modifié est NovaDrivers, SHA-256 `93a8f6f0db1a45ddfbdb611e2962c9da2f863af042c6fcc55c0c9503599ba596`. Un enfant direct remplace phy.rs, silicium.rs et port.rs. Aucun changement de droit, d’ABI, de producteur privilégié ou de diagnostic EFI livré.

The following review adds this folder only. The sole changed lock is NovaDrivers (digest above). One direct child replaces the three named files. No permission, ABI, privileged producer or delivered EFI diagnostic change.

## Défaut et résultats / Defect and results

Le défaut du décodeur direct et de Port::lien est présent dès leur introduction NovaOS `709f7d4296121ccd8becf2e845f4d9012ea7d7a9`, projetée dans NovaDrivers `87ea0d44b6990e91a08cc255df1fe99f1bb81084`. Le témoin échoue sur Darwin ARM64 (45 succès, un échec, deux entrées privées différées). Sur cinq cas par profil, trois rendaient Actif et acceptaient une proposition TX. Les deux autres rendaient Coupe ou Negociation sans quarantaine. Arrêt du témoin avant Rosetta. Le correctif partage le contrôle de faute entre sondages et décodeur TGP/ALX. Un mot FFFF seul reste invalide, une faute valide dans l’autre mot reste décisive. Le test vérifie refus, bail étranger inoffensif, conservation des comptes, interdiction de sceller et témoin positif. Cette anomalie a été exercée sur hôte, sans registre réel.

The direct decoder and Port::lien already had the defect at the two introductions above. The ARM64 witness stopped before Rosetta with 45 passes, one failure and two deferred private cases. Three of five cases per profile returned active and accepted a TX proposal. The others returned down or negotiating without quarantine. Polling and supplied states now share the remote fault check for TGP/ALX. FFFF alone remains invalid. A genuine fault in the other sample still wins. The regression covers rejection, stale lease isolation, outstanding counts, refusal to seal and positive operation. This fault was exercised on the host without real registers.

| Contrôle / check | Résultat nouveau / new result |
|---|---|
| Darwin ARM64 natif et x86_64 Rosetta, par ISA / per ISA | 46 tests Ethernet réussis / passed. Deux entrées privées exécutées séparément / two private cases separately exercised |
| Lecteurs / readers | P25-1 × 8, P25-2 × 9, P25-2B × 12 dont les 9 communs / including 9 shared, par ISA |
| Relecture physique / physical reread | P25-2 MSI complet, ancien STOP Dynabook conservé, 17 altérations du complément refusées / MSI selection complete, old Dynabook STOP retained, 17 mutations rejected |
| DMAR et trajets / paths | Deux inventaires relus, 7 ponts et 70 sens inchangés, deux refus / two inventories, unchanged bridges and directions, both refused |
| Assemblage, ABI / assembly, ABI | 9 contrôles communs, 2 chaînes de succession, 9 ABI, 5 fiches, 257 fonctions, 48 sélecteurs, 12 paires FR/EN |
| Q35 Ring 3 et ArmVirt GICv2 EL0, par ISA / per ISA | 384 Mio, 9 cycles, 18 processus, 2 restitutions, 7 rétentions. 30 altérations de traces refusées hors invité / trace mutations rejected outside guest |

Acteurs et noyaux reconstruits hors ligne, Rust/Cargo 1.99.1. Les deux invités ont réellement exécuté le parcours isolé sur représentations RAM sans NIC. Comparaison exacte des 1 771 lignes BAIL de chaque ISA avec son témoin P25-2B. Le nouveau cas de faute directe reste un test hôte. Les copies inactives ont été retirées sous verrou, avec contrôles des originaux et des bases protégées. Aucune attribution à un contrôleur physique. Les profils 4/16/32/64/128 Gio sont omis car aucun changement d’allocation ou de traduction. Menus, UTM, 82574L dédié, nouvelle image EFI, Secure Boot et matériel non exercés. Aucune fusion.

Both actors and kernels were rebuilt offline. Guests ran the isolated path on RAM representations with no NIC. The 1,771 BAIL lines per ISA match their P25-2B witness exactly. The new direct fault case remains host-only. Inactive copies were retired under lock with original and protected database checks. No physical inference. No allocator or translation change warrants 4/16/32/64/128 GiB reruns. Menus, UTM, dedicated 82574L, a new EFI image, Secure Boot and hardware were not exercised. No merge.

## Relecture sans démarrage / Replay without booting

Depuis ce dossier, définir PHOTO (archive privée de cette revue) et OLD (archive P25-2B mesurée à e4567c16). Comparer visuellement les neuf originaux. Les calculs ne font pas de reconnaissance de caractères. Les JSON exacts concernent ces archives, les reçus de nouvelles constructions peuvent différer.

From here set PHOTO to this private archive and OLD to the earlier P25-2B evidence at e4567c16. Compare all nine originals visually. The readers do not perform OCR. Exact JSON comparisons apply to the retained archives. New build receipts can differ.

```sh
set -eu
shasum -a 256 -c SHA256SUMS
(cd "$PHOTO" && shasum -a 256 -c photos.sha256 && openssl dgst -sha256 corps pages.txt)
python3 -B ../../../../boot/passif-gestion/complement.py < "$PHOTO/pages.txt"
python3 -B relire.py "$PHOTO/pages.txt" | cmp - observations.json
python3 -B invites.py "$OLD" "$PHOTO" | cmp - invites.json
(cd ../../v025-p25-2/resultats && shasum -a 256 -c SHA256SUMS && python3 -B relire.py)
```

## Reconstruction laboratoire / Lab rebuild

Reprendre les [prérequis et outils](../reproduire.md) et les [règles invités](../../v025-efi-reel/reproduire.md). Utiliser un checkout propre à la révision mesurée avec les objets auxiliaires et les neuf magasins locaux. Prévoir 20 Gio au-delà des 30 Gio réservés. La preuve privée contient les scripts de la campagne et les empreintes des outils. Vérifier les chemins locaux, les deux entrées privées et les prérequis du verrou avant usage. Ne jamais réécrire une archive. Pour reproduire seulement le défaut, employer le commit témoin et un répertoire neuf, assembler puis lancer hotes.py. Exiger l’échec de faute_distante_sur_etat_fourni.

Use the linked prerequisites, a clean measured checkout with auxiliary objects, nine local stores and 20 GiB above the 30 GiB reserve. The private evidence includes campaign scripts and tool digests. Check local paths, private inputs and lock prerequisites. Never write into a retained archive. To reproduce the defect use the witness commit in a separate fresh directory, assemble and run hotes.py. Expect the named regression to fail.

Depuis la racine physique de NovaOS, avec TOP physique, ID inédit sans séparateur et PHOTO absolu. Réserver les deux dernières commandes aux seuls passages invités autorisés sur les magasins inactifs, contrôle exclusif partagé, bases avant/après, retrait et vérification des originaux obligatoires.

From the physical NovaOS root set physical TOP, fresh single-component ID and absolute PHOTO. The last two commands require authorised lab runs with inactive stores, the shared exclusive lock, before/after checks of protected variables, retirement and original checks.

```zsh
set -eu
set -o pipefail
umask 077
t=$TOP
b=$t/OS-build/NovaOS/$ID
mkdir "$b"
mkdir "$b/tmp" "$b/OS-build" "$b/evidence"
a=$b/evidence
cp "$PHOTO"/{prepare.zsh,env.zsh,host.zsh,gates.zsh,isolation.zsh,outils} "$a/"
source "$a/prepare.zsh"
shasum -a 256 -c "$a/outils"
assemble >"$a/assemble"
cp "$S/components/.novacoreutils.json" "$a/tech.json"
(source "$a/host.zsh") >"$a/host" 2>&1
for arch in aarch64 x86_64; do
  for feature in '' complement; do
    run cargo test --offline --locked --lib --features "$feature" --target "$arch-apple-darwin" \
      --manifest-path novaOS/boot/passif-gestion/Cargo.toml --target-dir "$b/OS-build/tests"
  done
done
(source "$a/gates.zsh") >"$a/gates.log" 2>&1
run "$py" -B "$F/construire_isolation.py" >"$a/tech-build" 2>&1
(source "$a/isolation.zsh") >"$a/isolation.log" 2>&1
```

Conserver et vérifier les preuves utiles puis retirer les seuls intermédiaires libres de dépendances. Keep and verify necessary evidence before retiring unused intermediates.

## Références / References

* [Linux MII, bit 4](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/include/uapi/linux/mii.h#L59), [état mémorisé](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/phy/phy_device.c#L2542), [e1000e](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/intel/e1000e/phy.c#L1780), [alx](https://github.com/torvalds/linux/blob/97d73c8251226cf27cc6656b4c542869bb8c69fa/drivers/net/ethernet/atheros/alx/hw.c#L871).
* [FreeBSD MII](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/mii/mii.h#L79), [double lecture](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/mii/mii_physubr.c#L305), [e1000](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/e1000/e1000_phy.c#L2372), [alc](https://github.com/freebsd/freebsd-src/blob/833d39bd2e38421a14ea489a956261a0fa993fbc/sys/dev/alc/if_alc.c#L410).
* [EDK II NetworkPkg](https://github.com/tianocore/edk2/tree/edk2-stable202502/NetworkPkg), fichiers INF et points d’arrêt cités dans les rapports. Les correspondances de GUID restent des indices. La quarantaine est une décision propre à NovaOS. Aucun code tiers importé. GUID matches are clues. Quarantine is NovaOS policy. No third-party code imported.
