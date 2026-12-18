/* Bounded synchronous state machine. The hardware state, not the command's
   exit code, determines success. All task requests use fixed task names.
   No fallback dispatch, no retries or repeated toggles on uncertainty. */
#define TASK_QUEUED 2
#define TASK_READY 3
#define TASK_RUNNING 4
#define QUEUE_LIMIT 8000ULL
#define RUN_LIMIT 40000ULL
#define SETTLE_LIMIT 5000ULL
#define POLL 50
static int valid_task(D s){return s==TASK_READY||s==TASK_QUEUED||s==TASK_RUNNING;}
static int cancel_queued(int index){
 D state;
 if(!read_task_state(index,&state))return 0;
 if(state==TASK_READY)return 1;
 if(state!=TASK_QUEUED)return 0;
 /* Best effort: no broadened ACL. Verify the queue is gone, never infer it
    merely from successful /End. Do not send another toggle in this call. */
 task_command(index,1);
 U64 begin=GetTickCount64();
 do {
  if(!read_task_state(index,&state))return 0;
  if(state==TASK_READY)return 1;
  if(state!=TASK_QUEUED)return 0;
  Sleep(POLL);
 }while(GetTickCount64()-begin<2000);
 return 0;
}
static int wait_idle(void){
 U64 begin=GetTickCount64();
 for(;;){
  D a,b;
  if(!read_task_state(0,&a)||!read_task_state(1,&b)){failure_detail=L"Cannot read Task Scheduler state.";return 0;}
  if(a==TASK_READY&&b==TASK_READY)return 1;
  task_state=a!=TASK_READY?a:b;
  if(!valid_task(a)||!valid_task(b)){failure_detail=L"One of the two device tasks is disabled or unavailable.";return 0;}
  U64 elapsed=GetTickCount64()-begin;
  if(elapsed>=QUEUE_LIMIT&&a!=TASK_RUNNING&&b!=TASK_RUNNING){
   int ok=1;
   if(a==TASK_QUEUED&&!cancel_queued(0))ok=0;
   if(b==TASK_QUEUED&&!cancel_queued(1))ok=0;
   failure_detail=ok?L"A previous queued operation was cleared. Click again to use the current state.":L"A previous request remains pending. Run setup again; do not keep clicking.";
   return 0;
  }
  if(elapsed>=RUN_LIMIT){failure_detail=L"A previous device operation is still running. No new operation was sent.";return 0;}
  Sleep(POLL);
 }
}
static int perform_toggle(D *state){
 if(!scheduler_open()){*state=read_state();failure_detail=L"Cannot connect to the two installed Task Scheduler tasks.";return 5;}
 int result=5;
 if(!wait_idle())goto done;
 *state=read_state();
 if(*state!=0&&*state!=22){result=4;goto done;}
 requested=*state==0?22:0;
 int index=requested==0?0:1;
 U64 previous=0,now=0;int have_previous=read_task_time(index,&previous);
 U64 begin=GetTickCount64();
 int accepted=task_command(index,0);
 U64 ready_since=0;int seen_running=0,seen_queued=0,seen_ready=0;
 /* Even a client timeout or nonzero exit code is ambiguous: a request
    may have reached the service. Observe, never submit a second request. */
 for(;;){
  *state=read_state();
  if(!read_task_state(index,&task_state)){failure_detail=L"Cannot read the running task's state. No retry was sent.";break;}
  U64 elapsed=GetTickCount64()-begin;
  if(task_state==TASK_RUNNING){seen_running=1;seen_ready=0;}
  else if(task_state==TASK_QUEUED){seen_queued=1;seen_ready=0;
   if(!seen_running&&elapsed>=QUEUE_LIMIT){
    if(*state==requested){failure_detail=L"The device changed, but the task is still queued. No further operation was sent.";break;}
    int cancelled=cancel_queued(index);
    failure_detail=cancelled?L"Windows queued the operation without starting it. The pending request was cleared. Check Energy Saver and try again.":L"Windows queued the operation but it could not be cleared. Run setup again; do not keep clicking.";
    break;
   }
  }else if(task_state==TASK_READY){
   /* A queued observation alone does not prove that the task ran. */
   int fresh=seen_running||(have_previous&&read_task_time(index,&now)&&now!=previous);
   if(fresh)read_task_result(index);
   if(fresh&&(task_result==3010||task_result==1641)){failure_detail=L"Windows reports that a restart is required for this operation.";break;}
   if(*state==requested){result=0;break;}
   if(!seen_ready){seen_ready=1;ready_since=GetTickCount64();}
   if(fresh||seen_queued){
    if(GetTickCount64()-ready_since>=SETTLE_LIMIT){failure_detail=L"The task stopped, but the device did not reach the requested state.";break;}
   }else if(elapsed>=(accepted?QUEUE_LIMIT:1500)){
    failure_detail=accepted?L"Windows accepted the command but did not start the device task.":L"The device task could not be started. Check the technical details.";break;
   }
  }else{failure_detail=L"The requested task became disabled or unavailable.";break;}
  if(elapsed>=RUN_LIMIT){failure_detail=L"The device operation is still running or its state could not be confirmed. No retry was sent.";break;}
  Sleep(POLL);
 }
done:
 scheduler_close();*state=read_state();return result;
}
