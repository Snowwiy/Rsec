[CmdletBinding()]
param(
  [Parameter(Mandatory)][string]$GooseExe,
  [Parameter(Mandatory)][ValidateRange(1024,65535)][int]$Port,
  [Parameter(Mandatory)][ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$')][string]$Model,
  [Parameter(Mandatory)][ValidateLength(1,4000)][string]$Prompt,
  [switch]$PrivateContext
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$goose = Get-Item -LiteralPath $GooseExe
$python = Join-Path $root '.rsec-local/windows-venv/Scripts/python.exe'
if ($goose.PSIsContainer -or $goose.Extension -ine '.exe' -or !(Test-Path -LiteralPath $python -PathType Leaf)) {
  throw 'Select the existing Goose executable and isolated Rsec Python.'
}
$privateRoot = Join-Path $root '.rsec-local/knowledge'
if (!(Test-Path -LiteralPath (Join-Path $privateRoot 'index.sqlite3') -PathType Leaf)) {
  throw 'Prepare the local knowledge index first.'
}
$profile = Join-Path $privateRoot 'goose-profile'
if ((Test-Path -LiteralPath $profile) -and ((Get-Item -LiteralPath $profile -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
  throw 'The dedicated Goose profile must be a local directory.'
}
$hostUrl = "http://127.0.0.1:$Port"
$program = [Diagnostics.ProcessStartInfo]::new()
$program.FileName = $goose.FullName
$program.WorkingDirectory = $root
$program.UseShellExecute = $false
$program.Environment.Clear()
foreach ($name in 'SystemRoot','WINDIR','SystemDrive','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','PATH') {
  $value = [Environment]::GetEnvironmentVariable($name)
  if ($value) { $program.Environment[$name] = $value }
}
$localSettings = @{
  GOOSE_PATH_ROOT = $profile
  GOOSE_DISABLE_KEYRING = '1'
  GOOSE_DISABLE_SESSION_NAMING = '1'
  GOOSE_PROVIDER = 'openai'
  GOOSE_PROVIDER__TYPE = 'openai'
  GOOSE_PROVIDER__HOST = $hostUrl
  GOOSE_MODEL = $Model
  OPENAI_HOST = $hostUrl
  OPENAI_BASE_PATH = 'v1/chat/completions'
  OPENAI_API_KEY = 'rsec-local'
  GOOSE_PROVIDER__API_KEY = 'rsec-local'
  GOOSE_MODE = 'auto'
  GOOSE_MAX_TURNS = '4'
  GOOSE_MAX_TOKENS = '768'
  GOOSE_CONTEXT_LIMIT = '8192'
  CONTEXT_FILE_NAMES = '[]'
  NO_PROXY = '127.0.0.1'
  DO_NOT_TRACK = '1'
  PYTHONNOUSERSITE = '1'
  RSEC_LOCAL_MCP = '1'
  CUDA_VISIBLE_DEVICES = '-1'
  OMP_NUM_THREADS = '1'
}
foreach ($setting in $localSettings.GetEnumerator()) {
  $program.Environment[$setting.Key] = $setting.Value
}
$extension = '"' + ($python -replace '\\','/') + '" -m rsec.cli knowledge mcp'
if ($PrivateContext) { $extension += ' --private-context' }
foreach ($argument in @('run','--no-profile','--no-session','--provider','openai','--model',$Model,'--with-extension',$extension,'--text',$Prompt)) {
  $program.ArgumentList.Add($argument)
}
$worker = [Diagnostics.Process]::Start($program)
try {
  $worker.WaitForExit()
  exit $worker.ExitCode
} finally {
  $worker.Dispose()
}
