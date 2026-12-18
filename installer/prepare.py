#!/usr/bin/env python3
"""Compile the 4.0.0 runtime and the installation-only maintenance programs.
Inno Setup owns the wizard, uninstaller and its registry entry. The existing
transactional device registration engine is retained; no old EXE is chained.
All generated maintenance payloads are embedded, never executed as loose scripts.
"""
from pathlib import Path
import argparse, base64, gzip, hashlib, importlib.util, re, subprocess, tempfile
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'installer'; CORE=ROOT/'Core'
ARCHS={'x64':'x86_64-pc-windows-msvc','arm64':'aarch64-pc-windows-msvc'}
sha=lambda b: hashlib.sha256(b).hexdigest().upper()
b64=lambda b: base64.b64encode(b).decode('ascii')
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError(f'Expected exactly one occurrence of {a!r}, found {s.count(a)}')
    return s.replace(a,b,1)
BOOTSTRAP=r'''$ErrorActionPreference='Stop';try{$env:PSModulePath=Join-Path $PSHOME 'Modules';$stream=[Console]::OpenStandardInput();$gzip=New-Object IO.Compression.GZipStream($stream,[IO.Compression.CompressionMode]::Decompress);$reader=New-Object IO.StreamReader($gzip,[Text.Encoding]::UTF8);$text=$reader.ReadToEnd();$reader.Dispose();& ([ScriptBlock]::Create($text));exit 0}catch{try{Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'שליטה במסך המגע')}catch{};exit 1}'''
# Reject alternate credentials: this utility intentionally serves just the
# interactively logged-in administrator, not arbitrary users or SYSTEM.
CHECK=r'''$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$sid = $identity.User.Value
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Administrator approval is required.' }
$session = [Diagnostics.Process]::GetCurrentProcess().SessionId
$shells = @(Get-CimInstance Win32_Process -Filter ("Name='explorer.exe' AND SessionId="+$session))
if (!$shells.Count) { throw 'Run setup in an interactive Windows desktop session.' }
foreach ($shell in $shells) {
    $owner = Invoke-CimMethod -InputObject $shell -MethodName GetOwnerSid
    if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne $sid) { throw 'Setup must use the same account as the logged-in desktop.' }
}
$mutex = New-Object Threading.Mutex($false,'Local\TouchscreenToggleSetup')
$locked = $false
try {
    try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
    if (!$locked) { throw 'Another installation or removal is already in progress.' }
    & {
'''
END=r'''
    }
} finally {
    if ($locked) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
'''
EMBED=r'''$verifiedAssets = @{}
function Get-VerifiedEmbeddedAsset([string]$name) {
    if ($verifiedAssets.ContainsKey($name)) { return ,($verifiedAssets[$name]) }
    if (!$embedded.ContainsKey($name) -or !$hashes.ContainsKey($name)) { throw ('Missing embedded asset: '+$name) }
    $bytes = [Convert]::FromBase64String($embedded[$name])
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { $actual = [BitConverter]::ToString($algorithm.ComputeHash($bytes)).Replace('-','') } finally { $algorithm.Dispose() }
    if ($actual -cne $hashes[$name]) { throw ('Embedded asset integrity check failed: '+$name) }
    $verifiedAssets[$name] = $bytes
    return ,$bytes
}
'''

def split_core():
    raw=(HERE/'device_configuration.ps1').read_text(encoding='utf-8')
    start=raw.index('function Assert-Ordinary'); end=raw.index('$transaction = $false\n$committed')
    return raw[:start],raw[start:end],raw[end:]

