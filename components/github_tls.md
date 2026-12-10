# Git HTTPS · prévention et vérification / prevention and checks

## Français

Git 2.56.1 [teste la présence de GIT_SSL_NO_VERIFY](https://github.com/git/git/blob/v2.56.1/http.c), après lecture des réglages HTTP. Les chaînes vide, false et 0 désactivent toutes le contrôle du certificat. Un réglage sslVerify=true, même par URL, ne rétablit pas ce contrôle dans ce cas. Une récupération ultérieure identique ne garantit ni l’identité du premier serveur ni la confidentialité de la première connexion.

Depuis le dépôt visé, employer le chemin du script fourni par l’intégrateur. Cet exemple pour NovaOS reste local.

```sh
python3 -B components/github_tls.py NovaOS-Foundation/NovaOS
```

Ajouter `--heads` uniquement pour une lecture distante autorisée. Le script refuse la variable dangereuse avant même de lancer Git. Il refuse aussi les traces Git et HTTP héritées, un réglage TLS désactivé applicable et une destination réécrite. Il limite les dépôts et le transport, impose les options globales de commande et celles de l’URL exacte, contrôle leur résolution et transmet le même environnement à la lecture. Il ne propose aucune écriture distante. Le contrôle local ne contacte aucun serveur et ne valide aucun certificat distant.

Pour toute autre opération HTTPS autorisée, vérifier dans le même processus l’absence de la variable, y compris si sa valeur est vide. En cas de présence, arrêter, identifier son origine et la retirer avant une nouvelle vérification. Vérifier les inclusions, la portée système, globale, locale, worktree et commande, les URL effectives de lecture et d’écriture, réécritures, hooks et éventuelles destinations secondaires. Refuser les routes non prévues. Imposer `http.sslVerify=true` et `http.followRedirects=false` pour la commande et pour l’URL HTTPS exacte, puis vérifier les valeurs avec `git config --get-urlmatch` dans ces mêmes conditions. Ne jamais placer un secret dans une URL, une option ou un journal. Les autres conditions d’autorisation, de revue et de publication restent applicables.

La garde couvre les appels qui passent par elle. Une commande brute, une autre application ou un environnement réintroduisant la variable peut ignorer cette procédure. Les réglages Git locaux ne suivent pas un clone. Vérifier chaque nouveau contexte. Ne pas modifier une configuration globale sans accord.

Exécuter la régression hors GitHub avec TMPDIR sous OS-build et OpenSSL disponible.

```sh
python3 -B components/test_github_tls.py -v
```

La suite isole les configurations, vérifie le refus avant appel de Git et exerce le rejet d’un certificat non approuvé en boucle locale sans identifiant. En cas de doute sur une ancienne session, traiter l’autorisation comme potentiellement exposée, révoquer à la source, examiner les événements du compte et de l’organisation, puis renouveler avec le minimum de droits. Conserver en privé les faits vérifiés et les inconnues, sans valeur de secret.

## English

Git 2.56.1 checks whether GIT_SSL_NO_VERIFY exists after reading HTTP settings. Even an empty value, false or zero disables certificate verification. Matching subsequent refs cannot establish the earlier peer identity or confidentiality.

Run the integrator script above from the intended repository, adjusting the script path. By default it checks local settings only. Add --heads solely for an authorized remote branch listing. It rejects the variable before starting Git, inherited Git/HTTP tracing, disabled verification and URL changes. It restricts targets and transport, checks exact URL settings, requires TLS verification and forbids redirects. No remote write is supported.

For other authorized operations apply the same checks in the actual process, including effective fetch and push routes, rewrites, hooks and secondary targets. Stop on uncertainty. Remove unsafe environment settings at their source before retrying. Keep all existing publication approvals. Never put secrets in URLs, arguments or logs.

Direct clients can bypass this process and local settings do not travel with clones. Check each context. Global changes need approval. The offline regression above uses an isolated configuration and rejects an untrusted loopback certificate without credentials. If disclosure cannot be excluded, revoke at the issuer, review account and organization events and replace with least privilege. Keep sensitive incident details private.
