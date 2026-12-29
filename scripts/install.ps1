# Windows PowerShell 5.1. Copy only the skill resources, never host settings.
param([string]$Project)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$source = Join-Path (Split-Path -Parent $PSScriptRoot) 'goblin'
$files = @(
    'SKILL.md', 'LICENSE', 'agents\openai.yaml', 'assets\compare.html',
    'references\coordination.md', 'references\exploration.md',
    'references\interface.md', 'references\preferences.md',
    'references\product.md', 'references\software.md', 'references\writing.md'
)

function Assert-PlainPath([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        $entry = Get-Item -LiteralPath $Path -Force
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "发现链接，已停止。请手动检查 $Path"
        }
    }
}

function Test-GoblinCopy([string]$Folder) {
    Assert-PlainPath $Folder
    if (!(Test-Path -LiteralPath $Folder)) { return $false }
    foreach ($name in $files) {
        $path = Join-Path $Folder $name
        Assert-PlainPath (Split-Path -Parent $path)
        Assert-PlainPath $path
        if (!(Test-Path -LiteralPath $path -PathType Leaf) -or
            (Get-FileHash -LiteralPath $path).Hash -ne $hashes[$name]) {
            throw "保留了现有的同名目录。请先比对并备份，再移出技能目录。位置为 $Folder"
        }
    }
    return $true
}

try {
    Assert-PlainPath $source
    $hashes = @{}
    foreach ($name in $files) {
        $file = Join-Path $source $name
        Assert-PlainPath (Split-Path -Parent $file)
        Assert-PlainPath $file
        $hashes[$name] = (Get-FileHash -LiteralPath $file).Hash
    }
    $version = (Select-String -LiteralPath (Join-Path $source 'SKILL.md') -Encoding UTF8 -Pattern '^  version: "([0-9.]+)"').Matches[0].Groups[1].Value
    Write-Host "Goblin $version"
    if ($PSBoundParameters.ContainsKey('Project')) {
        $root = Get-Item -LiteralPath $Project -Force
        if (!$root.PSIsContainer -or $root.PSProvider.Name -ne 'FileSystem') {
            throw '请把一个已有的项目文件夹拖到安装程序上。'
        }
        Assert-PlainPath $root.FullName
        $bases = @(Join-Path $root.FullName '.agents')
        Write-Host '仅安装到这个项目'
    } else {
        $profileDir = $env:USERPROFILE
        if (!$profileDir) { throw '未找到当前用户目录。' }
        $codex = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $profileDir '.codex' }
        $config = if ($env:XDG_CONFIG_HOME) { $env:XDG_CONFIG_HOME } else { Join-Path $profileDir '.config' }
        $shared = Join-Path $profileDir '.agents'
        if (Test-Path -LiteralPath (Join-Path $shared 'skills\goblin')) {
            $bases = @($shared)
        } else {
            $bases = @($codex, (Join-Path $config 'opencode'))
        }
        Write-Host '安装到当前用户的技能目录'
    }

    # Check all destinations before writing either copy.
    $pending = @()
    foreach ($base in ($bases | Select-Object -Unique)) {
        if ($base -notmatch '^(?:[a-zA-Z]:[\\/]|\\\\)') { throw "需要绝对路径 $base" }
        $parent = Join-Path $base 'skills'
        $dest = Join-Path $parent 'goblin'
        Assert-PlainPath $base
        Assert-PlainPath $parent
        if (Test-GoblinCopy $dest) {
            Write-Host "已安装，文件一致  $dest"
        } else {
            $pending += $dest
        }
    }
    foreach ($dest in $pending) {
        $parent = Split-Path -Parent $dest
        [void][IO.Directory]::CreateDirectory($parent)
        $stage = Join-Path (Split-Path -Parent $parent) ('goblin-install-' + [guid]::NewGuid().ToString('N'))
        [void](New-Item -Path $stage -ItemType Directory)
        foreach ($name in $files) {
            $path = Join-Path $stage $name
            [void][IO.Directory]::CreateDirectory((Split-Path -Parent $path))
            [IO.File]::Copy((Join-Path $source $name), $path, $false)
        }
        if (!(Test-GoblinCopy $stage)) { throw "安装校验失败 $stage" }
        [IO.Directory]::Move($stage, $dest)
        Write-Host "已安装并校验  $dest"
    }
    Write-Host ''
    Write-Host '完成。请在实际项目中重启 OpenCode 或 Codex，打开新会话。'
    Write-Host 'OpenCode 输入 / 选择 goblin。Codex 输入 $goblin 加上你的要求。'
} catch {
    [Console]::Error.WriteLine("安装未完成。$($_.Exception.Message)")
    exit 1
}
