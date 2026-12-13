// SPDX-License-Identifier: MIT
// Services et adresses appartenant uniquement au processus Darwin.
// Ni récupération ni injection d'un seul identifiant issu d'un relevé PC.
enum situation {
    COMPLET, DIRECT, PORT_RACINE, SANS_TOUS, SANS_DMAR, DEUX_RSDP, DEUX_DMAR, SIGNATURE,
    RSDP_COURT, MAUVAISE_REVISION, MAUVAISE_SOMME, XSDT_TAILLE, XSDT_INACCESSIBLE,
    RSDT_HORS_CARTE, DMAR_SOMME, DMAR_REVISION, DMAR_CORPS, DMAR_LARGEUR, DMAR_RESERVE,
    DRHD_DOUBLE, DRHD_SANS_BASE, DRHD_FIN, DRHD_DOUBLE_TOUS, SCOPE_COURT, SCOPE_INVALIDE,
    SCOPE_DOUBLE, SCOPE_HORS_LISTE, RMRR_INVERSE, EXTENSION, SUR_PE, LECTURE_REFUSEE,
    CARTE_DOUBLE, CARTE_PAS, CARTE_TRONQUEE, CARTE_CLE, CARTE_CONTENU, CARTE_FIN,
    IMAGE_BORNE, IMAGE_ABSENTE, IMAGE_TYPE, HORS_PORTEE, SANS_CHEMIN, CHEMIN_SERVICE,
    MAUVAISE_FIN, INSTANCE, HORS_CHEMIN, TRONCATURE, RACINE, AUTRE_RACINE,
    PREFIXE, MAUVAIS_DF, MAUVAISE_TAILLE, NOEUD, SANS_PARENT, ALLOCATION, RENDU, PORT_SANS_PREFIXE, DOUBLE_IRQ, SANS_IR,
    SANS_TABLE, ACS_RESERVEE, FILS_I219, MEMOIRE_EPUISEE, FONCTION_SANS_LECTURE,
    PARTAGE, ACTIFS_NULS, STOCKAGE_INCONNU, PLUSIEURS, AUTRE_CLASSE, CLE_APRES,
    ERREUR_COMMANDE, VALEUR_COMMANDE, ERREUR_CLASSE, VALEUR_CLASSE
};
static unsigned defaut;
static EFI_STATUS complement(unsigned i, EFI_PCI_IO_PROTOCOL_WIDTH largeur, UINT32 offset,
                              UINTN n, void *valeur) {
    // L'ordre des protocoles initiaux diffère volontairement de l'ordre BDF.
    static const unsigned ordre[] = {1,0,2,3};
    assert(n == 1 && lectures == 3 && requetes == fonctions && cartes == 6);
    if (offset == 4) {
        assert(largeur == EfiPciIoWidthUint16 && commandes < fonctions && !classes);
        assert(i == ordre[commandes++]);
        if (mode == ERREUR_COMMANDE && commandes == defaut) return EFI_DEVICE_ERROR;
        *(UINT16 *)valeur = mode == VALEUR_COMMANDE && commandes == defaut ?
            0xffff : mode == ACTIFS_NULS || !i ? 0 : 4;
        return 0;
    }
    assert(offset == 8 && largeur == EfiPciIoWidthUint32 && commandes == fonctions);
    assert(i == 2+classes && i < fonctions);
    ++classes;
    if (mode == ERREUR_CLASSE && classes == defaut) return EFI_DEVICE_ERROR;
    *(UINT32 *)valeur = mode == VALEUR_CLASSE && classes == defaut ? UINT32_MAX :
        mode == STOCKAGE_INCONNU || (mode == AUTRE_CLASSE && i == 2) ? 0x02000001 : 0x01080201;
    return 0;
}
#ifdef NOVA_PE_UNIQUE
static _Alignas(4096) uint8_t espace[6*4096+NOVA_ETENDUE];
#else
static _Alignas(4096) uint8_t espace[6*4096];
#endif
#define ADR(i) (espace+(i)*4096)
static uint8_t *const tete = ADR(1), *const xsdt = ADR(1)+128, *const dm = ADR(1)+512;
static bool panne(unsigned i, bool retour) {
    return serie_plan && i == defaut && (retour ? mode == RENDU : mode == ALLOCATION);
}
static void placer(uint8_t *p, uint64_t x, unsigned n) {
    while (n--) { *p++ = (uint8_t)x; x >>= 8; }
}
static void somme_ok(uint8_t *p, unsigned n, unsigned k) {
    p[k] = 0;
    for (unsigned i = 0; i < n; ++i) if (i != k) p[k] -= p[i];
}
static EFI_STATUS carte_plan(UINTN *n, EFI_MEMORY_DESCRIPTOR *d, UINTN *cle,
                              UINTN *pas, UINT32 *ver) {
    assert(cartes <= 8 && lectures == 3 && requetes == fonctions);
    *cle = 700 + (mode == CARTE_CLE && cartes == 6) + (mode == CLE_APRES && cartes == 7);
    *pas = sizeof *d; *ver = 1;
    if (!d) { *n = mode == MEMOIRE_EPUISEE ? BUDGET*2 : 4*sizeof *d; return EFI_BUFFER_TOO_SMALL; }
    assert(*n >= 4*sizeof *d);
    *n = 4*sizeof *d;
    if (cartes == 6 && mode == CARTE_FIN) return EFI_DEVICE_ERROR;
    if (mode == CARTE_PAS) *pas = 39;
    if (mode == CARTE_TRONQUEE) --*n;
    for (unsigned i = 0; i < 4; ++i)
        d[3-i] = (EFI_MEMORY_DESCRIPTOR){.Type=i == 1 ? EfiACPIReclaimMemory :
            i == 3 ? EfiLoaderCode : EfiBootServicesData,
            .PhysicalStart=(uintptr_t)ADR(i), .NumberOfPages=i == 3 ? 2 : 1};
#ifdef NOVA_TEST_BOOT
    ajouter_pages(n,d,cle);
#endif
    if (mode == LECTURE_REFUSEE) d[2].Attribute = EFI_MEMORY_RP;
    if (mode == CARTE_DOUBLE) ++d[2].NumberOfPages;
    if (mode == IMAGE_TYPE) d[0].Type = EfiMemoryMappedIO;
    if (mode == CARTE_CONTENU && cartes == 6) d[0].Type = EfiLoaderData;
    return 0;
}

