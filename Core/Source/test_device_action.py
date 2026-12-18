#!/usr/bin/env python3
"""Compile the actual device_action.h and privileged entry helper functions on
Linux against mocked Win32 APIs. Sanitizers enabled; no hardware mutations.
"""
from pathlib import Path
import subprocess, tempfile
src=Path(__file__).resolve().parent
launcher=(src/'launcher.c').read_text()
helpers=launcher[launcher.index('static int read_text('):launcher.index('static D device_cr=')]
code=r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#include <stdlib.h>
#include <wchar.h>
typedef wchar_t W; typedef uint32_t D; typedef uint64_t U64; typedef int B; typedef void *H;
#define UNKNOWN 0xffffffffUL
#define N 32768
#define BAD ((H)(intptr_t)-1)
#define REPARSE 0x400
#define DIRECTORY 0x10
#define API
#define DLL
#define WLEN(a) ((D)(sizeof(a)/sizeof(W)-1))
typedef struct {D low,high;} FT;
typedef struct {D attr; FT create,access,write; D volume,high,low,links,index_high,index_low;} FI;
static W exe[N],dir[N],id[1024],tmp[N];
static const W good_id[]=L"HID\\VID_1234&PID_5678&COL01\\6&11223344&0&0000";
static const W good_hw[]=L"HID\\VID_1234&PID_5678\0HID_DEVICE_UP:000D_U:0004\0HID_DEVICE\0";
static const W bad_hw[]=L"HID_DEVICE_UP:000D_U:0005\0";
static const W real_sid[]=L"S-1-5-21-100-200-300-1001";
static const W wrong_sid[]=L"S-1-5-21-100-200-300-1002";
static W hw[4096],config[2048],ownerfile[2048];
static D hw_bytes,hw_type,loc_cr,hw_cr,state_cr,mutate_cr,status_flags,problem;
static D enable_count,disable_count,loc_count,hw_count,state_count,mutate_flags;
static D file_attr,file_links,config_bytes,owner_bytes,read_fail,short_read,token_fail,elevated,owner_wrong,dir_bad,dll_fail,open_fail,info_fail,token_closed,file_closed;
static int which_file;
static unsigned tests;
static D len(const W *s){D n=0;while(s[n])n++;return n;}
static int lstrcmpW(const W*a,const W*b){while(*a&&*a==*b){a++;b++;}return (int)*a-(int)*b;}
static int copy(W*d,const W*s,int cap){D n=len(s);if(n>=(D)cap)return 0;memcpy(d,s,(n+1)*sizeof(W));return 1;}
static int join(W*d,const W*a,const W*b){return copy(d,a,N)&&copy(d+len(a),L"\\",N-len(a))&&copy(d+len(d),b,N-len(d));}
static int parent(W*p){D n=len(p);while(n&&p[n-1]!='\\')n--;if(n<=3)return 0;p[n-1]=0;return 1;}
static D GetModuleFileNameW(H h,W*out,D size){copy(out,L"C:\\Program Files\\TouchscreenToggleSecure\\TouchscreenToggle.exe",size);return len(out);}
static D GetFileAttributesW(const W*p){return !lstrcmpW(p,dir)?(dir_bad?DIRECTORY|REPARSE:DIRECTORY):file_attr;}
static int ordinary(const W*p){D a=GetFileAttributesW(p);return a!=UNKNOWN&&!(a&(REPARSE|DIRECTORY));}
static H CreateFileW(const W*p,D access,D share,H sa,D disposition,D flags,H template){assert(access==0x80000000UL&&share==1&&disposition==3&&flags==0x00200080UL);if(open_fail)return BAD;which_file=!lstrcmpW(p+len(dir)+1,L"owner-sid.txt");return (H)1;}
static B GetFileInformationByHandle(H h,FI *i){assert(h==(H)1);if(info_fail)return 0;i->attr=file_attr;i->links=file_links;i->low=which_file?owner_bytes:config_bytes;i->high=0;return 1;}
static B ReadFile(H h,void*out,D size,D*read,H unused){if(read_fail)return 0;D n=which_file?owner_bytes:config_bytes;assert(size==n);memcpy(out,which_file?ownerfile:config,n);*read=short_read?n-2:n;return 1;}
static B CloseHandle(H h){if(h==(H)1)file_closed++;else if(h==(H)3)token_closed++;else assert(0);return 1;}
static H GetCurrentProcess(void){return (H)2;}
static B OpenProcessToken(H h,D access,H*out){assert(h==(H)2&&access==8);if(token_fail==1)return 0;*out=(H)3;return 1;}
static B GetTokenInformation(H h,int type,void*buf,D size,D*used){assert(h==(H)3);if(type==20){if(token_fail==2)return 0;assert(size==4);*(D*)buf=elevated;return 1;}assert(type==1);if(token_fail==3)return 0;*(H*)buf=(H)4;return 1;}
static B ConvertSidToStringSidW(H sid,W**out){assert(sid==(H)4);if(token_fail==4)return 0;*out=(W*)(owner_wrong?wrong_sid:real_sid);return 1;}
static H LocalFree(H h){return 0;}
static B SetDefaultDllDirectories(D flags){assert(flags==0x800);return !dll_fail;}
static D CM_Locate_DevNodeW(D*dev,W*selected,D flags){assert(flags==0);loc_count++;assert(!lstrcmpW(selected,good_id));*dev=42;return loc_cr;}
static D CM_Get_DevNode_Registry_PropertyW(D dev,D property,D*type,void*buf,D*size,D flags){hw_count++;assert(dev==42&&property==2&&flags==0&&*size==sizeof(hw));*type=hw_type;D n=hw_bytes;if(n<=*size)memcpy(buf,hw,n);*size=n;return hw_cr;}
static D CM_Get_DevNode_Status(D*flags,D*code,D dev,D unused){assert(dev==42&&unused==0);state_count++;*flags=status_flags;*code=problem;return state_cr;}
static D CM_Enable_DevNode(D dev,D flags){assert(dev==42&&flags==0);enable_count++;mutate_flags=flags;return mutate_cr;}
static D CM_Disable_DevNode(D dev,D flags){assert(dev==42&&flags==12);disable_count++;mutate_flags=flags;return mutate_cr;}
#include "device_action.h"
'''+helpers+r'''
static void textfile(W*out,const W*str,D*size){out[0]=0xfeff;D n=len(str);memcpy(out+1,str,n*sizeof(W));*size=(n+1)*sizeof(W);}
static void reset(void){
 hw_bytes=sizeof(good_hw);memcpy(hw,good_hw,hw_bytes);hw_type=7;
 loc_cr=hw_cr=state_cr=mutate_cr=0;status_flags=8;problem=0;
 enable_count=disable_count=loc_count=hw_count=state_count=mutate_flags=0;
 file_attr=0;file_links=1;read_fail=short_read=token_fail=owner_wrong=dir_bad=dll_fail=open_fail=info_fail=token_closed=file_closed=0;elevated=1;
 textfile(config,good_id,&config_bytes);textfile(ownerfile,real_sid,&owner_bytes);
}
static void assert_no_change(void){assert(!enable_count&&!disable_count);}
static void expect(D wanted,D result,int enable,int disable){D rc=worker_run(wanted,0);if(rc!=result)fprintf(stderr,"wanted=%u got=%08X expected=%08X\n",wanted,rc,result);assert(rc==result);assert(enable_count==(D)enable&&disable_count==(D)disable);tests++;}
static void count(const char*label,unsigned before){printf("%s: %u passed\n",label,tests-before);}
int main(void){assert(sizeof(W)==2);unsigned before=tests;
 /* Actual worker entry helpers and mutation routine, both directions, many API return values. */
 for(int initial=0;initial<2;initial++)for(int want=0;want<2;want++)for(D cr=0;cr<64;cr++){
  reset();status_flags=initial?0x400:8;problem=initial?22:0;mutate_cr=cr;
  int change=initial!=want;expect(want?22:0,change&&cr?(0xE0020000UL|cr):0,change&&!want,change&&want);assert(loc_count==1&&hw_count==1&&state_count==1&&token_closed==1&&file_closed==2);
 }
 count("Native CM operation/return-code matrix",before);before=tests;
 for(int want=0;want<2;want++)for(D cr=1;cr<=32;cr++){
  reset();loc_cr=cr;expect(want?22:0,0xE0020000UL|cr,0,0);assert(!hw_count&&!state_count);
  reset();hw_cr=cr;expect(want?22:0,0xE0020000UL|cr,0,0);assert(!state_count);
  reset();state_cr=cr;expect(want?22:0,0xE0020000UL|cr,0,0);
 }
 count("Locate/property/status failures",before);before=tests;
 for(int want=0;want<2;want++)for(D p=0;p<64;p++){
  if(p==22)continue;reset();status_flags=0x400;problem=p;expect(want?22:0,WORKER_BAD_STATE,0,0);
 }
 reset();status_flags=0;expect(22,WORKER_BAD_STATE,0,0);
 count("Unexpected or stopped device states",before);before=tests;
 for(int want=0;want<2;want++){
  D wanted=want?22:0;
  reset();memcpy(hw,bad_hw,sizeof(bad_hw));hw_bytes=sizeof(bad_hw);expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw_type=1;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw_bytes=8194;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw_bytes=3;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw_bytes=2;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw[hw_bytes/2-1]='X';expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw[hw_bytes/2-2]='X';expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw[0]=0;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();hw[1]=0;hw[2]=0;expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();const W partial[]=L"XHID_DEVICE_UP:000D_U:0004\0";memcpy(hw,partial,sizeof(partial));hw_bytes=sizeof(partial);expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();const W suffix[]=L"HID_DEVICE_UP:000D_U:0004X\0";memcpy(hw,suffix,sizeof(suffix));hw_bytes=sizeof(suffix);expect(wanted,WORKER_NOT_TOUCHSCREEN,0,0);
  reset();const W only[]=L"hid_device_up:000d_u:0004\0";memcpy(hw,only,sizeof(only));hw_bytes=sizeof(only);expect(wanted,0,0,want);
 }
 count("Touchscreen hardware allowlist and malformed properties",before);before=tests;
 for(int want=0;want<2;want++){
  D wanted=want?22:0;
  reset();elevated=0;expect(wanted,WORKER_NOT_ELEVATED,0,0);assert(!loc_count);
  for(int e=1;e<=4;e++){reset();token_fail=e;expect(wanted,e<=2?WORKER_NOT_ELEVATED:WORKER_WRONG_OWNER,0,0);assert(!loc_count);}
  reset();owner_wrong=1;expect(wanted,WORKER_WRONG_OWNER,0,0);assert(!loc_count);
  reset();ownerfile[0]=0;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();file_links=2;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();file_attr=REPARSE;expect(wanted,WORKER_INVALID,0,0);
  reset();file_attr=DIRECTORY;expect(wanted,WORKER_INVALID,0,0);
  reset();dir_bad=1;expect(wanted,WORKER_INVALID,0,0);
  reset();dll_fail=1;expect(wanted,WORKER_INVALID,0,0);
  reset();open_fail=1;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();info_fail=1;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();read_fail=1;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();short_read=1;expect(wanted,WORKER_WRONG_OWNER,0,0);
  reset();config_bytes=2048;expect(wanted,WORKER_INVALID,0,0);
  reset();config_bytes=3;expect(wanted,WORKER_INVALID,0,0);
  reset();config[0]=0x1234;expect(wanted,WORKER_INVALID,0,0);
  reset();config[6]=0;expect(wanted,WORKER_INVALID,0,0);
  reset();config[7]='"';expect(wanted,WORKER_INVALID,0,0);
  reset();config[5]='\\';expect(wanted,WORKER_INVALID,0,0);
  reset();textfile(config,L"USB\\VID_1234\\ABC",&config_bytes);expect(wanted,WORKER_INVALID,0,0);
  reset();textfile(config,L"HID\\BAD",&config_bytes);expect(wanted,WORKER_INVALID,0,0);
  reset();textfile(config,L"HID\\A\\B\\C",&config_bytes);expect(wanted,WORKER_INVALID,0,0);
  reset();textfile(config,L"HID\\A\\",&config_bytes);expect(wanted,WORKER_INVALID,0,0);
 }
 reset();expect(23,WORKER_INVALID,0,0);
 count("Privilege, owner, configuration and filesystem rejection",before);before=tests;
 for(D i=0;i<WLEN(good_id);i++)for(int b=0;b<5;b++){
  reset();W bad[1024];memcpy(bad,good_id,sizeof(good_id));bad[i]=(W[]){0,' ','"','/','\n'}[b];
  assert(!valid_device_id(bad,WLEN(good_id)));assert_no_change();tests++;
 }
 count("Instance-ID validation at every character position",before);before=tests;
 for(int initial=0;initial<2;initial++)for(D cr=0;cr<64;cr++){
  reset();status_flags=initial?0x400:8;problem=initial?22:0;mutate_cr=cr;
  assert(worker_run(0,1)==0);assert_no_change();assert(loc_count==1&&hw_count==1&&state_count==1);tests++;
 }
 reset();hw_type=1;assert(worker_run(0,1)==WORKER_NOT_TOUCHSCREEN);assert_no_change();tests++;
 reset();owner_wrong=1;assert(worker_run(0,1)==WORKER_WRONG_OWNER);assert_no_change();tests++;
 count("Read-only installation self-check",before);
 printf("TOTAL native worker checks: %u (mocked Windows APIs)\n",tests);return 0;
}
'''
with tempfile.TemporaryDirectory() as t:
    p=Path(t); (p/'test.c').write_text(code)
    subprocess.run(['clang','-std=c11','-fshort-wchar','-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-I'+str(src),str(p/'test.c'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)
