# Vitesses Ethernet sur un même port

[English](vitesses.en.md) · Note de travail du 12 décembre 2026. Aucune modification du périmètre des versions, des pilotes ou des autorisations d’essai.

## Pourquoi un lien détecté à 100 Mbit/s peut rester inactif

Le pilote interprète les annonces des deux extrémités et la résolution du contrôleur. Le profil de laboratoire décide ensuite si le pilote peut émettre et recevoir. Ces deux vérifications répondent à des questions différentes.

| Vérification | Constat à la révision examinée |
|---|---|
| Reconnaître la vitesse | Dans NovaDrivers, `silicium::lien` décode 10, 100 et 1 000 Mbit/s pour les profils actuels. `phy::negocie` compare le résultat aux annonces. |
| Vérifier le mode à 100 Mbit/s | Dans NovaOS, `accord_avant_mac_et_perte_pendant_la_lecture` attend un lien à 100 Mbit/s en duplex intégral pour TGP et ALX sur modèle. |
| Autoriser le trafic | Dans le profil OEM RAM, `applicable` exige 1 000 Mbit/s en duplex intégral. Le cas à 100 Mbit/s vérifie un refus avant activation. Il ne démontre aucun échange à 100 Mbit/s. |

Sources lues dans NovaDrivers `4feabb25744863fe227baf87d0b1dba310f74f05` sous `novaOS/user/ethernet-pci/` (`silicium.rs`, `phy.rs`) et NovaOS `fdbb502f359e5e53e7add5e965b858e5c97d2c9d` sous `novaOS/` (`tests/ethernet_pci/partage.rs`, `tests/vtd_natif/lien_oem.rs`, `docs/validation/v025-lien-oem/README.md`). Aucun nouvel essai pour cette note.

## Piste de développement et essais proposés

Conserver un pilote par famille et la pile IP commune. Sur le même port, sélectionner un mode compatible avec le contrôleur, le support et le partenaire. Vérifier la vitesse et le duplex avant activation et après renégociation. Accepter un mode inférieur autorisé. Refuser une valeur inconnue ou contradictoire. Conserver le profil fixe comme témoin de régression.

- Sur des modèles compatibles, couvrir 10 et 100 Mbit/s, 1, 2,5, 5 et 10 Gbit/s et des modes supérieurs selon les capacités du port. Ne pas attribuer aux profils Gigabit des modes absents du matériel.
- Contrôler les unités et les conversions de bout en bout. Le champ actuel `mbits: u16` représente 10 000 Mbit/s. Une valeur d’essai de 100 000 Mbit/s dépasse sa capacité de 65 535. Vérifier la transmission sans troncature dans les futurs formats et le refus explicite dans un format trop étroit.
- Changer les annonces du partenaire et vérifier sur un même port le passage à une vitesse inférieure, le retour à une vitesse supérieure et l’absence de mode commun. Consigner séparément détection, activation, échanges dans les deux sens et débit utile mesuré. Distinguer modèle et matériel.
