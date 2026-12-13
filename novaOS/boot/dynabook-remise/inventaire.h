// SPDX-License-Identifier: MIT
// Plus de service susceptible d'allouer entre les deux cartes. Le résultat
// est descriptif et périmé pour toute action dès le retour des emprunts.
#include "preparation.h"
#include "chemins.h"
#include "tables.h"
#include "pages_boot.h"
#ifdef NOVA_TEST_BOOT
#include "service_boot.h"
static struct emprunt_boot *service_hote(const struct periode *);
#endif

struct plan {
    struct bilan bilan;
    struct decision decision;
    unsigned pages_mmio, absentes, types, acces, conflits;
    enum etat_source source;
    enum phase_plan phase;
    enum constat etat;
};
static bool allouer_zone(EFI_BOOT_SERVICES *bs, size_t taille, void **p) {
    void *q = NULL;
    if (!taille || taille > BUDGET || bs->AllocatePool(EfiLoaderData,taille,&q)) return false;
    *p = q;
    return etendue(q,taille) && (uintptr_t)q%8 == 0;
}
// L'inventaire A8 n'existe pas à cette borne. Utiliser uniquement les
// protocoles PCI I/O déjà empruntés. La liste n'atteste pas son exhaustivité
// physique. Un handle silencieux peut encore être maître sur un autre chemin.
static enum constat echantillonner(struct trajet *v, struct plan *plan, UINT32 classe) {
    struct bilan *b = &plan->bilan;
    if (b->chemin != EXACT || b->inconnus || b->sans_portee || !b->unite_cible ||
        b->conflit || b->hors_largeur) return EXACT; // décision de périmètre seule
    plan->phase = ETAT_PCI;
    if (classe != 0x02000020) return DIFFERENT; // mot déjà lu de l'I219
    for (unsigned i = 0; i < b->localises; ++i) {
        if (!v[i].affectation || !v[i].io->Pci.Read) return INVALIDE;
    }
    for (unsigned i = 0; i < b->localises; ++i) {
        EFI_PCI_IO_PROTOCOL *io = v[i].io;
        UINT16 commande = UINT16_MAX;
        if (io->Pci.Read(io,EfiPciIoWidthUint16,4,1,&commande)) return SERVICE;
        if (commande & 0xf800) return INVALIDE; // réservé ou réponse tout à un
        v[i].bme = (commande & 4) != 0;
        ++b->commandes;
        b->actifs += v[i].bme;
        if (v[i].affectation == b->unite_cible) b->actifs_unite += v[i].bme;
        if (v[i].bdf == 0xfe) b->bme_i219 = v[i].bme;
    }
    plan->phase = CLASSE_VOISIN;
    for (unsigned i = 0; i < b->localises; ++i) {
        // Candidat au voisin derrière pont uniquement. N'inférer ni une
        // classe ni un bus secondaire de la position historique.
        if (v[i].affectation != b->unite_cible || v[i].profondeur < 2 ||
            v[i].parent || v[i].bdf == 0xfe) continue;
        EFI_PCI_IO_PROTOCOL *io = v[i].io;
        UINT32 valeur = UINT32_MAX;
        if (io->Pci.Read(io,EfiPciIoWidthUint32,8,1,&valeur)) return SERVICE;
        if (!valeur || (valeur >> 24) == 255) return INVALIDE;
        ++b->candidats;
        if ((valeur >> 8) == 0x010802) {
            if (++b->stockage != 1) return AMBIGU;
            b->bme_nvme = v[i].bme;
        }
    }
    return EXACT;
}

static enum constat carte_stable(EFI_BOOT_SERVICES *bs, const struct carte *m,
                                 void *seconde, size_t capacite) {
    struct carte fin = {.descripteurs=seconde};
    enum constat c = obtenir_carte(bs,&fin,capacite);
    if (c != EXACT) return c;
    if (m->taille != fin.taille || m->cle != fin.cle || m->pas != fin.pas ||
        m->version != fin.version || !egal(m->descripteurs,seconde,m->taille)) return DIFFERENT;
    return EXACT;
}

