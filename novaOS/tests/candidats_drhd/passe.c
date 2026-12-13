// SPDX-License-Identifier: MIT
// Instrumentation du seul exécutable Darwin. Les services de essai.c utilisent
// la mémoire du processus. Aucun PE, aucun service de lecture des registres.
#if !defined(__APPLE__) || defined(NDEBUG) || defined(NOVA_TEST_BOOT) || defined(NOVA_PE_DISTRIBUABLE)
#error Essai Darwin seul
#endif
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <efi.h>
#include "descriptions.h"

struct carte;
struct travaux;
static enum etat_source observer(const struct periode *, const struct ressources_boot *,
                                const struct carte *, const struct travaux *, void *, size_t,
                                enum etat_source);

// Une seule interception dans construire, après les deux extractions et la
// stabilité, avant toute consultation. Ne jamais modifier son verdict.
#define prealable(p,r) observer(p,r,m,w,seconde,capacite,prealable(p,r))
#define main historique
#include "essai.c"
#undef main
#undef prealable

typedef void (*examiner)(void *, const void *, size_t, size_t, const uint64_t (*)[3], size_t, uint64_t);
static struct {
    const void *supplement;
    size_t taille;
    unsigned panne;
    examiner comparer;
    void *contexte;
    unsigned visites;
    bool perdue;
} passe;

static enum etat_source observer(const struct periode *p, const struct ressources_boot *total,
    const struct carte *m, const struct travaux *w, void *autre, size_t n, enum etat_source motif) {
    assert(p->bilan->unites == 2 && p->bilan->commandes == 4 && p->bilan->stockage == 1);
    assert(p->unites == w->unites && p == total->periode && p->cle == m->cle);
    assert(cartes == 7 && !passe.visites);
    ++passe.visites;
    // Localiser chaque contribution au compteur avec le prédicat inchangé.
    // Ne jamais appliquer le précontrôle global aux sous-ensembles.
    uint64_t lignes[UNITES_MAX][3];
    struct ressources_boot somme = {0};
    for (unsigned i = 0; i < p->bilan->unites; ++i) {
        struct bilan b = *p->bilan;
        struct periode point = *p;
        b.unites = 1;
        point.bilan = &b;
        point.unites = p->unites+i;
        struct ressources_boot r = pages_boot(&point,m,w);
        assert(r.presentes+r.absentes+r.type+r.interdites+r.conflits == 1);
        somme.presentes += r.presentes;
        somme.absentes += r.absentes;
        somme.type += r.type;
        somme.interdites += r.interdites;
        somme.conflits += r.conflits;
        lignes[i][0] = point.unites->base;
        lignes[i][1] = r.presentes ? 0 : r.absentes ? 1 : r.type ? 2 : r.interdites ? 3 : 4;
        // Cette fixture ne contient qu'une portée directe et une unité
        // résiduelle. Contrôler le chemin réellement extrait par le parseur.
        const uint8_t *drhd = w->premier.dmar + 48 + 24*i;
        assert(w->premier.nd == 96 && le(drhd+2,2)==24 &&
               le(drhd+8,8)==lignes[i][0] && drhd[4]==point.unites->tous);
        if (!point.unites->tous)
            assert(drhd[16]==1 && drhd[17]==8 && !drhd[21] && drhd[22]==2 && !drhd[23]);
        lignes[i][2] = point.unites->tous;
        assert(!point.unites->segment);
    }
    assert(somme.presentes == total->presentes && somme.absentes == total->absentes &&
           somme.type == total->type && somme.interdites == total->interdites &&
           somme.conflits == total->conflits);
    assert(motif == (somme.presentes == 2 ? PAS_DE_SOURCE : PAGE_INDISPONIBLE));
    passe.comparer(passe.contexte,m->descripteurs,m->taille,m->pas,
                   lignes,p->bilan->unites,m->cle);
    // Contre-épreuve hôte, uniquement sur le double GetMemoryMap. Observer
    // un écart définitif même si la lecture suivante retrouve le même état.
    passe.perdue = carte_stable(&bs,m,autre,n) != EXACT;
    return motif;
}

