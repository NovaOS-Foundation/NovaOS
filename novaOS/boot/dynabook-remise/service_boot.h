// SPDX-License-Identifier: MIT
#pragma once
#include "descriptions.h"

// Objet compilé séparément, sans backend matériel. Aucun pointeur de
// périphérique. Le service ne reçoit qu'une référence de ressource et un
// sélecteur. Les seules implémentations fournies sont les services Darwin.
enum champ_boot {
    VERSION_VTD, CAP_VTD, ECAP_VTD, GSTS_VTD, PMEN_VTD,
    PLMBASE_VTD, PLMLIMIT_VTD, PHMBASE_VTD, PHMLIMIT_VTD, NB_CHAMPS
};
struct proprietaire; // identité opaque de l'emprunt
struct reference_boot {
    const struct proprietaire *titulaire;
    uint64_t generation;
    uint64_t debut, longueur;
    uint16_t segment, lectures;
    enum { INDETERMINE, REGISTRES_VTD } nature;
    enum { SANS_METHODE, UC_LECTURE_ALIGNEE_32_64 } methode;
    // Largeur et granularités documentées par le responsable. Zéro = inconnu.
    unsigned bits, pas_bas, pas_haut;
};
struct emprunt_boot {
    const struct periode *periode;
    const struct proprietaire *titulaire;
    uint64_t generation;
    UINTN cle;
    const struct reference_boot *references;
    size_t nombre;
    // Le détenteur signale aussi les ruptures entre deux observations.
    // Les appels n'ont aucun droit sur l'état de la machine.
    bool (*actuel)(const struct proprietaire *,uint64_t,const struct periode *);
    size_t (*consulter)(const struct reference_boot *,enum champ_boot,UINT64 *);
    enum { NEUF, ENGAGE, PERDU, CONSOMME } usage;
};
struct capture_boot {
    struct mesure mesures[UNITES_MAX];
    uint32_t demandes[UNITES_MAX];
    struct zone basses[UNITES_MAX], hautes[UNITES_MAX];
    struct reference_boot copie[UNITES_MAX];
    unsigned index[UNITES_MAX];
    struct emprunt_boot origine;
    struct unite unites[UNITES_MAX];
    const struct bilan *bilan;
    const struct unite *perimetre;
    const struct cle_pci *plages;
    size_t n_plages;
    struct releve_boot emission;
};
enum etat_source nova_observer_boot(const struct periode *,const struct ressources_boot *,
                                    struct emprunt_boot *,struct capture_boot *);
bool nova_consommable(const struct periode *,struct emprunt_boot *,const struct capture_boot *);
