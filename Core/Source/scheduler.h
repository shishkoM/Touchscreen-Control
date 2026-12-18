/* Local read-only Task Scheduler COM client. Requests are sent by the fixed
   Microsoft schtasks.exe command, as in 3.4.2. No additional privileges. */
DLL W* API SysAllocString(const W*);
DLL void API SysFreeString(W*);
/* Windows 64-bit VARIANT: 8-byte header and 16-byte payload. VT_EMPTY. */
typedef struct { W vt,r1,r2,r3; union { U64 value[2]; H pointer; double date; } u; } VAR;
_Static_assert(sizeof(VAR)==24,"Windows VARIANT ABI");
static const GUID CLSID_Scheduler={0x0f87369f,0xa4e5,0x4cfc,{0xbd,0x3e,0x73,0xe6,0x15,0x45,0x72,0xdd}};
static const GUID IID_Service={0x2faba4c7,0x4da9,0x4013,{0x96,0x97,0x20,0xcc,0x3f,0xd4,0x0f,0x85}};
typedef L(API* CONNECT)(H,VAR,VAR,VAR,VAR);
typedef L(API* GETOBJ)(H,W*,H*);
typedef L(API* GETLONG)(H,L*);
typedef L(API* GETDATE)(H,U64*);
/* ITaskService::Connect/GetFolder, ITaskFolder::GetTask,
   IRegisteredTask::get_State/Run/get_LastRunTime/get_LastTaskResult.
   Slot offsets include IUnknown and IDispatch (7 entries). */
static H tasks[2];
static L scheduler_hr;
static D task_state=UNKNOWN,task_result=UNKNOWN,requested=UNKNOWN;
static const W *failure_detail;
static int task_object(H obj,int slot,const W *text,H *out){
 W*b=SysAllocString(text);if(!b){scheduler_hr=(L)0x8007000e;return 0;}
 scheduler_hr=FN(obj,slot,GETOBJ)(obj,b,out);SysFreeString(b);return !FAILED(scheduler_hr)&&*out;
}
static void scheduler_close(void){release(tasks[0]);release(tasks[1]);tasks[0]=tasks[1]=0;}
static int scheduler_open(void){
 H service=0,folder=0;VAR empty={0};
 scheduler_hr=CoCreateInstance(&CLSID_Scheduler,0,1,&IID_Service,&service);
 if(FAILED(scheduler_hr)||!service)goto fail;
 scheduler_hr=FN(service,10,CONNECT)(service,empty,empty,empty,empty);
 if(FAILED(scheduler_hr)||!task_object(service,7,L"\\",&folder))goto fail;
 if(!task_object(folder,13,L"TouchscreenToggleEnable",&tasks[0])||!task_object(folder,13,L"TouchscreenToggleDisable",&tasks[1]))goto fail;
 release(folder);release(service);return 1;
fail:
 release(folder);release(service);scheduler_close();return 0;
}
static int read_task_state(int index,D *state){
 L value=0;scheduler_hr=FN(tasks[index],9,GETLONG)(tasks[index],&value);
 *state=FAILED(scheduler_hr)?UNKNOWN:(D)value;return !FAILED(scheduler_hr);
}
static int read_task_time(int index,U64 *value){
 return !FAILED(FN(tasks[index],15,GETDATE)(tasks[index],value));
}
static void read_task_result(int index){L value=0;task_result=FAILED(FN(tasks[index],16,GETLONG)(tasks[index],&value))?UNKNOWN:(D)value;}
#include "toggle_flow.h"
