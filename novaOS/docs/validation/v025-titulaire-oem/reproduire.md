# Reproduction hors matériel / Offline reproduction

Depuis la racine physique de NovaOS au commit documentaire, sur Darwin ARM64 avec Rosetta, les neuf fournisseurs locaux et la chaîne déjà qualifiée. Les recettes figent la révision mesurée et contrôlent les outils par [empreintes](../v025-pcie-autonome/outils.sha256). Utiliser des dossiers neufs, hors dépôt. Aucun téléchargement, aucune image de PC ni aucune opération sur un support physique. Une réservation OEM n'est exercée que dans le processus hôte de test.

From the physical path of the NovaOS checkout at the documentation commit, on Darwin ARM64 with Rosetta and the nine local stores. Use fresh directories outside the checkout. The recipes pin the measured commit and check the existing toolchain against the hashes above. No downloads, PC images or physical media. OEM reservation runs only in the host test process.

| Entrée / Input | Valeur / Value |
|---|---|
| NovaOS témoin / baseline | `65160cc233255c09367a8d5ad446ccb718e285cf` |
| NovaKernel témoin / baseline | `4899b67aaf4d8aebdb90a8504d49dcb56fc392b1` |
| NovaOS mesuré / measured | `6c0ad44b7c6ac0fcff7b9998f15c605532efe723` |
| NovaKernel mesuré / measured | `dd632951787999f6e22e8fa43697f442184bf9d7` |
| NovaDrivers | `e166f119f2294446e3767ccb8ce14d7d8847be97` |
| NovaNet | `2ec802c3eac30bafda509eaa32a383b2714567de` |

Préparer les variables d'environnement absolues existantes. `TOP` est le parent commun des répertoires de travail, `LOT` un préfixe neuf sans chemin, `ARCHIVE` le répertoire neuf de preuves, `LAB` le Python avec virt.firmware, `LIM` l'archive Limine, `OEM` et `RAPPORTS` les dossiers privés DMAR et trajets déjà collectés. Protéger les preuves. Maintenir 30 Gio disponibles, la recette demande 50 Gio avant les phases lourdes. Vérifier la disponibilité du banc avant chaque groupe et ne jamais modifier une recette pendant son exécution.

