/* Installation-only bridge. No UI wizard, self-elevation, script on disk, or
 * user-supplied commands. Inno Setup supplies the elevated installation context.
 * The only child is the system PowerShell, using a fixed embedded payload. */
typedef unsigned short W;
typedef unsigned long D;
typedef unsigned long long U64;
typedef int B;
typedef void *H;
#define DLL __declspec(dllimport)
#define API __stdcall
#define N 32768
#define BAD ((H)(long long)-1)
typedef struct {D length; H descriptor; B inherit;} SA;
typedef struct {D cb; W *reserved,*desktop,*title; D x,y,xsize,ysize,xchars,ychars,fill,flags; W show,cbreserved; unsigned char *reserved2; H input,output,error;} SI;
typedef struct {H process,thread; D pid,tid;} PI;
DLL void API ExitProcess(D);
DLL D API GetSystemDirectoryW(W*,D);
DLL B API CreatePipe(H*,H*,SA*,D);
DLL B API SetHandleInformation(H,D,D);
DLL H API CreateFileW(const W*,D,D,SA*,D,D,H);
DLL B API WriteFile(H,const void*,D,D*,H);
DLL B API CreateProcessW(const W*,W*,H,H,B,D,H,const W*,SI*,PI*);
DLL B API CloseHandle(H);
DLL D API WaitForSingleObject(H,D);
DLL B API GetExitCodeProcess(H,D*);
DLL int API lstrlenW(const W*);
DLL W* API GetCommandLineW(void);
DLL W** API CommandLineToArgvW(const W*,int*);
DLL H API LocalFree(H);
DLL B API SetDefaultDllDirectories(D);
void *memset(void*p,int c,U64 n){unsigned char*q=p;while(n--)*q++=(unsigned char)c;return p;}
void *memcpy(void*p,const void*s,U64 n){unsigned char*q=p;const unsigned char*r=s;while(n--)*q++=*r++;return p;}
#include "payload.h"
static W sys[N],ps[N],cmd[N];
static int copy(W*d,const W*s,int cap){int l=lstrlenW(s);if(l>=cap)return 0;memcpy(d,s,(l+1)*2);return 1;}
static int append(W*d,const W*s,int cap){int l=lstrlenW(d);return l<cap&&copy(d+l,s,cap-l);}
void entry(void){
 if(!SetDefaultDllDirectories(0x800))ExitProcess(1);
 int argc=0;W**argv=CommandLineToArgvW(GetCommandLineW(),&argc);
 if(!argv||argc!=1)ExitProcess(1);LocalFree(argv);
 D n=GetSystemDirectoryW(sys,N);if(!n||n>=N||!copy(ps,sys,N)||!append(ps,L"\\WindowsPowerShell\\v1.0\\powershell.exe",N))ExitProcess(1);
 if(!copy(cmd,L"\"",N)||!append(cmd,ps,N)||!append(cmd,L"\" -NoLogo -NoProfile -NonInteractive -STA -EncodedCommand ",N)||!append(cmd,BOOTSTRAP_COMMAND,N))ExitProcess(1);
 SA sa={sizeof(sa),0,1};H read=0,write=0;
 if(!CreatePipe(&read,&write,&sa,0))ExitProcess(1);
 if(!SetHandleInformation(write,1,0)){CloseHandle(read);CloseHandle(write);ExitProcess(1);}
 H nul=CreateFileW(L"NUL",0x40000000UL,3,&sa,3,0x80,0);if(nul==BAD){CloseHandle(read);CloseHandle(write);ExitProcess(1);}
 SI si={0};PI pi={0};si.cb=sizeof(si);si.flags=0x100;si.input=read;si.output=nul;si.error=nul;
 B ok=CreateProcessW(ps,cmd,0,0,1,0x08000000UL,0,sys,&si,&pi);CloseHandle(read);CloseHandle(nul);
 if(!ok){CloseHandle(write);ExitProcess(1);}CloseHandle(pi.thread);
 for(D pos=0;pos<sizeof(payload);){D sent=0,chunk=(D)sizeof(payload)-pos;if(chunk>65536)chunk=65536;if(!WriteFile(write,payload+pos,chunk,&sent,0)||!sent){ok=0;break;}pos+=sent;}
 CloseHandle(write);D result=1;if(WaitForSingleObject(pi.process,0xffffffffUL)==0&&ok)GetExitCodeProcess(pi.process,&result);CloseHandle(pi.process);ExitProcess(result);
}