static enum constat construire(EFI_SYSTEM_TABLE *st, struct plan *plan, struct zone image,
                               struct trajet *v, struct travaux *w, struct carte *m,
                               void *seconde, size_t capacite, UINT32 classe) {
    struct bilan *b = &plan->bilan;
    enum constat c = obtenir_carte(st->BootServices,m,capacite);
    if (c != EXACT) return c;
    c = indexer(m,b);
    if (c != EXACT) return c;
    if (!image.debut || image.debut%4096 || image.fin <= image.debut ||
        image.fin > UINTPTR_MAX-4095) return BORNE;
    image.fin = (image.fin+4095)&~4095ull;
    uint64_t n = image.fin-image.debut;
    if (n/4096 > UINT32_MAX || !lisible(m,(void *)image.debut,n,PROGRAMME)) return BORNE;
    b->pages = n/4096;
    unsigned reste = EFFORT;
    chemins(m,v,b,&reste);
    c = extraire(st,m,&w->premier,&plan->phase,&reste);
    if (c != EXACT) return c;
    enum phase_plan etape;
    plan->phase = CONFIRMATION;
    c = extraire(st,m,&w->second,&etape,&reste);
    if (c != EXACT || !meme_extrait(&w->premier,&w->second)) return DIFFERENT;
    plan->phase = STRUCTURES;
    c = decrire(w,v,b,image,&reste);
    if (c != EXACT) return c;
    for (size_t i = 0; i < m->nombre; ++i) {
        const uintptr_t *z = m->index[i].valeur;
        if (!sensible(z[2])) continue;
        if (((z[1]-1) >> w->premier.dmar[36]) > 1) b->hors_largeur = true;
        for (unsigned j = 0; j < b->exceptions; ++j)
            if (intersection(w->reserves[j],(struct zone){z[0],z[1]})) b->conflit = true;
    }
    // Plus de déréférencement de chemin après cette borne.
    plan->phase = CONFIRMATION;
    c = carte_stable(st->BootServices,m,seconde,capacite);
    if (c != EXACT) return c;
    c = echantillonner(v,plan,classe);
    if (c != EXACT) return c;
    if (b->commandes) {
        plan->phase = STABILITE;
        c = carte_stable(st->BootServices,m,seconde,capacite);
        if (c != EXACT) return c;
    }
    plan->phase = PREPARATION;
    const struct periode instant = {st,w->unites,b,image,m->cle,m->index,m->nombre};
    const struct ressources_boot r = pages_boot(&instant,m,w);
    plan->pages_mmio = r.presentes;
    plan->absentes = r.absentes;
    plan->types = r.type;
    plan->acces = r.interdites;
    plan->conflits = r.conflits;
    plan->source = prealable(&instant,&r);
#ifdef NOVA_TEST_BOOT
    // Seule la liaison Darwin possède le service inerte. Le chemin PE
    // n'embarque ni ce service, ni son lecteur ni une adresse de repli.
    struct emprunt_boot *e = plan->source == PAS_DE_SOURCE ? service_hote(&instant) : NULL;
    if (e) {
        struct capture_boot capture;
        plan->source = nova_observer_boot(&instant,&r,e,&capture);
        if (plan->source == OBSERVATION) {
            plan->phase = STABILITE;
            c = carte_stable(st->BootServices,m,seconde,capacite);
            if (c != EXACT) { e->usage = PERDU; return c; }
            plan->phase = PREPARATION;
            if (nova_consommable(&instant,e,&capture)) {
                struct decision d = nova_preparer(&instant,&capture.emission);
                if (nova_consommable(&instant,e,&capture)) {
                    e->usage = CONSOMME;
                    plan->decision = d;
                    return EXACT;
                }
            }
            plan->source = PERIODE_PERDUE;
        }
    }
#endif
    // Aucun nouvel emprunt en cas de refus. Seuls les manques sont rendus.
    plan->decision = nova_preparer(&instant,NULL);
    return EXACT;
}

static void relever_plan(EFI_SYSTEM_TABLE *st, struct plan *p, struct zone image,
                         const struct cle_pci *cles, size_t n, UINT32 classe) {
    EFI_BOOT_SERVICES *bs = st->BootServices;
    p->phase = RACINE_ACPI;
    if (!st->NumberOfTableEntries) { p->etat = ABSENT; return; }
    void *pools[5] = {0};
    EFI_GUID guid = EFI_DEVICE_PATH_PROTOCOL_GUID;
    struct carte m = {0};
    p->phase = MEMOIRE_EFI;
    p->etat = BORNE;
    if (n > BUDGET/sizeof(struct trajet)) return;
    p->etat = SERVICE;
    if (!allouer_zone(bs,n*sizeof(struct trajet),&pools[0]) ||
        !allouer_zone(bs,sizeof(struct travaux),&pools[1])) goto fin;
    struct trajet *v = pools[0];
    p->bilan.localises = n;
    for (size_t i = 0; i < n; ++i) {
        void *q = NULL;
        EFI_STATUS s = bs->HandleProtocol((EFI_HANDLE)cles[i].valeur[0],&guid,&q);
        v[i] = (struct trajet){.noeuds=q,.bdf=cles[i].valeur[2],
            .io=(EFI_PCI_IO_PROTOCOL *)cles[i].valeur[1],
            .etat=s == EFI_NOT_FOUND ? ABSENT : s ? SERVICE : q ? EXACT : INVALIDE};
    }
    UINTN taille = 0;
    if (bs->GetMemoryMap(&taille,NULL,&m.cle,&m.pas,&m.version) != EFI_BUFFER_TOO_SMALL)
        goto fin;
    if (!format(taille,m.pas,m.version) || taille > BUDGET - 12*m.pas) {
        p->etat = BORNE;
        goto fin;
    }
    taille += 12*m.pas;
    if (!allouer_zone(bs,taille,&pools[2]) || !allouer_zone(bs,taille,&pools[3]) ||
        !allouer_zone(bs,taille/sizeof(EFI_MEMORY_DESCRIPTOR)*sizeof *m.index,&pools[4]))
        goto fin;
    // Le remplissage de l'éventuel bourrage n'est pas garanti par EFI.
    for (size_t i = 0; i < taille; ++i) {
        ((volatile uint8_t *)pools[2])[i] = 0;
        ((volatile uint8_t *)pools[3])[i] = 0;
    }
    m.descripteurs = pools[2];
    m.index = pools[4];
    p->etat = construire(st,p,image,v,pools[1],&m,pools[3],taille,classe);
fin:
    for (unsigned i = 5; i; --i) {
        if (pools[i-1] && bs->FreePool(pools[i-1])) {
            p->phase = RETRAIT;
            p->etat = SERVICE;
        }
    }
}

