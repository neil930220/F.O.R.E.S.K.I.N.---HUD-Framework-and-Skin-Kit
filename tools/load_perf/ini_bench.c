#include <windows.h>
#include <stdio.h>
static double now(void){LARGE_INTEGER f,c;QueryPerformanceFrequency(&f);QueryPerformanceCounter(&c);return (double)c.QuadPart*1e6/f.QuadPart;}
static void run(const char*file,const char*sec,const char*key,int n){char buf[4096];double t=now();for(int i=0;i<n;i++)GetPrivateProfileStringA(sec,key,"",buf,sizeof buf,file);t=now()-t;printf("%-12s [%s] %-12s -> '%.20s'  %.1f us/call\n",file,sec,key,buf,t/n);}
int main(int argc,char**argv){char dir[MAX_PATH];GetCurrentDirectoryA(MAX_PATH,dir);char f1[MAX_PATH],f2[MAX_PATH],f3[MAX_PATH];
sprintf(f1,"%s\\eft.ini",dir);sprintf(f2,"%s\\condom.ini",dir);sprintf(f3,"%s\\vanilla.ini",dir);
int n=2000;
run(f1,"Skin","BaseHeight",n);
run(f1,"HP","Widget",n);
run(f1,"HP","NoSuchKey",n);
run(f1,"TgtHeavy","Widget",n);
run(f1,"TgtHeavy","NoSuchKey",n);
run(f2,"CdmCompassV","Widget",n);
run(f2,"CdmCompassV","NoSuchKey",n);
run(f3,"HP","NoSuchKey",n);
/* alternate files each call (skin + addon + FORESKIN.ini pattern) */
{char buf[256];double t=now();for(int i=0;i<n;i++){GetPrivateProfileStringA("HP","X","",buf,256,f1);GetPrivateProfileStringA("CdmLine9","X","",buf,256,f2);GetPrivateProfileStringA("HP","X","",buf,256,f3);}t=now()-t;printf("alternating 3 files: %.1f us/call\n",t/(3*n));}
{static char buf[65536];double t=now();for(int i=0;i<200;i++)GetPrivateProfileSectionNamesA(buf,sizeof buf,f2);t=now()-t;printf("SectionNames condom: %.1f us/call\n",t/200);}
return 0;}
