/* No command interpreter, no arbitrary arguments or paths, no elevation.
   Use the system executable and one of two fixed task names. End is called
   only on a request observed queued at the deadline, not a known running task.
   A queued instance can start between the final observation and /End. Never
   retry a cancelled or uncertain request automatically. */
static D dispatch_code=UNKNOWN,dispatch_error=UNKNOWN,cancel_code=UNKNOWN;
static int task_command(int index,int cancel){
 D *result=cancel?&cancel_code:&dispatch_code;*result=UNKNOWN;
 if(index!=0&&index!=1)return 0;
 D len=GetSystemDirectoryW(sys,N);
 if(!len||len>=N||!join(tmp,sys,L"schtasks.exe")){if(!cancel)dispatch_error=GetLastError();return 0;}
 cmd[0]=0;
 if(!append(cmd,L"\"",N)||!append(cmd,tmp,N)||!append(cmd,cancel?L"\" /End /TN ":L"\" /Run /TN ",N)||!append(cmd,index==0?L"\\TouchscreenToggleEnable":L"\\TouchscreenToggleDisable",N))return 0;
 SI si={0};PI pi={0};si.cb=sizeof(si);si.flags=1;si.show=0;
 if(!CreateProcessW(tmp,cmd,0,0,0,0x08000000UL,0,sys,&si,&pi)){if(!cancel)dispatch_error=GetLastError();return 0;}
 CloseHandle(pi.thread);
 D wait=WaitForSingleObject(pi.process,5000);
 if(wait==0){if(!GetExitCodeProcess(pi.process,result)){if(!cancel)dispatch_error=GetLastError();*result=UNKNOWN;}}
 else {
  if(!cancel)dispatch_error=wait==258?1460:GetLastError();
  /* This is only our unprivileged schtasks client, never PnPUtil or the
     scheduler service. A request may already have reached the scheduler. */
  TerminateProcess(pi.process,1);WaitForSingleObject(pi.process,1000);
 }
 CloseHandle(pi.process);return wait==0&&*result==0;
}
