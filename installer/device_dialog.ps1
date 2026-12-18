$ErrorActionPreference = 'Stop'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
[Windows.Forms.Application]::SetCompatibleTextRenderingDefault($false)
$script:guiIcon = $null
function New-SetupForm([string]$title,[int]$height,[int]$width=560) {
    $f = New-Object Windows.Forms.Form
    $f.Text = $title
    $f.ClientSize = New-Object Drawing.Size($width,$height)
    $f.FormBorderStyle = 'FixedDialog'
    $f.StartPosition = 'CenterScreen'
    $f.MaximizeBox = $false; $f.MinimizeBox = $false
    $f.AutoScaleMode = 'Dpi'
    $f.Font = New-Object Drawing.Font('Segoe UI',10)
    if ($script:guiIcon) { $f.Icon = $script:guiIcon }
    return $f
}
function New-SetupLabel($parent,[string]$text,[int]$x,[int]$y,[int]$w,[int]$h,[bool]$heading=$false) {
    $l = New-Object Windows.Forms.Label
    $l.Text = $text
    $l.Location = New-Object Drawing.Point($x,$y)
    $l.Size = New-Object Drawing.Size($w,$h)
    $l.RightToLeft = 'Yes'; $l.TextAlign = 'MiddleRight'
    if ($heading) { $l.Font = New-Object Drawing.Font('Segoe UI',15,[Drawing.FontStyle]::Bold) }
    $parent.Controls.Add($l)
    return $l
}
function New-SetupButton($f,[string]$text,[int]$x,[int]$y,[string]$result) {
    $b = New-Object Windows.Forms.Button
    $b.Text = $text
    $b.Location = New-Object Drawing.Point($x,$y)
    $b.Size = New-Object Drawing.Size(108,32)
    $b.DialogResult = $result
    $f.Controls.Add($b)
    return $b
}
function Select-DeviceInDialog($devices) {
    $f = New-SetupForm 'בחירת מסך מגע' 306 540
    try {
        [void](New-SetupLabel $f 'בחר את מסך המגע שברצונך לנהל:' 20 10 500 40 $true)
        $list = New-Object Windows.Forms.ListBox
        $list.Location = New-Object Drawing.Point(20,58); $list.Size = New-Object Drawing.Size(500,185)
        $list.HorizontalScrollbar = $true
        foreach ($d in $devices) { [void]$list.Items.Add(('{0} [{1}]' -f $d.FriendlyName,$d.InstanceId)) }
        $f.Controls.Add($list)
        $ok = New-SetupButton $f 'בחר' 20 254 'OK'; $cancel = New-SetupButton $f 'ביטול' 142 254 'Cancel'
        $f.AcceptButton = $ok; $f.CancelButton = $cancel
        if ($f.ShowDialog() -ne [Windows.Forms.DialogResult]::OK -or $list.SelectedIndex -lt 0) { throw 'No touchscreen was selected. No device was changed.' }
        return $devices[$list.SelectedIndex].InstanceId
    } finally { $f.Dispose() }
}
