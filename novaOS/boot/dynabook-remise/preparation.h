// SPDX-License-Identifier: MIT
// Diagnostic privé. Les descripteurs de préparation ne sont ni des commandes
// VT-d, ni des justificatifs d'autorité. Aucune adresse de registre déréférencée.
enum { UNITES_MAX = 32, DMAR_MAX = 16384, RACINE_MAX = 16384, EFFORT = 1024*1024 };
struct zone { uint64_t debut, fin; }; // demi-ouverte
static bool couvre(struct zone z, struct zone x) {
    return x.debut < x.fin && z.debut <= x.debut && x.fin <= z.fin;
}
static bool intersection(struct zone x, struct zone y) {
    return x.debut < y.fin && y.debut < x.fin;
}
struct unite { uint64_t base; uint16_t segment; bool tous; unsigned fonctions; };
// Vue empruntée des intervalles réellement attribués. Ne pas couvrir par
// extrapolation la RAM libre, les décodeurs MMIO ou les trous de carte.
#define LECTURE_INTERDITE (1ull<<32)
#define PERSISTANT (1ull<<33)
static bool sensible(uint64_t nature) {
    uint32_t t = (uint32_t)nature;
    return (t >= EfiLoaderCode && t <= EfiRuntimeServicesData) ||
           t == EfiACPIReclaimMemory || t == EfiACPIMemoryNVS ||
           ((nature & PERSISTANT) && t != EfiMemoryMappedIO && t != EfiMemoryMappedIOPortSpace);
}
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
struct mandat_boot {
    const struct periode *periode;
    const struct mesure *mesures;
    size_t nombre;
    UINTN cle;
    enum { SANS_MANDAT, ETUDE_MAINTIEN, ETUDE_PREPARATION } objet;
};
enum obstacle {
    TOPOLOGIE = 1, RESERVES = 2, INSTANT = 4, SUBSTITUTION = 8, INSTABLE = 16,
    MAITRES = 32, STOCKAGE = 64, INTERRUPTIONS = 128, ENGAGEMENT = 256,
    TABLES = 512, CONTINUITE = 1024, ETENDUE = 2048, PROPRIETAIRE = 4096,
    LOCALISATIONS = 8192, VOISIN = 16384, DMA_POSSIBLE = 32768,
    PMEN_INCONNU = 65536, PROTECTION_PARTIELLE = 131072
};
enum travail {
    PRECISER_PERIMETRE, ISOLER_PLAGES, RAPPROCHER_STOCKAGE, DEMANDER_ETAT,
    ECARTER_RELEVE, PRECISER_PMR, DEMANDER_MANDAT, EXAMINER_MAINTIEN, ETUDIER_PREPARATION
};
struct decision {
    unsigned manques, racines, traductions, remappages, pmr_actives, pe_couverts;
    unsigned conserver, preparer, irq_a_preparer, pmr_ensemble;
    enum travail suite;
};

// Les deux régions peuvent être adjacentes. Aucun crédit sur un recouvrement
// partiel, une capacité absente, une plage vide ou une portée non renseignée.
static bool pmr(const struct mesure *m, struct zone pe, unsigned *couvert) {
    const struct zone *l = m->basse, *h = m->haute;
    if ((!l && !h) || (l && (!(m->cap & 32) || l->debut >= l->fin ||
        l->fin > (1ull<<32) || (l->debut|l->fin)%4096)) ||
        (h && (!(m->cap & 64) || h->debut >= h->fin || (h->debut|h->fin)%4096)))
        return false;
    if (l && h && h->debut < l->debut) { const struct zone *tmp = h; h = l; l = tmp; }
    if ((l && couvre(*l, pe)) || (h && couvre(*h, pe)) ||
        (l && h && l->fin >= h->debut && couvre((struct zone){l->debut,h->fin},pe)))
        ++*couvert;
    return true;
}

// Une protection du seul PE laisserait exposés la pile, les pages Boot,
// les tables et les zones persistantes. Même l'ensemble n'est qu'un minimum.
static bool pmr_ensemble(const struct mesure *m, const struct periode *p) {
    unsigned couvert = 0;
    for (size_t j = 0; j < p->nombre; ++j) {
        const uintptr_t *z = p->plages[j].valeur;
        if (!sensible(z[2])) continue;
        unsigned avant = couvert;
        if (!pmr(m,(struct zone){z[0],z[1]},&couvert) || avant == couvert) return false;
    }
    return couvert > 0;
}