def scripts(arch,assets,remove_binary=None):
    v,f,m=split_core()
    # Generate hashes from freshly compiled, verified package bytes.
    assets = dict(assets)
    if remove_binary is not None:
        assets['MaintenanceRemove.exe'] = remove_binary
        v = replace(v, "'device-id.txt','owner-sid.txt')", "'device-id.txt','owner-sid.txt','MaintenanceRemove.exe')")
    hashes='$hashes = @{\n'+''.join(f"    '{n}' = '{sha(b)}'\n" for n,b in sorted(assets.items()))+'}\n'
    v=re.sub(r'\$hashes = @\{\n.*?\n\}\n',lambda _:hashes,v,count=1,flags=re.S)
    # Every legacy custom EXE must be explicitly removed before migrating.
    v += "\n$legacyKey = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\TouchscreenToggleSecure'\n"
    if remove_binary is None:
        matches=list(re.finditer(r'^function ([\w-]+)',f,re.M))
        funcs={a.group(1):f[a.start():matches[i+1].start() if i+1<len(matches) else len(f)] for i,a in enumerate(matches)}
        names=('Assert-Ordinary','Verify-PnPUtil','Read-Code','Remove-TaskSafe','Stop-LegacyF9','Remove-KnownAssets','Test-ManagedLink','Remove-AllTasks','Assert-Owner','Uninstall-Verified')
        removal=''.join(funcs[n] for n in names)
        removal=replace(removal,'                    Assert-Ordinary $exe\n                    $worker',"                    Assert-Ordinary $exe\n                    if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -notin $nativeHashes) { throw 'Installed runtime verification failed. Repair before uninstalling.' }\n                    $worker")
        removal=removal.replace('option 2','uninstall')
        body=v+"$nativeHashes = @('"+"','".join(sha(b) for n,b in assets.items() if n.endswith('.exe'))+"')\n"+removal+r'''
Assert-Owner
$id = $null
foreach ($p in @($idFile,$oldIdFile)) {
    if (Test-Path -LiteralPath $p -PathType Leaf) {
        Assert-Ordinary ([IO.Path]::GetDirectoryName($p)); Assert-Ordinary $p
        $id = [IO.File]::ReadAllText($p).Trim(); break
    }
}
Uninstall-Verified $id
'''
        return (CHECK+body+END).encode('utf-8')
    # Preserve the original native-device transaction and rollback logic.
    begin=f.index("    Write-Host 'More than one touchscreen is present.")
    finish=f.index('\n}',begin)
    f=f[:begin]+'    return (Select-DeviceInDialog $devices)'+f[finish:]
    f=replace(f,'''    $src = Join-Path $setupDir $sourceName
    $dest = Join-Path $root $destName
    Assert-Ordinary $src; Assert-Ordinary $dest
    if (!(Test-Path -LiteralPath $src -PathType Leaf) -or (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash -ne $hashes[$sourceName]) { throw "Package integrity check failed: $sourceName. Extract the complete original ZIP." }''','''    $dest = Join-Path $root $destName
    Assert-Ordinary $dest
    $bytes = Get-VerifiedEmbeddedAsset $sourceName''')
    f=replace(f,'[IO.File]::Copy($src,$stage,$false)','[IO.File]::WriteAllBytes($stage,$bytes)')
    f=f[:f.index('function Uninstall-Verified')]
    m=replace(m,'''    $id = Select-Touchscreen ($choice -eq '2')
    if ($choice -eq '2') {
        Uninstall-Verified $id
        return
    }''', '''    if (Test-Path -LiteralPath $legacyKey) { throw 'Remove the previous custom installer version through Windows Settings first.' }
    $id = Select-Touchscreen $false''')
    a=m.index('    foreach ($f in @($binary,');b=m.index('    # Preflight and snapshot',a)
    m=m[:a]+f'''    if ($binary -ne 'TouchscreenToggle-{arch}.exe') {{ throw 'Incorrect installer architecture.' }}
    foreach ($f in $embedded.Keys) {{ [void](Get-VerifiedEmbeddedAsset $f) }}
'''+m[b:]
    m=replace(m,"    $permitted = @($assetNames) + @($legacyIcons) + @('Uninstall.exe')", "    $permitted = @($assetNames) + @($legacyIcons) + @('MaintenanceRemove.exe')")
    m=replace(m,'$item.Name -notin $permitted)',"($item.Name -notin $permitted -and $item.Name -notmatch '^unins[0-9]{3}\\.(exe|dat|msg)$'))")
    m=replace(m,"    Copy-VerifiedAsset $binary 'TouchscreenToggle.exe'", "    Copy-VerifiedAsset $binary 'TouchscreenToggle.exe'\n    Copy-VerifiedAsset 'MaintenanceRemove.exe' 'MaintenanceRemove.exe'")
    # Existing core exit 1 would skip normal exception reporting; preserve rollback
    # and propagate the original error to the bridge's single error dialog.
    m=replace(m,'    exit 1\n}', '    throw $failure\n}')
    m=m.replace('run removal before selecting','remove the old installation before selecting').replace('option 2','uninstall')
    m=m[:m.index("    Write-Host 'Ready!")]+m[m.index('} catch {',m.index("    Write-Host 'Ready!")):]
    embedded='$embedded = @{\n'+''.join(f"    '{n}' = '{b64(b)}'\n" for n,b in sorted(assets.items()))+'}\n'
    body=v+embedded+EMBED+f+m
    return ((HERE/'device_dialog.ps1').read_text(encoding='utf-8')+CHECK+body+END).encode('utf-8')

