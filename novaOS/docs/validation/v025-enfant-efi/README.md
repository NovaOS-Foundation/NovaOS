# Désignation EFI de l’enfant réseau et remise PI/GCD · v0.25.0

**Q35 a exécuté 90 démarrages du profil fermé avec le même PE, le même noyau et le même acteur.** Quatre nominaux sont éligibles au contrôle seul. Les 86 autres tentatives échouent à la borne attendue. Les 90 réservations restent détenues, y compris au nominal. Aucun accès physique.

[English](README.en.md) · [Recette et empreintes](reproduire.md) · [Résultats détaillés](resultats.json) · [Lecteur indépendant](../../../tests/vtd_natif/lire_enfant_efi.py)

## Résultats du 13 décembre 2026

| Mémoire et famille | Démarrages | Éligibles au retour | Refus sans lecture MAC | Refus après lecture | Mots lus par passage avec transfert |
|---|---:|---:|---:|---:|---:|
| 384 Mio TGP | 39 | 1 | 35 | 3 | 16 |
| 384 Mio ALX | 39 | 1 | 35 | 3 | 10 |
| 4 Gio TGP | 6 | 1 | 4 | 1 | 16 |
| 4 Gio ALX | 6 | 1 | 4 | 1 | 10 |

Chaque démarrage crée un vrai processus Ring 3, PID 1, canal SEND 4611686018427387905, incarnation 1, époque 1. Le second processus, PID 2, utilise un nouveau canal 4611686018427387906. Il n’obtient ni l’ancien titre ni la reprise. Ces numéros locaux se répètent sur des démarrages distincts. Les 90 générations et les 90 repères de lancement sont distincts. Le domaine RAM représente l’unité `fed91000`, DID 1, index 6, cinq tables et 258 pages TGP ou 259 ALX. Les cadres extrêmes restent identiques jusqu’au bilan et le voisin reste intact. La deuxième tentative de reprise échoue.

À 384 Mio, par famille, 17 cas s’arrêtent au BSP, deux au rattachement du domaine ou du titulaire, puis 16 au gestionnaire avant lecture. Ces 16 cas couvrent producteur, parent, fonction, segment, identifiant, classe, BAR, titre concurrent limité à la dernière page, dernier détenteur, dernier attribut, époque et cinq protections retirées une à une. Les deux dernières discordances de page laissent 31 pages validées. Le concurrent bloque après l’examen des 32. Un trou ou un recouvrement est déjà refusé au BSP.

Quatre parcours par famille atteignent les lectures. Le nominal passe. Une rupture mémorisée après lecture, même si les valeurs d’époque restent identiques, refuse le contrôle du lot. Une révocation réelle de SEND avant la décision l’empêche. Une révocation après décision favorable invalide le résultat au retour. TGP ouvre et retire quatre fenêtres, ALX deux. Le nombre de mots reste identique avant décision et au retour, sans accès supplémentaire. Chaque absence d’une des cinq protections laisse zéro transfert et zéro mot lu. Le [lecteur](../../../tests/vtd_natif/test_enfant_efi.py) rejette aussi les traces tronquées, réordonnées ou altérées.

À 4 Gio, les six modes par famille sont `ok`, `attribut-temoin`, `concurrent`, `detenteur`, `route` et `rupture`. Le premier cadre est `0x140040000` dans les 12 cas. Les pages NVS restent basses. La carte amont compte 5 904 octets à 384 Mio, contre 6 192 pour la carte Limine observée. À 4 Gio les couples mesurés sont 5 616/5 808 et 5 712/5 904. Les 62 comparaisons disposant des deux cartes retrouvent sur les pages ciblées le type NVS 10, les attributs 15 et une étendue de 8 192 octets. Les autres cas échouent en amont ou injectent l’absence de carte. L’injection tardive touche une copie de travail. Aucune carte du firmware ou de Limine n’a été modifiée.

Les 26 contrôles du profil BSP seul et les trois témoins EDU ont leurs propres produits et verdicts. Ils n’ajoutent aucun trajet de désignation EFI. Les contrôles hôtes, les mutations et les limites de réexécution figurent dans la recette.


## Ce qui conditionne la décision

