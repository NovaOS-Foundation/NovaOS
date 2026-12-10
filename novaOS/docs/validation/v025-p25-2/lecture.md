# P25-2 · De la photo à la décision

[Opérateur](operateur.md) · [Sources et portée](references.md) · [Résultats](README.md)

Transcrire uniquement les pages P25-2, du titre PAGE à PHOTO inclus, titres et espaces internes exacts, sans bannière de démarrage. Sur un poste d’analyse, donner cette transcription à `python3 -B transcription.py` sur l’entrée standard. Aucune lecture de support. Le lecteur rejette les STOP, les pages absentes ou mélangées et les altérations non concordantes. Conserver les photos même si la lecture échoue.

La somme porte sur les lignes de données ASCII dans l’ordre, séparateur LF unique, sans LF final. Elle exclut titres, SHA256, FIN et PHOTO. ID en reprend les douze premiers chiffres. C’est une aide de transcription reproductible, sans signature, fraîcheur ni identification du support. Deux relevés identiques peuvent donner le même ID. Conserver séparément le numéro d’essai, le PC et le SHA du fichier brut.

| Observation | Déduction admissible et décision |
|---|---|
| D ou M, adresse, ID, classe/révision et SS exacts | Reconnaissance automatique entre les deux configurations inventoriées. Confirmer le châssis et le BIOS indépendamment. Aucun numéro de série lu. |
| NIC, BOOT, H, A, C, B, D, I, P, V | Numéros de handles locaux au démarrage. Un même numéro désigne le même handle dans ces pages uniquement. Tiret pour nul, point d’interrogation pour non résolu. BOOT est le DeviceHandle de l’application. Le nombre d’ouvertures global compte les lignes, N donne leur multiplicité. |
| ROOT r A b C nic 08 | Le pont r déclare la NIC enfant par l’agent b. Le comparer au 10 sur r. Ne pas prendre le gestionnaire du bus comme cible de retrait. Compter les frères et les marqueurs de stockage descendants. |
| PCI nic A a C nic 10 puis PCI nic A a C e 08 | Candidat a gestionnaire du contrôleur et e enfant déclaré. Vérifier même agent, multiplicité, autres enfants et leurs protocoles offerts. Une offre ne signifie pas une ouverture. |
| Attributs hexadécimaux | 01 par handle, 02 GET, 04 test, 08 enfant, 10 pilote, 20 exclusif, 30 pilote exclusif. Une consultation ne confère pas à elle seule la gestion. Les ouvertures transitoires ou non comptabilisées peuvent manquer. |
| B b D d I i VER et R | b publie DriverBinding, d est son handle déclaré, i son image déclarée. VER est la version du binding. R compare les trois adresses Supported/Start/Stop à la plage déclarée de l’image, sans les appeler. Désaccord, débordement, absence ou partage imposent revue. Une plage commune ne prouve ni code identique ni autorité exclusive. |
| I i P p V v OCTETS | LoadedImage rapporte parent chargeur éventuel, périphérique source et taille en mémoire. Un parent chargeur n’est pas un enfant PCI. Le chemin relatif suit cette ligne. CHARGEMENT donne le chemin complet publié séparément, SOURCE le chemin du périphérique v. GUID de fichier ou volume firmware et plage relative éventuels, chemins de fichiers masqués. Chaque PATH est le SHA-256 des octets du chemin correspondant, terminaison comprise. Aucun hash du code résident. |
| Liens supplémentaires, GUID et DEPENDANCE | Rechercher notamment ouverture auxiliaire, autre contrôleur, image commune au bus, partition, source ou support de démarrage partagé. Toute relation inexpliquée demande une analyse avant même d’envisager une déconnexion. Un marqueur indique une relation à examiner, sans établir son utilisation effective. |
| FORME SIMPLE | Examiner une proposition future limitée au bon contrôleur et au bon binding, avec ses enfants et effets exacts de Stop. Refaire la résolution dans ce futur démarrage. Ne jamais réutiliser un numéro de photo comme handle. Aucun appel de déconnexion dans P25-2. |
| RESERVE, STOP, contradiction ou manque | Conserver le refus. Plusieurs enfants ou agents nécessitent une cartographie distincte. Un STOP ou une photo incomplète interdit de conclure à l’exhaustivité. FIN ne lève aucun refus. |

### Périmètre du graphe

Trois inventaires de la base des handles et deux lectures de la cible, des bindings et des métadonnées retenues doivent concorder. Ce sont des instantanés successifs, sans atomicité. Une disparition puis réapparition entre lectures reste possible.

Le relevé détaille les ouvertures touchant la NIC ou ses descendants BY_CHILD dans les deux sens, les lignes de gestion ROOT, les agents associés, leurs bindings et images apparentés, puis les autres ouvertures des gestionnaires PCI de la NIC et des bindings de même image. Les offres des descendants sont indiquées par GUID. Les autres ouvertures de la racine commune sont résumées pour éviter de noyer le relevé. Les agents de simple consultation ne font pas tous l’objet d’une fermeture transitive de leurs dépendances.

Les marqueurs BLOC, DISQUE, FS et BOOT couvrent le sous-graphe local, les cibles auxiliaires et sources pertinentes, leurs descendants puis leurs ascendants déclarés. La racine a aussi un compte séparé de marqueurs en dessous. Un zéro n’exclut ni un pilote privé sans ouverture enregistrée, ni un accès direct, ni une dépendance hors périmètre, ni un agent persistant. Aucune indépendance du stockage déduite d’un zéro.