static EFI_STATUS chemin_plan(EFI_HANDLE h, void **q) {
    assert(serie_plan && lectures == 3 && cartes == 3 && ++requetes <= fonctions);
    unsigned i = (unsigned)((EFI_PCI_IO_PROTOCOL *)h-io);
    assert(i < fonctions);
    if (i == 1 && mode == SANS_CHEMIN) return EFI_NOT_FOUND;
    if (i == 2 && mode == CHEMIN_SERVICE) return EFI_DEVICE_ERROR;
    *q = ADR(2)+64*i;
    if (i == 2 && mode == HORS_CHEMIN) *q = ADR(5);
    if (i == 2 && mode == TRONCATURE) *q = ADR(3)-8;
    return 0;
}

static void exemple(void) {
    memset(espace,0,sizeof espace);
    li.ImageBase = ADR(3);
    li.ImageSize = 4097;
    if (mode == IMAGE_BORNE) li.ImageSize = UINT64_MAX;
    if (mode == IMAGE_ABSENTE) li.ImageSize = 0;
    for (unsigned i = 0; i < fonctions; ++i) {
        uint8_t *q = ADR(2)+64*i;
        placer(q,0x000c0102,4); placer(q+4,0x0a0841d0,4);
        placer(q+12,0x60101,4); q[16] = i ? 0 : 6; q[17] = i ? 1 : 31;
        if (i >= 2 && mode != SANS_PARENT) {
            placer(q+18,0x60101,4); q[23] = i;
            if (mode == PREFIXE) q[17] = 5;
            if (mode == FILS_I219) { q[16] = 6; q[17] = 31; }
            if (mode == AUTRE_RACINE) q[8] = 1;
            if (mode == MAUVAIS_DF) q[23] = 1;
            if (mode == NOEUD) q[18] = 3;
            if (mode == MAUVAISE_TAILLE) q[20] = 0;
            if (mode == RACINE) q[4] = 17;
            placer(q+24, mode == INSTANCE ? 0x4017f : mode == MAUVAISE_FIN ? 0 : 0x4ff7f,4);
        } else {
            if (i == 2) q[17] = 2;
            placer(q+18,0x4ff7f,4);
        }
    }
    const EFI_GUID ancien = ACPI_TABLE_GUID, moderne = ACPI_20_TABLE_GUID;
    bool court = mode == RSDT_HORS_CARTE;
    st.ConfigurationTable = (void *)espace;
    st.NumberOfTableEntries = mode == DEUX_RSDP ? 2 : 1;
    st.ConfigurationTable[0] = (EFI_CONFIGURATION_TABLE){court ? ancien : moderne,tete};
    st.ConfigurationTable[1] = st.ConfigurationTable[0];
    if (mode == SANS_TABLE) st.ConfigurationTable = NULL;
    if (mode == FONCTION_SANS_LECTURE) io[2].Pci.Read = NULL;
    memcpy(tete,"RSD PTR ",8);
    tete[15] = court ? 0 : mode == MAUVAISE_REVISION ? 3 : 2;
    placer(tete+16,0x1000,4);
    placer(tete+20,mode == RSDP_COURT ? 20 : 36,4);
    placer(tete+24,mode == XSDT_INACCESSIBLE ? UINT64_MAX-8 : (uintptr_t)xsdt,8);
    if (mode == SIGNATURE) tete[0] = 'Z';
    somme_ok(tete,20,8); somme_ok(tete,36,32);
    if (mode == MAUVAISE_SOMME) tete[32]++;
    unsigned nc = mode == XSDT_TAILLE ? 43 : mode == DEUX_DMAR ? 52 : 44;
    memcpy(xsdt,"XSDT",4); placer(xsdt+4,nc,4); xsdt[8] = 1;
    placer(xsdt+36,(uintptr_t)dm,8); placer(xsdt+44,(uintptr_t)dm,8);
    somme_ok(xsdt,nc,9);
    memcpy(dm,mode == SANS_DMAR ? "AUTR" : "DMAR",4);
    dm[8] = mode == DMAR_REVISION ? 3 : mode == PARTAGE ? 2 : 1;
    dm[36] = mode == DMAR_LARGEUR ? 64 : mode == HORS_PORTEE ? 31 : 47;
    dm[37] = mode == DMAR_RESERVE ? 8 : mode == SANS_IR ? 0 : 5;
    // Unité explicite pour la fonction sous pont puis unité résiduelle
    // déclarant une source d'interruption. Aucun état de contrôleur.
    uint8_t *r = dm+48;
    bool direct = mode == DIRECT || mode == PORT_RACINE;
    unsigned nr = direct ? 24 : 26;
    r[2] = nr; placer(r+8,0x101000,8);
    if (mode == DRHD_SANS_BASE) r[9] = r[10] = 0;
    r[16] = mode == PORT_RACINE ? 2 : 1; r[17] = nr-16;
    r[22] = mode == DIRECT ? 31 : 1; r[23] = mode == DIRECT ? 6 : 0;
    if (!direct) r[24] = 2;
    if (mode == DRHD_DOUBLE_TOUS) { r[4] = 1; r[16] = 3; }
    if (mode == DRHD_FIN) r[2] = 0xff;
    if (mode == ACS_RESERVEE) r[18] = 1;
    if (mode == PORT_SANS_PREFIXE) { r[16] = 2; r[17] = 8; r[2] = nr = 24; r[22] = 9; }
    if (mode == SCOPE_COURT) r[17] = 7;
    if (mode == SCOPE_INVALIDE) r[23] = 9;
    if (mode == SCOPE_HORS_LISTE) r[24] = 4;
    if (mode < PARTAGE) r += nr;
    else memset(r,0,nr);
    if (mode != SANS_TOUS) {
        r[2] = 24; r[4] = 1;
        placer(r+8,mode == DRHD_DOUBLE ? 0x101000 : 0x102000,8);
        r[16] = 3; r[17] = 8; r[20] = 5; r[22] = 30;
        if (mode == DOUBLE_IRQ) {
            memcpy(r+24,r+16,8); r[28] = 6; r[2] = 32; r += 8;
        }
        if (mode == SCOPE_DOUBLE) {
            memcpy(r+16,dm+64,10); r[2] = 26; r += 2;
        }
        r += 24;
    }
#ifdef NOVA_TEST_BOOT
    if (serie_boot) {
        // Autre unité sans fonction présentée. Jamais de crédit pour
        // un maître qui ne serait pas énuméré.
        r[2]=16; r[4]=1; r[6]=1;
        placer(r+8,0x103000,8); r += 16;
    }
#endif
    if (mode == EXTENSION) { r[0] = 9; r[2] = 4; r += 4; }
    if (mode == RMRR_INVERSE || mode == SUR_PE) {
        r[0] = 1; r[2] = 32;
        placer(r+8,(uintptr_t)ADR(3),8);
        placer(r+16,(uintptr_t)ADR(mode == SUR_PE ? 4 : 3)-1,8);
        r[24] = 1; r[25] = 8; r[30] = 31; r[31] = 6;
        r += 32;
    }
    unsigned nd = mode == DMAR_CORPS ? 46 : (unsigned)(r-dm);
    placer(dm+4,nd,4);
    somme_ok(dm,nd,9);
    if (mode == DMAR_SOMME) dm[9]++;
}

