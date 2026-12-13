// SPDX-License-Identifier: MIT
// Vérifie l'appelant en versions Darwin. StartImage est un service de test.
// Le passage dans le PE x86_64 est vérifié séparément sous Q35.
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
    NORMAL, TABLE, AUCUN_DELAI, CONSOLE, CRC, ERREUR_CRC, ECHEC_CHARGE,
    SECURITE, IDENTIQUE, PROTOCOLE, PARENT, SYSTEME, TAILLE, BASE,
    OPTION, LONGUEUR, REVISION, ECHEC_DECHARGE, SORTIE, RESULTAT, DELAI
} panne;

static void fait(char c) {
    assert(n+1 < sizeof journal);
    journal[n++] = c;
}
static EFI_STATUS EFIAPI ecrire(SIMPLE_TEXT_OUTPUT_INTERFACE *s, CHAR16 *p) {
    assert(s == &console && p && *p);
    fait('T');
    return panne == SORTIE && n == 6 ? EFI_DEVICE_ERROR : 0;
}
static EFI_STATUS EFIAPI effacer(SIMPLE_TEXT_OUTPUT_INTERFACE *s) {
    assert(s == &console);
    fait('E');
    return panne == CONSOLE ? EFI_DEVICE_ERROR : 0;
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
static EFI_STATUS EFIAPI attendre(UINTN t) {
    assert(t == 15000000);
    fait('A');
    return panne == DELAI ? EFI_DEVICE_ERROR : 0;
}
static void essayer(enum cas c,const char *nom,const char *attendu) {
    panne = c;
    n = 0;
    memset(journal,0,sizeof journal);
    // Services de watchdog, d'écriture persistante et d'EBS absents.
    bs = (EFI_BOOT_SERVICES){
        .Hdr={.Signature=EFI_BOOT_SERVICES_SIGNATURE,.HeaderSize=sizeof bs},
        .HandleProtocol=protocole,.CalculateCrc32=calcul,.LoadImage=charger,.StartImage=demarrer,
        .UnloadImage=decharger,.Stall=c == AUCUN_DELAI ? NULL : attendre
    };
    console = (SIMPLE_TEXT_OUTPUT_INTERFACE){.ClearScreen=effacer,.OutputString=ecrire};
    st = (EFI_SYSTEM_TABLE){.Hdr={.Signature=EFI_SYSTEM_TABLE_SIGNATURE,.HeaderSize=sizeof st},
                             .ConOut=&console,.BootServices=&bs};
    if (c == TABLE) --bs.Hdr.HeaderSize;
    li = (EFI_LOADED_IMAGE_PROTOCOL){
        .Revision=EFI_LOADED_IMAGE_PROTOCOL_REVISION,.ParentHandle=parent,.SystemTable=&st,
        .ImageBase=&li,.ImageSize=TAILLE_CHARGEE
    };
    if (c == PARENT) li.ParentHandle = enfant;
    if (c == SYSTEME) li.SystemTable = NULL;
    if (c == TAILLE) li.ImageSize--;
    if (c == BASE) li.ImageBase = NULL;
    if (c == OPTION || c == ECHEC_DECHARGE) li.LoadOptions = &bs;
    if (c == LONGUEUR) li.LoadOptionsSize = 1;
    if (c == REVISION) li.Revision--;
    assert(nova_appel(parent,&st) == EFI_ABORTED);
    printf("%s %s\n",nom,journal);
    assert(!strcmp(journal,attendu));
}
#define CAS(x,trace) essayer(x,#x,trace)
int main(void) {
    CAS(NORMAL,"ETCLPTSTAT");
    CAS(TABLE,""); CAS(AUCUN_DELAI,""); CAS(CONSOLE,"E");
    CAS(CRC,"ETCT"); CAS(ERREUR_CRC,"ETCT"); CAS(ECHEC_CHARGE,"ETCLT");
    CAS(SECURITE,"ETCLUT"); CAS(IDENTIQUE,"ETCLT");
    CAS(PROTOCOLE,"ETCLPUT"); CAS(PARENT,"ETCLPUT"); CAS(SYSTEME,"ETCLPUT");
    CAS(TAILLE,"ETCLPUT"); CAS(BASE,"ETCLPUT"); CAS(OPTION,"ETCLPUT");
    CAS(LONGUEUR,"ETCLPUT"); CAS(REVISION,"ETCLPUT"); CAS(ECHEC_DECHARGE,"ETCLPUTT");
    CAS(SORTIE,"ETCLPTUT"); CAS(RESULTAT,"ETCLPTST"); CAS(DELAI,"ETCLPTSTAT");
    printf("cas=%u\n",DELAI+1);
}
