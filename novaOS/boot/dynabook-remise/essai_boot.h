// SPDX-License-Identifier: MIT
// Double de service Darwin uniquement. Les ressources ci-dessous sont des
// identifiants fictifs. Aucun appel n'interprète une adresse comme pointeur.
enum anomalie {
    SANS_SERVICE, PAGE_MANQUANTE, PAGE_RAM, PAGE_RP, SANS_UC, SANS_TITRE, MAUVAISE_BASE,
    MAUVAIS_SEGMENT, MEME_PAGE, TITRE_COURT, MAUVAIS_TYPE, MAUVAIS_MODE, SANS_VER,
    SANS_ETENDUE, EPOQUE, AUTRE_BOOT, FAUSSE_CLE, ANCIEN, FONCTION_ABSENTE,
    RTPS_SEUL, TRADUCTION, REMAPPAGE, SANS_PMR, PMR_BASSE, PMR_HAUTE, PE_SEUL,
    PAS_INCONNU, LIMITE_HORS_LARGEUR, PAS_MAUVAIS, DESACTIVE, CAP_ABSENT, STATUT,
    IR_SANS_CAP, EPM_SEUL, VER_INVALIDE, VER_INSTABLE, PERTE, RETOUR_EGAL,
    CARTE_PERDUE, AVANT_DECISION, APRES_DECISION, REFERENCE_REMPLACEE,
    CARTE_MEME_CLE, GENERATION_CHANGE, SANS_ACCORD, DOUBLE_APPEL, CASCADE, PARTIEL, VARIATION
};
struct proprietaire { unsigned rang; };
static const struct proprietaire boot = {1};
static struct reference_boot titres[2];
static struct emprunt_boot session;
static const struct periode etrangere = {0};
static enum anomalie anomalie;
static unsigned consultations, appels_boot, controles_fin, borne, compteurs[2][NB_CHAMPS];
static bool perdu;
static char journal[80];

static void ajouter_pages(UINTN *n, EFI_MEMORY_DESCRIPTOR *d, UINTN *cle) {
    if (!serie_boot) return;
    if (cartes == 8 && anomalie == CARTE_PERDUE) ++*cle;
    *n = 6*sizeof *d;
    for (unsigned i = 0; i < 2; ++i) {
        d[i+4] = (EFI_MEMORY_DESCRIPTOR){.Type=EfiMemoryMappedIO,.PhysicalStart=0x102000+4096*i,
            .NumberOfPages=1,.Attribute=EFI_MEMORY_UC};
    }
    if (cartes == 8 && anomalie == CARTE_MEME_CLE) d[5].Attribute = EFI_MEMORY_WB;
    if (anomalie == PAGE_MANQUANTE) *n -= sizeof *d;
    if (anomalie == PAGE_RAM) d[5].Type = EfiConventionalMemory;
    if (anomalie == PAGE_RP) d[5].Attribute |= EFI_MEMORY_RP;
    if (anomalie == SANS_UC) d[5].Attribute = EFI_MEMORY_WB;
}
static bool actuel(const struct proprietaire *q,uint64_t generation,const struct periode *instant) {
    assert(q == &boot && generation == 42 && instant == session.periode);
    if (cartes == 8) {
        ++controles_fin;
        if ((anomalie == AVANT_DECISION && controles_fin == 1) ||
            (anomalie == APRES_DECISION && controles_fin == 2)) perdu = true;
    }
    return !perdu;
}

