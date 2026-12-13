// SPDX-License-Identifier: MIT
// Effets comptés et motifs vérifiés par le banc de référence, sans lecteur VT-d.
#define NOVA_TEST_PHOTO 1
static void verifier_texte(const char *);
#define main parcours
#include "essai.c"
#undef main

static unsigned hauteur, largeur;

static void verifier_texte(const char *s) {
    unsigned x = 0, y = 0;
    while (*s) {
        if (*s == '\r') {
            assert(*++s == '\n');
            x = 0;
            ++y;
        } else {
            assert(*s >= 32 && *s < 127 && ++x < 80);
            if (x > largeur) largeur = x;
        }
        ++s;
    }
    // Une ligne pour le parent et une pour le curseur après CRLF.
    assert(!x && y <= 23);
    if (y > hauteur) hauteur = y;
}

int main(int argc, char **argv) {
    assert(!parcours(argc,argv));
    // Bornes de présentation, sans introduire cette combinaison dans le plan.
    // Les valeurs maximales testent les colonnes, jamais l'admission.
    struct plan p = {.etat=EXACT, .source=PERIODE_PERDUE,
        .pages_mmio=UINT32_MAX, .absentes=UINT32_MAX, .types=UINT32_MAX,
        .acces=UINT32_MAX, .conflits=UINT32_MAX};
    p.decision.manques = TOPOLOGIE | ETENDUE | RESERVES | DMA_POSSIBLE |
        MAITRES | VOISIN | PROPRIETAIRE | INSTANT;
    p.bilan = (struct bilan){
        .localises=UINT32_MAX,.chemins=UINT32_MAX,.branches=UINT32_MAX,.inconnus=UINT32_MAX,
        .exceptions=UINT32_MAX,.irq=UINT32_MAX,.sans_portee=UINT32_MAX,.unites=UINT32_MAX,
        .globales=UINT32_MAX,.explicites=UINT32_MAX,.par_defaut=UINT32_MAX,.voisins=UINT32_MAX,
        .pages=UINT32_MAX,.pages_boot=UINT64_MAX,.pages_runtime=UINT64_MAX,.pages_initiales=UINT64_MAX,
        .intervalles=UINT32_MAX,.commandes=UINT32_MAX,.actifs=UINT32_MAX,.actifs_unite=UINT32_MAX,
        .candidats=UINT32_MAX,.opt_in=true,.conflit=true,.chemin=BORNE,.cible=RESIDUEL
    };
    for (unsigned k=0; k<3; ++k) {
        cas = NORMAL;
        ecran[0] = 0;
        if (k == 1) p.bilan.commandes = 0;
        struct cible c = k == 2 ? (struct cible){BORNE,BORNE,BORNE} :
                                   (struct cible){EXACT,EXACT,EXACT};
        afficher(&st,c,ENTETE,&p);
        verifier_texte(ecran);
        assert(hauteur < 23);
    }
    printf("photo=80x25 largeur=%u lignes=%u\n",largeur,hauteur);
    return 0;
}
