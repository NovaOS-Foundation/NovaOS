// SPDX-License-Identifier: MIT
// Le parent réel s'exécute avec ses services de banc. Relecture caractère
// par caractère de la sortie du PE produite par le témoin de partage.
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <zlib.h>
#include "appel.c"

static EFI_SYSTEM_TABLE st;
static EFI_BOOT_SERVICES bs;
static SIMPLE_TEXT_OUTPUT_INTERFACE console;
static EFI_LOADED_IMAGE_PROTOCOL li;
static EFI_HANDLE parent = &st, enfant = &li;
static char journal[32];
static unsigned n;
static enum cas {
    NORMAL, TABLE, AUCUN_DELAI, CRC, ERREUR_CRC, ECHEC_CHARGE,
    SECURITE, IDENTIQUE, PROTOCOLE, PARENT, SYSTEME, TAILLE, BASE,
    OPTION, LONGUEUR, REVISION, ECHEC_DECHARGE, RESULTAT
} panne;

static void fait(char c) {
    assert(n+1 < sizeof journal);
    journal[n++] = c;
}
static EFI_STATUS EFIAPI calcul(void *p,UINTN taille,UINT32 *crc) {
    assert(p == diagnostic && taille == sizeof diagnostic);
    fait('C');
    *crc = (UINT32)crc32(0,p,(unsigned)taille) ^ (panne == CRC);
    return panne == ERREUR_CRC ? EFI_DEVICE_ERROR : 0;
}
static EFI_STATUS EFIAPI charger(BOOLEAN boot,EFI_HANDLE h,EFI_DEVICE_PATH *chemin,
                                 void *p,UINTN taille,EFI_HANDLE *sortie) {
    assert(!boot && h == parent && !chemin && p == diagnostic && taille == sizeof diagnostic);
    fait('L');
    if (panne == ECHEC_CHARGE) return EFI_LOAD_ERROR;
    *sortie = panne == IDENTIQUE ? parent : enfant;
    return panne == SECURITE ? EFI_SECURITY_VIOLATION : 0;
}
static EFI_STATUS EFIAPI protocole(EFI_HANDLE h,EFI_GUID *g,void **resultat) {
    EFI_GUID attendu = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    assert(h == enfant && !memcmp(g,&attendu,sizeof attendu));
    fait('P');
    *resultat = &li;
    return panne == PROTOCOLE ? EFI_DEVICE_ERROR : 0;
}
static EFI_STATUS EFIAPI demarrer(EFI_HANDLE h,UINTN *taille,CHAR16 **donnees) {
    static const CHAR16 exact[] = u"dynabook-remise-v1";
    assert(h == enfant && taille && !*taille && !donnees);
    assert(li.LoadOptionsSize == sizeof exact && !memcmp(exact,li.LoadOptions,sizeof exact));
    fait('S');
    return panne == RESULTAT ? 0 : EFI_ABORTED;
}
static EFI_STATUS EFIAPI decharger(EFI_HANDLE h) {
    assert(h == enfant);
    fait('U');
    return panne == ECHEC_DECHARGE ? EFI_DEVICE_ERROR : 0;
}
static SIMPLE_TEXT_OUTPUT_MODE video;
static SIMPLE_INPUT_INTERFACE clavier;
static UINTN largeur, hauteur;
static unsigned sonde, lecture, lignes, colonne, pauses, delais, courts, appels, charges;
static char ecran[25][80], texte_enfant[2048];
static enum situation {
    ACCEPTATION, MAJUSCULE, SANS_TOUCHE, UN_SEUL, ENTREE_INITIALE, FILE_DV,
    D_PRECOCE, V_PRECOCE, REPETE_D, REPETE_V, REPETE_TARD, RESIDU, INVERSE,
    AMBIGU, ANNULER, ANNULER_V, ERREUR_CLAVIER, CLAVIER_ABSENT, CLAVIER_PERDU,
    ERREUR_ATTENTE, SANS_MODE, MAUVAIS_MODE, MODE_INCONNU, VIDE, COURT, ETROIT,
    MINUSCULE, UNE_COLONNE, CHANGEMENT, APRES_CHARGEMENT, EFFACEMENT, PROMPT,
    MODIF_RETOUR, RETOUR_ABSENT, PHOTO_ERREUR, SORTIE_PHOTO, MAXIMUM
} situation;