#ifndef NOVA_ESSAI_AFFICHAGE
static void essais_gestion(void) {
    const struct unite u[] = {{0x101000,0,false,1},{0x102000,0,true,2}};
    const struct bilan b = {.localises=3,.commandes=3,.stockage=1,.chemin=EXACT,.explicites=1,.par_defaut=2,
        .cible=RESIDUEL,.ir_demande=true,.unites=2,.pages=2};
    const struct cle_pci plages[] = {{{0x12000,0x14000,EfiLoaderCode}},
                                     {{0x25000,0x26000,EfiRuntimeServicesData}}};
    const struct periode instant = {&st,u,&b,{0x12000,0x14000},5,plages,2}, autre = instant;
    uint32_t arret = 0, demande = 0x80000000;
    struct mesure m[] = {
        {&instant,u,5,96,8,0x40000000,&arret,NULL,NULL},
        {&instant,u+1,5,96,8,0x40000000,&arret,NULL,NULL}
    };
    struct releve_boot boot = {&instant,m,2,5,ETUDE_MAINTIEN};
    struct decision d = nova_preparer(&instant,&boot);
    unsigned toujours = MAITRES|STOCKAGE|INTERRUPTIONS|CONTINUITE|TABLES;
    assert(d.suite == DEMANDER_MANDAT);
    assert(d.manques == (toujours|ENGAGEMENT) && d.racines == 2 && !d.traductions &&
           !d.remappages && d.preparer == 2 && d.irq_a_preparer == 2);
    boot.objet = ETUDE_PREPARATION;
    assert(nova_preparer(&instant,&boot).manques == toujours);
    assert(nova_preparer(&instant,&boot).suite == ETUDIER_PREPARATION);
    m[0].gsts = 0xc3000000;
    d = nova_preparer(&instant,&boot);
    assert(d.conserver == 1 && d.preparer == 1 && d.irq_a_preparer == 1 && d.manques == toujours);
    m[1].gsts = 0xc0000000;
    d = nova_preparer(&instant,&boot);
    assert(d.conserver == 2 && !d.preparer && d.irq_a_preparer == 1);
    m[1].gsts = 0xc3000000;
    assert(nova_preparer(&instant,&boot).suite == EXAMINER_MAINTIEN);
    m[1].gsts = UINT32_MAX;
    assert(nova_preparer(&instant,&boot).suite == ECARTER_RELEVE);
    m[1].gsts = 0x80000000;
    assert(nova_preparer(&instant,&boot).manques & INSTABLE);
    m[1].gsts = 0x42000000;
    assert(nova_preparer(&instant,&boot).manques & INSTABLE);
    m[1].gsts = 0x40000000;
    const struct zone a = {0x12000,0x13000}, h = {0x13000,0x14000};
    m[1].basse = &a;
    m[1].pmen = NULL;
    assert(nova_preparer(&instant,&boot).manques & PMEN_INCONNU);
    assert(nova_preparer(&instant,&boot).suite == PRECISER_PMR);
    m[1].pmen = &demande;
    assert(nova_preparer(&instant,&boot).manques & INSTABLE);
    ++demande;
    d = nova_preparer(&instant,&boot);
    assert(d.pmr_actives == 1 && !d.pe_couverts && d.irq_a_preparer == 1);
    m[1].haute = &h;
    d = nova_preparer(&instant,&boot);
    assert(d.pe_couverts == 1 && !d.pmr_ensemble && d.preparer == 1 &&
           d.manques == (toujours|PROTECTION_PARTIELLE));
    const struct zone complet = {0x12000,0x14000}, autre_bloc = {0x25000,0x26000};
    m[1].basse = &complet;
    m[1].haute = &autre_bloc;
    d = nova_preparer(&instant,&boot);
    assert(d.pmr_ensemble == 1 && d.manques == toujours && d.irq_a_preparer == 1);
    m[1].cap = 32;
    assert(nova_preparer(&instant,&boot).manques & INSTABLE);
    m[1].cap = 96;
    m[1].periode = &autre;
    assert(nova_preparer(&instant,&boot).manques & SUBSTITUTION);
    m[1].periode = &instant;
    m[1].unite = u;
    assert(nova_preparer(&instant,&boot).manques & SUBSTITUTION);
    m[1].unite = u+1;
    boot.cle++;
    assert(nova_preparer(&instant,&boot).manques & SUBSTITUTION);
    boot.cle--;
    boot.nombre--;
    assert(nova_preparer(&instant,&boot).manques & SUBSTITUTION);
    boot.nombre++;
    assert(nova_preparer(&autre,&boot).manques & SUBSTITUTION);
    assert(nova_preparer(&instant,NULL).manques == (toujours|INSTANT|PROPRIETAIRE));
    puts("inerte RTPS=2 TES=0 PREPARER=2 mixte=1 PMR=partielle,complete IRQ=distinctes periode=refusee");
}

