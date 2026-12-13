# Reproduction hors ligne · Offline reproduction

[FR](README.md) · [EN](README.en.md) · [Script](hotes.zsh) · [Synthèse vérifiée / Verified summary](resultats.json)

## Révisions · Revisions

| Rôle / Role | Commit |
|---|---|
| NovaOS, parent des trois apports / parent of all three contributions | `3daf75eb8f7c2c02009fecc0a032791914dbff18` |
| Dynabook · projection_invitee | `e4d042e7a1da59f3cb4e529a7909377edf20f7a2` |
| MSI · depot_invite | `79271fb51b355d3ee376d2143c3ce11a3c981d64` |
| Contrôle indépendant / Independent review · preuves_invitees | `5304ac24409870496c8c557996c7cb3c9d297645` |
| NovaOS intégré et exécuté / Integrated and tested | `bc6ffb0635085ce2296b9828c28edf2ff946b6ff` |
| NovaKernel | `c0b237afa22a8c311295fe951294ccedcb6e8677` |
| NovaDrivers | `7929b2b5ab7454f6ccdde8e34993b20811839247` |
| NovaNet | `bf3f5920e43b8e17a1a4924e844ef6739a362742` |

Les six fichiers des agents sont inchangés à l’intégration. Les neuf verrous et les projections fournisseurs sont identiques. Les preuves Git embarquées dans les reçus changent avec NovaOS. Comparer les objets à leur propre révision. La remise suivante n’ajoute que la documentation et la synthèse. Le candidat 82574L antérieur reste identifié par `a16fae5324738bc42b8ac06dc8c6abd03dd0f11e`, consolidation `bf0fc86cf3ca1fe0de87b994b34ea0abb163d292`.

All six agent files match the integrated revision. The nine locks and provider projections are unchanged. Git evidence embedded in the receipts varies with NovaOS. Compare objects to their own revision. The subsequent delivery adds only reports and the summary.

## Exécution · Run

Depuis la racine NovaOS de Foundation sur Darwin, utiliser les outils locaux existants. Fournir `SORTIE` sous le répertoire OS-build autorisé, à un emplacement neuf. Les neuf pages originales transcrites sont privées et obligatoires. Aucun accès distant. Vérifier la réserve avant assemblage et avant compilation. La recette refuse la réutilisation d’une sortie existante. Pour reproduire la référence, choisir une autre sortie et assembler le parent.

From the Foundation NovaOS root on Darwin, use the existing local tools and a new `SORTIE` under the approved OS-build directory. The private nine-page transcript is mandatory. No remote access. Check free space before assembly and compilation. Output directories must be new. For the reference, use a separate output and assemble the parent.

```zsh
set -eu
set -o pipefail
umask 077
export GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1 GIT_NO_REPLACE_OBJECTS=1
export RUSTUP_TOOLCHAIN=stable RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
export PYTHONDONTWRITEBYTECODE=1
P=$(cd .. && pwd -P)
T=$(cd ../../.. && pwd -P)
py=/opt/homebrew/bin/python3
D=novaOS/docs/validation/v025-rapprochement-p25
pages="$T/OS-archives/v025-p252b-resultats/pages.txt"
: ${SORTIE:?}
[[ -f "$pages" && "$SORTIE" == "$T"/OS-build/NovaOS/* && ! -e "$SORTIE" ]]
df -k "$T"
[[ $(df -k "$T" | awk 'END {print $4}') -ge 52428800 ]]
mkdir "$SORTIE"
mkdir "$SORTIE/tmp"
export TMPDIR="$SORTIE/tmp" NOVAOS_TMPDIR="$SORTIE/tmp"
rev=bc6ffb0635085ce2296b9828c28edf2ff946b6ff
"$py" -B components/novacoreutils.py assemble --revision "$rev" "$P/NovaCoreUtils" "$SORTIE/system" \
  --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" --novakernel-repo "$P/NovaKernel" \
  --novadrivers-repo "$P/NovaDrivers" --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
  --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"
(cd "$SORTIE/system" && "$py" -B components/novacoreutils.py check &&
 "$py" -B components/novacoreutils.py run -- /bin/zsh "$D/hotes.zsh" "$pages" "$SORTIE/qualification")
cmp "$D/resultats.json" "$SORTIE/qualification/arm64/resultats.json"
```

