# P25-1 · Récupération à valider / Recovery for review

[Opérateur / Operator](operateur.md) · [FR](README.md) · [EN](README.en.md)

**Responsabilités permanentes pour toutes les versions de NovaOS.** La MOE fournit les commandes à la MOA. Seule la MOA les exécute manuellement et manipule les supports. CodexDev prépare les images, leurs empreintes et la documentation technique. Aucun accès de CodexDev aux clés physiques, même pour identification, démontage, formatage, effacement, écriture ou relecture. Dans cette fiche, tout geste physique s’adresse à la MOA et reste soumis aux validations indiquées.

## Décision avant essai

Aucun démarrage autorisé. Faire valider par la MOE **pour chaque PC** les témoins d’arrêt, le traitement du blocage total et la conduite si le disque suivant démarre. Identifier avant départ la personne disponible pour décider en cas de panne. Sans issue acceptable, reporter. L’accord de Thierry pour effacer une clé identifiée, la preuve de relecture et l’accord d’un démarrage unique sont distincts. D d’abord. Revue du résultat D avant toute décision M. A8 fermé.

Préparer hors PC le relevé de la fiche opérateur, une horloge et l’appareil photo. Garder secteur stable, capot ouvert, Ethernet débranché. Repérer le voyant sur le châssis d’après la notice avant essai. Confirmer pendant le démarrage autorisé qu’il fonctionne. Une batterie en charge, le silence, une LED USB éteinte ou un écran noir isolés ne tranchent pas. Ne jamais presser un bouton pour tester si le PC est éteint.

### D · Dynabook Tecra A50-J · BIOS rapporté 2.90

* Suivre **Power**. Blanc indique une machine alimentée et allumée. Distinguer **DC IN/Battery** qui peut rester allumé sur secteur. Son clignotement blanc signale une anomalie à consigner séparément. Ne pas couper le secteur pour le faire disparaître.
* Si la demande d’arrêt est suivie de l’extinction durable de Power auparavant allumé, sans activité, veille ni reprise, appliquer le retour ci-dessous. Si Power reste blanc, clignote, devient illisible ou si le déroulement est incertain, appliquer « Blocage ». Ne pas utiliser d’orifice de secours.

