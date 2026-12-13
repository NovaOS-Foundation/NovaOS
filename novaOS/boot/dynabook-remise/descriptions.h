// SPDX-License-Identifier: MIT
// Diagnostic privé. Les descripteurs de préparation ne sont ni des commandes
// VT-d, ni des justificatifs d'autorité. Aucune adresse de registre déréférencée.
#pragma once
enum constat { INCONNU, EXACT, DIFFERENT, ABSENT, AMBIGU, INVALIDE, BORNE, SERVICE, NON_GERE };
struct cle_pci { uintptr_t valeur[3]; };
enum { UNITES_MAX = 32, DMAR_MAX = 16384, RACINE_MAX = 16384, EFFORT = 1024*1024 };
struct zone { uint64_t debut, fin; }; // demi-ouverte
struct unite { uint64_t base; uint16_t segment; bool tous; unsigned fonctions; };
// Vue empruntée des intervalles réellement attribués. Ne pas couvrir par
// extrapolation la RAM libre, les décodeurs MMIO ou les trous de carte.
#define LECTURE_INTERDITE (1ull<<32)
#define PERSISTANT (1ull<<33)
struct bilan {
    unsigned localises, chemins, directs, branches, inconnus, exceptions, irq, sans_portee;
    unsigned unites, globales, explicites, par_defaut, voisins, pages;
    uint64_t pages_boot, pages_runtime, pages_initiales;
    unsigned intervalles;
    unsigned unite_cible, commandes, actifs, actifs_unite, candidats, stockage;
    bool ir_demande, opt_in, conflit, hors_largeur, bme_i219, bme_nvme;
    enum constat chemin;
    enum { NON_RESOLU, EXPLICITE, RESIDUEL } cible;
};
struct periode {
    const EFI_SYSTEM_TABLE *systeme;
    const struct unite *unites;
    const struct bilan *bilan;
    struct zone pe;
    UINTN cle;
    const struct cle_pci *plages;
    size_t nombre;
};

// Données empruntées, interprétables seulement pendant la même invocation.
// Aucun lecteur de registres dans le PE. Le propriétaire Boot devrait fournir
// une observation par unité et l'accord portant sur cette opération précise.
struct mesure {
    const struct periode *periode;
    const struct unite *unite;
    UINTN cle;
    uint64_t cap, ecap;
    uint32_t gsts;
    const uint32_t *pmen; // absence du relevé distincte de PMEN nul
    const struct zone *basse, *haute; // limites effectives, granularité établie en amont
};
struct releve_boot {
    const struct periode *periode;
    const struct mesure *mesures;
    size_t nombre;
    UINTN cle;
    // Autorisation d'étude distincte d'une permission de lire une ressource.
    enum { SANS_MANDAT, ETUDE_MAINTIEN, ETUDE_PREPARATION } objet;
};

// Les adresses de page restent dans le périmètre emprunté. Cet agrégat
// n'accorde aucun droit de lire, même sur une page de type MMIO avec UC.
struct ressources_boot {
    const struct periode *periode;
    unsigned presentes, absentes, type, interdites, conflits;
};
enum etat_source {
    PAS_DE_SOURCE, PERIMETRE_INCOMPLET, PAGE_INDISPONIBLE, TITRE_INCONNU,
    METHODE_INCONNUE, PERIODE_PERDUE, LECTURE_PARTIELLE, REVISION_INCONNUE,
    ETAT_DIVERGENT, BORNES_INCONNUES, OBSERVATION
};

static inline enum etat_source prealable(const struct periode *p, const struct ressources_boot *r) {
    const struct bilan *b = p->bilan;
    if (r->periode != p || !b->unites || b->unites > UNITES_MAX || !b->cible ||
        b->chemin != EXACT || b->sans_portee || b->inconnus || b->conflit || b->hors_largeur ||
        !b->localises || b->localises != b->explicites+b->par_defaut ||
        !b->unite_cible || b->unite_cible > b->unites || b->commandes != b->localises || b->stockage != 1)
        return PERIMETRE_INCOMPLET;
    if (r->presentes != b->unites || r->absentes || r->type || r->interdites || r->conflits)
        return PAGE_INDISPONIBLE;
    return PAS_DE_SOURCE;
}