// Vérifier chaque champ et chaque largeur de la source, indépendamment
// du décodage. La trace distingue les deux unités et les relectures.
static size_t consulter(const struct reference_boot *r,enum champ_boot champ,UINT64 *valeur) {
    assert(r == titres || r == titres+1);
    unsigned u = r == titres;
    assert(cartes == 7 && lectures == 3 && commandes == 3 && classes == 1);
    assert(champ < NB_CHAMPS && consultations+1 < sizeof journal);
    journal[consultations++] = (char)((u ? 'a' : 'A') + champ);
    unsigned fois = ++compteurs[u][champ];
    assert(fois <= (champ == VERSION_VTD ? 3u : 2u));
    bool pmr = anomalie == PMR_BASSE || anomalie == PMR_HAUTE || anomalie == PE_SEUL ||
               anomalie == PAS_INCONNU || anomalie == PAS_MAUVAIS || anomalie == DESACTIVE ||
               anomalie == LIMITE_HORS_LARGEUR || anomalie == SANS_ETENDUE ||
               anomalie == PARTIEL || anomalie == VARIATION;
    unsigned largeur = 4;
    switch (champ) {
    case VERSION_VTD:
        *valeur = anomalie == VER_INVALIDE ? 0x70 :
            (anomalie == VER_INSTABLE && fois == 2) ? 0x11 : u ? 0x40 : 0x10;
        break;
    case CAP_VTD:
        largeur = 8;
        *valeur = u ? 0x1c0000c40660462ull : 0xd2008c40660462ull;
        if (anomalie == SANS_PMR) *valeur &= ~96ull;
        if (anomalie == PMR_BASSE) *valeur &= ~64ull;
        if (anomalie == PMR_HAUTE) *valeur &= ~32ull;
        if (anomalie == CAP_ABSENT) *valeur = 0;
        break;
    case ECAP_VTD:
        largeur = 8;
        *valeur = u ? 0x29a00f0505eull : 0xf050da;
        if (anomalie == IR_SANS_CAP) *valeur &= ~8ull;
        break;
    case GSTS_VTD:
        *valeur = 0x40000000;
        if (anomalie == TRADUCTION) *valeur |= 0x80000000;
        if (anomalie == REMAPPAGE || anomalie == IR_SANS_CAP) *valeur = 0xc3000000;
        if (anomalie == STATUT) *valeur = 0x80000000;
        break;
    case PMEN_VTD:
        assert(anomalie != SANS_PMR);
        *valeur = anomalie == EPM_SEUL ? 0x80000000 : pmr ? 0x80000001 : 0;
        break;
    case PLMBASE_VTD: case PLMLIMIT_VTD:
        assert(pmr && anomalie != PMR_HAUTE);
        *valeur = champ == PLMBASE_VTD ? 0x400000 : 0x200000;
        if (anomalie == PMR_BASSE) *valeur = 0x200000;
        break;
    case PHMBASE_VTD: case PHMLIMIT_VTD:
        assert(pmr && anomalie != PMR_BASSE);
        largeur = 8;
        *valeur = (uintptr_t)(champ == PHMBASE_VTD ? ADR(anomalie == PE_SEUL ? 3 : 0) : ADR(4));
        if (anomalie == DESACTIVE) *valeur = champ == PHMBASE_VTD ? 0x400000 : 0;
        if (anomalie == LIMITE_HORS_LARGEUR) *valeur |= 1ull<<52;
        break;
    default: abort();
    }
    if (anomalie == GENERATION_CHANGE && consultations == 12) ++session.generation;
    if (anomalie == DOUBLE_APPEL && consultations == 1) {
        struct capture_boot concurrent;
        assert(nova_observer_boot(NULL,NULL,&session,&concurrent) == PERIODE_PERDUE);
        assert(!concurrent.emission.mesures);
    }
    if (anomalie == PERTE && consultations == 5) perdu = true;
    if (anomalie == RETOUR_EGAL && consultations == 4) {
        ++titres[1].generation;
        perdu = true;
        --titres[1].generation;
    }
    if (anomalie == REFERENCE_REMPLACEE && consultations == 5) ++titres[0].generation;
    if (anomalie == VARIATION && champ == borne && fois == 2) *valeur ^= 1;
    if ((anomalie == CASCADE && u && champ == CAP_VTD) ||
        (anomalie == PARTIEL && consultations == borne)) return largeur-1;
    return largeur;
}