// Priorité à la portée, puis aux contradictions et aux faits à emprunter.
// La dernière étape proposée est une étude, jamais une permission de reprise.
static enum travail prochain(const struct decision *d, const struct bilan *b) {
    unsigned m = d->manques;
    if (m & TOPOLOGIE) return PRECISER_PERIMETRE;
    if (b->conflit || (m & ETENDUE)) return ISOLER_PLAGES;
    if (m & (INSTABLE | SUBSTITUTION)) return ECARTER_RELEVE;
    if (m & LOCALISATIONS) return PRECISER_PERIMETRE;
    if (m & VOISIN) return RAPPROCHER_STOCKAGE;
    if (m & INSTANT) return DEMANDER_ETAT;
    if (m & PMEN_INCONNU) return PRECISER_PMR;
    if (m & (PROPRIETAIRE | ENGAGEMENT)) return DEMANDER_MANDAT;
    return d->preparer || d->irq_a_preparer ? ETUDIER_PREPARATION : EXAMINER_MAINTIEN;
}

// Reste compilé pour la cible même lorsque le producteur d'état est absent.
// Aucun cas de succès matériel. Choisir le prochain travail du propriétaire
// courant sans valider le contenu des tables ni la durée d'une protection.
__attribute__((noinline,used))
struct decision nova_preparer(const struct periode *p, const struct mandat_boot *boot) {
    const struct bilan *b = p->bilan;
    struct decision d = {.manques = MAITRES | STOCKAGE | INTERRUPTIONS | CONTINUITE | TABLES};
    if (b->chemin != EXACT || b->inconnus || b->sans_portee || !b->cible ||
        b->localises != b->explicites + b->par_defaut || !b->unites) d.manques |= TOPOLOGIE;
    if (!b->localises || b->commandes != b->localises) d.manques |= LOCALISATIONS;
    if (b->stockage != 1) d.manques |= VOISIN;
    if (b->actifs) d.manques |= DMA_POSSIBLE;
    if (b->exceptions || b->conflit) d.manques |= RESERVES;
    if (b->hors_largeur || !b->pages || p->pe.debut >= p->pe.fin) d.manques |= ETENDUE;
    if (!boot || !boot->objet) d.manques |= PROPRIETAIRE;
    if (!boot || !boot->mesures) { d.manques |= INSTANT; goto resultat; }
    if (boot->periode != p || boot->cle != p->cle || boot->nombre != b->unites ||
        boot->objet > ETUDE_PREPARATION) {
        d.manques |= SUBSTITUTION;
        goto resultat;
    }
    for (unsigned i = 0; i < b->unites; ++i) {
        const struct mesure *m = &boot->mesures[i];
        if (m->periode != p || m->cle != p->cle || m->unite != &p->unites[i]) {
            d.manques |= SUBSTITUTION;
            continue;
        }
        if (m->gsts == UINT32_MAX || m->cap == UINT64_MAX || m->ecap == UINT64_MAX ||
            (m->pmen && (*m->pmen & 0x7ffffffe))) {
            d.manques |= INSTABLE;
            continue;
        }
        bool tes = m->gsts >> 31, rtps = (m->gsts >> 30) & 1;
        bool ires = (m->gsts >> 25) & 1, irtps = (m->gsts >> 24) & 1;
        d.racines += rtps;
        d.traductions += tes;
        d.remappages += ires;
        bool epm = m->pmen && (*m->pmen >> 31);
        bool prs = m->pmen && (*m->pmen & 1);
        if (!m->pmen && (m->cap & 96)) d.manques |= PMEN_INCONNU;
        if (tes && !rtps) d.manques |= INSTABLE;
        if (ires && (!irtps || !(m->ecap & 8) || !b->ir_demande)) d.manques |= INSTABLE;
        if (epm != prs || (prs && !pmr(m, p->pe, &d.pe_couverts))) d.manques |= INSTABLE;
        else if (prs) {
            ++d.pmr_actives;
            if (pmr_ensemble(m,p)) ++d.pmr_ensemble;
            else d.manques |= PROTECTION_PARTIELLE;
        }
        if (tes || prs) ++d.conserver; // examiner l'existant avant toute bascule
        if (!tes) ++d.preparer;        // PMR ne fournit pas une traduction
        if (!ires) ++d.irq_a_preparer;
    }
    if ((d.preparer || d.irq_a_preparer) && boot->objet != ETUDE_PREPARATION)
        d.manques |= ENGAGEMENT;
    if (d.manques & (INSTABLE | SUBSTITUTION))
        d.conserver = d.preparer = d.irq_a_preparer = d.pe_couverts = d.pmr_ensemble = 0;
resultat:
    d.suite = prochain(&d,b);
    return d;
}
