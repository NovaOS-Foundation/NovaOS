// SPDX-License-Identifier: MIT
// Objet natif freestanding hors PE. Ni lancement ni fonction générique de
// lecture mémoire. Registres décrits par Intel D51397-017 §11.4.1 à 11.4.8.
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <efi.h>
#include "service_boot.h"
#if !defined(NOVA_LECTEUR_INERTE) || NOVA_LECTEUR_INERTE != 1 || defined(NOVA_PE_DISTRIBUABLE)
#error Lecteur separe obligatoire
#endif

struct acces { unsigned position, largeur; };
static const struct acces registre[NB_CHAMPS] = {
    [VERSION_VTD]={0,4}, [CAP_VTD]={8,8}, [ECAP_VTD]={16,8}, [GSTS_VTD]={0x1c,4},
    [PMEN_VTD]={0x64,4}, [PLMBASE_VTD]={0x68,4}, [PLMLIMIT_VTD]={0x6c,4},
    [PHMBASE_VTD]={0x70,8}, [PHMLIMIT_VTD]={0x78,8}
};

static bool identique(const struct reference_boot *a, const struct reference_boot *b) {
    return a->titulaire == b->titulaire && a->generation == b->generation &&
        a->debut == b->debut && a->longueur == b->longueur && a->segment == b->segment &&
        a->lectures == b->lectures && a->nature == b->nature && a->methode == b->methode &&
        a->bits == b->bits && a->pas_bas == b->pas_bas && a->pas_haut == b->pas_haut;
}

static bool lie(const struct periode *p, const struct emprunt_boot *e,
                const struct capture_boot *c) {
    const struct emprunt_boot *a = &c->origine;
    if (e->usage != ENGAGE || c->bilan != p->bilan || c->perimetre != p->unites ||
        c->plages != p->plages || c->n_plages != p->nombre || e->periode != p || a->periode != p || e->cle != p->cle ||
        a->cle != p->cle || !a->generation || !a->titulaire || a->titulaire != e->titulaire ||
        a->generation != e->generation || a->references != e->references ||
        a->nombre != e->nombre || e->nombre != p->bilan->unites ||
        a->actuel != e->actuel || a->consulter != e->consulter) return false;
    for (size_t i = 0; i < e->nombre; ++i) {
        const struct reference_boot *r = &e->references[c->index[i]];
        if (p->unites[i].fonctions != c->unites[i].fonctions ||
            p->unites[i].tous != c->unites[i].tous || !identique(r,&c->copie[i]) || p->unites[i].base != r->debut ||
            p->unites[i].segment != r->segment) return false;
    }
    return true;
}

bool nova_consommable(const struct periode *p, struct emprunt_boot *e,
                      const struct capture_boot *c) {
    if (lie(p,e,c) && e->actuel(e->titulaire,e->generation,p) && lie(p,e,c)) return true;
    e->usage = PERDU;
    return false;
}

static enum etat_source qualifier(const struct periode *p,struct emprunt_boot *e,
                                  struct capture_boot *c) {
    if (e->periode != p || e->cle != p->cle || !e->generation || !e->titulaire)
        return PERIODE_PERDUE;
    if (!e->references || e->nombre != p->bilan->unites || !e->nombre || e->nombre > UNITES_MAX)
        return TITRE_INCONNU;
    if (!e->actuel || !e->consulter) return METHODE_INCONNUE;
    c->origine = *e;
    c->bilan = p->bilan;
    c->perimetre = p->unites;
    c->plages = p->plages;
    c->n_plages = p->nombre;
    _Static_assert(UNITES_MAX <= 32, "Masque de correspondance des pages");
    uint32_t utilises = 0;
    // Toutes les unités avant la première demande. La référence du détenteur
    // doit être indépendante de DMAR et de la carte. Aucun accès par base.
    for (size_t i = 0; i < e->nombre; ++i) {
        const struct unite *u = &p->unites[i];
        unsigned j = 0;
        while (j < e->nombre && e->references[j].debut != u->base) ++j;
        if (j == e->nombre || (utilises & (1u<<j))) return TITRE_INCONNU;
        utilises |= 1u<<j;
        const struct reference_boot *r = &e->references[j];
        if (r->nature != REGISTRES_VTD || r->titulaire != e->titulaire ||
            r->generation != e->generation || r->segment != u->segment || !r->debut ||
            r->debut%4096 || r->longueur != 4096 || r->debut > UINT64_MAX-r->longueur ||
            r->bits < 32 || r->bits > 64 ||
            ((r->debut+4095) >> (r->bits-1)) > 1) return TITRE_INCONNU;
        if (r->methode != UC_LECTURE_ALIGNEE_32_64 || (r->lectures & 15) != 15 ||
            (r->lectures >> NB_CHAMPS)) return METHODE_INCONNUE;
        c->unites[i] = *u;
        c->index[i] = j;
        c->copie[i] = *r;
    }
    return OBSERVATION;
}