static void nombre(EFI_SYSTEM_TABLE *st, uint64_t n) {
    CHAR16 s[21] = {0};
    unsigned i = 20;
    do { s[--i] = '0'+n%10; n /= 10; } while (n);
    texte(st,s+i);
}
// Seuls les libellés et les retours à la ligne changent pour la photo.
// La sortie historique reste celle du lot 3 hors sélection explicite.
#ifdef NOVA_DYNABOOK_PHOTO
#define LIBELLE(historique, photo) photo
#else
#define LIBELLE(historique, photo) historique
#endif
static void bilan_plan(EFI_SYSTEM_TABLE *st, const struct plan *p) {
    static const CHAR16 *const noms[] = {
        u"non lance",u"carte EFI / PE",u"RSDP",u"XSDT/RSDT",u"DMAR",
        u"seconde carte / tables",u"perimetres DMAR",u"Command PCI",
        u"classe stockage",u"carte apres PCI",u"plan",u"liberation"
    };
    if (p->etat != EXACT) {
        texte(st,u"REFUS : "); texte(st,noms[p->phase]); texte(st,u" - ");
        texte(st,motif(p->etat)); texte(st,LIBELLE(u". Plan indisponible.\r\n",u".\r\n"));
        return;
    }
    const struct bilan *b = &p->bilan;
    texte(st,u"Chemins PCI : "); texte(st,motif(b->chemin));
    texte(st,LIBELLE(u" (decodes/localises) ",u"\r\nDecodes/localises ")); nombre(st,b->chemins); texte(st,u"/"); nombre(st,b->localises);
    texte(st,LIBELLE(u" dont sous pont valides ",u"  sous pont valides ")); nombre(st,b->branches);
    texte(st,u"\r\nDRHD/INCLUDE_ALL "); nombre(st,b->unites); texte(st,u"/"); nombre(st,b->globales);
    texte(st,u"  RMRR "); nombre(st,b->exceptions);
    texte(st,LIBELLE(u"  sources IRQ declarees ",u"\r\nsources IRQ declarees ")); nombre(st,b->irq);
    texte(st,b->ir_demande ? u"  IR annonce" : u"  IR non annonce");
    texte(st,b->opt_in ? u"  opt-in\r\n" : u"\r\n");
    texte(st,LIBELLE(u"Fonctions explicites/residuelles/inconnues ",u"Fn explicites/defaut/inconnues "));
    nombre(st,b->explicites); texte(st,u"/"); nombre(st,b->par_defaut);
    texte(st,u"/"); nombre(st,b->sans_portee);
#ifndef NOVA_DYNABOOK_PHOTO
    texte(st,u"  clauses non resolues "); nombre(st,b->inconnus);
#endif
    texte(st,u"\r\nI219 : ");
    texte(st,b->cible == EXPLICITE ? u"explicite" : b->cible == RESIDUEL ? u"INCLUDE_ALL" : u"inconnue");
    texte(st,u"  voisins possibles "); nombre(st,b->voisins);
#ifdef NOVA_DYNABOOK_PHOTO
    texte(st,u"  non resolus "); nombre(st,b->inconnus);
#endif
    if (b->commandes) {
        texte(st,u"\r\nBME a 1 / lus "); nombre(st,b->actifs); texte(st,u"/"); nombre(st,b->commandes);
        texte(st,u"  dont sur unite I219 "); nombre(st,b->actifs_unite);
        texte(st,b->bme_i219 ? u"  I219=1" : u"  I219=0");
        texte(st,u"\r\nClasses sous pont lues "); nombre(st,b->candidats);
        texte(st,!b->stockage ? u"  classe NVMe inconnue" :
              b->bme_nvme ? u"  classe NVMe, BME=1" : u"  classe NVMe, BME=0");
    } else texte(st,LIBELLE(u"  Command et classes voisines non lus",u"\r\nCommand et classes voisines non lus"));
    texte(st,u"\r\n");
    texte(st,LIBELLE(u"Pages PE / Boot (chargeur inclus) / Runtime ",u"Pages PE/Boot/Runtime "));
    nombre(st,b->pages); texte(st,u"/"); nombre(st,b->pages_boot); texte(st,u"/"); nombre(st,b->pages_runtime);
    texte(st,LIBELLE(u"\r\nMinimum a proteger (Boot, Runtime, ACPI) : ",u"\r\nMinimum Boot/Runtime/ACPI "));
    nombre(st,b->pages_initiales); texte(st,u" pages, plages "); nombre(st,b->intervalles);
    texte(st,LIBELLE(u"\r\nDRHD pages MMIO UC possibles ",u"\r\nDRHD UC? ")); nombre(st,p->pages_mmio);
    texte(st,LIBELLE(u" absentes ",u" abs ")); nombre(st,p->absentes);
    texte(st,LIBELLE(u" type ",u" typ ")); nombre(st,p->types);
    texte(st,LIBELLE(u" acces ",u" acc ")); nombre(st,p->acces);
    texte(st,LIBELLE(u" conflits ",u" con ")); nombre(st,p->conflits);
    texte(st,u"\r\nEtat Boot : ");
    static const CHAR16 *const raisons[] = {
        u"aucun canal du detenteur",u"perimetre non resolu",u"ressource non etablie",
        u"reference absente ou etrangere",u"methode ou champ non garanti",
        u"periode perdue",u"lecture partielle",u"revision inconnue",
        u"etat divergent",u"limites PMR inconnues",u"instantane sans mandat"
    };
    texte(st,raisons[p->source]);
    if (p->source == OBSERVATION) {
        const struct decision *d = &p->decision;
        texte(st,u"\r\nRTPS/TES/IRES "); nombre(st,d->racines); texte(st,u"/");
        nombre(st,d->traductions); texte(st,u"/"); nombre(st,d->remappages);
        texte(st,u" PMR actives/PE/minimum "); nombre(st,d->pmr_actives);
        texte(st,u"/"); nombre(st,d->pe_couverts); texte(st,u"/"); nombre(st,d->pmr_ensemble);
        texte(st,u"\r\nMaintien a verifier "); nombre(st,d->conserver);
        texte(st,u" traductions a preparer "); nombre(st,d->preparer);
        texte(st,u" IRQ a preparer "); nombre(st,d->irq_a_preparer);
        if (d->manques & PROTECTION_PARTIELLE) texte(st,u" PMR partielles");
    }
    texte(st,u"\r\nREFUS : ");
    unsigned m = p->decision.manques;
    if (m & TOPOLOGIE) texte(st,LIBELLE(u"perimetre incomplet. ",u"perimetre partiel. "));
    if (m & ETENDUE) texte(st,u"portee physique inconnue. ");
    if (m & RESERVES) texte(st,b->conflit ? u"RMRR sur pages sensibles. " : u"RMRR a verifier. ");
#ifdef NOVA_DYNABOOK_PHOTO
    if (m & (TOPOLOGIE|ETENDUE|RESERVES)) texte(st,u"\r\n");
#endif
    if (m & LOCALISATIONS) texte(st,u"BME inconnus.");
    else if (m & DMA_POSSIBLE) texte(st,u"DMA possible, confinement inconnu.");
    else texte(st,u"BME lus a zero, garde inconnue.");
    if (m & MAITRES) texte(st,u"\r\nMaitres hors liste non exclus.");
    if (m & VOISIN) texte(st,u" Voisin NVMe non etabli.");
    if (m & PROPRIETAIRE) texte(st,u"\r\nMandat Boot absent.");
    if (m & INSTANT) texte(st,u" Etat VT-d/PMR et remappage IRQ non fournis.");
    static const CHAR16 *const suite[] = {
        u"resoudre les portees et chemins",u"clarifier les plages sensibles",
        u"identifier le stockage sous Boot",u"obtenir l'etat VT-d sous Boot",
        u"ecarter le releve",u"etablir les limites PMR",u"obtenir le mandat Boot",
        u"examiner le maintien",u"etudier une preparation sous Boot"
    };
    texte(st,u"\r\nSuite : "); texte(st,suite[p->decision.suite]);
    texte(st,u". Aucune reprise.\r\n");
}
#undef LIBELLE
