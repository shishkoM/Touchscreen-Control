#!/usr/bin/env python3
"""Compile and exercise the real toggle_flow.h with deterministic mock Windows APIs.
Each row is an independent timeline or fault, not a Windows hardware test."""
from pathlib import Path
import subprocess,tempfile
source=Path(__file__).with_name('toggle_flow.h').read_text()
mock=r'''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <wchar.h>
#include <string.h>
typedef uint32_t D; typedef uint64_t U64; typedef wchar_t W;
#define UNKNOWN UINT32_MAX
static D task_state,task_result,requested;
static const W *failure_detail;
static U64 tick,submitted,queue_ms,run_ms,lag_ms,prior_ms,command_ms;
static D initial,final_result;
static int starts,cancels,closed,active_index,prior_index,prior_kind,prior_cancelled,cancelled;
static int open_fail,state_fail,disabled,dispatch_ok,cancel_ok,never_start,never_finish,no_device_change,history_available,history_fresh,unknown_while_running,after_cancel_running,device_early,already_target_after_queue,initial_invalid,observed_run;
static unsigned tests;
static const char*group;
static U64 GetTickCount64(void){return tick;}
static void Sleep(D ms){assert(ms>0);tick+=ms;assert(tick<100000);}
static int scheduler_open(void){return !open_fail;}
static void scheduler_close(void){closed++;}
static int read_task_state(int index,D*out){
 if(state_fail==1|| (state_fail==2&&starts))return 0;
 if(disabled==1 || (disabled==2&&starts)){*out=1;return 1;}
 if(!starts){*out=(!prior_cancelled&&index==prior_index&&tick<prior_ms)?prior_kind:3;return 1;}
 if(index!=active_index){*out=3;return 1;}
 if(cancelled){*out=after_cancel_running?4:3;return 1;}
 U64 e=tick-submitted;
 if(never_start){*out=3;return 1;}
 if(e<queue_ms){*out=2;return 1;}
 if(never_finish||e<queue_ms+run_ms){*out=4;observed_run=1;return 1;}
 *out=3;return 1;
}
static int read_task_time(int index,U64 *value){
 if(!history_available)return 0;
 *value=(starts&&!never_start&&!cancelled&&history_fresh&&tick-submitted>=queue_ms+run_ms)?2:1;return 1;
}
static void read_task_result(int index){task_result=final_result;}
static int task_command(int index,int cancel){
 if(cancel){
  cancels++;D state=0;assert(read_task_state(index,&state)&&state==2);
  if(cancel_ok){if(starts)cancelled=1;else prior_cancelled=1;}
  return cancel_ok;
 }
 assert(!starts&&!cancels);starts++;active_index=index;submitted=tick;tick+=command_ms;return dispatch_ok;
}
static D read_state(void){
 if(initial_invalid)return (D)initial_invalid;
 if(!starts)return initial;
 U64 e=tick-submitted;
 if(already_target_after_queue&&e>=1000)return initial==0?22:0;
 if(cancelled||never_start||never_finish||no_device_change||final_result==3010||final_result==1641)return initial;
 if(unknown_while_running&&e<queue_ms+run_ms+lag_ms)return UNKNOWN;
 U64 change=device_early?queue_ms:queue_ms+run_ms+lag_ms;
 return e>=change?(initial==0?22:0):initial;
}
static void reset(D state){
 tick=submitted=queue_ms=run_ms=lag_ms=prior_ms=command_ms=0;
 initial=state;final_result=0;task_state=task_result=requested=UNKNOWN;failure_detail=0;
 starts=cancels=closed=prior_cancelled=cancelled=0;active_index=-1;prior_index=1;prior_kind=4;
 open_fail=state_fail=disabled=never_start=never_finish=no_device_change=unknown_while_running=after_cancel_running=device_early=already_target_after_queue=initial_invalid=observed_run=0;
 dispatch_ok=cancel_ok=history_available=history_fresh=1;
}
static void success(void);static void failure(int want,int sent,int stopped);
'''
test=r'''
static void success(void){D state=UNKNOWN;int r=perform_toggle(&state);if(r!=0){fprintf(stderr,"FAIL success case %s: initial=%u queue=%llu run=%llu lag=%llu tick=%llu accepted=%d reason=%ls\n",group,initial,(unsigned long long)queue_ms,(unsigned long long)run_ms,(unsigned long long)lag_ms,(unsigned long long)tick,dispatch_ok,failure_detail);assert(r==0);}assert(state==(initial==0?22:0));assert(starts==1&&active_index==(initial==0?1:0)&&!cancels&&closed==1);assert(!failure_detail);tests++;}
static void failure(int want,int sent,int stopped){D state=UNKNOWN;int r=perform_toggle(&state);if(r!=want||starts!=sent||cancels!=stopped){fprintf(stderr,"FAIL error case %s expected r=%d start=%d cancel=%d got r=%d start=%d cancel=%d reason=%ls\n",group,want,sent,stopped,r,starts,cancels,failure_detail);assert(0);}assert(closed==(open_fail?0:1));if(want==5)assert(failure_detail);assert(state==read_state());tests++;}
static void total(const char *name,unsigned start){printf("%s: %u passed\n",name,tests-start);}
int main(void){
 unsigned from=tests;
 const U64 queues[]={0,50,250,1000,4000,7950},runs[]={0,50,300,1800,12000,27000},lags[]={0,50,350,1800,4500};
 group="valid scheduling timelines";
 for(int d=0;d<2;d++)for(unsigned q=0;q<6;q++)for(unsigned r=0;r<6;r++)for(unsigned l=0;l<5;l++){
  reset(d?22:0);queue_ms=queues[q];run_ms=runs[r];lag_ms=lags[l];if(queue_ms+run_ms+lag_ms>=40000)continue;success();
 }
 total(group,from);from=tests;
 group="ambiguous dispatch and transient hardware status";
 for(int d=0;d<2;d++)for(int a=0;a<2;a++)for(int h=0;h<2;h++)for(int u=0;u<2;u++)for(int c=0;c<3;c++){
  reset(d?22:0);dispatch_ok=a;history_available=h;unknown_while_running=u;command_ms=c*300;queue_ms=200;run_ms=1500;lag_ms=600;success();
 }
 total(group,from);from=tests;
 group="prior operations and early device state";
 for(int d=0;d<2;d++)for(int k=2;k<=4;k+=2)for(int i=0;i<2;i++)for(int t=1;t<=5;t++){
  reset(d?22:0);prior_kind=k;prior_index=i;prior_ms=t*250;run_ms=500;device_early=1;success();assert(submitted>=prior_ms&&tick>=submitted+run_ms);
 }
 total(group,from);from=tests;
 group="explicit failure handling";
 for(int d=0;d<2;d++){
  D s=d?22:0;
  reset(s);open_fail=1;failure(5,0,0);
  reset(s);state_fail=1;failure(5,0,0);
  reset(s);state_fail=2;failure(5,1,0);
  reset(s);disabled=1;failure(5,0,0);
  reset(s);disabled=2;failure(5,1,0);
  reset(s);initial_invalid=10;failure(4,0,0);
  reset(s);initial_invalid=-1;failure(4,0,0);
  reset(s);prior_kind=2;prior_ms=99999;failure(5,0,1);assert(prior_cancelled&&tick==8000);
  reset(s);prior_kind=2;prior_ms=99999;cancel_ok=0;failure(5,0,1);assert(tick==10000);
  reset(s);prior_kind=4;prior_ms=99999;failure(5,0,0);assert(tick==40000);
  reset(s);never_start=1;failure(5,1,0);assert(tick==8000&&task_result==UNKNOWN);
  reset(s);never_start=1;dispatch_ok=0;failure(5,1,0);assert(tick==1500&&task_result==UNKNOWN);
  reset(s);queue_ms=99999;failure(5,1,1);assert(cancelled&&tick==8000&&task_result==UNKNOWN);
  reset(s);queue_ms=99999;cancel_ok=0;failure(5,1,1);assert(!cancelled&&tick==10000);
  reset(s);queue_ms=99999;after_cancel_running=1;failure(5,1,1);assert(cancelled&&tick==8000);
  reset(s);queue_ms=99999;already_target_after_queue=1;failure(5,1,0);
  reset(s);never_finish=1;failure(5,1,0);assert(tick==40000);
  reset(s);run_ms=300;no_device_change=1;final_result=5;failure(5,1,0);assert(task_result==5&&tick==5300);
  reset(s);run_ms=300;no_device_change=1;final_result=0;failure(5,1,0);assert(task_result==0&&tick==5300);
  reset(s);run_ms=300;final_result=3010;failure(5,1,0);assert(task_result==3010&&tick==300);
  reset(s);run_ms=300;final_result=1641;failure(5,1,0);assert(task_result==1641&&tick==300);
  reset(s);run_ms=300;no_device_change=1;history_available=0;failure(5,1,0);assert(task_result==0&&tick==5300);
  reset(s);run_ms=0;no_device_change=1;history_fresh=0;final_result=3010;failure(5,1,0);assert(task_result==UNKNOWN);
  reset(s);run_ms=200;lag_ms=6000;failure(5,1,0);assert(tick==5200);
  reset(s);queue_ms=1000;run_ms=50000;failure(5,1,0);assert(!cancels&&tick==40000);
  reset(s);queue_ms=9000;dispatch_ok=0;command_ms=5000;failure(5,1,1);assert(cancelled&&tick==8000);
 }
 total(group,from);printf("TOTAL scheduler flow cases: %u (mocked Windows APIs)\n",tests);assert(tests>=200);return 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    path=Path(d)/'test.c';path.write_text(mock+source+test)
    subprocess.run(['clang','-std=c11','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',str(path),'-o',str(Path(d)/'test')],check=True)
    subprocess.run([str(Path(d)/'test')],check=True)
