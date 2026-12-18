/* Touchscreen Control 4.0.0: ordinary GUI launcher and narrowly scoped
   elevated device action. No service, network, runtime compilation, or resident process. */
typedef unsigned short W;
typedef unsigned long D;
typedef unsigned long long U64;
typedef long L;
typedef int B;
typedef void *H;
typedef struct { D a; W b,c; unsigned char d[8]; } GUID;
typedef struct { D low,high; } FT;
typedef struct { D cb; W *reserved,*desktop,*title; D x,y,xsize,ysize,xchars,ychars,fill,flags; W show,cbreserved; unsigned char *reserved2; H input,output,error; } SI;
typedef struct { H process,thread; D pid,tid; } PI;
typedef struct { D attr; FT create,access,write; D high,low,r0,r1; W name[260],alt[14]; } FD;
#define DLL __declspec(dllimport)
#define API __stdcall
#define N 32768
#define BAD ((H)(long long)-1)
#define UNKNOWN 0xffffffffUL
#define REPARSE 0x400
#define DIRECTORY 0x10
#define FAILED(x) ((L)(x)<0)
DLL void API ExitProcess(D);
DLL D API GetModuleFileNameW(H,W*,D);
DLL D API GetSystemDirectoryW(W*,D);
DLL D API GetFileAttributesW(const W*);
DLL H API CreateFileW(const W*,D,D,H,D,D,H);
DLL B API ReadFile(H,void*,D,D*,H);
DLL B API CloseHandle(H);
DLL D API WaitForSingleObject(H,D);
DLL B API CreateProcessW(const W*,W*,H,H,B,D,H,const W*,SI*,PI*);
DLL B API GetExitCodeProcess(H,D*);
DLL B API TerminateProcess(H,D);
DLL D API GetLastError(void);
typedef struct { unsigned char ac,battery,percent,saver; D life,full; } POWER;
_Static_assert(sizeof(W)==2 && sizeof(D)==4 && sizeof(SI)==104 && sizeof(PI)==24 && sizeof(POWER)==12,"Windows ABI");
DLL B API GetSystemPowerStatus(POWER*);
DLL void API Sleep(D);
DLL H API CreateMutexW(H,B,const W*);
DLL B API ReleaseMutex(H);
DLL int API lstrlenW(const W*);
DLL int API lstrcmpiW(const W*,const W*);
DLL int API lstrcmpW(const W*,const W*);
DLL W* API GetCommandLineW(void);
DLL U64 API GetTickCount64(void);
DLL H API LocalFree(H);
DLL H API FindFirstFileW(const W*,FD*);
DLL B API FindNextFileW(H,FD*);
DLL B API FindClose(H);
DLL D API CM_Locate_DevNodeW(D*,W*,D);
DLL D API CM_Get_DevNode_Status(D*,D*,D,D);
DLL D API CM_Get_DevNode_Registry_PropertyW(D,D,D*,void*,D*,D);
DLL D API CM_Enable_DevNode(D,D);
DLL D API CM_Disable_DevNode(D,D);
DLL H API GetCurrentProcess(void);
DLL B API OpenProcessToken(H,D,H*);
DLL B API GetTokenInformation(H,int,void*,D,D*);
DLL B API ConvertSidToStringSidW(H,W**);
DLL B API SetDefaultDllDirectories(D);
typedef struct {D attr; FT create,access,write; D volume,high,low,links,index_high,index_low;} FI;
_Static_assert(sizeof(FI)==52,"BY_HANDLE_FILE_INFORMATION ABI");
DLL B API GetFileInformationByHandle(H,FI*);
DLL L API CoInitializeEx(H,D);
DLL void API CoUninitialize(void);
DLL L API CoInitializeSecurity(H,L,H,H,D,D,H,D,H);
DLL L API CoCreateInstance(const GUID*,H,D,const GUID*,H*);
DLL void API CoTaskMemFree(H);
DLL L API SHGetKnownFolderPath(const GUID*,D,H,W**);
DLL void API SHChangeNotify(L,D,const void*,const void*);
DLL W** API CommandLineToArgvW(const W*,int*);
DLL int API MessageBoxW(H,const W*,const W*,D);
/* No CRT dependency. */
void *memset(void *p,int c,unsigned long long n){unsigned char *q=p;while(n--)*q++=(unsigned char)c;return p;}
void *memcpy(void *p,const void *s,unsigned long long n){unsigned char*q=p;const unsigned char*r=s;while(n--)*q++=*r++;return p;}
static const GUID CLSID_Link={0x00021401,0,0,{0xc0,0,0,0,0,0,0,0x46}};
static const GUID IID_Link={0x000214f9,0,0,{0xc0,0,0,0,0,0,0,0x46}};
static const GUID IID_Persist={0x0000010b,0,0,{0xc0,0,0,0,0,0,0,0x46}};
static const GUID Desktop={0xb4bfcc3a,0xdb2c,0x424c,{0xb0,0x29,0x7f,0xe9,0x9a,0x87,0xc6,0x41}};
static const GUID Programs={0xa77f5d77,0x2e2b,0x44c3,{0xa6,0xa2,0xab,0xa6,0x01,0x05,0x4a,0x51}};
static const GUID Roaming={0x3eb685db,0x65f9,0x4cf6,{0xa0,0x3a,0xe3,0xef,0x65,0x72,0x9f,0x3d}};
static const W name[]=L"\u05de\u05e1\u05da \u05de\u05d2\u05e2.lnk";
static const W neutraltext[]=L"\u05de\u05e1\u05da \u05de\u05d2\u05e2";
static W exe[N],dir[N],id[1024],icon[N],path[N],tmp[N],sys[N],cmd[N],target[N],oldicon[N],desc[1024],args[1024],pinDir[N],pinPattern[N];
static int copy(W*d,const W*s,int cap){int l=lstrlenW(s);if(l>=cap)return 0;memcpy(d,s,(l+1)*2);return 1;}
static int append(W*d,const W*s,int cap){int l=lstrlenW(d);return l<cap && copy(d+l,s,cap-l);}
static int join(W*d,const W*a,const W*b){return copy(d,a,N)&&append(d,L"\\",N)&&append(d,b,N);}
static int parent(W*p){int i=lstrlenW(p);while(i>0&&p[i-1]!='\\')i--;if(i<=3)return 0;p[i-1]=0;return 1;}
static int ordinary(const W*p){D a=GetFileAttributesW(p);return a!=UNKNOWN&&!(a&(REPARSE|DIRECTORY));}
static int known(const GUID*g,W*out){W*p=0;L r=SHGetKnownFolderPath(g,0,0,&p);if(FAILED(r)||!p)return 0;int ok=copy(out,p,N);CoTaskMemFree(p);return ok;}
#include "device_action.h"
/* Read exact BOM-prefixed UTF-16, rejecting NULs, reparse points, multiple
   hard links and truncated reads. Setup writes these files in Program Files. */
