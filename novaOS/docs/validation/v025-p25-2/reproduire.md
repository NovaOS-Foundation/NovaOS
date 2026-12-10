# P25-2 · Rejeu hors ligne

[FR](README.md) · [EN](README.en.md) · [Mesures](mesures.json) · [Identité](identite.json)

Utiliser le checkout Foundation avec ce rapport pour les lecteurs. Pour retrouver le reçu exact, sélectionner le commit technique `f21839d5db7aeabb408db93c433eec0e4dd889a7` avec l’option --revision de l’assembleur. Conserver les objets historiques auxiliaires locaux pour le registre. NovaDrivers doit contenir le successeur, y compris ses parents. Aucun remplacement par les pointes mobiles. Les nouvelles pièces de revue ne participent pas au binaire.

Prévoir les outils préinstallés du banc Darwin ARM64 avec Rosetta, Rust et Cargo 1.99.1 stable, les cibles Darwin des deux ISA et x86_64-unknown-uefi, Python 3.14 et le Python 3.12 avec virt-firmware déjà qualifié dans LAB. Pour l’isolation, ajouter les deux cibles bare metal, LLVM et l’archive Limine 10.8.5 vérifiée dans LIM. Vérifier les chemins, les empreintes des outils et les magasins inactifs avant la campagne. Conserver 30 Gio libres en plus du pic estimé de 12 Gio. Travailler dans un emplacement neuf à la profondeur exacte indiquée pour la résolution du verrou partagé. Ne jamais utiliser un magasin actif.

Depuis la racine physique de NovaOS Foundation, avec StudioProjects dans TOP, OUT nom simple inédit et LAB absolu. Les recettes utilisent seulement des fichiers ordinaires de laboratoire. Ne jamais donner un périphérique comme entrée ou sortie.

```sh
set -eu
umask 077
P=$(cd .. && pwd -P)
O=$(pwd -P)
B="$TOP/OS-build/NovaOS/$OUT"
mkdir "$B"
mkdir "$B/tmp" "$B/OS-build" "$B/livraison"
B=$(cd "$B" && pwd -P)
S="$B/system"
export TMPDIR="$B/tmp" NOVAOS_TMPDIR="$B/tmp" CARGO_NET_OFFLINE=true
export PYTHONDONTWRITEBYTECODE=1 GIT_NO_REPLACE_OBJECTS=1 GIT_NO_LAZY_FETCH=1
export RUSTC="$(rustup which --toolchain stable rustc)"
export RUSTDOC="$(rustup which --toolchain stable rustdoc)"
export PATH="$(dirname "$RUSTC"):/opt/homebrew/opt/llvm/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin"
unset CARGO_TARGET_DIR
H=novaOS/boot/passif-gestion
V="$O/novaOS/docs/validation/v025-p25-2"
py=$(command -v python3)
"$py" components/novacoreutils.py assemble "$P/NovaCoreUtils" "$S" \
  --novafs-repo "$P/NovaFS" --novasdk-repo "$P/NovaSDK" \
  --novakernel-repo "$P/NovaKernel" --novadrivers-repo "$P/NovaDrivers" \
  --novashell-repo "$P/NovaShell" --novanet-repo "$P/NovaNet" \
  --novaauth-repo "$P/NovaAuth" --novakeystore-repo "$P/NovaKeyStore"
run() { (cd "$S" && "$py" components/novacoreutils.py run -- "$@"); }
for isa in aarch64 x86_64; do
  run cargo test --offline --locked --lib --target "$isa-apple-darwin" \
    --manifest-path "$H/Cargo.toml" --target-dir "$B/OS-build/tests"
done
run "$py" "$H/construire.py"
"$py" "$V/conditionner.py" "$B/OS-build" "$B/livraison"
cmp "$B/livraison/identite.json" "$V/identite.json"
run "$LAB" "$H/laboratoire.py" "$B/OS-build/q35"
"$py" "$V/verifier.py" "$B/OS-build/q35"
(cd "$S" && PATH="/usr/bin:$PATH" "$py" components/check_sdk_registry.py "$O")
```

Le conditionnement utilise gzip niveau 6, nom vide et date zéro. Une bibliothèque différente peut changer le flux comprimé. En cas d’écart, suspendre toute substitution, comparer séparément PE, notices et brut. Les sommes publiées identifient la livraison précise. La recette vérifie PE x64, absence de répertoire de certificats, GPT, FAT et contenu. La comparaison de deux constructions locales ne prouve pas une reproductibilité sur une autre chaîne.

Le banc vérifie l’image avant et après chaque passage. D/M/X/Y incorporent l’application livrée octet pour octet et ajoutent des protocoles de test dans la base OVMF. Aucun de ces quatre disques ne doit quitter le banc. Le contrôle QMP exige une extinction invitée et une capture par page. Inspecter visuellement tous les PPM. Le lecteur indépendant vérifie aussi l’ordre, la somme et la cohérence des glyphes dans la grille VGA 1280×800 propre à ce profil. Les identifiants locaux, temps et empreintes d’écran ne sont pas des constantes de plateforme. Les archives privées conservent les PPM compressés sans perte et les traces, sans image de test.

### Autres contrôles

* 26209512 construit puis 82a756cc exécute les quatre premiers témoins avec le même code. bed468e9 ajoute le gestionnaire réel de racine et les chemins complets. Ses quatre démarrages sont distincts. Le sous-système fictif initial ne correspondait à aucune des deux cartes inventoriées. La pointe technique impose maintenant les valeurs archivées et refuse cette autre variante dans Y. Les neuf tests du candidat sont exécutés sur chaque ISA hôte.
* À bed468e9, double contrôle de chaîne et neuf tests communs via `components/test_successor_chain.py` et `components/test_novacoreutils.py` avec les magasins frères, y compris CUT séparé. Le message Git d’objet absent est provoqué dans le témoin négatif. Reprise sous identité des neuf verrous et des lecteurs. Les deux tests privés réservés par la suite hôte sont exercés séparément sur les deux ISA avec `relire_dmar_prive.py` et `trajets.py`. Résultat trajets identique à la pièce antérieure. Le delta vers la pointe technique ne touche que l’application et ses témoins.
* À la pointe technique, depuis l’assemblage, `novaOS/tests/ethernet_pci/hotes.py` prend un répertoire neuf sous OS-build. Le rapprochement des pièces P25-1 compile sonde.rs en rlib puis resultats/relecture.rs en test avec les bibliothèques de ce banc et exécution arch native ou Rosetta. Le registre est rejoué à cette même pointe.
* Pour les passages isolés, reprendre les commandes de [la qualification précédente](../v025-efi-reel/reproduire.md) limitées à construire_isolation.py, chargeur.sh, isolation_q35.py campagne, isolation_arm.py campagne et tester_isolation.py, avec les nouveaux objets, le même contrôle des magasins et les chemins de sortie propres au banc. [isolation.py](isolation.py) reprend les vérifications pertinentes de ce lecteur à la révision mesurée. Donner l’archive précédente puis le nouveau dossier contenant tech.json, tech-build, q35 et arm. [Résultat](isolation.json).
* Vérifier la libération du verrou et le retrait des copies même en échec. Conserver les journaux, les commandes, les sources et les empreintes en privé. Après relecture et contrôle des dépendances, retirer uniquement les intermédiaires propres à cette opération. Garder la seule archive commune pour revue jusqu’à remplacement ou abandon du candidat. Son identité exacte est nécessaire à une future décision de support.