static struct emprunt_boot *service_hote(const struct periode *instant) {
    if (!serie_boot) return NULL;
    assert(++appels_boot == 1 && cartes == 7 && instant->cle == 700);
    if (anomalie == SANS_SERVICE) return NULL;
    // Deux affectations indépendantes de la description DMAR, ordre inversé.
    titres[0] = (struct reference_boot){&boot,42,0x103000,4096,1,511,REGISTRES_VTD,
                                       UC_LECTURE_ALIGNEE_32_64,48,21,12};
    titres[1] = (struct reference_boot){&boot,42,0x102000,4096,0,511,REGISTRES_VTD,
                                       UC_LECTURE_ALIGNEE_32_64,48,21,12};
    session = (struct emprunt_boot){instant,&boot,42,700,titres,2,actuel,consulter,NEUF};
    if (anomalie == SANS_ACCORD) perdu = true;
    if (anomalie == SANS_TITRE) session.nombre = 1;
    if (anomalie == MAUVAISE_BASE) titres[0].debut = 0x104000;
    if (anomalie == MAUVAIS_SEGMENT) titres[0].segment = 2;
    if (anomalie == MEME_PAGE) titres[0].debut = titres[1].debut;
    if (anomalie == TITRE_COURT) titres[0].longueur = 4095;
    if (anomalie == MAUVAIS_TYPE) titres[0].nature = INDETERMINE;
    if (anomalie == MAUVAIS_MODE) titres[0].methode = SANS_METHODE;
    if (anomalie == SANS_VER) titres[0].lectures &= ~1;
    if (anomalie == SANS_ETENDUE) titres[1].lectures &= ~(1u<<PHMLIMIT_VTD);
    if (anomalie == EPOQUE) titres[0].generation = 41;
    if (anomalie == AUTRE_BOOT) session.periode = &etrangere;
    if (anomalie == FAUSSE_CLE) session.cle = 699;
    if (anomalie == ANCIEN) session.usage = CONSOMME;
    if (anomalie == FONCTION_ABSENTE) session.consulter = NULL;
    if (anomalie == PAS_INCONNU) titres[1].pas_haut = 0;
    if (anomalie == PAS_MAUVAIS) titres[1].pas_bas = 32;
    return &session;
}

static void exercice(enum anomalie a, const char *nom,const char *mot,unsigned nombre) {
    anomalie = a;
    ++serie_boot;
    ++serie_plan;
    mode = PARTAGE;
    fonctions = 3;
    requetes = commandes = classes = consultations = appels_boot = controles_fin = 0;
    perdu = false;
    memset(journal,0,sizeof journal);
    memset(compteurs,0,sizeof compteurs);
    verifier(NORMAL,nom,mot,1,3);
    assert(consultations == nombre);
    bool recu = strstr(ecran,"instantane sans mandat") != NULL;
    assert(!recu || (controles_fin == 2 && session.usage == CONSOMME &&
           strstr(ecran,"Mandat Boot absent") && strstr(ecran,"Garde DMA/IRQ et NVMe")));
    if (!recu) assert(!strstr(ecran,"RTPS/TES/IRES"));
    if (appels_boot && a != SANS_SERVICE) {
        assert(session.usage == PERDU || session.usage == CONSOMME);
        struct capture_boot copie;
        // Refus avant tout déréférencement de l'ancienne période.
        assert(nova_observer_boot(NULL,NULL,&session,&copie)==PERIODE_PERDUE);
        assert(!copie.emission.mesures && consultations == nombre);
        session.periode = NULL;
    }
    printf("etat=%s rang=%u demandes=%u valide=%u trace=%s\n",nom,borne,nombre,recu,journal);
}

