#!/usr/bin/env python3
"""Compile the real fixed command builder and process cleanup logic with mock Win32 APIs."""
from pathlib import Path
import subprocess,tempfile
source=Path(__file__).with_name('task_command.h').read_text()
mock=r'''
#include <assert.h>
#include <stdint.h>
#include <wchar.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t D;typedef wchar_t W;typedef int B;typedef void *H;
typedef struct {D cb;W *reserved,*desktop,*title;D x,y,xsize,ysize,xchars,ychars,fill,flags;W show,cbreserved;unsigned char*reserved2;H input,output,error;} SI;
typedef struct{H process,thread;D pid,tid;} PI;
#define N 512
#define UNKNOWN UINT32_MAX
#define API
static W sys[N],tmp[N],cmd[N];
static const W system_path[]=L"C:\\Windows\\System32";
static const W exec_path[]=L"C:\\Windows\\System32\\schtasks.exe";
static const W *expected_cmd;
static int scenario,creates,closes,waits,terminates,gets;
static int append(W*d,const W*s,int cap){size_t l=wcslen(d),r=wcslen(s);if(l+r>=(size_t)cap)return 0;wcscat(d,s);return 1;}
static int join(W*d,const W*a,const W*b){d[0]=0;return append(d,a,N)&&append(d,L"\\",N)&&append(d,b,N);}
static D GetSystemDirectoryW(W*p,D cap){assert(cap==N);if(scenario==1)return 0;if(scenario==2)return N;wcscpy(p,system_path);return (D)wcslen(p);}
static D GetLastError(void){return 5;}
static B CreateProcessW(const W*exe,W*command,H a,H b,B inherit,D flags,H env,const W*cwd,SI*si,PI*pi){
 creates++;assert(!wcscmp(exe,exec_path)&&!wcscmp(command,expected_cmd)&&!wcscmp(cwd,system_path));assert(!a&&!b&&!inherit&&!env&&flags==0x08000000&&si->cb==sizeof(*si)&&si->flags==1&&si->show==0);if(scenario==3)return 0;pi->process=(H)1;pi->thread=(H)2;return 1;
}
static B CloseHandle(H h){assert(h==(H)1||h==(H)2);closes++;return 1;}
static D WaitForSingleObject(H h,D ms){assert(h==(H)1);waits++;if(waits==2){assert(ms==1000);return 0;}assert(ms==5000);return scenario==6?258:scenario==7?UNKNOWN:0;}
static B GetExitCodeProcess(H h,D*p){assert(h==(H)1);gets++;if(scenario==5)return 0;*p=scenario==4?1:0;return 1;}
static B TerminateProcess(H h,D code){assert(h==(H)1&&code==1);terminates++;return 1;}
'''
test=r'''
int main(void){int tests=0;W expected[N];
 for(int i=0;i<2;i++)for(int stop=0;stop<2;stop++)for(int s=0;s<8;s++){
  scenario=s;creates=closes=waits=terminates=gets=0;dispatch_code=dispatch_error=cancel_code=UNKNOWN;
  swprintf(expected,N,L"\"%ls\" /%ls /TN \\TouchscreenToggle%ls",exec_path,stop?L"End":L"Run",i?L"Disable":L"Enable");expected_cmd=expected;
  assert(task_command(i,stop)==(s==0));D result=stop?cancel_code:dispatch_code;
  if(s==0)assert(result==0);else if(s==4)assert(result==1);else assert(result==UNKNOWN);
  if(s<=2&&s!=0)assert(!creates&&!closes&&!waits&&!terminates&&!gets);
  else if(s==3)assert(creates==1&&!closes&&!waits&&!terminates&&!gets);
  else if(s>=6)assert(creates==1&&closes==2&&waits==2&&terminates==1&&!gets);
  else assert(creates==1&&closes==2&&waits==1&&!terminates&&gets==1);
  if(stop)assert(dispatch_code==UNKNOWN&&dispatch_error==UNKNOWN);
  else {assert(cancel_code==UNKNOWN);assert(dispatch_error==(s==6?1460:s==1||s==2||s==3||s==5||s==7?5:UNKNOWN));}
  tests++;
 }
 creates=0;assert(!task_command(-1,0)&&!creates);tests++;assert(!task_command(2,1)&&!creates);tests++;
 printf("Fixed task command and process handling: %d passed (mocked Windows APIs)\n",tests);return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'test.c';path.write_text(mock+source+test)
    subprocess.run(['clang','-std=c11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',str(path),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)
