// SPDX-License-Identifier: MIT
// Double exécution Darwin des mêmes services. Aucun octet du PE n'est exécuté.
#define main essais_historiques
#include "essai.c"
#undef main
#include "unique.c"

enum variante {
    PRESENT, ATTENDRE, ANNULER, RESIDU, REPETITION, TROISIEME, PETIT, SANS_OPTIONS,
    PROTOCOLE_LI, VERSION_LI, TABLE_LI, SUBSTITUTION_LI, BASE_LI, TAILLE_LI, CODE_LI, DONNEES_LI,
    SIGNATURE_PE, BORNE_PE, TAILLE_PE, ENTREE_PE, DERNIERE, LACUNE, DOUBLE, TYPE, RP, RUNTIME,
    CHANGEMENT, CLE, ALLOUER, LIBERER, RETOUR_LI, RETOUR_CARTE_PE, RETOUR_FIN, RETOUR_CLE
};
static enum variante variante;
static SIMPLE_INPUT_INTERFACE clavier;
static SIMPLE_TEXT_OUTPUT_MODE curseur;
static unsigned frappes, delais, photos, protocoles, phase, cartes_pe, pris, rendus_pe, largeur;
static uint8_t en_tete[4096];
static uintptr_t point_entree;

static EFI_STATUS EFIAPI touche(SIMPLE_INPUT_INTERFACE *s, EFI_INPUT_KEY *k) {
    assert(s == &clavier);
    ++frappes;
    if (variante == ATTENDRE) return EFI_NOT_READY;
    if (variante == ANNULER && frappes == 44) { k->ScanCode = SCAN_ESC; return 0; }
    if ((variante == RESIDU && frappes == 1) || (variante == REPETITION && frappes == 45) ||
        frappes == 44) { k->UnicodeChar = 'D'; return 0; }
    if (frappes == 88 || (variante == TROISIEME && frappes == 129)) {
        k->UnicodeChar = 'v'; return 0;
    }
    return EFI_NOT_READY;
}

static EFI_STATUS EFIAPI attendre(UINTN us) {
    assert(us == 25000 || us == 3000000 || us == 15000000);
    ++delais;
    if (us == 15000000) {
        assert(strstr(ecran,"Photo 15 s") && !strstr(ecran,"Fin photo.") && !photos++);
        assert(curseur.CursorRow <= 23 && rendus_pe == pris && reserves == rendus);
    }
    return 0;
}

static EFI_STATUS EFIAPI taille_console(SIMPLE_TEXT_OUTPUT_INTERFACE *s, UINTN m, UINTN *x, UINTN *y) {
    assert(s == &console && !m);
    *x = variante == PETIT ? 79 : 80;
    *y = 25;
    return 0;
}
static EFI_STATUS EFIAPI effacer(SIMPLE_TEXT_OUTPUT_INTERFACE *s) {
    assert(s == &console);
    curseur.CursorColumn = curseur.CursorRow = 0;
    *ecran = 0;
    return 0;
}
static EFI_STATUS EFIAPI afficher_texte(SIMPLE_TEXT_OUTPUT_INTERFACE *s, CHAR16 *p) {
    for (CHAR16 *q = p; *q; ++q) {
        if (*q == '\r') { assert(q[1]=='\n'); curseur.CursorColumn = 0; }
        else if (*q == '\n') { assert(!curseur.CursorColumn && ++curseur.CursorRow < 25); }
        else {
            assert(*q >= 32 && ++curseur.CursorColumn < 80);
            if ((unsigned)curseur.CursorColumn > largeur) largeur = curseur.CursorColumn;
        }
    }
    return ecrire(s,p);
}
static EFI_STATUS EFIAPI protocole_pe(EFI_HANDLE h, EFI_GUID *g, void **p) {
    if (h != image) return obtenir(h,g,p);
    assert(frappes == 129 && ++protocoles <= 2);
    phase = protocoles;
    if (variante == PROTOCOLE_LI) return EFI_NOT_FOUND;
    EFI_STATUS s = obtenir(h,g,p);
    if (phase == 2 && variante == SUBSTITUTION_LI) {
        static EFI_LOADED_IMAGE_PROTOCOL autre;
        autre = li;
        *p = &autre;
    }
    if (phase == 2 && variante == RETOUR_LI) --li.ImageSize;
    return s;
}
static EFI_STATUS EFIAPI liste_pe(EFI_LOCATE_SEARCH_TYPE t, EFI_GUID *g, void *c,
                                  UINTN *n, EFI_HANDLE **p) {
    assert(protocoles == 1 && cartes_pe == 3 && rendus_pe == 3);
    phase = 0;
    return lister(t,g,c,n,p);
}
static EFI_STATUS EFIAPI reserver_pe(EFI_MEMORY_TYPE t, UINTN n, void **p) {
    if (!phase) return allouer(t,n,p);
    if (variante == ALLOUER && pris == 2) return EFI_OUT_OF_RESOURCES;
    assert(t == EfiLoaderData && n && n <= BUDGET && ++pris <= 6);
    *p = calloc(1,n);
    assert(*p);
    return 0;
}
static EFI_STATUS EFIAPI restituer_pe(void *p) {
    if (!phase) return rendre(p);
    assert(p && ++rendus_pe <= pris);
    free(p);
    return variante == LIBERER && rendus_pe == 1 ? EFI_DEVICE_ERROR : 0;
}

