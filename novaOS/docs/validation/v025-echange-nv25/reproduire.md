# Rejouer le banc · Reproduce the harness

[FR](README.md) · [EN](README.en.md)

## Relecture locale · Local replay

À la racine de la révision de revue, Python 3.12+ suffit pour relire les observations, sans extraction ni fournisseur. Les empreintes détectent un écart local. Elles ne sont pas signées.

From the review revision root, Python 3.12+ can replay observations without extraction or provider access. Hashes detect local differences and are unsigned.

```sh
set -eu
d=novaOS/docs/validation/v025-echange-nv25
t=novaOS/tests/ethernet_pci
(cd "$d" && shasum -a 256 -c SHA256SUMS)
python3 -B "$t/nv25/relire_lot.py" "$d/observations.zip"
```

L’archive contient exactement 146 entrées synthétiques. Pour chaque ISA, neuf dossiers de sept pièces contiennent le défi, les deux journaux, le PCAP, le relevé du pont, le bilan et la preuve du modèle. Deux dossiers de cinq pièces conservent les refus sans bilan positif. Le lecteur impose les couples, les défis distincts, les retraits, les compteurs, les empreintes des copies et les refus. Il ne déduit pas l’ISA d’une capture. Voir [mesures](mesures.json) pour les exécutables et les sources mesurés.

The archive has exactly 146 synthetic entries. For each ISA, nine seven-file directories contain the challenge, both journals, PCAP, bridge counts, report and model evidence. Two five-file directories retain refusals without positive reports. Replay enforces pairings, distinct challenges, withdrawal, counts, copy hashes and refusals. Architecture cannot be inferred from a packet capture. See [measurements](mesures.json) for executable and input identities.

## Nouvelle exécution · Fresh run

Depuis le checkout Foundation de revue, avec les neuf magasins voisins et les objets historiques locaux du registre. Utiliser les versions de la révision mesurée ou justifier les écarts. Mac Apple Silicon, Rosetta, Apple Clang, Python natif, Rust stable déjà installé avec les quatre cibles ci-dessous. Aucune installation automatique. Réserver au moins 32 Gio au départ et surveiller les 30 Gio libres. Conserver les preuves utiles puis retirer uniquement ses propres sorties sans lecteur. Les chemins de travail et les défis varient, donc ne pas exiger les mêmes SHA de binaires ou de captures.

Start in the Foundation review checkout with the nine sibling repositories and the registry’s auxiliary local history. Use the measured versions or account for differences. Requires Apple Silicon, Rosetta, Apple Clang, native Python and an installed stable Rust with the four targets below. No automatic installation. Start with at least 32 GiB available and keep 30 GiB free. Retain needed evidence and remove only your own unused outputs. Work paths and challenges vary. Binary and capture hashes may differ.

```sh
set -eu
umask 077
export PYTHONDONTWRITEBYTECODE=1 RUSTUP_AUTO_INSTALL=0 CARGO_NET_OFFLINE=true
os=$(pwd -P)
top=$(cd ../../.. && pwd -P)
w=$(mktemp -d "$top/OS-build/nv25.XXXXXXXX")
mkdir "$w/tmp" "$w/mesure"
export TMPDIR="$w/tmp" NOVAOS_TMPDIR="$w/tmp"
py=$(command -v python3)
"$py" -B components/novacoreutils.py assemble ../NovaCoreUtils "$w/os" \
  --novafs-repo ../NovaFS --novasdk-repo ../NovaSDK --novakernel-repo ../NovaKernel \
  --novadrivers-repo ../NovaDrivers --novashell-repo ../NovaShell --novanet-repo ../NovaNet \
  --novaauth-repo ../NovaAuth --novakeystore-repo ../NovaKeyStore
cd "$w/os"
t=novaOS/tests/ethernet_pci
"$py" -B components/novacoreutils.py check
"$py" -B components/novacoreutils.py run -- "$py" -B novaOS/docs/validation/v025-courtier-ethernet/controle.py
for arch in aarch64 x86_64; do
  bash "$t/nv25/qualifier.sh" "$w/mesure/$arch" "$arch"
done
"$py" -B "$t/nv25/relire_lot.py" "$w/observations.zip" --depuis "$w/mesure"
PATH="/usr/bin:$PATH" "$py" -B components/check_sdk_registry.py "$os"
```

