$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPort = 8010
$BackendUrl = "http://127.0.0.1:$BackendPort"
$AppUrl = $BackendUrl
$ConfigPath = Join-Path $Root "config.json"
$PythonExe = Join-Path $Root "backend\.venv\Scripts\python.exe"
$FrontendDist = Join-Path $Root "frontend\dist\index.html"
$TempDir = Join-Path $Root "backend\temp"
$StdOutLog = Join-Path $TempDir "launcher-stdout.log"
$StdErrLog = Join-Path $TempDir "launcher-stderr.log"
$ManagedPidFile = Join-Path $TempDir "app-backend.pid"
$ChromeProfileDir = Join-Path $TempDir "chrome-app-profile-icon-refresh-v2"
$ComfyExeCandidates = @(
    "$env:LOCALAPPDATA\Programs\ComfyUI\ComfyUI.exe",
    "$env:ProgramFiles\ComfyUI\ComfyUI.exe",
    "$env:ProgramFiles(x86)\ComfyUI\ComfyUI.exe"
)
$BrowserCandidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles(x86)\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
    "$env:ProgramFiles(x86)\Microsoft\Edge\Application\msedge.exe"
)

Add-Type -AssemblyName System.Windows.Forms

function Show-Message([string]$message, [string]$title = "Image Tool") {
    [System.Windows.Forms.MessageBox]::Show($message, $title) | Out-Null
}

function Test-BackendReady {
    try {
        $response = Invoke-WebRequest -UseBasicParsing "$BackendUrl/api/system/health" -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
}

function Get-ComfyUrl {
    try {
        if (Test-Path $ConfigPath) {
            $config = Get-Content $ConfigPath -Raw | ConvertFrom-Json
            if ($config.comfyui_base_url) {
                return [string]$config.comfyui_base_url
            }
        }
    } catch {
    }
    return "http://127.0.0.1:8000"
}

function Test-ComfyReady([string]$url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing $url -TimeoutSec 3
        return $response.StatusCode -ge 200 -and $response.StatusCode -lt 500
    } catch {
        return $false
    }
}

function Test-PortListening {
    try {
        $connections = Get-NetTCPConnection -State Listen -LocalPort $BackendPort -ErrorAction Stop
        return @($connections).Count -gt 0
    } catch {
        return $false
    }
}

function Wait-BackendReady([int]$seconds) {
    for ($index = 0; $index -lt $seconds; $index++) {
        if (Test-BackendReady) {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Wait-ComfyReady([string]$url, [int]$seconds) {
    for ($index = 0; $index -lt $seconds; $index++) {
        if (Test-ComfyReady $url) {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Resolve-BrowserExe {
    foreach ($candidate in $BrowserCandidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return $null
}

function Get-ManagedBackendPid {
    if (-not (Test-Path $ManagedPidFile)) {
        return $null
    }
    try {
        $raw = (Get-Content $ManagedPidFile -Raw).Trim()
        if ([string]::IsNullOrWhiteSpace($raw)) {
            return $null
        }
        return [int]$raw
    } catch {
        return $null
    }
}

function Remove-ManagedBackendPid {
    if (Test-Path $ManagedPidFile) {
        Remove-Item $ManagedPidFile -Force -ErrorAction SilentlyContinue
    }
}

function Resolve-ComfyExe {
    foreach ($candidate in $ComfyExeCandidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return $null
}

function Stop-ManagedBackend {
    $pidValue = Get-ManagedBackendPid
    if ($null -eq $pidValue) {
        return
    }
    try {
        Stop-Process -Id $pidValue -Force -ErrorAction Stop
    } catch {
    }
    Remove-ManagedBackendPid
}

if (-not (Test-Path $PythonExe)) {
    Show-Message "未找到后端虚拟环境。请先按 README 初始化 backend\.venv。"
    exit 1
}

if (-not (Test-Path $FrontendDist)) {
    Show-Message "未找到前端构建产物。请先在 frontend 目录执行 npm run build。"
    exit 1
}

New-Item -ItemType Directory -Force -Path $TempDir | Out-Null
New-Item -ItemType Directory -Force -Path $ChromeProfileDir | Out-Null
$ComfyUrl = Get-ComfyUrl
$BrowserExe = Resolve-BrowserExe

if (-not $BrowserExe) {
    Show-Message "未检测到可用浏览器。请先安装 Chrome 或 Edge。"
    exit 1
}

$ComfyReady = Test-ComfyReady $ComfyUrl
if (-not $ComfyReady) {
    $ComfyExe = Resolve-ComfyExe
    if ($ComfyExe) {
        Start-Process -FilePath $ComfyExe | Out-Null
        $ComfyReady = Wait-ComfyReady $ComfyUrl 90
    }

    if (-not $ComfyReady) {
        Show-Message "无法连接 ComfyUI。已尝试自动启动，但在等待时间内仍未就绪。`n`n请先确认 ComfyUI 已启动，并检查 config.json 中的 comfyui_base_url 是否正确。`n`n当前 ComfyUI 地址：$ComfyUrl"
        exit 1
    }
}

$startedBackend = $false

if (Test-BackendReady) {
    $startedBackend = $false
} elseif (Test-PortListening) {
    if (-not (Wait-BackendReady 8)) {
        Show-Message "8010 端口已被占用，但本工具后端健康检查未通过。请先关闭占用该端口的进程后再重试。"
        exit 1
    }
    $startedBackend = $false
} else {
    Remove-ManagedBackendPid
    $backendProcess = Start-Process `
        -FilePath $PythonExe `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort", "--app-dir", "backend") `
        -WorkingDirectory $Root `
        -WindowStyle Hidden `
        -RedirectStandardOutput $StdOutLog `
        -RedirectStandardError $StdErrLog `
        -PassThru

    Set-Content -Path $ManagedPidFile -Value $backendProcess.Id -Encoding ascii
    $startedBackend = $true
}

if (-not (Wait-BackendReady 30)) {
    if ($startedBackend) {
        Stop-ManagedBackend
    }
    Show-Message "本工具后端启动超时。可以查看 backend\temp\launcher-stderr.log 获取详细错误。"
    exit 1
}

$browserProcess = Start-Process `
    -FilePath $BrowserExe `
    -ArgumentList @(
        "--app=""$AppUrl""",
        "--new-window",
        "--user-data-dir=""$ChromeProfileDir""",
        "--window-size=1440,960",
        "--disable-session-crashed-bubble",
        "--no-first-run"
    ) `
    -PassThru

try {
    Wait-Process -Id $browserProcess.Id
} catch {
}

if ($startedBackend) {
    Stop-ManagedBackend
}

exit 0
