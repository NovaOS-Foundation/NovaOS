# Reproduire les essais du titulaire OEM / Reproducing the OEM guest tests

11 décembre 2026 · [FR](README.md) · [EN](README.en.md)

## Relecture hors ligne / Offline verification

Depuis le dépôt intégrateur Foundation à la pointe documentaire livrée, définir `PREUVES` vers l'archive privée `OS-archives/v025-titulaire-invite-1211` et `LAB` vers le Python de laboratoire déjà qualifié. Aucune VM ni dépendance réseau. Le lecteur ne modifie pas l'archive. Les empreintes identifient les pièces de cette campagne. Elles ne certifient pas un démarrage physique.

At the delivered NovaOS documentation revision, set these variables to the private archive and the qualified laboratory Python. The following commands verify the exact artifacts and the original observations without writing to the archive.

```zsh
set -eu
set -o pipefail
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
: ${PREUVES:?} ${LAB:?}
V=novaOS/docs/validation
D=$V/v025-titulaire-invite
(cd "$D" && shasum -a 256 -c SHA256SUMS)
(cd "$PREUVES" && shasum -a 256 -c FIN.sha256 && shasum -a 256 -c MANIFESTE)
"$LAB" -B "$D/verifier.py" "$PREUVES" | cmp - "$D/resultats.json"
"$LAB" -B "$V/v025-lot-actif/recus.py" "$PREUVES" "$PREUVES/reprise" | cmp - "$D/net4.json"
```

Les 165 entrées de MANIFESTE sont liées au reçu de nettoyage par `FIN.sha256`. SHA-256 de ce dernier fichier = `096b3f6a948b5d10f4a6488a9a1fb1c17fad759345b9a1bc9c1cd3f67ae122bc`. Les ELF OEM bruts, incorporés et chargés sont dans `elf-2`. Les ELF NET4 sont dans `produits`, les exécutables hôtes dans `hotes-exacts` et les noyaux ordinaires témoins et candidats dans `separation`. Le rôle et la condition de conservation figurent dans `CONSERVATION.md`. Aucune image de VM n'est archivée.

The frozen launcher, per-boot inputs, serial output and firmware receipts are under `qa1`. Its six subdirectories are independent boots. `net4` and `reprise` contain the separate NET4 runs and offline verdicts. `executables.sha256` identifies the retained executables. No firmware store or disk image is needed to verify the traces.

## Construction et campagne OEM / Building and booting the OEM profile

Employer les neuf dépôts fournisseurs aux révisions des verrous mesurés. Utiliser l'environnement et les outils locaux vérifiés de la [recette des anneaux invités](../v025-anneaux-invites/env.zsh). Définir `LOT` avec un nom disponible sous OS-build/NovaOS, `ARCHIVE` avec une **nouvelle** destination privée, `LAB` avec le Python qualifié et `LIM` avec l'archive Limine identifiée dans la recette PCIe. Le constructeur refuse une combinaison de profils non admise. Une seule vCPU est admise par le scénario. La réserve minimale permanente est 30 Gio. La recette vérifie une marge de lancement de 50 Gio.

Use local locked providers and the existing QEMU/LLVM tools. The paths used for a build can affect an ELF. Use fresh destinations and retain the new hashes. These are new runs, even if a hash matches. The commands below run the six Q35 cases sequentially, with one inactive temporary firmware store, the shared lock and PK/KEK/db/dbx checks for each boot. Never run them on the archived output.

```zsh
set -eu
set -o pipefail
umask 077
cd -P .
: ${LOT:?} ${ARCHIVE:?} ${LAB:?} ${LIM:?}
export LOT ARCHIVE LAB LIM GIT_ALLOW_PROTOCOL=file
D=novaOS/docs/validation/v025-titulaire-invite
source novaOS/docs/validation/v025-anneaux-invites/env.zsh
[[ ! -e "$a" && ! -L "$a" && ! -e "$b" && ! -L "$b" ]]
espace
mkdir "$a" "$b"
mkdir "$b/tmp" "$b/OS-build"
controle
print -r -- a0d3554e35d7995c84c6ed17936173e3511da1c2 >"$a/mesure-2"
shasum -a 256 components/*.lock.json >"$a/locks-2"
[[ $(wc -l <"$a/locks-2") -eq 9 ]]
/bin/zsh "$D/construire.zsh" 2
/bin/zsh "$D/campagne.zsh" 2 qa1
cp "$Q/tgp/stage/NOVAOS.ELF" "$a/elf-2/"
"$LAB" -B "$D/verifier.py" "$a"
controle
```

Dans le lancement initial, le fichier `qa1/oem_q35.py` a été figé avant toute VM. L'exécution du lecteur isolé par processus est passée par le Python du banc. Le contrôle `avant/apres` de la liste des onze entrées inclut le chargeur Limine avant incorporation de la configuration. Les six empreintes EFI après incorporation figurent dans les reçus de chaque scénario.

* Pour les tests hôtes, depuis le même assemblage, utiliser `run "$py" -B "$V/reservation.py" "$b/OS-build/reservations"`, puis `run "$py" -B "$F/hotes.py" "$b/OS-build/host"`. Les appels précis des deux lecteurs nécessitant les pièces privées, du test de prise et du registre ABI sont dans `hotes.zsh` de l'archive. Conserver les journaux et les exécutables des deux ISA.
* Pour la séparation des profils, `/bin/zsh "$D/separation.zsh"` teste cinq combinaisons interdites, construit deux noyaux ordinaires et compare leurs marqueurs à ceux du profil OEM. Conserver la sortie standard et les journaux détaillés. Le contrôle ELF à chemin identique est décrit par `temoin-ordinaire-2.zsh` et `controle-ordinaire.py` dans les preuves.
* Pour NET4, les scripts archivés `net4-construction.zsh`, `net4-invites.zsh` et `net4-reception.zsh` identifient la construction et le déploiement distincts et les lecteurs de chaque architecture. Les anciens témoins utilisés pour comparer les ELF viennent de `OS-archives/v025-rangs-oem-1211`. Les entrées figées et les reçus identifient la série de huit démarrages, six OEM et deux NET4.
* En fin de campagne ou sur échec, vérifier l'arrêt des VM, les reçus firmware, le retrait des copies, les originaux et la libération du verrou. Archiver et relire les preuves avant de retirer les images et les seuls intermédiaires dont les lecteurs et dépendances ont été vérifiés. Ne pas réutiliser un nom occupé.

The host commands above exercise the Darwin ARM64 and Rosetta x86_64 suites. Keep their results separate from the guest proofs. The archived separation, matched-path build and NET4 scripts identify the exact comparison inputs. Check firmware and lock state even after a failure, verify the archive, and remove temporary outputs only after checking their consumers.