[Dynabook, maintenance 960-946, rév. 00, §2.3.1, p. 2-6](https://aps2.support.emea.dynabook.com/kb0/MAN1604010000R01_MM_A50-J.pdf#page=29). La table décrit les indicateurs. Elle ne certifie aucun arrêt forcé sans perte sous EFI 2.90.

**Option D à arbitrer uniquement.** Le [guide utilisateur Tecra A50-J, chap. 6, blocage du clavier, copie consultée](https://device.report/m/9873fb904cd78f2c283fe8544495e931430544ff22af78da84fc26a2e21214ad) décrit cinq secondes sur Marche. Proposer cette borne maximale uniquement dans le dernier recours du point 6, machine certainement allumée et figée, avec accord préalable. Relâcher dès extinction. Si Power reste allumé après cinq secondes, relâcher et signaler. Ne pas réallumer. Exclure la manipulation longue de dépannage d’alimentation qui peut affecter l’horloge.

### M · MSI GE62 6QC · BIOS rapporté E16J5IMS.11D

* Suivre **Power LED / GPU Mode LED** du bouton marche. Bleu ou ambre indique une machine encore allumée sur la famille décrite. Un changement de couleur ne justifie aucune action GPU. Clignotement compatible avec la veille. Distinguer charge, touches de lancement et activité du stockage. Ne pas réveiller la machine.
* Après demande d’arrêt, exiger l’extinction durable du voyant auparavant allumé et l’absence d’activité, de veille et de reprise. Sinon appliquer « Blocage ». Si le voyant stockage signale une activité, attendre sous surveillance sans couper ni retirer le support. Ne pas utiliser de remise à zéro EC ou batterie.

[Manuel MSI de famille, copie japonaise, vue du dessus, élément 2 et tableau GE62 6QC](https://manualzz.com/doc/59692751/msi-gl62--6th-gen-i5---gtx-960m--laptop-%E5%8F%96%E6%89%B1%E8%AA%AC%E6%98%8E%E6%9B%B8). Confirmer la disposition sur l’exemplaire. Cette source ne qualifie aucune durée d’appui sur ce BIOS.

**Décision M.** Si l’interface ne propose aucun arrêt ordonné approuvé, garder le PC sous surveillance et appliquer le point 5. La [fiche MSI sur l’arrêt Windows](https://us.msi.com/support/technical_details/NB_OS_Cannot_Shutdown) ne fournit aucune borne propre au GE62 bloqué en EFI. Ne transposer ni les cinq secondes du Dynabook ni une séquence de réparation Windows. Si une extinction locale garantie est exigée, différer M jusqu’à validation d’une méthode applicable.

### Arrêt de l’essai et retour

1. Photographier le premier message utile, les voyants et l’heure. Garder séparément PC, BIOS, SHA brut, identifiant d’essai, dernière ligne, apparition ou absence de FIN et état final. Aucune saisie sur le PC pour compléter une lecture ambiguë. Une donnée illisible reste inconnue.
2. Refus Secure Boot, entrée absente, mauvais profil, écran incomplet, veto ou demande inattendue mettent fin à l’essai. Ne rien enrôler, modifier ou réessayer. Si une interface reconnue offre explicitement **Éteindre** sans sauvegarde de réglages et que cette sortie est approuvée, la choisir une fois. Sinon suivre « Blocage ». Si la sonde tourne encore, laisser d’abord sa demande d’arrêt se dérouler même sur refus.
3. Déclarer l’échec après 60 s sans bannière depuis la sélection, 60 s sans FIN depuis la bannière ou 120 s sans extinction depuis le résultat. Ce sont des seuils de signalement. Après le relevé, la sonde laisse normalement environ 90 s pour la photo puis demande l’arrêt EFI afin d’éviter un second amorçage volontaire. Le délai peut être écourté, la demande peut échouer et le firmware peut redémarrer. Même après FIN, surveiller jusqu’à l’arrêt confirmé.
4. Si un autre système ou le menu revient, consigner le redémarrage et suspendre. Ne sélectionner aucun autre démarrage, ne saisir ni secret ni clé de récupération. Si le système habituel a déjà démarré seul, des écritures sont possibles. Utiliser uniquement son arrêt normal approuvé si accessible et sans interrompre une mise à jour. Sinon suivre « Blocage ». Aucune répétition volontaire.
5. **Blocage** ou arrêt incertain. Laisser clé et alimentation en place sous surveillance, sans fermer le capot. La MOA signale à la MOE l’état exact et attend une décision. Pas de raccourci de redémarrage, d’appui bref à l’aveugle, de coupure, démontage, décharge provoquée ou modification BIOS. En cas de danger électrique ou thermique, abandonner le protocole et privilégier la sécurité des personnes.
6. **Dernier recours soumis à décision distincte.** Un maintien du seul bouton marche pour arrêter de force peut interrompre des écritures. L’absence de voyant disque ne les exclut pas. Aucun appui forcé autorisé par cette fiche. Avant de le retenir, exiger pour le modèle précis une consigne applicable, une limite d’appui validée, l’exclusion de toute mise à jour ou activité sensible et l’acceptation explicite du risque résiduel. Si ultérieurement autorisé dans ces conditions, un seul maintien, relâcher dès extinction ou à la limite approuvée, au premier changement inattendu ou doute. Si échec, aucune deuxième action, conserver sous surveillance et demander assistance. Aucune durée générique transposée entre machines.
7. **Retour** uniquement après arrêt certain selon la fiche machine. Retirer la clé, la mettre de côté et laisser le PC éteint. Noter heure, mode d’arrêt, éventuel échec et retrait. Après anomalie, isoler la clé et soumettre le relevé avant toute réutilisation. Aucun redémarrage de contrôle requis. Le retour normal facultatif, sans clé, exige que les écritures ordinaires soient permises. Ne rien changer si le retour échoue.

### Décision à consigner séparément pour chaque PC

| Situation | D · Tecra | M · GE62 |
|---|---|---|
| Arrêt normal | Confirmer Power éteint selon les critères D | Confirmer Power/GPU éteint selon les critères M |
| Écran figé, machine certainement allumée | Décider avant essai si le dernier recours D est recevable sous toutes ses conditions | Aucun maintien minuté retenu. Identifier une assistance disponible ou reporter si le blocage reste sans issue acceptable |
| État indéterminé ou redémarrage | Surveillance et signalement, aucune coupure | Même règle, y compris si le voyant change de couleur |

À renseigner hors PC avant essai par la MOE et la MOA.

* Machine, version relevée, date, responsable joignable et moyen de le joindre.
* Sortie ordonnée acceptée si le firmware ou le système habituel reprend la main. Si une écriture du système habituel serait inadmissible et que le repli est possible, reporter.
* Décision explicite pour le blocage total et conduite si cette solution échoue. Toute case incertaine suspend le départ.
* Validation du retour par la MOE, puis autorisation distincte pour un démarrage unique. L’absence de réponse ne vaut jamais accord.

En cas d’incident, la MOA rapporte à la MOE le dernier écran identifiable, le temps écoulé depuis chaque repère, le voyant exact et son évolution, toute activité visible, les gestes déjà effectués et l’état actuel. Aucun secret à transmettre.

## English · Recovery decision

**Standing rule for all NovaOS versions.** MOE supplies commands to MOA. Only MOA executes them manually and handles physical media. CodexDev prepares images, digests and technical documentation. CodexDev must never access physical USB sticks, including identification, unmounting, formatting, erasure, writing or readback. All physical steps below are for MOA following approval.

Record a separate decision for each PC off the target. Include model, firmware, date, reachable decision maker and contact method. Agree on orderly fallback, a complete hang and failure of the last resort. Defer if fallback could cause forbidden writes or any response remains uncertain. D requires a decision on the conditional last resort. M has no approved timed hold. Arrange assistance. MOE recovery validation precedes separate single-boot approval. Silence grants nothing. MOA reports the last identifiable screen, elapsed times, indicator changes, activity, actions and current state to MOE without secrets.

No boot approved. Before each PC, obtain MOE review of shutdown indicators, a complete hang and automatic fallback. Arrange a reachable decision maker. Defer if no acceptable exit exists. Named media consent, mandatory full readback and single boot permission are separate. Review D before deciding M. A8 remains closed. Prepare a private external record, camera and clock. Keep AC stable, lid open and Ethernet disconnected. Locate the indicator beforehand and observe it working during the approved boot. Never press a button to check power. A dark screen, silence, charging or an idle USB LED alone are inconclusive.

* **D · Tecra A50-J, reported 2.90.** See Dynabook table 2-2 above. White Power means on. DC IN/Battery may remain lit on AC. Record flashing white on that separate indicator as abnormal. Leave AC connected. Treat Power still lit, flashing or uncertain as a hang. No emergency pin. The linked Tecra user guide, chapter 6, describes five seconds for an unresponsive computer. Only propose this maximum for the separately approved last resort when certainly powered and frozen. Release immediately on power-off or at five seconds if still on, report failure and do not restart. Exclude extended power troubleshooting that may affect the clock.
* **M · GE62 6QC, reported E16J5IMS.11D.** Match the chassis to the family manual above. Blue or amber Power/GPU LED indicates on, flashing can mean sleep. Do not wake or act on colour changes. Distinguish charge, launch keys and storage activity. Wait under supervision during activity. No EC or battery reset. The linked MSI Windows advice gives no GE62 EFI hold limit. Without approved orderly shutdown use the supervised hang procedure. Never borrow the Tecra timing. Defer M if a guaranteed local shutdown is required until a method is validated.
* **Both.** Require the previously lit power indicator to stay off after shutdown with no activity, sleep or restart. If uncertain keep the stick inserted. Neither reference proves lossless forced power-off for this firmware.
* Photograph the first symptom, indicators and time. Record PC, BIOS, raw SHA, trial ID, last legible line, FIN and final state. Unknown stays unknown. Stop on Secure Boot refusal, missing entry, wrong profile, incomplete display, veto or unexpected prompt. No enrolment, settings change or retry. Let a running probe finish first. In a recognised interface use an explicit approved power-off once if available without saving settings.
* Report failure at 60 s from selection without a banner, 60 s from banner without FIN or 120 s from result without shutdown. These limits only trigger reporting. Normally the probe allows about 90 s for a photo then requests EFI shutdown to avoid deliberately booting again. Delay can shorten, shutdown can fail and firmware can restart. Monitor even after FIN.
* Record any fallback. Select no further boot and enter no secret or recovery key. An automatically started OS may write. Use its approved normal shutdown only if available without interrupting updates.
* **Hang or uncertainty.** Keep power and stick connected under supervision, lid open. MOA reports to MOE and awaits instructions. No blind taps, reboot shortcuts, disconnection, disassembly, intentional discharge or firmware changes. Personal safety takes priority in electrical or thermal danger.
* **Last resort requires separate approval.** Holding Power can interrupt writes even with no visible activity. No forced shutdown authorised here. Require applicable model instructions, an agreed limit, exclusion of updates or sensitive activity and explicit risk acceptance. Only if subsequently approved, hold Power once and release at the first of power-off, approved limit, unexpected change or uncertainty. On failure stop, supervise and seek assistance. Never transfer timings between machines.
* **Return.** Only after confirmed shutdown remove the stick and stay off. Record time, method, failure and removal. Set aside after anomalies pending review. Optional ordinary return without USB requires permission for normal disk writes. Change nothing on failure.
