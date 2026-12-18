$system = [Environment]::SystemDirectory
$pnputil = Join-Path $system 'pnputil.exe'
$pf = [Environment]::GetFolderPath('ProgramFiles')
$root = Join-Path $pf 'TouchscreenToggleSecure'
$oldRoot = Join-Path $pf 'TouchscreenToggleFast'
$legacyRoot = Join-Path $pf 'TouchscreenF9'
$exe = Join-Path $root 'TouchscreenToggle.exe'
$oldExe = Join-Path $oldRoot 'TouchscreenToggle.exe'
$idFile = Join-Path $root 'device-id.txt'
$oldIdFile = Join-Path $oldRoot 'device-id.txt'
$ownerFile = Join-Path $root 'owner-sid.txt'
$legacyIcons = @('EnableTouch.ico','DisableTouch.ico','UnknownTouch.ico','TouchOn-Fluent.ico','TouchOff-Fluent.ico','TouchUnknown-Fluent.ico','EnableTouch-Fluent345.ico','DisableTouch-Fluent345.ico','UnknownTouch-Fluent345.ico','TouchOn-v35.ico','TouchOff-v35.ico','TouchUnknown-v35.ico','TouchOn-Fluent-719ee84d28f1.ico','TouchOff-Fluent-dbc868743a77.ico','TouchUnknown-Fluent-8aebe862896a.ico','TouchOff-Fluent-901b1009c5ef.ico','TouchOn-Fluent-5c8fd6628efc.ico','TouchUnknown-Fluent-6f1bb4b80621.ico','TouchOff-BlueRings-901b1009c5ef.ico','TouchOn-BlueRings-5c8fd6628efc.ico','TouchUnknown-BlueRings-6f1bb4b80621.ico')
$assetNames = @('TouchscreenToggle.exe','TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico','device-id.txt','owner-sid.txt')
$enableTask = 'TouchscreenToggleEnable'
$disableTask = 'TouchscreenToggleDisable'
$refreshTask = 'TouchscreenToggleRefreshAtLogon'
$allTasks = @($enableTask,$disableTask,$refreshTask,'TouchscreenToggleOnce','TouchscreenToggleLiveTray','TouchscreenToggle','TouchscreenToggleInstallTest')
$baseName = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('157XodeaINee15LXog=='))
$activeText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('16TXoteZ15w='))
$inactiveText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('15vXkdeV15k='))
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$programs = [Environment]::GetFolderPath('Programs')
$links = @((Join-Path $desktop ($baseName + '.lnk')),(Join-Path $programs ($baseName + '.lnk')))
$variants = @($links)
$unknownText = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('157XpteRINec15Ag15nXk9eV16I='))
foreach ($label in @($activeText,$inactiveText,$unknownText)) { $variants += Join-Path $desktop ($baseName+' ('+$label+').lnk') }
foreach ($sep in @(' - ',(' ' + [char]0x2013 + ' '))) {
    foreach ($label in @($activeText,$inactiveText)) { $variants += Join-Path $desktop ($baseName+$sep+$label+'.lnk') }
}
$hashes = @{
    'TouchscreenToggle-x64.exe' = '7EB869886AC8BEB53D682A7D29442B68ED589978F70F03A41E6F818B59B56490'
    'TouchscreenToggle-arm64.exe' = '853C9F91A3BD0F201A019DFFA30013623A16A901AE618D2E0F4E43A8B1396978'
    'TouchOn-Compact-65d1bbc0436f.ico' = '65D1BBC0436FCF134BDFF23FF34821DF77C02B63A5FE00DF18CF23C4ED87BEA3'
    'TouchOff-Compact-74939fbad652.ico' = '74939FBAD65276D28A5DE4258BF2058E0F27AD012110F8FB5B72363C403563FF'
    'TouchUnknown-Compact-c3b312aa8a86.ico' = 'C3B312AA8A86595000B54A8491DAF22160C6B756673DA1D20578F78C49912101'
}
function Assert-Ordinary([string]$p) {
    if (Test-Path -LiteralPath $p) {
        if ((Get-Item -LiteralPath $p -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected filesystem link: $p" }
    }
}
function Verify-PnPUtil {
    Assert-Ordinary $pnputil
    $sig = Get-AuthenticodeSignature -LiteralPath $pnputil
    if ($sig.Status -ne 'Valid' -or !$sig.SignerCertificate -or $sig.SignerCertificate.Subject -notmatch 'Microsoft Corporation') { throw 'Microsoft signature verification of pnputil.exe failed. No privileged task will be installed.' }
}
function Find-Touchscreens {
    foreach ($d in (Get-PnpDevice -PresentOnly -Class HIDClass -ErrorAction Stop)) {
        $hw = Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName DEVPKEY_Device_HardwareIds -ErrorAction SilentlyContinue
        if (@($hw.Data) -contains 'HID_DEVICE_UP:000D_U:0004') { $d }
    }
}
function Select-Touchscreen([bool]$removing) {
    $previous = $null
    foreach ($p in @($idFile,$oldIdFile)) {
        if (Test-Path -LiteralPath $p -PathType Leaf) {
            Assert-Ordinary ([IO.Path]::GetDirectoryName($p)); Assert-Ordinary $p
            $previous = [IO.File]::ReadAllText($p).Trim(); break
        }
    }
    # Removal must revoke privileged tasks even when hardware is disconnected.
    if ($removing) { return $previous }
    $devices = @(Find-Touchscreens)
    if ($previous -and @($devices | Where-Object { $_.InstanceId -eq $previous }).Count -eq 1) { return $previous }
    if ($previous) { throw 'The previously selected touchscreen is not present. Reconnect it and run removal before selecting a different device.' }
    if (!$devices.Count) { throw 'No present standard HID touchscreen was found.' }
    if ($devices.Count -eq 1) { return $devices[0].InstanceId }
    Write-Host 'More than one touchscreen is present. Select the correct screen:'
    for ($i=0; $i -lt $devices.Count; $i++) { Write-Host ('{0}. {1} [{2}]' -f ($i+1),$devices[$i].FriendlyName,$devices[$i].InstanceId) }
    $idx = 0
    if (![int]::TryParse((Read-Host 'Device number'),[ref]$idx) -or $idx -lt 1 -or $idx -gt $devices.Count) { throw 'Invalid selection. No device was changed.' }
    return $devices[$idx-1].InstanceId
}
function Read-Code([string]$id) {
    if ($id.Length -gt 1000 -or $id -notmatch '^HID\\[A-Za-z0-9_&.{}+\-]+\\[A-Za-z0-9_&.{}+\-]+$') { throw 'Unexpected HID device instance ID.' }
    $hw = Get-PnpDeviceProperty -InstanceId $id -KeyName DEVPKEY_Device_HardwareIds
    if (@($hw.Data) -notcontains 'HID_DEVICE_UP:000D_U:0004') { throw 'Touchscreen verification failed.' }
    [int](Get-PnpDeviceProperty -InstanceId $id -KeyName DEVPKEY_Device_ProblemCode).Data
}
function Remove-TaskSafe([string]$n) {
    if (Get-ScheduledTask -TaskName $n -TaskPath '\' -ErrorAction SilentlyContinue) {
        Stop-ScheduledTask -TaskName $n -TaskPath '\' -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $n -TaskPath '\' -Confirm:$false
        if (Get-ScheduledTask -TaskName $n -TaskPath '\' -ErrorAction SilentlyContinue) { throw "Could not remove task: $n" }
    }
}
function Stop-LegacyF9 {
    Remove-TaskSafe 'TouchscreenToggle'
    $old = Join-Path $legacyRoot 'TouchscreenF9.ps1'
    Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue | Where-Object {
        $_.ProcessId -ne $PID -and $_.CommandLine -and $_.CommandLine.IndexOf($old,[StringComparison]::OrdinalIgnoreCase) -ge 0 -and $_.CommandLine -match '(?i)(?:^|\s)-File\s'
    } | ForEach-Object { Stop-Process -Id $_.ProcessId -ErrorAction SilentlyContinue }
}
function Remove-KnownAssets([string]$folder,[string[]]$names) {
    if (!(Test-Path -LiteralPath $folder -PathType Container)) { return }
    Assert-Ordinary $folder
    foreach ($n in $names) {
        $p = Join-Path $folder $n
        if (Test-Path -LiteralPath $p -PathType Leaf) { Assert-Ordinary $p; Remove-Item -LiteralPath $p -Force }
    }
    if (@(Get-ChildItem -LiteralPath $folder -Force).Count -eq 0) { Remove-Item -LiteralPath $folder -Force }
}
function Test-ManagedLink([string]$p) {
    if (!(Test-Path -LiteralPath $p -PathType Leaf)) { return $false }
    Assert-Ordinary $p
    $shell = New-Object -ComObject WScript.Shell
    $l = $shell.CreateShortcut($p)
    if ($l.TargetPath -in @($exe,$oldExe) -and !$l.Arguments) { return $true }
    $ps = Join-Path $system 'WindowsPowerShell\v1.0\powershell.exe'
    return ($l.TargetPath -eq $ps -and $l.Arguments -eq '-NoProfile -NonInteractive -WindowStyle Hidden -Command "Start-ScheduledTask -TaskName TouchscreenToggleOnce"')
}
function Protect-Root {
    Assert-Ordinary $pf
    if (!(Test-Path -LiteralPath $root)) { New-Item -ItemType Directory -Path $root | Out-Null }
    Assert-Ordinary $root
    $acl = New-Object System.Security.AccessControl.DirectorySecurity
    $acl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)')
    Set-Acl -LiteralPath $root -AclObject $acl
    $actual = Get-Acl -LiteralPath $root
    $raw = New-Object System.Security.AccessControl.RawSecurityDescriptor -ArgumentList ($actual.GetSecurityDescriptorSddlForm([System.Security.AccessControl.AccessControlSections]::All))
    if ($raw.Owner.Value -notin @('S-1-5-32-544','S-1-5-18')) { throw 'Installation directory ownership verification failed.' }
    foreach ($ace in $raw.DiscretionaryAcl) {
        if ($ace.SecurityIdentifier.Value -in @('S-1-5-18','S-1-5-32-544')) { continue }
        if ($ace.SecurityIdentifier.Value -ne 'S-1-5-32-545' -or $ace.AceQualifier -ne 'AccessAllowed') { throw 'Unexpected installation-directory access rule.' }
        $mask = [BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$ace.AccessMask),0)
        if ($mask -band 0x5fedff56) { throw 'Installation directory grants unexpected write permissions.' }
    }
}
function Protect-Asset([string]$p) {
    Assert-Ordinary $p
    $acl = New-Object System.Security.AccessControl.FileSecurity
    $acl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;0x1200a9;;;BU)')
    Set-Acl -LiteralPath $p -AclObject $acl
    $actual = Get-Acl -LiteralPath $p
    $raw = New-Object System.Security.AccessControl.RawSecurityDescriptor -ArgumentList ($actual.GetSecurityDescriptorSddlForm([System.Security.AccessControl.AccessControlSections]::All))
    if ($raw.Owner.Value -notin @('S-1-5-32-544','S-1-5-18')) { throw 'Installed file ownership verification failed.' }
    foreach ($ace in $raw.DiscretionaryAcl) {
        if ($ace.SecurityIdentifier.Value -in @('S-1-5-18','S-1-5-32-544')) { continue }
        if ($ace.SecurityIdentifier.Value -ne 'S-1-5-32-545' -or $ace.AceQualifier -ne 'AccessAllowed') { throw 'Unexpected installed-file access rule.' }
        $mask = [BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$ace.AccessMask),0)
        if ($mask -band 0x5fedff56) { throw 'Installed file grants unexpected write permissions.' }
    }
}
function Copy-VerifiedAsset([string]$sourceName,[string]$destName) {
    $src = Join-Path $setupDir $sourceName
    $dest = Join-Path $root $destName
    Assert-Ordinary $src; Assert-Ordinary $dest
    if (!(Test-Path -LiteralPath $src -PathType Leaf) -or (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash -ne $hashes[$sourceName]) { throw "Package integrity check failed: $sourceName. Extract the complete original ZIP." }
    $stage = Join-Path $root ([Guid]::NewGuid().ToString('N')+'.tmp')
    try {
        [IO.File]::Copy($src,$stage,$false)
        Protect-Asset $stage
        if ((Get-FileHash -LiteralPath $stage -Algorithm SHA256).Hash -ne $hashes[$sourceName]) { throw "Installed file integrity check failed: $sourceName" }
        # Do not preserve a pre-existing file's ACL or follow a hard link.
        if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
        [IO.File]::Move($stage,$dest)
        if ((Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash -ne $hashes[$sourceName]) { throw "Final asset integrity check failed: $dest" }
    } finally { if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Force } }
}
function Verify-TaskAcl($task) {
    $raw = New-Object System.Security.AccessControl.RawSecurityDescriptor -ArgumentList ($task.GetSecurityDescriptor(7))
    if (!$raw.Owner -or $raw.Owner.Value -notin @('S-1-5-32-544','S-1-5-18') -or !$raw.DiscretionaryAcl) { throw 'Task owner/ACL verification failed.' }
    if (!($raw.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclProtected)) { throw 'Task ACL is not protected.' }
    $userCanRun = $false
    $hasSystem = $false
    $hasAdmins = $false
    foreach ($ace in $raw.DiscretionaryAcl) {
        if ($ace.AceQualifier -ne 'AccessAllowed') { throw 'Unexpected task access rule.' }
        $who = $ace.SecurityIdentifier.Value
        if ($who -eq 'S-1-5-18') { $hasSystem = $true; continue }
        if ($who -eq 'S-1-5-32-544') { $hasAdmins = $true; continue }
        if ($who -ne $sid) { throw 'An unexpected account has access to the privileged task.' }
        $mask = [BitConverter]::ToUInt32([BitConverter]::GetBytes([int]$ace.AccessMask),0)
        if ($mask -band 0x5fedff56) { throw 'The ordinary user has unexpected task modification permissions.' }
        if (($mask -band 0x1200a9) -eq 0x1200a9 -or ($mask -band [uint32]2684354560) -eq [uint32]2684354560) { $userCanRun = $true }
    }
    if (!$userCanRun -or !$hasSystem -or !$hasAdmins) { throw 'Task access rules did not grant the intended limited rights.' }
}
function Get-PrincipalSid([string]$accountName) {
    if ($accountName -match '^S-1-[0-9-]+$') { return ([Security.Principal.SecurityIdentifier]::new($accountName)).Value }
    return ([Security.Principal.NTAccount]::new($accountName)).Translate([Security.Principal.SecurityIdentifier]).Value
}
function Verify-DeviceTask($task,[string]$name,[string]$verb,[string]$id,[int]$backend,[bool]$enabled,[bool]$strictSettings) {
    if ($verb -notin @('/enable-device','/disable-device') -or !$id -or $id.Length -gt 1000 -or $id -notmatch '^HID\\[A-Za-z0-9_&.{}+\-]+\\[A-Za-z0-9_&.{}+\-]+$') { throw 'Unexpected device task arguments.' }
    if ($backend -notin @(3,5,13)) { throw 'Unsupported device task backend.' }
    $logonType = if ($backend -eq 13) { 3 } else { $backend }
    $expectedPath = if ($backend -eq 13) { $exe } else { $pnputil }
    $expectedArg = if ($backend -eq 13) { if ($verb -eq '/enable-device') { '/enable-selected' } else { '/disable-selected' } } else { $verb+' "'+$id+'"' }
    $d = $task.Definition
    $expectedPrincipal = if ($logonType -eq 3) { $sid } else { 'S-1-5-18' }
    if ($d.Actions.Count -ne 1 -or $d.Triggers.Count -ne 0 -or $d.Actions.Item(1).Type -ne 0 -or $d.Actions.Item(1).Path -ne $expectedPath -or $d.Actions.Item(1).Arguments -cne $expectedArg -or $d.Actions.Item(1).WorkingDirectory -ne $system -or [int]$d.Principal.LogonType -ne $logonType -or (Get-PrincipalSid $d.Principal.UserId) -ne $expectedPrincipal) { throw "Task action or principal verification failed: $name" }
    if ($logonType -eq 3 -and [int]$d.Principal.RunLevel -ne 1) { throw "Interactive task is not Highest: $name" }
    Verify-TaskAcl $task
    $actual = $d.Settings
    if ($strictSettings) {
        if ([bool]$actual.Enabled -ne $enabled -or [bool]$task.Enabled -ne $enabled -or !$actual.AllowDemandStart -or $actual.StartWhenAvailable -or $actual.RunOnlyIfIdle -or $actual.RunOnlyIfNetworkAvailable -or $actual.DisallowStartIfOnBatteries -or $actual.StopIfGoingOnBatteries -or $actual.WakeToRun -or [int]$actual.Priority -ne 4 -or [int]$actual.MultipleInstances -ne 2 -or $actual.ExecutionTimeLimit -ne 'PT30S') { throw "Device task settings verification failed: $name" }
        if ($enabled -and [int]$task.State -ne 3) { throw "Device task is not ready: $name" }
    }
}
function Register-DeviceTask($folder,$service,[string]$name,[string]$verb,[string]$id,[int]$backend=13) {
    if ($verb -notin @('/enable-device','/disable-device')) { throw 'Unsupported device action.' }
    if ($id.Length -gt 1000 -or $id -notmatch '^HID\\[A-Za-z0-9_&.{}+\-]+\\[A-Za-z0-9_&.{}+\-]+$') { throw 'Unexpected device ID.' }
    # The two older PnPUtil backends are permitted only for verified rollback.
    if ($backend -notin @(3,5,13)) { throw 'Unsupported device task backend.' }
    $logonType = if ($backend -eq 13) { 3 } else { $backend }
    if ($backend -ne 13) { Verify-PnPUtil }
    $account = if ($logonType -eq 3) { $identity.Name } else { 'S-1-5-18' }
    if ($logonType -eq 3 -and (Get-PrincipalSid $account) -ne $sid) { throw 'Installing account verification failed.' }
    $actionPath = if ($backend -eq 13) { $exe } else { $pnputil }
    $argument = if ($backend -eq 13) { if ($verb -eq '/enable-device') { '/enable-selected' } else { '/disable-selected' } } else { $verb + ' "' + $id + '"' }
    $def = $service.NewTask(0)
    $def.RegistrationInfo.Description = 'On-demand fixed operation on the verified selected HID touchscreen.'
    $def.Principal.UserId = $account
    $def.Principal.LogonType = $logonType
    $def.Principal.RunLevel = $(if ($logonType -eq 3) { 1 } else { 0 })
    # Register disabled, verify definition and protected ACL, then enable.
    $def.Settings.Enabled = $false
    $def.Settings.AllowDemandStart = $true
    $def.Settings.StartWhenAvailable = $false
    $def.Settings.RunOnlyIfIdle = $false
    $def.Settings.RunOnlyIfNetworkAvailable = $false
    $def.Settings.Priority = 4
    $def.Settings.WakeToRun = $false
    $def.Settings.DisallowStartIfOnBatteries = $false
    $def.Settings.StopIfGoingOnBatteries = $false
    $def.Settings.MultipleInstances = 2
    $def.Settings.ExecutionTimeLimit = 'PT30S'
    $act = $def.Actions.Create(0)
    $act.Path = $actionPath
    $act.Arguments = $argument
    $act.WorkingDirectory = $system
    # Identical protected ACL and registration flags to the successful read-only diagnostic.
    # No credentials, parameter substitution, arbitrary device IDs, or automatic trigger.
    $sddl = 'O:BAG:BAD:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;0x1200a9;;;' + $sid + ')'
    $task = $folder.RegisterTaskDefinition($name,$def,18,$account,$null,$logonType,$sddl)
    Verify-DeviceTask $task $name $verb $id $backend $false $true
    $task.Enabled = $true
    $task = $folder.GetTask($name)
    Verify-DeviceTask $task $name $verb $id $backend $true $true
}
function Set-ManagedLink([string]$p,[string]$icon,[string]$description) {
    if ((Test-Path -LiteralPath $p) -and !(Test-ManagedLink $p)) { throw "A different shortcut already exists at $p" }
    $parent = [IO.Path]::GetDirectoryName($p)
    if (!(Test-Path -LiteralPath $parent -PathType Container)) { throw "Shortcut directory not found: $parent" }
    $stage = Join-Path $parent ('Touchscreen-'+[Guid]::NewGuid().ToString('N')+'.tmp.lnk')
    $linkBackup = Join-Path $parent ('Touchscreen-'+[Guid]::NewGuid().ToString('N')+'.bak')
    try {
        $shell = New-Object -ComObject WScript.Shell
        $l = $shell.CreateShortcut($stage)
        $l.TargetPath = $exe
        $l.Arguments = ''
        $l.WorkingDirectory = $root
        $l.IconLocation = $icon + ',0'
        $l.Description = $description
        $l.Save()
        # Windows PowerShell 5.1 converts ordinary $null to an empty string
        # for a .NET string parameter. File.Replace requires actual null
        # (no backup) or a valid backup path, never an empty path.
        if (!(Test-Path -LiteralPath $stage -PathType Leaf)) { throw "Shortcut staging failed: $p" }
        Assert-Ordinary $stage
        if (Test-Path -LiteralPath $p) {
            Assert-Ordinary $p
            if (!(Test-ManagedLink $p)) { throw "Shortcut changed during setup: $p" }
            [IO.File]::Replace($stage,$p,$linkBackup,$false)
        } else { [IO.File]::Move($stage,$p) }
        $verified = $shell.CreateShortcut($p)
        if ($verified.TargetPath -ne $exe -or $verified.Arguments -or $verified.Description -cne $description -or ($verified.IconLocation -replace ',\s*0$', ',0') -ne ($icon + ',0')) {
            throw "Saved shortcut verification failed: $p"
        }
    } finally {
        if ((Test-Path -LiteralPath $linkBackup) -and !(Test-Path -LiteralPath $p)) { [IO.File]::Move($linkBackup,$p) }
        foreach ($q in @($stage,$linkBackup)) { if (Test-Path -LiteralPath $q) { Remove-Item -LiteralPath $q -Force } }
    }
}

function Register-Refresh {
    $refreshAction = New-ScheduledTaskAction -Execute $exe -Argument '/refresh' -WorkingDirectory $root
    $refreshPrincipal = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
    $refreshTrigger = New-ScheduledTaskTrigger -AtLogOn -User $identity.Name
    $refreshSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Seconds 30)
    Register-ScheduledTask -TaskName $refreshTask -TaskPath '\' -Action $refreshAction -Principal $refreshPrincipal -Trigger $refreshTrigger -Settings $refreshSettings -Description 'One ordinary-user shortcut refresh at sign-in. No device changes.' -Force | Out-Null
    $t = Get-ScheduledTask -TaskName $refreshTask -TaskPath '\'
    if (@($t.Actions).Count -ne 1 -or $t.Actions[0].Execute -ne $exe -or $t.Actions[0].Arguments -cne '/refresh' -or $t.Principal.RunLevel -ne 'Limited' -or $t.Principal.LogonType -ne 'Interactive' -or @($t.Triggers).Count -ne 1) { throw 'Sign-in refresh verification failed.' }
}
# Never restore an arbitrary prior elevated command or a user-writable backup.
function Get-TrustedPreviousTask([string]$name,[string]$verb,[string]$previous) {
    if (!(Get-ScheduledTask -TaskName $name -TaskPath '\' -ErrorAction SilentlyContinue)) { return 0 }
    $t = $folder.GetTask($name)
    $type = [int]$t.Definition.Principal.LogonType
    # Only recognize the exact existing native executable, or the previous
    # fixed Microsoft action. Never replay arbitrary task XML.
    if ($t.Definition.Actions.Count -eq 1 -and $t.Definition.Actions.Item(1).Path -eq $exe) {
        if ($type -ne 3) { throw 'Unexpected native task principal.' }
        Assert-Ordinary $exe
        $actualHash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
        if ($actualHash -notin @($hashes['TouchscreenToggle-x64.exe'],$hashes['TouchscreenToggle-arm64.exe'])) { throw 'Unrecognized native launcher. Remove the old installation first.' }
        $type = 13
    }
    Verify-DeviceTask $t $name $verb $previous $type $true $false
    return $type
}
function Save-Original([string]$path,[hashtable]$snapshot) {
    if (Test-Path -LiteralPath $path) {
        Assert-Ordinary $path
        if (!(Test-Path -LiteralPath $path -PathType Leaf)) { throw "Expected a file: $path" }
        if ((Get-Item -LiteralPath $path -Force).Length -gt 4194304) { throw "Unexpectedly large installation file: $path" }
        $snapshot[$path] = [IO.File]::ReadAllBytes($path)
    } else { $snapshot[$path] = $null }
}
function Restore-Original([string]$path,$bytes,[bool]$protect) {
    Assert-Ordinary $path
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
    if ($null -ne $bytes) {
        [IO.File]::WriteAllBytes($path,[byte[]]$bytes)
        if ($protect) { Protect-Asset $path }
        if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne [Convert]::ToBase64String([byte[]]$bytes)) { throw "Rollback verification failed: $path" }
    }
}
function Remove-AllTasks {
    $errors = @()
    foreach ($n in $allTasks) {
        try { Remove-TaskSafe $n } catch { $errors += $n + ': ' + $_.Exception.Message }
    }
    if ($errors.Count) { throw ('Task cleanup incomplete: '+($errors -join '; ')) }
}
function Assert-Owner {
    if (Test-Path -LiteralPath $ownerFile) {
        Assert-Ordinary $root; Assert-Ordinary $ownerFile
        if ([IO.File]::ReadAllText($ownerFile).Trim() -ne $sid) { throw 'This installation belongs to another Windows account. Run setup from that account.' }
    }
}
function Uninstall-Verified([string]$id) {
    $issues = New-Object 'System.Collections.Generic.List[string]'
    $deviceOK = !$id
    # Never remove the installed image or change hardware if task revocation failed.
    Remove-AllTasks
    try { Stop-LegacyF9 } catch { $issues.Add($_.Exception.Message) }
    # Even if device recovery fails, revoke tasks and clean the application. Keep
    # only a device identifier if needed for a later removal retry.
    if ($id) {
        try {
            $code = Read-Code $id
            if ($code -eq 22) {
                # Native fixed operation, same account already elevated by uninstall.
                # A failed prior recovery can leave only the identifier; retain a
                # signed Microsoft recovery route for that specific case.
                if (Test-Path -LiteralPath $exe -PathType Leaf) {
                    Assert-Ordinary $exe
                    $worker = Start-Process -FilePath $exe -ArgumentList '/enable-selected' -WorkingDirectory $system -Wait -PassThru
                    if ($worker.ExitCode -ne 0) { throw ('Native touchscreen recovery failed: ' + $worker.ExitCode) }
                } else {
                    Verify-PnPUtil
                    $worker = Start-Process -FilePath $pnputil -ArgumentList ('/enable-device "' + $id + '"') -WorkingDirectory $system -WindowStyle Hidden -Wait -PassThru
                    if ($worker.ExitCode -notin @(0,3010)) { throw ('Microsoft touchscreen recovery failed: ' + $worker.ExitCode) }
                }
                for ($i=0; $i -lt 100 -and (Read-Code $id) -ne 0; $i++) { Start-Sleep -Milliseconds 100 }
            }
            if ((Read-Code $id) -ne 0) { throw 'Windows did not confirm that the touchscreen is enabled. Reconnect it or enable it in Device Manager and rerun option 2.' }
            $deviceOK = $true
        } catch { $issues.Add('Touchscreen recovery: '+$_.Exception.Message+' Reconnect the selected screen or enable it in Device Manager, then retry option 2.') }
    }
    foreach ($p in ($variants | Select-Object -Unique)) {
        try { if (Test-ManagedLink $p) { Remove-Item -LiteralPath $p -Force; if (Test-Path -LiteralPath $p) { throw "Shortcut remains: $p" } } } catch { $issues.Add($_.Exception.Message) }
    }
    # Keep the identifier on failed hardware recovery; no executable is needed.
    foreach ($r in @($root,$oldRoot)) {
        try {
            $names = @('TouchscreenToggle.exe','TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico') + $legacyIcons
            if ($deviceOK -and !$issues.Count) { $names += @('device-id.txt','owner-sid.txt') }
            Remove-KnownAssets $r $names
        } catch { $issues.Add($_.Exception.Message) }
    }
    try { Remove-KnownAssets $legacyRoot @('TouchscreenF9.ps1','status.log') } catch { $issues.Add($_.Exception.Message) }
    try { $log = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'TouchscreenToggle-diagnostic.txt'; if (Test-Path -LiteralPath $log) { Assert-Ordinary $log; Remove-Item -LiteralPath $log -Force } } catch { $issues.Add($_.Exception.Message) }
    try {
        # Non-recursive deletion of this application's own per-user marker key.
        [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKey('Software\TouchscreenControl.PinState',$false)
    } catch { $issues.Add('Taskbar pin marker cleanup: '+$_.Exception.Message) }
    foreach ($n in $allTasks) { if (Get-ScheduledTask -TaskName $n -TaskPath '\' -ErrorAction SilentlyContinue) { $issues.Add("Task still present: $n") } }
    foreach ($r in @($root,$oldRoot,$legacyRoot)) {
        foreach ($n in (@('TouchscreenToggle.exe','TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico','TouchscreenF9.ps1','status.log') + $legacyIcons)) { if (Test-Path -LiteralPath (Join-Path $r $n)) { $issues.Add("File still present: $r\$n") } }
        if ($deviceOK) { foreach ($n in @('device-id.txt','owner-sid.txt')) { if (Test-Path -LiteralPath (Join-Path $r $n)) { $issues.Add("File still present: $r\$n") } } }
    }
    if ($issues.Count) { throw ('Removal incomplete. Retry option 2. '+($issues -join '; ')) }
    Write-Host 'Removed and verified. Unpin any remaining taskbar shortcut manually.' -ForegroundColor Green
}
$transaction = $false
$committed = $false
$assetsBefore = @{}
$linksBefore = @{}
$oldEnable = 0
$oldDisable = 0
$oldRefresh = $false
$previousId = $null
try {
    Assert-Owner
    $id = Select-Touchscreen ($choice -eq '2')
    if ($choice -eq '2') {
        Uninstall-Verified $id
        return
    }
    if ([int](Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' -Name CurrentBuildNumber).CurrentBuildNumber -lt 19041) { throw 'Windows 10 version 2004 or later is required.' }
    $arch = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
    $binary = switch ($arch) { 'AMD64' {'TouchscreenToggle-x64.exe'} 'ARM64' {'TouchscreenToggle-arm64.exe'} default { throw 'This build supports 64-bit Windows (x64 and ARM64).' } }
    Verify-PnPUtil
    $code = Read-Code $id
    if ($code -notin @(0,22)) { throw "Unexpected touchscreen problem code: $code. No device was changed." }
    foreach ($p in $links) { if ((Test-Path -LiteralPath $p) -and !(Test-ManagedLink $p)) { throw "A different shortcut already exists at $p" } }
    foreach ($f in @($binary,'TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico')) {
        $p = Join-Path $setupDir $f
        Assert-Ordinary $p
        if (!(Test-Path -LiteralPath $p -PathType Leaf) -or (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash -ne $hashes[$f]) { throw "Package integrity check failed: $f. Extract the complete ZIP." }
    }
    # Preflight and snapshot the trusted installation before any changes.
    $service = New-Object -ComObject 'Schedule.Service'
    $service.Connect()
    $folder = $service.GetFolder('\')
    if (Test-Path -LiteralPath $idFile) { Assert-Ordinary $root; Assert-Ordinary $idFile; $previousId = [IO.File]::ReadAllText($idFile).Trim(); [void](Read-Code $previousId) }
    $oldEnable = Get-TrustedPreviousTask $enableTask '/enable-device' $previousId
    $oldDisable = Get-TrustedPreviousTask $disableTask '/disable-device' $previousId
    $oldRefresh = $false
    if (Get-ScheduledTask -TaskName $refreshTask -TaskPath '\' -ErrorAction SilentlyContinue) {
        $t = Get-ScheduledTask -TaskName $refreshTask -TaskPath '\'
        $oldRefresh = (@($t.Actions).Count -eq 1 -and $t.Actions[0].Execute -eq $exe -and $t.Actions[0].Arguments -eq '/refresh' -and $t.Principal.RunLevel -eq 'Limited')
    }
    Protect-Root
    $permitted = @($assetNames) + @($legacyIcons) + @('Uninstall.exe')
    foreach ($item in (Get-ChildItem -LiteralPath $root -Force)) {
        if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.Name -notin $permitted) { throw ('Unexpected item in protected application directory: ' + $item.Name) }
    }
    foreach ($n in $assetNames) { Save-Original (Join-Path $root $n) $assetsBefore }
    foreach ($p in $links) { Save-Original $p $linksBefore }
    $transaction = $true
    # Revoke old unsafe launchers first; never recreate them in rollback.
    Stop-LegacyF9
    Remove-TaskSafe 'TouchscreenToggleOnce'
    Remove-TaskSafe 'TouchscreenToggleLiveTray'
    Remove-TaskSafe 'TouchscreenToggleInstallTest'
    Remove-TaskSafe $refreshTask
    Remove-TaskSafe $enableTask
    Remove-TaskSafe $disableTask
    Copy-VerifiedAsset $binary 'TouchscreenToggle.exe'
    foreach ($f in @('TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico')) { Copy-VerifiedAsset $f $f }
    $settingsFiles = @{}
    $settingsFiles[$idFile] = $id
    $settingsFiles[$ownerFile] = $sid
    foreach ($dest in $settingsFiles.Keys) {
        Assert-Ordinary $dest
        if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
        [IO.File]::WriteAllText($dest,[string]$settingsFiles[$dest],[Text.Encoding]::Unicode)
        Protect-Asset $dest
    }
    # Native read-only verification before granting the two on-demand tasks.
    $probe = Start-Process -FilePath $exe -ArgumentList '/verify-selected' -WorkingDirectory $system -Wait -PassThru
    if ($probe.ExitCode -ne 0) { throw ('Native read-only device verification failed: ' + $probe.ExitCode) }
    Register-DeviceTask $folder $service $enableTask '/enable-device' $id 13
    Register-DeviceTask $folder $service $disableTask '/disable-device' $id 13
    $code = Read-Code $id
    $stateIcon = Join-Path $root $(if ($code -eq 0) {'TouchOn-Compact-65d1bbc0436f.ico'} elseif ($code -eq 22) {'TouchOff-Compact-74939fbad652.ico'} else {'TouchUnknown-Compact-c3b312aa8a86.ico'})
    $description = $baseName
    # Keep the existing stable shortcut path. No desktop-wide refresh.
    foreach ($p in $links) { Set-ManagedLink $p $stateIcon $description }
    Register-Refresh
    if ((Get-TrustedPreviousTask $enableTask '/enable-device' $id) -ne 13 -or (Get-TrustedPreviousTask $disableTask '/disable-device' $id) -ne 13) { throw 'Required device task is missing after registration.' }
    foreach ($n in @('TouchscreenToggleOnce','TouchscreenToggleLiveTray','TouchscreenToggle','TouchscreenToggleInstallTest')) {
        if (Get-ScheduledTask -TaskName $n -TaskPath '\' -ErrorAction SilentlyContinue) { throw "Legacy task remains: $n" }
    }
    $committed = $true
    $transaction = $false
    try {
        # Retire only this application's obsolete pin bookkeeping after commit.
        [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKey('Software\TouchscreenControl.PinState',$false)
    } catch { Write-Warning 'Obsolete taskbar pin marker could not be removed.' }
    foreach ($p in ($variants | Select-Object -Unique)) {
        try { if ($p -notin $links -and (Test-ManagedLink $p)) { Remove-Item -LiteralPath $p -Force } } catch { Write-Warning ('Old shortcut cleanup incomplete: '+$p) }
    }
    Remove-Item -LiteralPath (Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'TouchscreenToggle-diagnostic.txt') -Force -ErrorAction SilentlyContinue
    try { Remove-KnownAssets $root $legacyIcons } catch { Write-Warning 'Some old icons could not be removed.' }
    try { Remove-KnownAssets $oldRoot (@('TouchscreenToggle.exe','device-id.txt','owner-sid.txt','TouchOn-Compact-65d1bbc0436f.ico','TouchOff-Compact-74939fbad652.ico','TouchUnknown-Compact-c3b312aa8a86.ico') + $legacyIcons) } catch { Write-Warning 'Some inactive old installation files could not be removed.' }
    try { Remove-KnownAssets $legacyRoot @('TouchscreenF9.ps1','status.log') } catch { Write-Warning 'Some inactive F9 files could not be removed.' }
    Write-Host 'Ready! Use the touchscreen shortcut on your desktop.' -ForegroundColor Green
    Write-Host 'The shortcut name and tooltip are fixed. The icon indicates the state. If Explorer shows an old tooltip or hides the shortcut after upgrading, refresh the desktop once (F5).'
    Write-Host 'Only signed Microsoft PnPUtil runs with elevated rights. No custom elevated worker or diagnostic log.'
    Write-Host 'No resident app, keyboard listener, or local compilation.'
} catch {
    $failure = $_
    if ($transaction -and !$committed) {
        Write-Warning 'Installation failed. Rolling back managed assets and safe tasks.'
        $rollbackOK = $true
        foreach ($n in @($enableTask,$disableTask,$refreshTask)) {
            try { Remove-TaskSafe $n } catch { $rollbackOK = $false; Write-Warning "Rollback task cleanup failed: $n" }
        }
        if ($rollbackOK) {
            foreach ($p in $assetsBefore.Keys) {
                try { Restore-Original $p $assetsBefore[$p] $true } catch { $rollbackOK = $false; Write-Warning $_.Exception.Message }
            }
        }
        foreach ($p in $linksBefore.Keys) {
            try { Restore-Original $p $linksBefore[$p] $false } catch { $rollbackOK = $false; Write-Warning $_.Exception.Message }
        }
        # Only reconstruct previously verified fixed Microsoft actions. Never restore
        # an arbitrary XML task or the old custom elevated worker.
        if ($rollbackOK) {
            try {
                if ($oldEnable) { Register-DeviceTask $folder $service $enableTask '/enable-device' $previousId $oldEnable }
                if ($oldDisable) { Register-DeviceTask $folder $service $disableTask '/disable-device' $previousId $oldDisable }
                if ($oldRefresh -and (Test-Path -LiteralPath $exe)) { Register-Refresh }
            } catch {
                $rollbackOK = $false
                foreach ($n in @($enableTask,$disableTask,$refreshTask)) { try { Remove-TaskSafe $n } catch { Write-Warning "Could not revoke $n" } }
                Write-Warning $_.Exception.Message
            }
        }
        if ($rollbackOK) {
            try { if ((Test-Path -LiteralPath $root -PathType Container) -and @(Get-ChildItem -LiteralPath $root -Force).Count -eq 0) { Remove-Item -LiteralPath $root -Force } } catch { Write-Warning 'An empty installation directory remains.' }
            Write-Host 'Rollback completed for managed files and recognized safe tasks. Legacy elevated workers were not restored.'
        }
        else { Write-Warning 'Rollback incomplete. Rerun setup or choose option 2.' }
    }
    Write-Host $failure.Exception.Message -ForegroundColor Red
    if ($failure.ScriptStackTrace) { Write-Host $failure.ScriptStackTrace }
    exit 1
}
