$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
$cuda=Split-Path -Parent (Split-Path -Parent (Get-Command nvcc).Source)
g++ -O3 -march=native -DNDEBUG -DLIMIT_MS=5000 -fopenmp -std=c++17 bench.cpp "-I$cuda\include" "$cuda\lib\x64\cuda.lib" "$cuda\lib\x64\nvrtc.lib" -o bench.exe
if ($LASTEXITCODE){throw 'Compilation failed'}
