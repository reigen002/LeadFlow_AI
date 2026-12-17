param([ValidateRange(1024,65535)][int]$Port = 8091)
$ErrorActionPreference = 'Stop'
$projectDir = Split-Path $PSScriptRoot
$cacheDir = Join-Path $projectDir '.tmp'
New-Item -ItemType Directory -Force $cacheDir | Out-Null

function Get-VerifiedAsset([string]$Url, [string]$Filename, [string]$Digest) {
    $destination = Join-Path $cacheDir $Filename
    if (!(Test-Path -LiteralPath $destination)) {
        $partial = "$destination.partial"
        & curl.exe --fail --location --retry 2 $Url --output $partial
        if ($LASTEXITCODE -ne 0) { throw "Download failed for $Filename" }
        if ((Get-FileHash -LiteralPath $partial).Hash -ne $Digest) { throw "Unexpected checksum for $Filename" }
        Move-Item -LiteralPath $partial -Destination $destination
    }
    if ((Get-FileHash -LiteralPath $destination).Hash -ne $Digest) { throw "Unexpected checksum for $Filename" }
    return $destination
}

$weights = Get-VerifiedAsset 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf?download=true' 'qwen.gguf' '6A1A2EB6D15622BF3C96857206351BA97E1AF16C30D7A74EE38970E434E9407E'
$archive = Get-VerifiedAsset 'https://github.com/ggml-org/llama.cpp/releases/download/b13415/llama-b13415-bin-win-cpu-x64.zip' 'cpu.zip' '88B4712F3C17CD609AA3DA6D4A6E64DBF5E6FEEB99FD37C801E082D7B1574BAB'
$runtimeDir = Join-Path $cacheDir 'cpu-b13415'
Expand-Archive -LiteralPath $archive -DestinationPath $runtimeDir -Force
& (Join-Path $runtimeDir 'llama-server.exe') -m $weights --alias leadflow-local -c 8192 --parallel 1 -t 6 --host 127.0.0.1 --port $Port
exit $LASTEXITCODE