Le script construit la bibliothèque depuis le fournisseur contrôlé, avec la seule option `observation-efi`. Chaque pièce est vérifiée par empreinte, y compris les pages 2B et leur corps. Le [lecteur indépendant](../../../tests/vtd_natif/p25_independant.py) repart des origines et compare les enregistrements et les positions indépendamment de l’ordre en mémoire. Son attendu ne fournit aucun verdict à la sonde. Le SHA-256 qui accompagne chaque ligne est un identifiant local de la pièce contrôlée. Il ne prouve aucune origine de plateforme. Les entiers et la taille de l’entrée de la sonde sont bornés par les 7 identifiants, les deux cardinalités, 3 ouvertures et 2 déclarations au maximum. Toute entrée excédentaire, incomplète ou de provenance mélangée est refusée par le transport ou le contrôle commun. Seule la synthèse peut quitter l’espace de travail privé du lot.

The script builds the checked provider library with only the `observation-efi` feature. Input digests include both the 2B transcript and its body. The [independent reader](../../../tests/vtd_natif/p25_independant.py) parses the originals afresh and compares anchored records regardless of in-memory order. Its expected result never feeds the probe. The SHA-256 carried on each line scopes local identifiers to a checked record without authenticating a platform. The probe accepts seven identifiers, two cardinalities, at most three openings and two declarations. Excess, incomplete or mixed-source input is rejected by transport or the common check. Keep the full output private.

## Mesures et contrôles · Measurements and checks

| Darwin · Python 3.9.6 · rustc 1.99.1 | ARM64 | x86_64 Rosetta |
|---|---:|---:|
| Dynabook / MSI | 8 + 7 | 8 + 7 |
| Relecture indépendante avec rapport / Independent replay with report | 12 | 12 |
| Raccord et régressions / Integration and regressions | 11 | 11 |
| Total avec entrées / With inputs | 38 | 38 |
| Découverte sans paramètres, recouvrement / Discovery without arguments, overlaps | 12, 3 classes omises | 12, 3 classes skipped |
| NovaKernel sur assemblage parent, ordinaire puis observation / Parent assembly, default then observation | 51 + 52 | 51 + 52 |

Référence NovaKernel dans l’assemblage parent contrôlé, par cible `aarch64-apple-darwin` et `x86_64-apple-darwin`, sans puis avec `--features observation-efi`. Reference command per target, first default then with that feature.

```zsh
cargo test --locked --offline --manifest-path novaOS/boot/diagnostic-5u/Cargo.toml \
  --target "$cible" --target-dir "$SORTIE/OS-build/tests"
```

Les contre-épreuves modifient uniquement des copies en mémoire. Elles couvrent l’ordre, les identités locales, les empreintes, les changements de compte, les doublons, les images partagées, le STOP, la substitution d’un relevé, les bornes et le refus effectif par la sonde. Les deux sorties sont identiques entre ISA et la synthèse est reproduite sous Python optimisé. Aucune structure partagée modifiée. Les anciennes validations de pile, de l’ABI 48 et des 40 + 30 refus restent à leur révision [82574L](../v025-agents-efi/reproduire.md). Aucun rejeu des cartes, VM, matrices mémoire ou menus. Seuls des programmes hôtes ont été ajoutés.

Negative tests mutate in-memory copies only. They cover ordering, local identities, digests, counts, duplicates, shared images, STOP, cross-record substitution, bounds and actual probe refusals. Both outputs match across ISAs and optimized Python reproduces the summary. No shared layout changed. Prior stack checks, 48-selector ABI and 40 + 30 refusals stay at the [82574L revision](../v025-agents-efi/reproduire.md). No hardware, VM, memory matrix or menu replay. All new programs are host-only.