static int read_text(const W *filename,W *out,D cap,D *count){
 if(!join(tmp,dir,filename)||!ordinary(tmp))return 0;
 H h=CreateFileW(tmp,0x80000000UL,1,0,3,0x00200080UL,0);if(h==BAD)return 0;
 FI info={0};D n=0;B ok=GetFileInformationByHandle(h,&info);
 if(ok)ok=!(info.attr&(REPARSE|DIRECTORY))&&info.links==1&&!info.high&&info.low>=4&&!(info.low&1)&&info.low<cap*2;
 if(ok)ok=ReadFile(h,out,info.low,&n,0)&&n==info.low;
 CloseHandle(h);if(!ok||out[0]!=0xfeff)return 0;
 D chars=n/2-1;for(D i=0;i<chars;i++){if(!out[i+1])return 0;out[i]=out[i+1];}
 out[chars]=0;*count=chars;return 1;
}
static D id_count;
static int read_config(void){return read_text(L"device-id.txt",id,1024,&id_count)&&valid_device_id(id,id_count);}
static int locate_install(void){
 D n=GetModuleFileNameW(0,exe,N);if(!n||n>=N||!copy(dir,exe,N)||!parent(dir))return 0;
 D attr=GetFileAttributesW(dir);return attr!=UNKNOWN&&(attr&DIRECTORY)&&!(attr&REPARSE)&&ordinary(exe);
}
/* The elevated branch must authenticate the installed account and never
   fall through to ordinary shortcut/COM processing. */