static EFI_STATUS EFIAPI carte_pe(UINTN *n, EFI_MEMORY_DESCRIPTOR *d, UINTN *c, UINTN *p, UINT32 *v) {
    if (!phase) {
        EFI_STATUS s = cartographier(n,d,c,p,v);
        if (!s && d && cartes > 3) d[0].NumberOfPages = NOVA_ETENDUE/4096;
        return s;
    }
    assert(++cartes_pe <= 6);
    *p = sizeof *d;
    *v = 1;
    *c = 90 + phase;
    if (!d) { *n = 2*sizeof *d; return EFI_BUFFER_TOO_SMALL; }
    assert(*n >= 2*sizeof *d);
    *n = 2*sizeof *d;
    uintptr_t base = (uintptr_t)ADR(3);
    d[1] = (EFI_MEMORY_DESCRIPTOR){.Type=EfiLoaderCode,.PhysicalStart=base,
                                  .NumberOfPages=NOVA_ETENDUE/4096-1};
    d[0] = (EFI_MEMORY_DESCRIPTOR){.Type=EfiLoaderData,.PhysicalStart=base+NOVA_ETENDUE-4096,
                                  .NumberOfPages=1};
    switch (variante) {
        case RETOUR_FIN: if (phase == 1) break; /* fallthrough */
        case DERNIERE: d[0].PhysicalStart += 4096; break;
        case LACUNE: --d[1].NumberOfPages; break;
        case DOUBLE: ++d[1].NumberOfPages; break;
        case TYPE: d[0].Type = EfiMemoryMappedIO; break;
        case RP: d[0].Attribute = EFI_MEMORY_RP; break;
        case RUNTIME: d[0].Attribute = EFI_MEMORY_RUNTIME; break;
        case CHANGEMENT: if (cartes_pe == 3) d[0].Type = EfiLoaderCode; break;
        case CLE: if (cartes_pe == 3) ++*c; break;
        case RETOUR_CARTE_PE: if (cartes_pe == 5) return EFI_DEVICE_ERROR; break;
        case RETOUR_CLE: if (cartes_pe == 6) ++*c; break;
        default: break;
    }
    return 0;
}

static void preparer_test(enum cas c, bool unique) {
    serie_plan = 1;
    commandes = classes = requetes = 0;
    fonctions = 3;
    phase = protocoles = cartes_pe = pris = rendus_pe = largeur = delais = frappes = photos = 0;
    initialiser(c);
    memcpy(ADR(3),en_tete,sizeof en_tete);
    li.ImageSize = NOVA_ETENDUE;
    li.ImageCodeType = EfiLoaderCode;
    li.ImageDataType = EfiLoaderData;
    bs.GetMemoryMap = carte_pe;
    console.OutputString = ecrire;
    if (unique) {
        curseur = (SIMPLE_TEXT_OUTPUT_MODE){.MaxMode=1};
        console.Mode = &curseur;
        console.QueryMode = taille_console;
        console.ClearScreen = effacer;
        console.OutputString = afficher_texte;
        clavier.ReadKeyStroke = touche;
        st.ConIn = &clavier;
        bs.HandleProtocol = protocole_pe;
        bs.LocateHandleBuffer = liste_pe;
        bs.AllocatePool = reserver_pe;
        bs.FreePool = restituer_pe;
        bs.Stall = attendre;
    }
    sceller(&st.Hdr,EFI_SYSTEM_TABLE_SIGNATURE,sizeof st);
    sceller(&bs.Hdr,EFI_BOOT_SERVICES_SIGNATURE,sizeof bs);
}