static EFI_STATUS EFIAPI carte_essai(UINTN *n, EFI_MEMORY_DESCRIPTOR *d,
                                     UINTN *cle, UINTN *pas, UINT32 *ver) {
    UINTN capacite = *n;
    EFI_STATUS s = cartographier(n,d,cle,pas,ver);
    if (cartes <= 3) return s;
    assert(*pas == 40 && passe.taille <= BUDGET && *n <= BUDGET-passe.taille);
    if (d) {
        assert(!s && *n+passe.taille <= capacite);
        memcpy((uint8_t *)d+*n,passe.supplement,passe.taille);
        if (cartes == 8 && passe.panne == 1) ++*cle;
        if (cartes == 8 && passe.panne == 2) d[4].Attribute ^= EFI_MEMORY_WB;
    }
    *n += passe.taille;
    return s;
}

// Le quatrième handle est la fonction graphique de cette fixture uniquement.
// Les autres restent l'I219, le pont et son enfant de classe stockage.
static EFI_STATUS EFIAPI graphique(EFI_PCI_IO_PROTOCOL *p, UINTN *s, UINTN *b, UINTN *d, UINTN *f) {
    EFI_STATUS r = situer(p,s,b,d,f);
    assert(p == io+3 && !r);
    *b = 0; *d = 2;
    return r;
}
static EFI_STATUS EFIAPI config_essai(EFI_PCI_IO_PROTOCOL *p, EFI_PCI_IO_PROTOCOL_WIDTH largeur,
                                      UINT32 offset, UINTN n, void *valeur) {
    if (lectures < 3) return lire(p,largeur,offset,n,valeur);
    if (offset == 4) {
        const unsigned ordre[] = {1,3,0,2};
        assert(cartes == 6 && largeur == EfiPciIoWidthUint16 && n == 1 && commandes < 4);
        assert(p == io+ordre[commandes]);
        ++commandes;
        *(UINT16 *)valeur = p == io+2 ? 4 : 0;
        return 0;
    }
    return complement((unsigned)(p-io),largeur,offset,n,valeur);
}

// Toutes les adresses de périphérique sont des nombres fictifs non déréférencés.
unsigned parcourir(const void *descripteurs, size_t taille, unsigned incident,
                   examiner comparer, void *contexte) {
    assert(!passe.comparer && taille && taille%40 == 0);
    passe.supplement = descripteurs;
    passe.taille = taille;
    passe.comparer = comparer;
    passe.contexte = contexte;
    passe.panne = incident;
    serie_plan = 1;
    fonctions = 4;
    mode = DIRECT;
    requetes = commandes = classes = 0;
    initialiser(NORMAL);
    bs.GetMemoryMap = carte_essai;
    sceller(&bs.Hdr,EFI_BOOT_SERVICES_SIGNATURE,sizeof bs);
    io[3].GetLocation = graphique;
    for (unsigned i = 0; i < fonctions; ++i) io[i].Pci.Read = config_essai;
    uint8_t *q = ADR(2)+3*64;
    q[17] = 2;
    placer(q+18,0x4ff7f,4);
    dm[48+22] = 2;
    dm[48+23] = 0;
    somme_ok(dm,48+24+24,9);
    EFI_STATUS s = nova_prequalification(image,&st);
    assert(s == EFI_ABORTED && !sorties && !chargements && !minuterie && !ecritures);
    assert(reserves == rendus && lectures == 3 && enumerations == 1);
    unsigned bilan = !passe.visites ? 1 : passe.perdue ? 2 : 0;
    if (bilan == 1) assert(cartes == 5 && !commandes && !classes);
    else assert(cartes == 8 && commandes == 4 && classes == 1);
    memset(&passe,0,sizeof passe);
    return bilan;
}