Les cibles Darwin sont `aarch64-apple-darwin` et `x86_64-apple-darwin`. Les deux bibliothèques seules sont aussi compilées pour `aarch64-unknown-none-softfloat` et `x86_64-unknown-none`. Le script appelle directement rustc. Il vérifie d’abord le reçu et refuse une sortie existante. Il faut protéger l’assemblage contre les écritures concurrentes. Les appels bruts individuels ne refont pas ce contrôle.

The Darwin targets are `aarch64-apple-darwin` and `x86_64-apple-darwin`. Only the two libraries are also built for `aarch64-unknown-none-softfloat` and `x86_64-unknown-none`. The script invokes rustc directly after checking the receipt and requires a fresh output directory. Protect the assembly from concurrent writers. Raw individual calls do not repeat that check.

## Rôle du superviseur · Supervisor responsibilities

Les deux processus Rust exercent les ports. Dans `executer()`, le superviseur Python interprète le défi et construit la réponse avec `repondre(recue)` à partir de la copie RX du pair. Il fournit cette réponse à la commande `tx` du pair, puis compare la copie RX de la station à la réponse attendue. Les journaux distincts ne démontrent ni deux applications invitées autonomes ni deux observateurs indépendants du superviseur.

Dans le cas de perte du retour, suivre `traverser()`. Après capture, la livraison échoue et le pont s’interrompt avant d’envoyer `completion` au pair. Le crédit TX reste donc en attente et le banc refuse le bilan. Une perte à destination sur matériel peut coexister avec une transmission locale terminée.

The two Rust processes exercise the ports. In `executer()`, the Python supervisor interprets the challenge and builds the reply with `repondre(recue)` from the peer’s RX copy. It supplies the reply to the peer’s `tx` command, then compares the station’s RX copy with the expected reply. Separate journals establish neither two autonomous guest applications nor two observers independent of the supervisor.

For the lost reply, follow `traverser()`. Delivery fails after capture and the bridge stops before sending `completion` to the peer. The TX credit therefore remains outstanding and the harness refuses the report. On hardware, loss at the destination can coexist with a completed local transmission.

## Bornes et lecture des refus · Bounds and refusals

Une ouverture sert un aller et un retour de 60 octets chacun, premier descripteur et un crédit, conformément à ce témoin. Une seconde offre ou une réponse supplémentaire invalide l’essai. Les 258 ou 259 pages résultent de la géométrie fixe de la fixture. Ces valeurs ne dimensionnent pas un pilote de production. Les cinq secondes par réponse de processus sont une limite administrative du banc local. Un délai dépassé invalide le passage. Réexaminer ce délai en cas de changement d’hôte ou de transport. Les deux tests d’interruption provoquent volontairement des diagnostics de fin prématurée. Une capture partielle ne suffit jamais.

Each opening covers one 60-byte request and one 60-byte reply, first descriptor and one credit. An extra offer or response invalidates the run. The fixture geometry accounts for 258 or 259 pages. These values do not size a production driver. Five seconds per process response is a local harness limit. Expiry invalidates the run. Revisit it if the host or transport changes. Both interruption tests intentionally emit early termination diagnostics. Partial captures never suffice.

Les anciens bancs couverts par empreintes restent à [leur révision](https://github.com/NaviStorm/NovaOS/tree/abd6ed0639f36eca99e6272cb21b9a8ff5b7a616/novaOS/docs/validation/v025-courtier-ethernet). Aucun manifeste ancien n’est réémis. Pour revenir au comportement initial, consulter la base en contexte séparé ou, après décision, inverser les commits du lot dans l’ordre inverse. Aucun verrou à restaurer.

Earlier checksummed harnesses remain at [their revision](https://github.com/NaviStorm/NovaOS/tree/abd6ed0639f36eca99e6272cb21b9a8ff5b7a616/novaOS/docs/validation/v025-courtier-ethernet). Historical manifests are unchanged. For the original behaviour inspect the baseline in isolation or, following review, revert the lot commits newest first. No provider pin needs reverting.
