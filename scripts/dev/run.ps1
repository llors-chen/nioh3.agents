param(
    [ValidateSet("setup","sync","serve","mcp","mcp-http","test","check","package")]
    [string]$Action = "serve",
    [ValidateSet("knowledge","retrieval","web","mcp","all")]
    [string]$Module = "all"
)
$ErrorActionPreference = "Stop"
$root = (Get-Item -LiteralPath (Join-Path $PSScriptRoot "../..")).FullName
Push-Location -LiteralPath $root
try {
    foreach ($name in @(".", ".cache", ".cache/temp", ".cache/uv", ".venv", "data", "dist")) {
        if ((Test-Path -LiteralPath $name) -and ((Get-Item -Force -LiteralPath $name).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing linked project paths"
        }
    }
    $env:UV_CACHE_DIR = "$root/.cache/uv"
    $env:UV_PYTHON_DOWNLOADS = "never"
    $env:PYTHONDONTWRITEBYTECODE = "1"
    $env:PYTHONUTF8 = "1"
    $env:RUFF_CACHE_DIR = "$root/.cache/ruff"
    $env:TEMP = "$root/.cache/temp"
    $env:TMP = $env:TEMP
    $env:TMPDIR = $env:TEMP
    New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
    function Invoke-ProjectTool {
        param([string]$Program, [string[]]$Options)
        & $Program @Options
        if ($LASTEXITCODE -ne 0) { throw "$Program failed ($LASTEXITCODE)" }
    }
    $bin = if ($IsLinux -or $IsMacOS) { ".venv/bin" } else { ".venv/Scripts" }
    $python = "$bin/python"
    if ($Action -eq "setup" -or !(Test-Path .venv/pyvenv.cfg)) {
        Invoke-ProjectTool uv @("sync","--locked","--native-tls")
    }
    switch ($Action) {
        "sync" { Invoke-ProjectTool $python @("-m","nioh.knowledge.collect") }
        "serve" { Invoke-ProjectTool $python @("-m","nioh.web.server") }
        "mcp" { Invoke-ProjectTool $python @("-m","nioh.mcp") }
        "mcp-http" { Invoke-ProjectTool $python @("-m","nioh.mcp","--http","--port","8740") }
        "test" {
            $target = if ($Module -eq "all") { "tests" } else { "tests/$Module" }
            Invoke-ProjectTool $python @("-m","pytest","-q",$target)
        }
        { $_ -in @("check","package") } {
            Invoke-ProjectTool "$bin/ruff" @("check","nioh","tests","scripts")
            Invoke-ProjectTool "$bin/ruff" @("format","--check","nioh","tests","scripts")
            Invoke-ProjectTool $python @("scripts/ci/docs.py")
            Invoke-ProjectTool $python @("-m","pytest","-q")
            if ($Action -eq "package") {
                Invoke-ProjectTool $python @("-m","scripts.ci.package")
            }
        }
    }
} finally {
    Pop-Location
}