static void jouer(enum variante v, enum cas c, const char *nom) {
    variante = v;
    bool comparer = v == PRESENT || v == SANS_OPTIONS;
    char reference[sizeof ecran] = {0};
    unsigned compteurs[10] = {0};
    if (comparer) {
        preparer_test(c,false);
        assert(nova_prequalification(image,&st) == EFI_ABORTED);
        strcpy(reference,strstr(ecran,"Produit : "));
        *strstr(reference,"Arret avant") = 0;
        unsigned mesures[] = {appels,cartes,enumerations,localisations,lectures,
                               reserves,rendus,requetes,commandes,classes};
        memcpy(compteurs,mesures,sizeof compteurs);
    }
    preparer_test(c,true);
    size_t n = le(en_tete+60,4);
    switch (v) {
        case SANS_OPTIONS: li.LoadOptions = NULL; li.LoadOptionsSize = 0; break;
        case VERSION_LI: ++li.Revision; break;
        case TABLE_LI: li.SystemTable = NULL; break;
        case BASE_LI: li.ImageBase = ADR(4); break;
        case TAILLE_LI: li.ImageSize -= 4096; break;
        case CODE_LI: li.ImageCodeType = EfiBootServicesCode; break;
        case DONNEES_LI: li.ImageDataType = EfiBootServicesData; break;
        case SIGNATURE_PE: ADR(3)[n] ^= 1; break;
        case BORNE_PE: placer(ADR(3)+60,UINT32_MAX,4); break;
        case TAILLE_PE: ADR(3)[n+80] ^= 1; break;
        case ENTREE_PE: ADR(3)[n+40] ^= 1; break;
        default: break;
    }
    assert(application(image,&st,(uintptr_t)ADR(3),point_entree) == EFI_ABORTED);
    assert(!sorties && !chargements && !minuterie && !ecritures && reserves == rendus &&
           rendus_pe == pris && !strstr(ecran,"PRIVE") && !strstr(ecran,"Version 2.90"));
    if (v >= ATTENDRE && v <= PETIT) {
        assert(!protocoles && !cartes_pe && !appels && !lectures && !photos);
        if (v == ATTENDRE) assert(strstr(ecran,"Expiration") && delais == 520);
        if (v == ANNULER) assert(strstr(ecran,"Annulation"));
    } else {
        assert(photos == 1 && strstr(ecran,"Fin photo."));
        if (comparer) {
            assert(protocoles == 2 && cartes_pe == 6 && pris == 6 && strstr(ecran,reference));
            unsigned mesures[] = {appels,cartes,enumerations,localisations,lectures,
                                   reserves,rendus,requetes,commandes,classes};
            assert(!memcmp(compteurs,mesures,sizeof mesures));
            if (c == BIOS_DIFFERENT || c == PRODUIT_MSI) assert(!enumerations && !lectures);
            if (c == NORMAL && mode == PARTAGE) {
                assert(lectures == 3 && commandes == 3 && classes == 1 && cartes == 7 &&
                       strstr(ecran,"classe NVMe, BME=1"));
                if (v == PRESENT) printf("photo-debut\n%s\nphoto-fin\n",ecran);
            }
        } else if (v == SUBSTITUTION_LI || v >= RETOUR_LI) {
            assert(protocoles == 2 && lectures == 3 && strstr(ecran,"au retour") &&
                   !strstr(ecran,"Cible conforme"));
        } else {
            assert(protocoles == 1 && !appels && !lectures && !enumerations &&
                   strstr(ecran,"avant diagnostic"));
        }
    }
    printf("cas=%s image=%u cartesPE=%u SMBIOS=%u PCI=%u cmd=%u classes=%u photo=%u largeur=%u\n",
           nom,protocoles,cartes_pe,appels,lectures,commandes,classes,photos,largeur);
    ++numero;
}

#define CAS_PE(v) jouer(v,NORMAL,#v)
#define MEME(c) jouer(PRESENT,c,#c)
int main(void) {
    assert(fread(en_tete,1,sizeof en_tete,stdin)==sizeof en_tete);
    size_t n = le(en_tete+60,4);
    assert(n <= sizeof en_tete-264 && le(en_tete+n+80,4)==NOVA_ETENDUE);
    point_entree = (uintptr_t)ADR(3)+le(en_tete+n+40,4);
    mode = PARTAGE;
    CAS_PE(PRESENT); CAS_PE(ATTENDRE); CAS_PE(ANNULER); CAS_PE(RESIDU);
    CAS_PE(REPETITION); CAS_PE(TROISIEME); CAS_PE(PETIT); CAS_PE(SANS_OPTIONS);
    CAS_PE(PROTOCOLE_LI); CAS_PE(VERSION_LI); CAS_PE(TABLE_LI); CAS_PE(SUBSTITUTION_LI);
    CAS_PE(BASE_LI); CAS_PE(TAILLE_LI); CAS_PE(CODE_LI); CAS_PE(DONNEES_LI);
    CAS_PE(SIGNATURE_PE); CAS_PE(BORNE_PE); CAS_PE(TAILLE_PE); CAS_PE(ENTREE_PE);
    CAS_PE(DERNIERE); CAS_PE(LACUNE); CAS_PE(DOUBLE); CAS_PE(TYPE); CAS_PE(RP);
    CAS_PE(RUNTIME); CAS_PE(CHANGEMENT); CAS_PE(CLE); CAS_PE(ALLOUER); CAS_PE(LIBERER);
    CAS_PE(RETOUR_LI); CAS_PE(RETOUR_CARTE_PE); CAS_PE(RETOUR_FIN); CAS_PE(RETOUR_CLE);
    MEME(PRODUIT_MSI); MEME(BIOS_DIFFERENT); MEME(SANS_BIOS); MEME(INDEX);
    MEME(PCI_ABSENT); MEME(BDF_DOUBLE); MEME(HANDLE_DOUBLE); MEME(AUTRE_ID);
    MEME(AUTRE_REVISION); MEME(ENTETE_DOUBLE); MEME(ID_ECHEC); MEME(CLASSE_ECHEC);
    MEME(ENTETE_ECHEC); MEME(LIBERE_LISTE);
    mode = CLE_APRES; MEME(NORMAL);
    mode = SANS_PARENT; MEME(NORMAL);
    printf("essais=%u EBS=0 lancement=0 minuterie=0 ecritures=0\n",numero);
    return 0;
}
