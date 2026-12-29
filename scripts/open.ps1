# Launch OpenCode with a single process-scoped, additional skill path.
param([string]$Project)
$ErrorActionPreference = 'Stop'
try {
    $root = Split-Path -Parent $PSScriptRoot
    $skill = Join-Path $root 'goblin'
    $entry = Join-Path $skill 'SKILL.md'
    if (!(Test-Path -LiteralPath $entry -PathType Leaf)) {
        throw '找不到完整的 goblin 目录。请先解压，保留原目录结构。'
    }
    if (![string]::IsNullOrWhiteSpace($env:OPENCODE_CONFIG_CONTENT)) {
        throw "当前环境已有 OPENCODE_CONFIG_CONTENT，本次未覆盖。可以直接让助手读取 $entry"
    }
    $cli = Get-Command -Name opencode -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (!$cli) { throw "没有找到 OpenCode 命令。也可以让能读文件的助手直接读取 $entry" }
    if (!$PSBoundParameters.ContainsKey('Project')) {
        Add-Type -AssemblyName System.Windows.Forms
        $picker = New-Object System.Windows.Forms.FolderBrowserDialog
        try {
            $picker.Description = '选择要用 Goblin 的项目。只在本次打开的 OpenCode 中添加技能。'
            $picker.ShowNewFolderButton = $false
            if ($picker.ShowDialog() -ne [Windows.Forms.DialogResult]::OK) { exit 0 }
            $Project = $picker.SelectedPath
        } finally {
            $picker.Dispose()
        }
    }
    $folder = Get-Item -LiteralPath $Project -Force
    if (!$folder.PSIsContainer -or $folder.PSProvider.Name -ne 'FileSystem') {
        throw '请提供一个已有的项目文件夹。'
    }
    $config = @{skills = @{paths = @($skill)}} | ConvertTo-Json -Depth 4 -Compress
    $previous = $env:OPENCODE_CONFIG_CONTENT
    Push-Location -LiteralPath $folder.FullName
    try {
        $env:OPENCODE_CONFIG_CONTENT = $config
        Write-Host '本次 OpenCode 可以输入 / 选择 goblin。关闭后临时路径失效。'
        & $cli.Source
        $result = $LASTEXITCODE
    } finally {
        $env:OPENCODE_CONFIG_CONTENT = $previous
        Pop-Location
    }
    exit $result
} catch {
    [Console]::Error.WriteLine("未启动 OpenCode。$($_.Exception.Message)")
    exit 1
}