def build_bridge(work,arch,payload,clang,lld):
    work.mkdir(parents=True)
    z=gzip.compress(payload,compresslevel=9,mtime=0)
    (work/'payload.h').write_text('#define BOOTSTRAP_COMMAND L"'+b64(BOOTSTRAP.encode('utf-16le'))+'"\nstatic const unsigned char payload[] = {\n'+'\n'.join(','.join(map(str,z[i:i+32]))+',' for i in range(0,len(z),32))+'\n};\n',encoding='ascii')
    for lib in ('kernel32','shell32'):
        subprocess.run([lld,'/lib','/def:'+str(HERE/(lib+'.def')),'/machine:'+arch,'/out:'+lib+'.lib'],cwd=work,check=True)
    subprocess.run([clang,'--target='+ARCHS[arch],'-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-I'+str(work),'-c',str(HERE/'maintenance.c'),'-o','maintenance.obj'],cwd=work,check=True)
    subprocess.run([lld,'/machine:'+arch,'/entry:entry','/subsystem:windows,6.0','/nodefaultlib','/incremental:no','/Brepro','/manifest:embed',"/manifestuac:level='asInvoker' uiAccess='false'",'/out:maintenance.exe','maintenance.obj','kernel32.lib','shell32.lib'],cwd=work,check=True)
    data=(work/'maintenance.exe').read_bytes();assert z in data;return data

def main():
    p=argparse.ArgumentParser();p.add_argument('--clang',default='clang');p.add_argument('--lld',default='lld-link');p.add_argument('--output',type=Path,default=HERE/'generated');a=p.parse_args()
    spec=importlib.util.spec_from_file_location('core_build',CORE/'Source/build.py');core_build=importlib.util.module_from_spec(spec);spec.loader.exec_module(core_build)
    print(subprocess.check_output([a.clang,'--version'],text=True).splitlines()[0]);print(subprocess.check_output([a.lld,'--version'],text=True).splitlines()[0])
    icons={p.name:p.read_bytes() for p in CORE.glob('*.ico')};assert len(icons)==3
    with tempfile.TemporaryDirectory() as t:
        w=Path(t)
        for arch in ARCHS:
            dest=a.output.resolve()/arch;dest.mkdir(parents=True,exist_ok=True)
            exe=core_build.build(w/(arch+'-core-a'),arch,a.clang,a.lld)
            assert exe==core_build.build(w/(arch+'-core-b'),arch,a.clang,a.lld)
            assets={**icons,'TouchscreenToggle-'+arch+'.exe':exe}
            remove=scripts(arch,assets); r=build_bridge(w/(arch+'-remove-a'),arch,remove,a.clang,a.lld);assert r==build_bridge(w/(arch+'-remove-b'),arch,remove,a.clang,a.lld)
            install=scripts(arch,assets,r);i=build_bridge(w/(arch+'-install-a'),arch,install,a.clang,a.lld);assert i==build_bridge(w/(arch+'-install-b'),arch,install,a.clang,a.lld)
            for name,data in [('MaintenanceInstall.exe',i),('MaintenanceRemove.exe',r),('install.ps1',install),('remove.ps1',remove)]: (dest/name).write_bytes(data)
            (dest/'hashes.iss').write_text(f'#define InstallHash "{sha(i)}"\n#define RemoveHash "{sha(r)}"\n',encoding='ascii')
            print(arch,'runtime and maintenance builds reproducible;',len(i),len(r),'bytes')
if __name__=='__main__': main()
