@echo off
rem Cube navigator for SolidCraft: double-click to install. Source: github.com/luwi8011/solidcraft-cube-navigator
rem Talks to the SolidCraft window on this computer only (its local control channel). Downloads nothing.
title Cube navigator for SolidCraft
set "CUBE_FILE=%~f0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText($env:CUBE_FILE); & ([scriptblock]::Create($t.Substring($t.LastIndexOf('#PS'+'1#')+5)))"
if errorlevel 1 (
  echo.
  pause
  exit /b 1
)
exit /b 0
#PS1#
$cube = @'
@@PROFILE@@
'@

$ErrorActionPreference = 'Stop'
$control = Join-Path $env:LOCALAPPDATA 'SolidCraft\control'
$manual = 'You can still install by hand: https://github.com/luwi8011/solidcraft-cube-navigator#install-by-hand'
Add-Type -AssemblyName System.Web.Extensions
$json = New-Object System.Web.Script.Serialization.JavaScriptSerializer
$json.MaxJsonLength = [int]::MaxValue
$json.RecursionLimit = 200
$script:link = $null
$script:id = 0

function Find-SolidCraft {
    foreach ($root in 'HKCU:', 'HKLM:') {
        $key = "$root\Software\Classes\solidcraft\shell\open\command"
        if ((Test-Path $key) -and (Get-ItemProperty $key).'(default)' -match '^"([^"]+)"' -and (Test-Path $Matches[1])) { return $Matches[1] }
    }
    foreach ($folder in $env:ProgramFiles, (Join-Path $env:LOCALAPPDATA 'Programs')) {
        $exe = Join-Path $folder 'SolidCraft\solidcraft.exe'
        if (Test-Path $exe) { return $exe }
    }
}

# The running window's port and token, as SolidCraft writes them for this user. False when none answers yet.
function Connect-SolidCraft {
    $portFile = Join-Path $control 'current.port'
    if (-not (Test-Path $portFile)) { return $false }
    $client = New-Object Net.Sockets.TcpClient
    try {
        $port = [int][IO.File]::ReadAllText($portFile).Trim()
        $token = [IO.File]::ReadAllText((Join-Path $control "$port.token")).Trim()
        $client.Connect('127.0.0.1', $port)
    } catch {
        $client.Close()
        return $false
    }
    $client.ReceiveTimeout = 60000
    $stream = $client.GetStream()
    $utf8 = New-Object Text.UTF8Encoding $false
    $script:link = @{
        Client = $client; Token = $token
        Reader = New-Object IO.StreamReader($stream, $utf8)
        Writer = New-Object IO.StreamWriter($stream, $utf8)
    }
    return $true
}

# Runs one SolidCraft command; $params is JSON text. Returns the reply's result.
function Invoke-SolidCraft([string]$command, [string]$params) {
    $script:id++
    $link.Writer.Write('{"id":' + $script:id + ',"method":"engine.execute","params":{"command":"' + $command + '","params":' + $params + '},"token":"' + $link.Token + '"}' + "`n")
    $link.Writer.Flush()
    while ($true) {
        $line = $link.Reader.ReadLine()
        if ($null -eq $line) { throw 'SolidCraft closed the connection.' }
        $reply = $json.DeserializeObject($line)
        if ($reply.ContainsKey('id') -and $reply['id'] -ne $script:id) { continue }
        if (-not $reply.ContainsKey('ok')) { continue }
        if (-not $reply['ok']) { throw "$command`: $($reply['error'])" }
        return $reply['result']
    }
}

try {
    $running = [bool](Get-Process solidcraft -ErrorAction SilentlyContinue)
    $wait = 15
    if (-not $running) {
        $wait = 120
        $exe = Find-SolidCraft
        if ($exe) {
            Write-Host 'Starting SolidCraft...'
            Start-Process $exe
        } else {
            Write-Host 'Open SolidCraft now. The install continues by itself.'
        }
    }
    $until = (Get-Date).AddSeconds($wait)
    while (-not (Connect-SolidCraft)) {
        if ((Get-Date) -gt $until) {
            throw 'SolidCraft did not answer. In Preferences > Assistant > Agents through MCP, turn on "Let AI agents connect", then run this again.'
        }
        Start-Sleep -Milliseconds 500
    }

    # The profile keeps every setting the user has now and changes only the navigator, so versions that
    # reset shortcuts and toolbars missing from a profile have nothing to reset.
    $temp = '{"name":"Cube navigator setup"}'
    $null = Invoke-SolidCraft 'settings.profile.save' $temp
    try {
        $mine = (Invoke-SolidCraft 'settings.profile.export' $temp)['profile']
    } finally {
        $null = Invoke-SolidCraft 'settings.profile.delete' $temp
    }
    $new = $json.DeserializeObject($cube)
    $mine['name'] = $new['name']
    foreach ($key in @($new['preferences'].Keys)) { $mine['preferences'][$key] = $new['preferences'][$key] }
    $mine['view_navigator'] = $new['view_navigator']
    $mine['view_gizmo'] = $new['view_gizmo']

    $name = '{"name":"Cube navigator"}'
    if ((Invoke-SolidCraft 'settings.profile.list' '{}')['profiles'] -contains 'Cube navigator') {
        $null = Invoke-SolidCraft 'settings.profile.delete' $name
    }
    $null = Invoke-SolidCraft 'settings.profile.import' ('{"profile":' + $json.Serialize($mine) + '}')
    $null = Invoke-SolidCraft 'settings.profile.apply' $name

    Write-Host 'Done. The cube is in the top-right corner of SolidCraft.' -ForegroundColor Green
    Start-Sleep -Seconds 3
    exit 0
} catch {
    Write-Host "Not installed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host $manual
    exit 1
} finally {
    if ($script:link) { $script:link.Client.Close() }
}