Set absolute environment paths in advance. `TOP` is the common parent, `LOT` a new simple prefix, `ARCHIVE` the new evidence directory, `LAB` the Python interpreter with virt.firmware, `LIM` the Limine archive, `OEM` and `RAPPORTS` the existing private DMAR and route reports. Preserve 30 GiB free, with 50 GiB checked before large phases. Check bench availability before each group and freeze launchers until completion.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${TOP:?} ${ARCHIVE:?} ${LOT:?} ${LAB:?} ${LIM:?} ${OEM:?} ${RAPPORTS:?}
export TOP ARCHIVE LOT LAB LIM OEM RAPPORTS
export GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1 GIT_ALLOW_PROTOCOL=file
export PYTHONDONTWRITEBYTECODE=1
D=novaOS/docs/validation/v025-titulaire-oem
J=novaOS/docs/validation/v025-liaison-remise
(cd "$D"; shasum -a 256 -c SHA256SUMS)
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
espace
mkdir "$b" "$a"
mkdir "$b/tmp" "$b/OS-build"
controle
assemble 65160cc233255c09367a8d5ad446ccb718e285cf "$b/temoin" >"$a/assemblage-avant"
cp "$b/temoin/components/.novacoreutils.json" "$a/recu-avant.json"
zsh "$J/construire.zsh" avant
zsh "$D/qualifier.zsh" >"$a/qualification" 2>&1
zsh "$J/passif.zsh"
zsh "$D/chaine.zsh"
controle
zsh "$D/invite.zsh" >"$a/campagne-net4" 2>&1
controle
zsh "$D/temoin.zsh" >"$a/campagne-temoin" 2>&1
controle
zsh "$J/construire.zsh" apres
"$py" -B novaOS/docs/validation/v025-reservation-oem/elf.py "$b" >"$a/produits.json"
"$LAB" -B "$D/relire.py" "$a" | cmp - "$a/temoin82574/resultats.json"
"$py" -B "$D/bilan.py" "$a" >"$a/resultats.json"
(cd "$D"; shasum -a 256 -c SHA256SUMS)
controle
```

## Provenance et limites

* Lecteur corrigé `7ec372bb7e8cf02f14d13d43acd55b6d105bd7ec`. Les lancements ont utilisé le commit mesuré ci-dessus. L'assemblage est identique pour l'hôte et les trois profils 82574L, et le reçu du second assemblage NET4 est identique octet par octet. Les outils de relecture et rapports se trouvent au commit documentaire. Les empreintes identifient cette exécution. Le temps, les PID hôtes et les chemins peuvent faire varier les journaux. Ne pas exiger une reconstruction binaire identique.
* Après les deux démarrages NET4, la contre-épreuve 793 a échoué sur Q35. Introduite en `6c0ad44b`, elle ajoutait les caractères littéraux barre oblique inverse et n. Aucun nouveau début de ligne TIT n'était créé. Le test corrigé duplique la ligne complète de solde de la génération 9. Le lecteur de fond reste inchangé. Après les trois démarrages 82574L, le premier archivage a échoué à l'import de conserver car le chemin remontait d'un niveau de trop peu. Correction du chemin local. La première synthèse hors ligne attendait quatre entrées sur les deux profils. Elle exige maintenant aussi SecureBootEnable et CustomMode sur Q35, où ces deux éléments sont suivis. Les deux originaux inactifs ont gardé leurs empreintes. Les contrôles avant et après chaque démarrage ont réussi. Copies retirées et verrou libéré.
* Aucun lanceur modifié pendant une exécution. Les cinq séries brutes ont gardé leurs empreintes avant et après relecture. Le premier lanceur NET4 (SHA-256 `8d5946c7d265b80007923e99d2a41c2d64e4f2cfc1771fac15a0964a83f0f69b`) et les premières erreurs restent en archive privée. La recette consolidée sépare à présent la boucle VM historique de la relecture. Les phases ont été vérifiées séparément, sans second lancement global. Pour relire les séries NET4 pendant que l'assemblage existe, exécuter `zsh "$D/relire-net4.zsh"` avec les mêmes variables. Pour relire les reçus conservés, exécuter les deux commandes de lecture ci-dessus avec le chemin d'archive d'origine. Le contrôle final exige les objets Git locaux des deux révisions. Conserver les preuves, vérifier leurs sommes et les lecteurs des images avant tout retrait de temporaires.
* La recette sérialise les contrôles. Les tests de verrou indépendants se sont terminés en parallèle de NET4, sans autre VM. 384 Mio suffisent ici pour le changement de propriété et de clôture. Aucune conversion d'adresse, nouvelle géométrie ou politique d'allocation. Pas de rejeu à 4/16/32/64/128 Gio, ni de mesure de pression. Le relais autonome NVMe/AHCI entre directement dans `hardware::relais::executer` depuis `main.rs` sous suite-pcie et quitte le banc hors du cycle Child/PORTAL. Aucun changement de ses entrées fonctionnelles. La preuve historique reste limitée à sa révision. Aucun nouveau démarrage de ce relais, du menu physique ou des profils NET3. NET4 exerce les événements communs aux deux architectures.
* Comparaison de six produits. Seul modele.elf a les mêmes segments et octets contrôlés. Les produits Arm, x86, Q35, live-admission-a8 et photo-decodeurs diffèrent. Aucune équivalence binaire ou exécution des deux derniers n'en est déduite. Avertissement de construction sur les deux bases, rust-objcopy ne charge pas libLLVM.dylib. La passe explicite llvm-objcopy et les contrôles des produits réussissent. Aucune installation.

## Provenance and limits

The corrected test at `7ec372bb7e8cf02f14d13d43acd55b6d105bd7ec` duplicates the actual generation 9 settlement. The measured revision originally appended a literal backslash and n. This did not create a new TIT line and offline mutation 793 failed on Q35 after both boots. The underlying reader is unchanged. The first 82574L archive import used the wrong parent directory after all three runs. The corrected path loads the existing helper. The summary now checks four firmware entries on Arm and also SecureBootEnable and CustomMode on Q35. All five original serial hashes survived reprocessing. Each boot passed its before/after checks. Both inactive originals retained their digests, copies were removed and the lock released. No runner changed mid-run. The consolidated recipe separates the historical VM loop from corrected offline checks. The stages were verified separately without another full campaign.

The recipe serializes independent checks. Lock validation overlapped NET4 without concurrent VMs. The 384 MiB tests exercise ownership and settlement. No address conversion, geometry or allocation policy change warranted 4/16/32/64/128 GiB or pressure tests. The standalone NVMe/AHCI handoff calls hardware::relais::executer and exits outside the Child/PORTAL path. Its historical evidence retains its original scope. No new standalone storage, PC menu or NET3 run. NET4 exercises the affected shared path. Only modele.elf matched in the six-product comparison. No binary equivalence for Arm, x86, Q35 or either passive build. A rust-objcopy warning about libLLVM.dylib occurred on both builds. Explicit llvm-objcopy and product checks passed. No installation. Preserve private inputs, digests and evidence, then check dependencies before removing temporary builds.
