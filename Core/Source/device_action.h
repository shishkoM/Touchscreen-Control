/* Bounded, fixed-operation worker. Included by the launcher and test harness.
   W is UTF-16; D is a 32-bit Windows DWORD. No command strings, no shell,
   no arbitrary device ID from arguments, no COM or user shortcut access. */
#define WORKER_INVALID 0xE0010001UL
#define WORKER_NOT_ELEVATED 0xE0010002UL
#define WORKER_WRONG_OWNER 0xE0010003UL
#define WORKER_NOT_TOUCHSCREEN 0xE0010004UL
#define WORKER_BAD_STATE 0xE0010005UL
#define WORKER_CFG_ERROR 0xE0020000UL
#define CM_DRP_HARDWAREID 2UL
#define REG_MULTI_SZ 7UL
#define DN_STARTED 8UL
#define DN_HAS_PROBLEM 0x400UL
#define CM_PROB_DISABLED 22UL
#define CM_DISABLE_UI_NOT_OK 4UL
#define CM_DISABLE_PERSIST 8UL
static int id_char(W c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='&'||c=='.'||c=='{'||c=='}'||c=='+'||c=='-';}
static W upper_ascii(W c){return c>='a'&&c<='z'?(W)(c-'a'+'A'):c;}
static int valid_device_id(const W *s,D count){
 if(count<7||count>1000||upper_ascii(s[0])!='H'||upper_ascii(s[1])!='I'||upper_ascii(s[2])!='D'||s[3]!='\\')return 0;
 int segments=1;D segment_size=0;
 for(D i=4;i<count;i++){
  if(s[i]=='\\'){if(!segment_size||segments!=1)return 0;segments++;segment_size=0;}
  else {if(!id_char(s[i]))return 0;segment_size++;}
 }
 return segments==2&&segment_size!=0;
}
static int exact_touch_id(const W *s,D count){
 static const W match[]=L"HID_DEVICE_UP:000D_U:0004";
 if(count!=sizeof(match)/sizeof(W)-1)return 0;
 for(D i=0;i<count;i++)if(upper_ascii(s[i])!=match[i])return 0;
 return 1;
}
/* Accept only a well-formed, bounded REG_MULTI_SZ with an exact HID usage.
   Validate the entire property, not merely a matching prefix. */
static int touchscreen_ids(const W *s,D count){
 if(count<2||s[count-1]||s[count-2])return 0;
 D i=0;int found=0;
 while(i<count){
  if(!s[i]){while(i<count)if(s[i++])return 0;return found;}
  D start=i;while(i<count&&s[i])i++;
  if(i==count)return 0;
  if(exact_touch_id(s+start,i-start))found=1;
  i++;
 }
 return 0;
}
static D worker_state(D dev,D *out){
 D flags=0,problem=0,cr=CM_Get_DevNode_Status(&flags,&problem,dev,0);
 if(cr)return WORKER_CFG_ERROR|(cr&0xffffUL);
 *out=(flags&DN_HAS_PROBLEM)?problem:((flags&DN_STARTED)?0:UNKNOWN);
 if((flags&DN_HAS_PROBLEM)&&!problem)*out=UNKNOWN;
 return 0;
}
/* Do not call a mutation API for malformed IDs, missing/other devices,
   unexpected problem states or an already satisfied request. */
static D apply_selected(W *selected,D count,D requested_state,int verify_only){
 if((!verify_only&&requested_state!=0&&requested_state!=CM_PROB_DISABLED)||!valid_device_id(selected,count)||selected[count])return WORKER_INVALID;
 D dev=0,cr=CM_Locate_DevNodeW(&dev,selected,0);
 if(cr)return WORKER_CFG_ERROR|(cr&0xffffUL);
 static W hardware[4096];D size=sizeof(hardware),type=0;
 cr=CM_Get_DevNode_Registry_PropertyW(dev,CM_DRP_HARDWAREID,&type,hardware,&size,0);
 if(cr)return WORKER_CFG_ERROR|(cr&0xffffUL);
 if(type!=REG_MULTI_SZ||size>sizeof(hardware)||size%sizeof(W)||!touchscreen_ids(hardware,size/sizeof(W)))return WORKER_NOT_TOUCHSCREEN;
 D current=UNKNOWN,rc=worker_state(dev,&current);if(rc)return rc;
 if(current!=0&&current!=CM_PROB_DISABLED)return WORKER_BAD_STATE;
 if(verify_only||current==requested_state)return 0;
 cr=requested_state==0?CM_Enable_DevNode(dev,0):CM_Disable_DevNode(dev,CM_DISABLE_UI_NOT_OK|CM_DISABLE_PERSIST);
 if(cr)return WORKER_CFG_ERROR|(cr&0xffffUL);
 /* The ordinary launcher observes actual state after the task exits. A
    zero here means the documented API succeeded, not an optimistic icon. */
 return 0;
}