1. Avant `StartImage`, le [programme EFI](../../../tests/efi_cooperation/src/amont.rs) effectue deux relevés de carte, [désigne l’enfant fictif](../../../tests/efi_cooperation/src/amont_enfant.rs) et dépose deux enregistrements scellés dans deux pages NVS. Le rappel de sortie conserve son seul signal sans appel aux services. Il ne rapporte ni la dernière clé EFI acceptée ni la carte exacte associée à cette clé.
2. Le [BSP](../../../tests/vtd_natif/amont_bsp.rs) vérifie la génération et le repère fourni séparément par la demande de lancement, les usages des deux pages et leurs couvertures EFI et générique. Il consomme l’origine amont une fois et la lie aux identités complètes de 16 et 32 octets du démarrage invité. Ni le préfixe commun ni SHA-256 n’authentifient cette origine. Le programme EFI ignore le futur PID, le canal, les cadres du lot et le titre SEND.
3. [Sous la garde du dépôt](../../../tests/vtd_natif/remise_invitee.rs), `Suivi::confronter` rapproche le gestionnaire, le démarrage et le reçu du domaine réservé. La [vue du bus](../../../tests/vtd_natif/projection_fermee.rs) se construit avec les propres fonctions, faits PI, carte, décodeurs et route de la projection RAM. Elle ne reçoit aucun champ de l’enfant importé pour se construire. Les deux sources partagent la définition du profil de laboratoire. L’accord porte sur deux chemins logiciels, sans producteurs de confiance indépendants.
4. [Le rapprochement](../../../tests/vtd_natif/gestion_enfant.rs) exige le même producteur, lancement, usage, époque, parent, segment, fonction, identifiant PCI, classe et BAR. Il parcourt chacune des 32 pages, même celles qui ne contiennent aucun mot autorisé en lecture. Il confronte le détenteur et les attributs aux faits PI, vérifie la route et rejette une occupation concurrente. La longueur importée ne dimensionne aucune allocation.
5. `Observation::avec_remise_mac` et `Etat::transferer` revérifient l’affectation et la couverture. La source RAM doit encore confirmer séparément la sortie des services, la fin des usages Boot, l’exclusion des agents persistants, la continuité mémoire et l’exclusivité route/cache. Les trois premiers constats proviennent de la coopération représentée, les deux derniers de l’état du gestionnaire et du registre représentés. Le fournisseur détenait le titre passif du banc. La désignation seule ne produit aucun `Gel`.
6. Le Port lit les mots sur les seules fenêtres RAM interceptées. Les compteurs de poses, retraits et mots lus ne participent à aucune décision. La garde reste requise après retrait des fenêtres pendant le contrôle du lot et au retour du rappel. [Le superviseur](../../../tests/vtd_natif/titulaire_ferme.rs) revalide le vrai Child et SEND à la décision sérialisée et au retour. Ni réouverture, ni publication DMA/IRQ, ni armement, ni trafic, ni rendu du lot.

## Étape suivante pour les deux plateformes

**Une observation réelle et partielle du gestionnaire est réalisable en laboratoire sans modifier OVMF ni intervenir sur un PC.** Le [collecteur existant](../../../boot/preparation-a8/ressources_mmio.h) sait repérer et contrôler la table DXE, vérifier le code des services et relever les descripteurs GCD avec `nova_ressources_pi`. `nova_ressources` rapproche les handles racine et PCI et les ressources des BAR. Le [précédent Q35](../v025-r02-mmio/README.md) atteint ECAM avec identification des deux services DXE et refuse la DRHD faute de décodeur indépendant. Ce résultat porte sur ECAM.

Le prochain raccord local utile consiste à projeter, avant le dernier relevé de carte du producteur, les faits GCD et PCI effectivement lisibles pour une fonction déjà émulée, par exemple le contrôleur VirtIO-blk de démarrage, dans un témoin séparé en lecture seule. Contrôler sa véritable identité et ses plages, conserver les inconnues, refuser une fenêtre parente seule et interdire toute confusion avec la cible réseau. Ce lot n’a ni interrogé ce gestionnaire pour l’enfant ni transféré le stockage. Q35 sans NIC ne présente aucun enfant TGP ou ALX. Les conditions de `nova_titulaire_pi` propres aux deux ponts physiques ne sont pas transposables à Q35. Aucun relevé ponctuel ne peut fournir la délégation exclusive, l’historique de garde ou la preuve de fin de tous les agents.

| Dossier | Faits produits en EFI et représentation | Première pièce externe et vérification encore nécessaire |
|---|---|---|
| Dynabook Tecra A50-J, TGP/I219 `00:1f.6` | Le PE a émis et transporté la désignation synthétique Intel. Le gestionnaire, le titre et la lecture RAM restent représentés. 40 trajets refusés sur les archives. | Garde DMA/IRQ depuis avant la première exposition, attestée par le firmware de plateforme et un moniteur précoce authentifié. Puis titre enfant PI/GCD exclusif, exclusion ME/SMM et continuité de la lecture NVMe `58:00.0` sur l’unité partagée. |
| MSI GE62 6QC, E2400 `03:00.0` | Même émission contrôlée avec profil ALX synthétique. 30 trajets refusés. Alias et trajets locaux/DMI/PEG aller et retour non établis. | Même garde initiale propre à ce démarrage MSI. Justification des routes par l’intégrateur et le fournisseur du silicium, titre exclusif, non-interférence GM107, INTx masqué, maintien du bail AHCI `00:17.0` distinct. |

[Critères d’admission](../v025-garanties-admission/README.md) · [Chaîne fermée hôte](../v025-remise-fermee/README.md) · [Titulaire invité](../v025-remise-invite/README.md) · [Relais amont](../v025-amont-efi/README.md) · [Couvertures NVS](../v025-continuite-nvs/README.md)

Aucune intervention de Thierry sur un PC n’est demandée. A8 fermé, mandat physique 3 non engagé, v0.25.0 ouverte. Le veto GM107 et l’incertitude du cas MSI historique 3/4 demeurent.
