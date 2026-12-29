# Choix techniques de NovaOS

[English](choix-techniques.en.md) · [Feuille de route](feuille-de-route.md) · [Registre des décisions](reconciliation-v0300/decisions.md)

État au 29 décembre 2026. Cette page garde les choix qui guident les prochaines versions, avec leurs raisons. Elle décrit un travail à faire, pas des fonctions livrées.

- **Décidé** : choisi par Théo.
- **Proposé** : direction de conception retenue pour l’instant, à confirmer au lancement du chantier.
- **À mesurer** : nombre de départ ou estimation, à vérifier par des essais.

Un choix décidé ne vaut accord ni pour un essai sur PC ni pour une publication.

## Limites et quotas

**Décidé le 29 décembre 2026.** Le noyau n’aura plus de plafond fixe pour les threads et les canaux. Il appliquera des quotas réglables.

| Ressource | v0.26.11 | Règle décidée |
|---|---|---|
| Threads d’un programme | 8 en plus du premier | Quota de départ de 1 024, réglable |
| Threads de tout le système | 32 | Selon la mémoire du PC |
| Canaux créés par un programme | 4 | Quota de départ de 1 024, réglable |
| Canaux de tout le système | 64 | Selon la mémoire du PC |

- **Par programme et par compte.** L’administrateur peut changer le quota d’un programme précis, sans recompiler le noyau.
- **Réserve du système.** Une part reste libre pour se connecter et arrêter un programme, même quand un compte a atteint son quota.
- **Refus propre.** Au-delà du quota, le programme reçoit une erreur et NovaOS continue.

### Pourquoi des quotas

Pourquoi des quotas plutôt qu’aucune limite ? Chaque thread et chaque canal prend de la mémoire. Sans quota, un seul programme défectueux ou malveillant pourrait remplir la mémoire et empêcher de l’arrêter.

### Pourquoi un total sans nombre fixe

Avec un total de 1 024, trois ou quatre gros programmes suffiraient à le remplir.

### Mesures à faire

- mémoire prise par thread et par canal ;
- vitesse avec 1 024 canaux ouverts ;
- ordonnanceur, prévu aujourd’hui pour 32 threads, à revoir puis à mesurer jusqu’à 4 096.

Besoins estimés, sans mesure : 4 à 8 threads pour NovaWM, 200 à 500 threads pour un système avec bureau, environ 300 canaux pour 100 applications à trois canaux chacune.

## Sept API générales avant la v0.32.0

**Ordre décidé le 29 décembre 2026.** Les trois premières passent avant le réseau, avec une version et un essai sur PC chacune.

| Ordre | API | Étape | Pourquoi à ce moment |
|---|---|---|---|
| 1 | Limites et quotas | Avant la v0.27.0 | SSH et plusieurs sessions demandent plus de threads et de canaux |
| 2 | Mémoire partagée | Avant la v0.27.0 | Échanges volumineux entre programmes, limités à 4 096 octets par échange |
| 3 | Threads pour les services et virgule flottante | Avant la v0.27.0 | Bibliothèque standard de Rust et compilateur natif |
| 4 | Horloge monotone et minuteries | v0.27.0 | Délais et reprises du réseau |
| 5 | Attente groupée | v0.27.0 | Attendre plusieurs connexions à la fois |
| 6 | Identité de l’émetteur | v0.27.1 | Savoir quelle session fait une demande |
| 7 | Lancement avec des droits choisis | v0.28 ou v0.29 | Lancer un programme installé, hors catalogue |

### Pourquoi avant la v0.32.0

La pré-stable fixe les contrats publics du noyau. Changer ensuite la forme des droits ou des attentes obligerait à refaire les programmes déjà compilés. NovaWM s’appuiera sur ces API, mais l’interface graphique reste après la v0.32.0.

### Règles de sécurité proposées

- **Mémoire partagée.** Adresses aléatoires, droits stricts, jamais exécutable, taille figée après le don, comptée dans le quota, effacée avant réemploi.
- **Threads et virgule flottante.** Registres sauvegardés, puis effacés entre programmes.
- **Horloge.** Précision limitée pour les applications, pour gêner les attaques par mesure du temps.
- **Attente groupée.** Un programme n’attend que des objets dont il possède le droit.
- **Identité de l’émetteur.** Le noyau la joint au message. L’émetteur ne peut pas la choisir.
- **Lancement.** Aucun droit hérité par défaut. Le filtre des appels est posé avant la première instruction.

### Précautions proposées pour l’ABI

Réserver une plage de numéros d’appel à l’affichage, donner un type à chaque droit dans une table commune, et garder appui, relâchement, appareil et heure dans le format des entrées.

## Interface graphique