static EFI_STATUS EFIAPI mesurer_test(SIMPLE_TEXT_OUTPUT_INTERFACE *s,UINTN m,
                                      UINTN *x,UINTN *y) {
    assert(s==&console && !m);
    ++sonde;
    *x = largeur; *y = hauteur;
    if ((situation == CHANGEMENT && sonde == 2) ||
        (situation == APRES_CHARGEMENT && sonde == 3) ||
        (situation == MODIF_RETOUR && sonde == 4)) *y = 24;
    return situation == MODE_INCONNU ? EFI_UNSUPPORTED : 0;
}
static EFI_STATUS EFIAPI nettoyer(SIMPLE_TEXT_OUTPUT_INTERFACE *s) {
    assert(s==&console);
    memset(ecran,0,sizeof ecran);
    video.CursorColumn = video.CursorRow = 0;
    return situation == EFFACEMENT && charges ? EFI_DEVICE_ERROR : 0;
}
static void placer(unsigned c) {
    if (c=='\r') { video.CursorColumn = 0; return; }
    if (c=='\n') {
        assert(!video.CursorColumn && (UINTN)++video.CursorRow < hauteur);
        return;
    }
    assert(c>=32 && c<127 && video.CursorRow>=0 && video.CursorRow<25 &&
           (UINTN)video.CursorRow<hauteur && (UINTN)(video.CursorColumn+1)<largeur);
    ecran[video.CursorRow][video.CursorColumn++] = (char)c;
    if ((unsigned)video.CursorColumn>colonne) colonne = video.CursorColumn;
    if ((unsigned)video.CursorRow+1>lignes) lignes = video.CursorRow+1;
}
static EFI_STATUS EFIAPI imprimer(SIMPLE_TEXT_OUTPUT_INTERFACE *s,CHAR16 *p) {
    assert(s==&console);
    if ((situation == PROMPT && p[0]=='2') ||
        (situation == SORTIE_PHOTO && p[0]=='R' && appels)) return EFI_DEVICE_ERROR;
    while (*p) placer(*p++);
    return 0;
}
static EFI_STATUS EFIAPI clavier_test(SIMPLE_INPUT_INTERFACE *s,EFI_INPUT_KEY *k) {
    assert(s==&clavier);
    unsigned i=++lecture;
    if (situation==CLAVIER_PERDU && i==43) st.ConIn=NULL;
    if (situation==ERREUR_CLAVIER && i==42) return EFI_DEVICE_ERROR;
    if (situation==SANS_TOUCHE || (situation==UN_SEUL && i>44)) return EFI_NOT_READY;
    if (situation==ENTREE_INITIALE && i==1) k->UnicodeChar='\r';
    else if (situation==FILE_DV && i<=2) k->UnicodeChar=i==1 ? 'd' : 'v';
    else if (situation==RESIDU && i==129) k->UnicodeChar='\r';
    else if (situation==D_PRECOCE && i==41) k->UnicodeChar='d';
    else if (situation==V_PRECOCE && i==85) k->UnicodeChar='v';
    else if (situation==REPETE_D && i==45) k->UnicodeChar='d';
    else if (situation==REPETE_TARD && i==86) k->UnicodeChar='d';
    else if (situation==REPETE_V && i==128) k->UnicodeChar='v';
    else if ((situation==ANNULER && i==44) || (situation==ANNULER_V && i==88))
        k->ScanCode=SCAN_ESC;
    else if (i==44) {
        k->UnicodeChar=situation==MAJUSCULE ? 'D' : situation==INVERSE ? 'v' : 'd';
        if (situation==AMBIGU) k->ScanCode=SCAN_ESC;
    } else if (i==88) k->UnicodeChar=situation==MAJUSCULE ? 'V' : 'v';
    else return EFI_NOT_READY;
    return 0;
}
static EFI_STATUS EFIAPI pause_test(UINTN duree) {
    if (duree==15000000) {
        ++delais;
        assert(appels==1 && strstr(ecran[video.CursorRow],"Photo 15 s"));
        if (situation==ACCEPTATION && panne==NORMAL) {
            puts("photo-parent");
            for (int i=0;i<=video.CursorRow;++i) puts(ecran[i]);
            puts("fin-photo");
        }
        if (situation==PHOTO_ERREUR) return EFI_DEVICE_ERROR;
    } else if (duree==3000000) ++courts;
    else {
        assert(duree==25000 && ++pauses<=1080);
        if (situation==ERREUR_ATTENTE && pauses==80) return EFI_DEVICE_ERROR;
    }
    return 0;
}
static EFI_STATUS EFIAPI charge_test(BOOLEAN boot,EFI_HANDLE h,EFI_DEVICE_PATH *chemin,
                                     void *p,UINTN taille,EFI_HANDLE *sortie) {
    ++charges;
    return charger(boot,h,chemin,p,taille,sortie);
}
static EFI_STATUS EFIAPI entree_test(EFI_HANDLE h,UINTN *taille,CHAR16 **donnees) {
    assert(++appels==1 && lecture==129 && video.CursorColumn==0 && video.CursorRow==0);
    EFI_STATUS r = demarrer(h,taille,donnees);
    if (situation!=RETOUR_ABSENT)
        for (const char *p=texte_enfant; *p; ++p) placer((unsigned char)*p);
    return r;
}
static unsigned total;
static void test(enum situation cas, enum cas erreur, const char *nom,
                 unsigned charger_attendu,unsigned attendu,unsigned attente) {
    ++total;
    situation=cas; panne=erreur;
    n=sonde=lecture=lignes=colonne=pauses=delais=courts=appels=charges=0;
    memset(journal,0,sizeof journal);
    largeur=cas==ETROIT?79:cas==MINUSCULE?9:cas==UNE_COLONNE?1:80;
    hauteur=cas==COURT?24:cas==MINUSCULE?1:cas==VIDE?0:25;
    video=(SIMPLE_TEXT_OUTPUT_MODE){.MaxMode=1,.Mode=cas==MAUVAIS_MODE?-1:0};
    console=(SIMPLE_TEXT_OUTPUT_INTERFACE){.ClearScreen=nettoyer,.OutputString=imprimer,
        .Mode=cas==SANS_MODE ? NULL : &video,.QueryMode=mesurer_test};
    clavier=(SIMPLE_INPUT_INTERFACE){.ReadKeyStroke=clavier_test};
    bs=(EFI_BOOT_SERVICES){.Hdr={.Signature=EFI_BOOT_SERVICES_SIGNATURE,.HeaderSize=sizeof bs},
        .Stall=pause_test,.LoadImage=charge_test,.StartImage=entree_test,.UnloadImage=decharger,
        .HandleProtocol=protocole,.CalculateCrc32=calcul};
    st=(EFI_SYSTEM_TABLE){.Hdr={.Signature=EFI_SYSTEM_TABLE_SIGNATURE,.HeaderSize=sizeof st},
        .BootServices=&bs,.ConOut=&console,.ConIn=cas==CLAVIER_ABSENT?NULL:&clavier};
    li=(EFI_LOADED_IMAGE_PROTOCOL){.Revision=EFI_LOADED_IMAGE_PROTOCOL_REVISION,
        .ParentHandle=parent,.SystemTable=&st,.ImageBase=&li,.ImageSize=TAILLE_CHARGEE};
    if (erreur==LONGUEUR) li.LoadOptionsSize=1;
    if (erreur==TABLE) --st.Hdr.HeaderSize;
    if (erreur==AUCUN_DELAI) bs.Stall=NULL;
    if (erreur==SYSTEME) li.SystemTable=NULL;
    if (erreur==TAILLE) li.ImageSize--;
    if (erreur==BASE) li.ImageBase=NULL;
    if (erreur==OPTION || erreur==ECHEC_DECHARGE) li.LoadOptions=&bs;
    if (erreur==REVISION) li.Revision--;
    if (erreur==PARENT) li.ParentHandle=enfant;
    assert(nova_appel(parent,&st)==EFI_ABORTED);
    assert(charges==charger_attendu && appels==attendu && delais==attente);
    assert(courts==(cas==COURT || cas==ETROIT || cas==MINUSCULE || cas==UNE_COLONNE));
    if (courts && largeur>5) assert(strstr(ecran[0],"REFUS"));
    if ((charges && !appels && erreur!=ECHEC_CHARGE && erreur!=IDENTIQUE)) assert(strchr(journal,'U'));
    printf("%s polls=%u charge=%u enfant=%u photo=%u petit=%u grille=%ux%u ordre=%s\n",
           nom,lecture,charges,appels,delais,courts,colonne,lignes,journal);
}
#define NON(c) test(c,NORMAL,#c,0,0,0)
#define CAS_MANUEL(c,m) test(c,NORMAL,#c,1,1,m)
#define ECHEC(c) test(ACCEPTATION,c,#c,1,0,0)
int main(void) {
    size_t nr=fread(texte_enfant,1,sizeof texte_enfant,stdin);
    assert(nr>0 && nr<sizeof texte_enfant && feof(stdin) && strstr(texte_enfant,"classe NVMe, BME=1"));
    CAS_MANUEL(ACCEPTATION,1); NON(SANS_TOUCHE); CAS_MANUEL(MAJUSCULE,1);
    NON(UN_SEUL); NON(ENTREE_INITIALE); NON(FILE_DV); NON(D_PRECOCE); NON(V_PRECOCE);
    NON(REPETE_D); NON(REPETE_V); NON(REPETE_TARD); NON(INVERSE); NON(AMBIGU);
    NON(ANNULER); NON(ANNULER_V); NON(ERREUR_CLAVIER); NON(CLAVIER_ABSENT);
    NON(CLAVIER_PERDU); NON(ERREUR_ATTENTE); NON(SANS_MODE); NON(MAUVAIS_MODE);
    NON(MODE_INCONNU); NON(VIDE); NON(COURT); NON(ETROIT); NON(MINUSCULE); NON(UNE_COLONNE);
    NON(CHANGEMENT); NON(PROMPT);
    test(RESIDU,NORMAL,"RESIDU",1,0,0);
    test(APRES_CHARGEMENT,NORMAL,"APRES_CHARGEMENT",1,0,0);
    test(EFFACEMENT,NORMAL,"EFFACEMENT",1,0,0);
    CAS_MANUEL(MODIF_RETOUR,0); CAS_MANUEL(RETOUR_ABSENT,0);
    CAS_MANUEL(PHOTO_ERREUR,1); CAS_MANUEL(SORTIE_PHOTO,0);
    test(ACCEPTATION,TABLE,"TABLE",0,0,0);
    test(ACCEPTATION,AUCUN_DELAI,"AUCUN_DELAI",0,0,0);
    test(ACCEPTATION,CRC,"CRC",0,0,0);
    test(ACCEPTATION,ERREUR_CRC,"ERREUR_CRC",0,0,0);
    ECHEC(SYSTEME); ECHEC(TAILLE); ECHEC(BASE); ECHEC(OPTION); ECHEC(IDENTIQUE);
    ECHEC(REVISION); ECHEC(ECHEC_DECHARGE);
    ECHEC(ECHEC_CHARGE); ECHEC(SECURITE); ECHEC(PROTOCOLE); ECHEC(PARENT); ECHEC(LONGUEUR);
    test(ACCEPTATION,RESULTAT,"RESULTAT",1,1,0);
    printf("cas=%u\n",total);
}