static enum etat_source lire_champ_boot(const struct periode *p,struct emprunt_boot *e,
                                        struct capture_boot *c,unsigned i,
                                        enum champ_boot champ,uint64_t *valeur) {
    if (!nova_consommable(p,e,c)) return PERIODE_PERDUE;
    const struct reference_boot *r = &e->references[c->index[i]];
    struct acces a = registre[champ];
    if (!(r->lectures & (1u<<champ)) || !a.largeur || a.position%a.largeur ||
        a.position > r->longueur || a.largeur > r->longueur-a.position) return METHODE_INCONNUE;
    UINT64 v = UINT64_MAX;
    size_t lu = e->consulter(r,champ,&v);
    if (!nova_consommable(p,e,c)) return PERIODE_PERDUE;
    if (lu != a.largeur || v == UINT64_MAX || (lu == 4 && v >= UINT32_MAX))
        return LECTURE_PARTIELLE;
    *valeur = v;
    return OBSERVATION;
}

// Granularité fournie, jamais sondée. Ne pas prendre une limite inclusive
// pour une taille. Une paire désactivée ne protège aucun octet.
static enum etat_source intervalle(uint64_t a,uint64_t l,unsigned bits,unsigned g,
                                   struct zone *z,const struct zone **valide) {
    if (g < 12 || g >= bits) return BORNES_INCONNUES;
    if ((a >> (bits-1)) > 1 || (l >> (bits-1)) > 1) return ETAT_DIVERGENT;
    uint64_t masque = (1ull<<g)-1;
    a &= ~masque;
    l |= masque;
    if (l < a) return OBSERVATION;
    if (l == UINT64_MAX) return BORNES_INCONNUES;
    *z = (struct zone){a,l+1};
    *valide = z;
    return OBSERVATION;
}

