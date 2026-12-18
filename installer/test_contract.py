#!/usr/bin/env python3
"""Static contract and generated payload checks. No real Windows mutation."""
import argparse, gzip, hashlib, re, struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]; installer=root/'installer'
parser=argparse.ArgumentParser();parser.add_argument('--generated',action='store_true');args=parser.parse_args()
iss=(installer/'TouchscreenControl.iss').read_text(encoding='utf-8-sig')
code=(installer/'prepare.py').read_text(encoding='utf-8');bridge=(installer/'maintenance.c').read_text()
launcher=(root/'Core/Source/launcher.c').read_text();worker=(root/'Core/Source/device_action.h').read_text()
checks=0
def check(condition,label):
    global checks
    assert condition,label;checks+=1
for item in ('PrivilegesRequired=admin','DisableStartupPrompt=yes','DisableDirPage=yes','UsePreviousAppDir=no','Uninstallable=yes','CreateUninstallRegKey=yes','AllowCancelDuringInstall=no','ArchitecturesInstallIn64BitMode={#AllowedArchitecture}','SetupMutex=Global\\TouchscreenControlInstaller','MessagesFile: "compiler:Languages\\Hebrew.isl"','Compression=lzma2/max','CurStepChanged(CurStep: TSetupStep)','CurUninstallStepChanged(CurUninstallStep: TUninstallStep)','CurUninstallStep = usUninstall','CurStep = ssInstall','CurStep = ssPostInstall','ExtractTemporaryFile(\'MaintenanceInstall.exe\')','if not RunChecked','GetSHA256OfFile','ExistingInstall','LegacyRegistryPath'):
    check(item in iss,'Inno: '+item)
check(iss.count('SHChangeNotify($1000, $2005,')==1,'one success-only desktop notification')
check('DelTree(' not in iss and 'filesandordirs' not in iss,'no recursive arbitrary deletion')
check('Type: files; Name: "{app}\\MaintenanceRemove.exe"' in iss,'explicit removal helper cleanup')
check('Configured and not Finished and not ExistingInstall' in iss,'fresh-install rollback')
for item in ('SetDefaultDllDirectories(0x800)','argc!=1','GetSystemDirectoryW(sys,N)','CreatePipe(&read,&write','SetHandleInformation(write,1,0)','0x08000000UL','WaitForSingleObject(pi.process','GetExitCodeProcess(pi.process'):
    check(item in bridge,'bridge: '+item)
check('ShellExecute' not in bridge and 'runas' not in bridge,'no hidden self-elevation')
check('CM_Enable_DevNode' in worker and 'CM_Disable_DevNode' in worker,'native fixed device operation')
check('HID_DEVICE_UP:000D_U:0004' in worker,'touchscreen usage allowlist')
check('/enable-selected' in launcher and '/disable-selected' in launcher,'existing fixed worker modes')
check('Register-DeviceTask' in (installer/'device_configuration.ps1').read_text() and 'Copy-VerifiedAsset' in code,'reuse transactional configuration')
check('GetOwnerSid' in code and '$owner.Sid -ne $sid' in code,'same interactive account enforced')
check('Get-VerifiedEmbeddedAsset' in code and 'SHA256' in code,'embedded asset integrity')
check('VID_1234&PID_5678' in (root/'Core/Source/test_device_action.py').read_text() and '11223344' in (root/'Core/Source/test_device_action.py').read_text(),'no machine-specific fixture')
workflow=(root/'.github/workflows/build.yml').read_text()
check('runs-on: windows-2025' in workflow and 'ISCC.exe' in workflow,'real Windows installer compilation configured')
check('permissions:\n  contents: read' in workflow,'read-only CI token')
check('[IO.File]::ReadAllText($path, [Text.UTF8Encoding]::new($false, $true))' in workflow
      and 'Parser]::ParseInput($source, $path, [ref]$tokens, [ref]$errors)' in workflow
      and 'if ($errors.Count)' in workflow, 'Windows PowerShell syntax verification with strict UTF-8 decoding')
check('upload-artifact@v4' in workflow and 'path: dist/*' in workflow,'installer artifacts')
for name in ('test_device_action','test_scheduler','test_dispatch','test_notifications'):
    check('python Core/Source/'+name+'.py' in workflow,'CI regression: '+name)
if args.generated:
    for arch,machine in [('x64',0x8664),('arm64',0xaa64)]:
        g=installer/'generated'/arch
        h=(g/'hashes.iss').read_text();m=dict(re.findall(r'#define (\w+) "([0-9A-F]{64})"',h));check(set(m)=={'InstallHash','RemoveHash'},arch+' hash keys')
        payloads={}
        for mode in ('Install','Remove'):
            exe=(g/('Maintenance'+mode+'.exe')).read_bytes();ps=(g/(mode.lower()+'.ps1')).read_bytes();payloads[mode]=ps.decode()
            pe=struct.unpack_from('<I',exe,0x3c)[0]
            check(exe[:2]==b'MZ' and exe[pe:pe+4]==b'PE\0\0',arch+mode+' PE')
            check(struct.unpack_from('<H',exe,pe+4)[0]==machine,arch+mode+' architecture')
            check(struct.unpack_from('<H',exe,pe+24+68)[0]==2,arch+mode+' GUI subsystem')
            check(b'level="asInvoker" uiAccess="false"' in exe.replace(b"'",b'"'),arch+mode+' asInvoker manifest')
            check(hashlib.sha256(exe).hexdigest().upper()==m[mode+'Hash'],arch+mode+' hash')
            check(gzip.compress(ps,compresslevel=9,mtime=0) in exe,arch+mode+' exact embedded payload')
            check('$owner.Sid -ne $sid' in payloads[mode],arch+mode+' same account guard')
            check('Get-AppSnapshot' not in payloads[mode] and 'Register-AppEntry' not in payloads[mode],arch+mode+' no custom uninstall registry')
            check('Confirm-Setup' not in payloads[mode] and 'Start-ProgressForm' not in payloads[mode],arch+mode+' no old wizard')
        install,remove=payloads['Install'],payloads['Remove']
        check("Copy-VerifiedAsset 'MaintenanceRemove.exe' 'MaintenanceRemove.exe'" in install,arch+' maintenance copied under protected ACL')
        check("'device-id.txt','owner-sid.txt','MaintenanceRemove.exe'" in install,arch+' maintenance included in rollback snapshot')
        check('Register-DeviceTask $folder $service $enableTask' in install,arch+' enable task registration')
        check('Register-DeviceTask $folder $service $disableTask' in install,arch+' disable task registration')
        check('Register-DeviceTask $folder $service $enableTask' not in remove,arch+' no task creation in removal')
        check('Uninstall-Verified $id' in remove,arch+' hardware recovery during uninstall')
        check('Remove-AllTasks' in remove,arch+' revocation during uninstall')
        check('Verify-PnPUtil' in remove,arch+' retained signed emergency recovery route')
        check('MaintenanceRemove.exe' not in remove,arch+' removal helper does not delete itself')
print(f'{checks} static'+(' and generated-payload' if args.generated else '')+' checks passed. No Windows execution.')