#define ETAT(k,m,n) exercice(k,#k,m,n)
static void tester_boot(void) {
    ETAT(SANS_SERVICE,"aucun canal du detenteur",0);
    ETAT(PAGE_MANQUANTE,"absentes 1",0);
    ETAT(PAGE_RAM,"type 1",0);
    ETAT(PAGE_RP,"acces 1",0);
    ETAT(SANS_UC,"acces 1",0);
    ETAT(SANS_TITRE,"reference absente ou etrangere",0);
    ETAT(MAUVAISE_BASE,"reference absente ou etrangere",0);
    ETAT(MAUVAIS_SEGMENT,"reference absente ou etrangere",0);
    ETAT(MEME_PAGE,"reference absente ou etrangere",0);
    ETAT(TITRE_COURT,"reference absente ou etrangere",0);
    ETAT(MAUVAIS_TYPE,"reference absente ou etrangere",0);
    ETAT(MAUVAIS_MODE,"methode ou champ non garanti",0);
    ETAT(SANS_VER,"methode ou champ non garanti",0);
    ETAT(SANS_ETENDUE,"methode ou champ non garanti",6);
    ETAT(EPOQUE,"reference absente ou etrangere",0);
    ETAT(AUTRE_BOOT,"periode perdue",0);
    ETAT(FAUSSE_CLE,"periode perdue",0);
    ETAT(ANCIEN,"periode perdue",0);
    ETAT(FONCTION_ABSENTE,"methode ou champ non garanti",0);
    ETAT(RTPS_SEUL,"RTPS/TES/IRES 2/0/0",22);
    assert(strstr(ecran,"traductions a preparer 2 IRQ a preparer 2"));
    printf("exemple-boot\n%sfin-exemple\n",ecran);
    ETAT(TRADUCTION,"RTPS/TES/IRES 2/2/0",22);
    assert(strstr(ecran,"traductions a preparer 0 IRQ a preparer 2"));
    ETAT(REMAPPAGE,"RTPS/TES/IRES 2/2/2",22);
    assert(strstr(ecran,"Maintien a verifier 2 traductions a preparer 0 IRQ a preparer 0"));
    ETAT(SANS_PMR,"RTPS/TES/IRES 2/0/0",18);
    ETAT(PMR_BASSE,"PMR actives/PE/minimum 2/0/0",30);
    ETAT(PMR_HAUTE,"PMR actives/PE/minimum 2/2/2",30);
    ETAT(PE_SEUL,"PMR actives/PE/minimum 2/2/0",38);
    ETAT(PAS_INCONNU,"limites PMR inconnues",19);
    ETAT(LIMITE_HORS_LARGEUR,"etat divergent",19);
    ETAT(PAS_MAUVAIS,"limites PMR inconnues",19);
    ETAT(DESACTIVE,"limites PMR inconnues",19);
    ETAT(CAP_ABSENT,"etat divergent",5);
    ETAT(STATUT,"etat divergent",5);
    ETAT(IR_SANS_CAP,"etat divergent",5);
    ETAT(EPM_SEUL,"etat divergent",6);
    ETAT(VER_INVALIDE,"revision inconnue",2);
    ETAT(VER_INSTABLE,"etat divergent",2);
    ETAT(PERTE,"periode perdue",5);
    ETAT(RETOUR_EGAL,"periode perdue",4);
    ETAT(CARTE_PERDUE,"carte apres PCI - discordant",22);
    ETAT(AVANT_DECISION,"periode perdue",22);
    ETAT(APRES_DECISION,"periode perdue",22);
    ETAT(REFERENCE_REMPLACEE,"periode perdue",5);
    ETAT(CARTE_MEME_CLE,"carte apres PCI - discordant",22);
    ETAT(GENERATION_CHANGE,"periode perdue",12);
    ETAT(SANS_ACCORD,"periode perdue",0);
    ETAT(DOUBLE_APPEL,"periode perdue",1);
    ETAT(CASCADE,"lecture partielle",14);
    for (borne=1; borne<=38; ++borne) ETAT(PARTIEL,"lecture partielle",borne);
    for (borne=0; borne<NB_CHAMPS; ++borne)
        ETAT(VARIATION,"etat divergent",borne ? 19-borne : 2);
    printf("inertes=%u EBS=%u lancement=%u minuterie=%u ecritures=%u\n",
           serie_boot,sorties,chargements,minuterie,ecritures);
}