**Incidents.** Avant commit, la découverte créait `Raccord` sans les attributs renseignés par la ligne de commande. Le premier échec `AttributeError: pages` est conservé. Prérequis explicites et régression `Decouverte` sur les deux ISA. La correction précède le premier commit du lanceur. Au bilan, deux hypothèses de lecture du reçu ont été corrigées. Le champ NovaOS est un SHA et les objets d’historique diffèrent par intégrateur. Les 4 + 13 + 5 arbres et commits associés ont été vérifiés pour chacune des deux révisions. Aucun produit modifié.

**Incidents.** Before commit, discovery created `Raccord` without its command-line attributes. The first `AttributeError: pages` was retained. Explicit prerequisites and permanent discovery regression on both ISAs. Fixed before the first launcher commit. Two receipt comparison assumptions were corrected during reconciliation. NovaOS is a SHA and history is integrator-specific. All 4 + 13 + 5 trees and corresponding commits were checked for both revisions. Products unchanged.

## Empreintes · SHA-256

| Objet / Item | SHA-256 |
|---|---|
| Sonde ARM64 | `145caefbd83c9dfad22e653b4751c65ce7b4330c6bc67ff8c8e5b70729ee8a36` |
| Sonde x86_64 | `f9c690b2daab916467be17cf136da19cb907bd81128dc8c0c17b605a01fee749` |
| Remise plateforme Rust / Shared code | `7d9760eb7f341fab37cdb75e9d52c4f087d92ebeca55012cc54c7c51b64e33c7` |
| Rapport privé régénérable / Reproducible private report | `65f73d90848f596b59fc8ceafc0c41af907ea43047ae5ba835d7fc213b07c436` |
| Synthèse / Summary | `d298eead677907c05cbc993f5e85abee985aa6ca86533adfa182c3ad709ba2ca` |
| Journal / qualification | `87f0cbe1d23eb17ed5ebffd23927f85c2fb1337dd4c99d865604005658551846` |
| Reçu / recu.json | `a5a114071517ced39affe4ab66f20fce2294251150e428e2ee62f451fd80ce7b` |
| MANIFESTE | `f41d89bdc5ed1a48c558c745956d472cab828948b5044c432cfe29850d966fa6` |

`OS-archives/v025-rapprochement-p25-1213` · `shasum -a 256 -c MANIFESTE` · 50 entrées contrôlées / checked files. Les empreintes de binaire identifient les produits mesurés. Comparer les rapports au rejeu. Binary hashes identify the measured build. Compare reports on replay.

**Bilan.** Un seul chantier, trois contributions parallèles vérifiées sur des worktrees réutilisés. NovaOS, Kernel, Drivers, Net, dans cet ordre, 42/14/8/5 branches locales, 17/6/7/4 worktrees, 1/1/1/0 références distantes en cache. Totaux GitHub non consultés. Filiations locales non publiées, archives et suspensions préservées. Aucun banc pris. Les deux assemblages temporaires de 9 244 et 9 254 fichiers hors reçus et les dérivés ont été vérifiés avant retrait. 1 887 816 Kio retirés. OS-build revenu à 10 470 932 Kio. Archives +888 Kio, 135,75 Gio au total. Revoir les références historiques au prochain point de conservation, sans suppression automatique. Espace libre relevé de 234,57 à 233,61 Gio, minimum 231,82 Gio.

**Resources.** One effort, three verified parallel contributions in reused worktrees. NovaOS, Kernel, Drivers, Net respectively have 42/14/8/5 local branches, 17/6/7/4 worktrees and 1/1/1/0 cached remote references. GitHub counts were not queried. Unpublished history, archives and suspended work preserved. No bench acquired. Both temporary assemblies of 9,244 and 9,254 files excluding receipts and their derivatives were verified before removing 1,887,816 KiB. OS-build returned to 10,470,932 KiB. Archives grew by 888 KiB to 135.75 GiB. Review historical dependencies at the next retention checkpoint. Free space went from 234.57 to 233.61 GiB, with a 231.82 GiB minimum.
