#!/usr/bin/env python3
"""Exercise the real update_link function against a small mocked shell API.
This is a host-side unit test, not a Windows Explorer integration test.
"""
from pathlib import Path
import subprocess, tempfile
src=Path(__file__).with_name('launcher.c').read_text()
code=src[src.index('static void notify('):src.index('static int refresh(')]
mock=r'''
#include <assert.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>
typedef wchar_t W; typedef unsigned long D; typedef long L; typedef void* H;
#define UNKNOWN 0xffffffffUL
#define REPARSE 0x400
#define DIRECTORY 0x10
#define FAILED(x) ((x)<0)
#define FN(o,n,t) ((n)==7?(t)set_desc:(n)==17?(t)set_icon:(t)save)
typedef L(*SETSTR)(H,const W*); typedef L(*SETICON)(H,const W*,int); typedef L(*SAVE)(H,const W*,int);
static W exe[]=L"our.exe", icon[]=L"new.ico",neutraltext[]=L"Touch";
static W target[64],oldicon[64],desc[64],args[64];
static W saved_target[64],saved_icon[64],saved_desc[64],saved_args[64];
static int loads,writes,events,fail_load,fail_info,fail_save,fail_verify; static D attr;
static L event_id[4]; static const void *event_a[4],*event_b[4];
static const W pinpath[]=L"Our pinned shortcut.lnk";
static void SHChangeNotify(L id,D flags,const void*a,const void*b){assert(events<4);assert(flags==0x1005);event_id[events]=id;event_a[events]=a;event_b[events]=b;events++;}
static D GetFileAttributesW(const W*p){return attr;}
static int lstrcmpW(const W*a,const W*b){return wcscmp(a,b);}
static int lstrcmpiW(const W*a,const W*b){return wcscmp(a,b);}
static void release(H o){}
static int load(const W*p,H*l,H*f,D mode){loads++;*l=(H)1;*f=(H)2;return loads!=fail_load;}
static int info(H l){wcscpy(target,saved_target);wcscpy(oldicon,saved_icon);wcscpy(desc,saved_desc);wcscpy(args,saved_args);return !fail_info&&!(fail_verify&&loads==3);}
static L set_desc(H l,const W*s){wcscpy(saved_desc,s);return 0;}
static L set_icon(H l,const W*s,int idx){assert(idx==0);wcscpy(saved_icon,s);return 0;}
static L save(H f,const W*s,int remember){writes++;return fail_save?-1:0;}
static void reset(int correct){loads=writes=events=fail_load=fail_info=fail_save=fail_verify=0;attr=0;wcscpy(saved_target,exe);wcscpy(saved_desc,neutraltext);wcscpy(saved_icon,correct?icon:L"old.ico");saved_args[0]=0;}
static void pair(void){assert(events==2&&event_id[0]==1&&event_id[1]==0x2000);assert(event_a[0]==pinpath&&event_b[0]==pinpath&&event_a[1]==pinpath&&!event_b[1]);}
'''
test=r'''
int main(void){
 reset(0);assert(update_link(pinpath,1));pair();assert(writes==1&&loads==3);
 reset(1);assert(update_link(pinpath,1));pair();assert(writes==0&&loads==1);
 /* Another click, after a reorder or a re-pin; no persisted identity needed. */
 events=0;assert(update_link(pinpath,1));pair();assert(writes==0);
 reset(0);assert(update_link(pinpath,0));assert(events==1&&event_id[0]==0x2000&&writes==1);
 reset(1);assert(update_link(pinpath,0));assert(events==0&&writes==0);
 reset(0);wcscpy(saved_target,L"other.exe");assert(update_link(pinpath,1));assert(!events&&!writes);
 reset(0);wcscpy(saved_args,L"/other");assert(update_link(pinpath,1));assert(!events&&!writes);
 reset(0);attr=UNKNOWN;assert(update_link(pinpath,1));assert(!events&&!loads);
 reset(0);attr=REPARSE;assert(!update_link(pinpath,1));assert(!events&&!loads);
 reset(0);fail_load=1;assert(!update_link(pinpath,1));assert(!events&&!writes);
 reset(0);fail_load=2;assert(!update_link(pinpath,1));assert(!events&&!writes);
 reset(0);fail_info=1;assert(!update_link(pinpath,1));assert(!events&&!writes);
 reset(0);fail_save=1;assert(!update_link(pinpath,1));assert(!events);
 reset(0);fail_verify=1;assert(!update_link(pinpath,1));assert(!events);
 puts("14 notification cases passed (mocked shell, not real Explorer).");return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'test.c';path.write_text(mock+code+test)
    subprocess.run(['clang','-Wno-incompatible-function-pointer-types',str(path),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)