static enum etat_source observer_unite(const struct periode *p, struct emprunt_boot *e,
                                       struct capture_boot *c, unsigned i) {
    uint64_t v[NB_CHAMPS], seconde;
    const struct reference_boot *r = &c->copie[i];
    enum etat_source s;
    // Même préfixe et même liste de révisions que lecture.rs::sonder.
    // FSTS, RTADDR, IQA et IRTA sont exclus du présent contrat.
    for (unsigned j = 0; j < 2; ++j) {
        s = lire_champ_boot(p,e,c,i,VERSION_VTD,j ? &seconde : &v[VERSION_VTD]);
        if (s != OBSERVATION) return s;
    }
    uint64_t ver = v[VERSION_VTD];
    if (ver != seconde) return ETAT_DIVERGENT;
    if (ver>>4 != 1 && ver>>4 != 2 && ver != 0x30 && ver != 0x40 && ver != 0x50 && ver != 0x60)
        return REVISION_INCONNUE;
    unsigned masque = 15;
    for (unsigned k = CAP_VTD; k <= GSTS_VTD; ++k) {
        s = lire_champ_boot(p,e,c,i,k,&v[k]);
        if (s != OBSERVATION) return s;
    }
    uint64_t cap = v[CAP_VTD], ecap = v[ECAP_VTD];
    uint32_t gsts = (uint32_t)v[GSTS_VTD];
    if (!cap || ((gsts & (1u<<31)) && !(gsts & (1u<<30))) ||
        ((gsts & (1u<<25)) && (!(gsts & (1u<<24)) || !(ecap & 8) ||
                                !p->bilan->ir_demande))) return ETAT_DIVERGENT;
    if (cap & 96) {
        masque |= 1u<<PMEN_VTD;
        s = lire_champ_boot(p,e,c,i,PMEN_VTD,&v[PMEN_VTD]);
        if (s != OBSERVATION) return s;
        uint64_t demande = v[PMEN_VTD];
        if ((demande & 0x7ffffffe) || (demande>>31) != (demande&1)) return ETAT_DIVERGENT;
        if (demande & 1) {
            if (cap & 32) masque |= (1u<<PLMBASE_VTD)|(1u<<PLMLIMIT_VTD);
            if (cap & 64) masque |= (1u<<PHMBASE_VTD)|(1u<<PHMLIMIT_VTD);
        }
    }
    if ((r->lectures & masque) != masque) return METHODE_INCONNUE;
    for (unsigned k = PLMBASE_VTD; k < NB_CHAMPS; ++k) {
        if (!(masque & (1u<<k))) continue;
        s = lire_champ_boot(p,e,c,i,k,&v[k]);
        if (s != OBSERVATION) return s;
    }
    // Encadrer la lecture sans boucler en cas de discordance.
    for (unsigned j = NB_CHAMPS; j; --j) {
        unsigned k = j-1;
        if (!(masque & (1u<<k))) continue;
        s = lire_champ_boot(p,e,c,i,k,&seconde);
        if (s != OBSERVATION) return s;
        if (v[k] != seconde) return ETAT_DIVERGENT;
    }
    struct mesure *m = &c->mesures[i];
    *m = (struct mesure){p,&p->unites[i],p->cle,cap,ecap,gsts,NULL,NULL,NULL};
    if (!(cap & 96)) return OBSERVATION;
    c->demandes[i] = v[PMEN_VTD];
    m->pmen = &c->demandes[i];
    if (!(*m->pmen & 1)) return OBSERVATION;
    if (cap & 32) {
        s = intervalle(v[PLMBASE_VTD],v[PLMLIMIT_VTD],32,r->pas_bas,&c->basses[i],&m->basse);
        if (s != OBSERVATION) return s;
    }
    if (cap & 64) {
        s = intervalle(v[PHMBASE_VTD],v[PHMLIMIT_VTD],r->bits,r->pas_haut,&c->hautes[i],&m->haute);
        if (s != OBSERVATION) return s;
    }
    return m->haute || m->basse ? OBSERVATION : BORNES_INCONNUES;
}

enum etat_source nova_observer_boot(const struct periode *p,const struct ressources_boot *pages,
                                    struct emprunt_boot *e,struct capture_boot *c) {
    c->emission = (struct releve_boot){0};
    if (!e) return PAS_DE_SOURCE;
    if (e->usage != NEUF) {
        if (e->usage == ENGAGE) e->usage = PERDU;
        return PERIODE_PERDUE;
    }
    e->usage = ENGAGE;
    enum etat_source s = prealable(p,pages);
    if (s == PAS_DE_SOURCE) s = qualifier(p,e,c);
    for (unsigned i = 0; s == OBSERVATION && i < e->nombre; ++i)
        s = observer_unite(p,e,c,i);
    if (s != OBSERVATION || !nova_consommable(p,e,c)) {
        e->usage = PERDU;
        return s == OBSERVATION ? PERIODE_PERDUE : s;
    }
    // Même une lecture complète n'émet jamais de mandat de préparation.
    c->emission = (struct releve_boot){p,c->mesures,e->nombre,p->cle,SANS_MANDAT};
    return OBSERVATION;
}