static D worker_identity(void){
 union {U64 alignment;unsigned char data[256];} token_user;
 H token=0;D used=0,elevated=0,rc=WORKER_NOT_ELEVATED;W *actual=0;
 static W owner[192];D count=0;
 if(!OpenProcessToken(GetCurrentProcess(),8,&token))return rc;
 if(GetTokenInformation(token,20,&elevated,sizeof(elevated),&used)&&elevated){
  rc=WORKER_WRONG_OWNER;
  if(GetTokenInformation(token,1,token_user.data,sizeof(token_user.data),&used)&&ConvertSidToStringSidW(*(H*)token_user.data,&actual)&&actual&&read_text(L"owner-sid.txt",owner,192,&count)&&!lstrcmpW(actual,owner))rc=0;
 }
 if(actual)LocalFree(actual);CloseHandle(token);return rc;
}
static D worker_run(D wanted,int verify_only){
 if(!SetDefaultDllDirectories(0x800)||!locate_install())return WORKER_INVALID;
 D rc=worker_identity();if(rc)return rc;
 if(!read_config())return WORKER_INVALID;
 return apply_selected(id,id_count,wanted,verify_only);
}
static D device_cr=UNKNOWN,device_flags=UNKNOWN,device_problem=UNKNOWN;
static D read_state(void){
 D d,s=0,p=0;device_flags=device_problem=UNKNOWN;
 device_cr=CM_Locate_DevNodeW(&d,id,0);if(device_cr)return UNKNOWN;
 device_cr=CM_Get_DevNode_Status(&s,&p,d,0);if(device_cr)return UNKNOWN;
 device_flags=s;device_problem=(s&0x400)?p:0;
 if(s&0x400)return p?p:UNKNOWN;return (s&8)?0:UNKNOWN;
}
#define FN(o,n,t) ((t)((*(void***)(o))[n]))
typedef L(API* QI)(H,const GUID*,H*);
typedef D(API* REL)(H);
typedef L(API* LOAD)(H,const W*,D);
typedef L(API* SAVE)(H,const W*,B);
typedef L(API* GETPATH)(H,W*,int,H,D);
typedef L(API* GETSTR)(H,W*,int);
typedef L(API* SETSTR)(H,const W*);
typedef L(API* GETICON)(H,W*,int,int*);
typedef L(API* SETICON)(H,const W*,int);
static void release(H o){if(o)FN(o,2,REL)(o);}
#include "task_command.h"
#include "scheduler.h"
static int load(const W*p,H*l,H*f,D mode){*l=0;*f=0;if(FAILED(CoCreateInstance(&CLSID_Link,0,1,&IID_Link,l)))return 0;if(FAILED(FN(*l,0,QI)(*l,&IID_Persist,f))||FAILED(FN(*f,5,LOAD)(*f,p,mode))){release(*f);release(*l);*l=*f=0;return 0;}return 1;}
static int info(H l){int idx=-1;target[0]=desc[0]=oldicon[0]=args[0]=0;return !FAILED(FN(l,3,GETPATH)(l,target,N,0,0))&&!FAILED(FN(l,6,GETSTR)(l,desc,1024))&&!FAILED(FN(l,10,GETSTR)(l,args,1024))&&!FAILED(FN(l,16,GETICON)(l,oldicon,N,&idx))&&idx==0;}
static void notify(const W*p){SHChangeNotify(0x2000,0x1005,p,0);}
/* Repeat the exact successful diagnostic notification pair for each verified
   managed pin, even when its on-disk icon is already correct. Rearranging a
   pin can reset Explorer's state without changing the file identity.
   Same-path RENAMEITEM is a compatibility workaround, not a documented rename.
   No actual rename, global refresh, Explorer restart or persistent state. */