L’interface graphique vient après la v0.32.0.

### Isolation

**Proposé.**

1. **Une application ne parle qu’à NovaWM.** Elle n’a accès ni à l’écran, ni aux touches des autres, ni à la carte graphique.
2. **NovaWM ne touche pas au matériel.** Il remet une image finale à un service d’écran séparé.
3. **Le noyau garde le dernier mot.** Le verrouillage, la saisie du mot de passe et le retour à la console marchent même si NovaWM est en panne ou compromis.

NovaOS n’offrira aux applications ordinaires ni écoute globale du clavier, ni fabrication de frappes vers une autre application, ni lecture de l’écran entier. Les outils d’accessibilité auront un droit à part.

### Contrat entre NovaWM et les applications

**Proposé.**

- valider les dimensions reçues par message, borner chaque lecture et ne rien croire de ce qui est écrit dans la zone partagée ;
- employer des jetons aléatoires pour les gestes de l’utilisateur ;
- garder la barre et les dialogues de sécurité au-dessus des applications ;
- ne pas laisser une application lente bloquer NovaWM : elle perd ses propres événements et en est avertie ;
- si NovaWM tombe en panne, verrouiller la session et rendre la console du noyau.

### Cinq API d’affichage

**Décidé :** elles attendent l’étape graphique. **Proposé :** leur contenu.

| API | Qui la reçoit |
|---|---|
| Bail d’écran | Le service d’écran seul |
| Rythme d’affichage | Le service d’écran, puis NovaWM |
| Entrées brutes | NovaWM seul |
| Touches de sécurité et verrouillage | Le noyau les garde |
| File de commandes graphiques | NovaGPU, plus tard les applications |

L’écran préparé au démarrage ne signale pas la fin d’une image. Une minuterie donnera donc le rythme jusqu’au premier vrai pilote de carte graphique. Le dessin par le processeur ne transmettra que la zone modifiée : recopier une image 1920 × 1080 entière 60 fois par seconde demande environ 500 Mo par seconde.

### Applications Rust avec fenêtres

**Décidé le 29 décembre 2026 :** egui sur NovaWM d’abord, puis winit.

- **Pourquoi egui d’abord ?** Il demande peu au système : la bibliothèque standard de Rust, la virgule flottante, les entrées et un programme qui affiche ses formes.
- **Pourquoi winit ensuite ?** Il accueille les applications existantes, mais il lui faut une version pour NovaOS, fondée surtout sur l’horloge, l’attente groupée et la mémoire partagée.
- **softbuffer, proposé.** Il affiche dans une fenêtre winit une image dessinée par le processeur.
- **Compilation.** Depuis un Mac, ou sur NovaOS avec le compilateur de la v0.32.0.

### Ordre des étapes graphiques

**Proposé :** entrées et souris, service d’écran, NovaWM seul, deux applications dont une hostile, NovaUI et le texte, egui puis winit, enfin NovaGPU. Chaque étape s’essaie sous QEMU, puis sur PC avec l’accord de Théo.

## Autres choix décidés

### SSH et sessions en parallèle

**SSH livré avec plusieurs sessions en parallèle.** Travailler à distance sans fermer la session locale.

### Sauvegarde avant le réseau

**Sauvegarde des comptes et des fichiers avant le réseau.** Protéger les données avant d’ajouter des fonctions. Elle reste chiffrée et ne rouvre pas un accès retiré.

### Fuzzing

**Fuzzing de l’USB, du réseau et des fichiers.** Ces parties reçoivent des données d’inconnus. Critère : 24 heures d’affilée sans défaut par partie.

### ACL avant NFS

**ACL avant NFS.** Le partage de fichiers a besoin de droits plus fins que `chmod`.

### Wi-Fi et partage de connexion

**Wi-Fi et partage de connexion entre la pré-stable et la première version stable.** Requis pour l’usage quotidien, sans retarder la v0.32.0.

### Énergie du processeur

**Énergie du processeur gérée par le noyau seul.** Les programmes ne règlent pas la fréquence et ne la lisent pas.

### Applications Linux

**Pas de compatibilité Linux directe.** Les applications Linux tourneront dans l’hyperviseur, après la première version stable.

### Options des commandes

**Options des commandes en anglais.** Une seule forme pour toutes les commandes, comme `fido --add`.

## Points ouverts

- Vitesse d’écriture dans l’image de démarrage sur un vrai PC, qui dira si le dessin par le processeur est assez fluide.
- Moteur de texte et polices redistribuables pour NovaUI.
- Compatibilité macOS et Windows : à confirmer, l’hyperviseur pourrait la remplacer.
- Place exacte du Wi-Fi, du partage de connexion et du chiffrement de tout le SSD.