#endif

static void temoin(unsigned k, const char *nom, const char *mot) {
    mode = k;
    ++serie_plan;
    requetes = commandes = classes = 0;
    fonctions = (k == PLUSIEURS || k == AUTRE_CLASSE || k >= ERREUR_CLASSE) ? 4 : 3;
    verifier(NORMAL,nom,mot,1,3);
    assert(requetes == ((k == ALLOCATION && defaut <= 5) ? 0u : fonctions));
    if (k == COMPLET || k == DIRECT || k == PORT_RACINE) {
        if (k == COMPLET) assert(classes == 0 && commandes == fonctions);
        assert(strstr(ecran,k == PORT_RACINE ? "2/1/0" : "1/2/0") && strstr(ecran,"DRHD/INCLUDE_ALL 2/1") &&
               strstr(ecran,"sources IRQ declarees 1") && strstr(ecran,"sous pont valides 1") &&
               strstr(ecran,"2/4/0") && strstr(ecran,"Etat VT-d/PMR") &&
               strstr(ecran,"Voisin NVMe non etabli") && cartes == 7);
    }
    if (k == COMPLET || k == DIRECT || k == PORT_RACINE) {
        printf("table-%s ",nom);
        for (size_t i = 0; i < le(dm+4,4); ++i) printf("%02x",dm[i]);
        puts("");
    }
}
#define PLAN(c,m) temoin(c,#c,m)
static void tester_plan(void) {
    PLAN(COMPLET,"I219 : INCLUDE_ALL  voisins possibles 1");
    PLAN(DIRECT,"I219 : explicite  voisins possibles 0");
    PLAN(PORT_RACINE,"DMA possible, confinement inconnu");
    PLAN(SANS_TOUS,"1/0/2"); PLAN(SANS_DMAR,"DMAR - inconnu (absent)");
    PLAN(DEUX_RSDP,"RSDP - inconnu (ambigu)"); PLAN(DEUX_DMAR,"XSDT/RSDT - inconnu (ambigu)");
    PLAN(SIGNATURE,"RSDP - inconnu (champ"); PLAN(RSDP_COURT,"RSDP - inconnu (champ");
    PLAN(MAUVAISE_REVISION,"RSDP - inconnu (champ"); PLAN(MAUVAISE_SOMME,"RSDP - inconnu (champ");
    PLAN(XSDT_TAILLE,"XSDT/RSDT - inconnu (champ"); PLAN(XSDT_INACCESSIBLE,"XSDT/RSDT - inconnu (borne");
    PLAN(RSDT_HORS_CARTE,"XSDT/RSDT - inconnu (borne");
    PLAN(DMAR_SOMME,"DMAR - inconnu (champ"); PLAN(DMAR_REVISION,"DMAR - inconnu (champ");
    PLAN(DMAR_CORPS,"perimetres DMAR - inconnu (champ"); PLAN(DMAR_LARGEUR,"perimetres DMAR - inconnu (champ");
    PLAN(DMAR_RESERVE,"perimetres DMAR - inconnu (champ");
    PLAN(DRHD_DOUBLE,"perimetres DMAR - inconnu (ambigu)");
    PLAN(DRHD_SANS_BASE,"perimetres DMAR - inconnu (champ"); PLAN(DRHD_FIN,"perimetres DMAR - inconnu (borne");
    PLAN(DRHD_DOUBLE_TOUS,"perimetres DMAR - inconnu (ambigu)");
    PLAN(SCOPE_COURT,"perimetres DMAR - inconnu (borne");
    PLAN(SCOPE_INVALIDE,"perimetres DMAR - inconnu (champ"); PLAN(SCOPE_DOUBLE,"perimetres DMAR - inconnu (ambigu)");
    PLAN(SCOPE_HORS_LISTE,"0/0/3"); PLAN(RMRR_INVERSE,"perimetres DMAR - inconnu (champ");
    PLAN(EXTENSION,"1/0/2"); PLAN(SUR_PE,"RMRR sur pages sensibles");
    PLAN(LECTURE_REFUSEE,"RSDP - inconnu (borne"); PLAN(CARTE_DOUBLE,"carte EFI / PE - inconnu (ambigu)");
    PLAN(CARTE_PAS,"carte EFI / PE - inconnu (champ"); PLAN(CARTE_TRONQUEE,"carte EFI / PE - inconnu (champ");
    PLAN(CARTE_CLE,"seconde carte / tables - discordant"); PLAN(CARTE_CONTENU,"seconde carte / tables - discordant");
    PLAN(CARTE_FIN,"seconde carte / tables - inconnu (service");
    PLAN(IMAGE_BORNE,"carte EFI / PE - inconnu (borne"); PLAN(IMAGE_ABSENTE,"carte EFI / PE - inconnu (borne");
    PLAN(IMAGE_TYPE,"carte EFI / PE - inconnu (borne"); PLAN(HORS_PORTEE,"portee physique inconnue");
    PLAN(SANS_CHEMIN,"Chemins PCI : inconnu (absent)"); PLAN(CHEMIN_SERVICE,"Chemins PCI : inconnu (service");
    PLAN(MAUVAISE_FIN,"Chemins PCI : inconnu (champ"); PLAN(INSTANCE,"Chemins PCI : inconnu (ambigu)");
    PLAN(HORS_CHEMIN,"Chemins PCI : inconnu (borne"); PLAN(TRONCATURE,"Chemins PCI : inconnu (borne");
    PLAN(RACINE,"Chemins PCI : inconnu (non pris"); PLAN(AUTRE_RACINE,"Chemins PCI : inconnu (absent)");
    PLAN(PREFIXE,"Chemins PCI : inconnu (absent)"); PLAN(MAUVAIS_DF,"Chemins PCI : discordant");
    PLAN(MAUVAISE_TAILLE,"Chemins PCI : inconnu (champ"); PLAN(NOEUD,"Chemins PCI : inconnu (champ");
    PLAN(SANS_PARENT,"Chemins PCI : inconnu (ambigu)");
    for (defaut = 4; defaut < 9; ++defaut) {
        PLAN(ALLOCATION,"carte EFI / PE - inconnu (service");
        PLAN(RENDU,"liberation - inconnu (service");
    }
    PLAN(PORT_SANS_PREFIXE,"resoudre les portees et chemins");
    PLAN(DOUBLE_IRQ,"perimetres DMAR - inconnu (ambigu)");
    PLAN(SANS_IR,"IR non annonce");
    PLAN(SANS_TABLE,"RSDP - inconnu (borne");
    PLAN(ACS_RESERVEE,"resoudre les portees et chemins");
    PLAN(FILS_I219,"Chemins PCI : discordant");
    PLAN(MEMOIRE_EPUISEE,"carte EFI / PE - inconnu (borne");
    PLAN(FONCTION_SANS_LECTURE,"Command PCI - inconnu (champ");
    assert(!commandes && !classes);
    PLAN(PARTAGE,"classe NVMe, BME=1");
    assert(classes == 1 && commandes == 3 && strstr(ecran,"BME a 1 / lus 2/3"));
    assert(strstr(ecran,"5 pages, plages 1"));
    assert(strstr(ecran,"obtenir l'etat VT-d sous Boot"));
    printf("ecran-partage\n%sfin-ecran\n",ecran);
    PLAN(ACTIFS_NULS,"BME lus a zero, garde inconnue");
    PLAN(STOCKAGE_INCONNU,"classe NVMe inconnue");
    assert(strstr(ecran,"identifier le stockage sous Boot"));
    PLAN(PLUSIEURS,"classe stockage - inconnu (ambigu)");
    PLAN(AUTRE_CLASSE,"Classes sous pont lues 2  classe NVMe, BME=1");
    PLAN(CLE_APRES,"carte apres PCI - discordant");
    for (defaut = 1; defaut <= 3; ++defaut) {
        PLAN(ERREUR_COMMANDE,"Command PCI - inconnu (service");
        assert(commandes == defaut && !classes);
        PLAN(VALEUR_COMMANDE,"Command PCI - inconnu (champ");
        assert(commandes == defaut && !classes);
    }
    for (defaut = 1; defaut <= 2; ++defaut) {
        PLAN(ERREUR_CLASSE,"classe stockage - inconnu (service");
        assert(commandes == 4 && classes == defaut);
        PLAN(VALEUR_CLASSE,"classe stockage - inconnu (champ");
        assert(commandes == 4 && classes == defaut);
    }
#ifndef NOVA_ESSAI_AFFICHAGE
    essais_gestion();
#endif
    printf("plans=%u EBS=0 reprise=0 lancement=0 minuterie=0 ecritures=0\n",serie_plan);
}
// Seule entrée sur fichier du banc. Lire DMAR seule sur stdin, sans
// localisations, carte ou relevé de registres d'un autre démarrage.
static int dmar_seule(void) {
    static _Alignas(4096) uint8_t donnees[DMAR_MAX];
    static struct travaux w;
    uint32_t n;
    assert(fread(&n,4,1,stdin)==1 && n >= 48 && n <= DMAR_MAX);
    assert(fread(donnees,1,n,stdin)==n && fgetc(stdin)==EOF);
    // Fenêtre de lecture Darwin du tampon de test, aucune carte du PC.
    struct cle_pci index = {{(uintptr_t)donnees,(uintptr_t)donnees+sizeof donnees,EfiACPIReclaimMemory}};
    const struct carte m = {.index=&index,.nombre=1};
    enum constat c = sdt(&m,(uintptr_t)donnees,"DMAR",w.premier.dmar,DMAR_MAX,&w.premier.nd);
    if (c != EXACT || w.premier.nd != n) {
        fprintf(stderr,"DMAR revision=%u controle=%u\n",donnees[8],c);
        return 2;
    }
    unsigned reste = EFFORT;
    struct bilan b = {0};
    assert(decrire(&w,NULL,&b,(struct zone){0},&reste)==EXACT);
    assert(!b.cible && !b.localises && !b.commandes && b.inconnus);
    printf("archive-seule revision=%u DRHD=%u INCLUDE_ALL=%u RMRR=%u IRQ=%u "
           "localisations=0 BME=non-lu I219=inconnue\n",
           donnees[8],b.unites,b.globales,b.exceptions,b.irq);
    return 0;
}