static int finish_link(const W*p,int pinned,int changed){
 if(pinned)SHChangeNotify(0x00000001,0x1005,p,p);
 if(pinned||changed)notify(p);
 return 1;
}
/* Returns success for absent or unrelated shortcuts; never creates a removed link.
   Read once on the unchanged path. Only reopen for writing and verification
   when a managed link actually needs a change. */
static int update_link(const W*p,int pinned){
 const W*text=neutraltext;
 D attr=GetFileAttributesW(p);if(attr==UNKNOWN)return 1;if(attr&(REPARSE|DIRECTORY))return 0;
 H l=0,f=0;if(!load(p,&l,&f,0))return 0;
 int readable=info(l);int ours=readable&&!lstrcmpiW(target,exe)&&!args[0];
 int changed=ours&&(lstrcmpW(desc,text)||lstrcmpiW(oldicon,icon));
 release(f);release(l);if(!readable)return 0;if(!ours)return 1;
 if(!changed)return finish_link(p,pinned,0);
 if(!load(p,&l,&f,2))return 0;
 int ok=info(l)&&!lstrcmpiW(target,exe)&&!args[0];
 changed=ok&&(lstrcmpW(desc,text)||lstrcmpiW(oldicon,icon));
 if(changed){
  if(lstrcmpW(desc,text))ok=!FAILED(FN(l,7,SETSTR)(l,text));
  if(ok&&lstrcmpiW(oldicon,icon))ok=!FAILED(FN(l,17,SETICON)(l,icon,0));
  if(ok)ok=!FAILED(FN(f,6,SAVE)(f,p,1));
 }
 release(f);release(l);if(!ok)return 0;
 if(changed){
  if(!load(p,&l,&f,0))return 0;ok=info(l)&&!lstrcmpiW(target,exe)&&!args[0]&&!lstrcmpW(desc,text)&&!lstrcmpiW(oldicon,icon);release(f);release(l);if(!ok)return 0;
 }
 return finish_link(p,pinned,changed);
}
static int refresh(D code){
 if(!join(icon,dir,code==0?L"TouchOn-Compact-65d1bbc0436f.ico":code==22?L"TouchOff-Compact-74939fbad652.ico":L"TouchUnknown-Compact-c3b312aa8a86.ico"))return 0;
 int ok=1;
 if(!known(&Desktop,tmp)||!join(path,tmp,name)||!update_link(path,0))ok=0;
 if(known(&Programs,tmp)&&join(path,tmp,name))if(!update_link(path,0))ok=0;
 /* Update the managed taskbar shortcut, if any. Do not touch other pins. */
 if(known(&Roaming,tmp)&&join(pinDir,tmp,L"Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar")&&join(pinPattern,pinDir,L"*.lnk")){
  FD fd;H h=FindFirstFileW(pinPattern,&fd);if(h!=BAD){do{if(!(fd.attr&(DIRECTORY|REPARSE))&&join(path,pinDir,fd.name)){
    /* update_link verifies the target and arguments before any write.
       Unrelated pins are inspected once and never changed. */
    update_link(path,1);
   }}while(FindNextFileW(h,&fd));FindClose(h);}
 }
 return ok;
}
static int main_run(int refresh_only){
 if(!locate_install()||!read_config())return 2;
 H mutex=CreateMutexW(0,0,L"Local\\TouchscreenToggleSecureLauncher");if(!mutex)return 2;D w=WaitForSingleObject(mutex,refresh_only?5000:0);if(w!=0&&w!=0x80){CloseHandle(mutex);return refresh_only?2:0;}
 int result=0;D state=read_state();
 if(refresh_only){if(!refresh(state))result=3;}
 else {
  result=perform_toggle(&state);
  /* Final actual state, never an optimistic icon. */
  if(!result&&state!=requested){failure_detail=L"Device state changed again before confirmation.";result=5;}
  if(!refresh(state)&&!result)result=3;
 }
 ReleaseMutex(mutex);CloseHandle(mutex);return result;
}
static W message[2048];
static void hex_field(const W *label,D value){
 static const W digits[]=L"0123456789ABCDEF";W hex[11]=L"0x00000000";
 for(int i=9;i>=2;i--){hex[i]=digits[value&15];value>>=4;}
 append(message,L"\n",2048);append(message,label,2048);append(message,hex,2048);
}
static void show_failure(int result){
 if(result!=4&&result!=5){MessageBoxW(0,result==3?L"Touchscreen state was read, but the shortcut could not be updated.":L"Touchscreen Toggle is not configured correctly. Run setup again.",L"Touchscreen Toggle",0x10);return;}
 copy(message,result==4?L"The selected touchscreen is unavailable or has an unexpected device problem.":(failure_detail?failure_detail:L"The device state could not be confirmed."),2048);
 append(message,L"\n\nTechnical details (copy with Ctrl+C):",2048);
 hex_field(L"Requested device state: ",requested);hex_field(L"Scheduler HRESULT: ",(D)scheduler_hr);hex_field(L"Task dispatch exit code: ",dispatch_code);hex_field(L"Task dispatch Win32 error: ",dispatch_error);hex_field(L"Queue cancellation exit code: ",cancel_code);hex_field(L"Task state: ",task_state);hex_field(L"Task result (this run, if available): ",task_result);
 hex_field(L"Configuration Manager result: ",device_cr);hex_field(L"Device status flags: ",device_flags);hex_field(L"Device problem code: ",device_problem);
 POWER power;hex_field(L"Energy saver status (1=on): ",GetSystemPowerStatus(&power)?(D)power.saver:UNKNOWN);
 MessageBoxW(0,message,L"Touchscreen Toggle",0x10);
}
void entry(void){
 int argc=0;W**argv=CommandLineToArgvW(GetCommandLineW(),&argc);
 if(argv&&argc==2&&(!lstrcmpW(argv[1],L"/enable-selected")||!lstrcmpW(argv[1],L"/disable-selected")||!lstrcmpW(argv[1],L"/verify-selected"))){
  int verify_only=!lstrcmpW(argv[1],L"/verify-selected");D wanted=!lstrcmpW(argv[1],L"/disable-selected")?22:0;LocalFree(argv);ExitProcess(worker_run(wanted,verify_only));return;
 }
 int refresh_only=argv&&argc==2&&!lstrcmpW(argv[1],L"/refresh");int valid=argv&&(argc==1||refresh_only);if(argv)LocalFree(argv);if(!valid)ExitProcess(1);
 L hr=CoInitializeEx(0,2);if(FAILED(hr))ExitProcess(2);
 /* Local RPC only; Microsoft Task Scheduler COM examples initialize
    packet privacy and impersonation before connecting to the service. */
 if(!refresh_only){
  hr=CoInitializeSecurity(0,-1,0,0,6,3,0,0,0);
  if(FAILED(hr)&&hr!=(L)0x80010119){scheduler_hr=hr;failure_detail=L"Task Scheduler COM security initialization failed.";CoUninitialize();show_failure(5);ExitProcess(5);}
 }
 int result=main_run(refresh_only);CoUninitialize();
 if(result&&!refresh_only)show_failure(result);
 ExitProcess(result);
}
