param([string]$Graphs="../../hamilton-flow/spring-flow/irregular/exchange/tournament/fhcp")
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
$cuda=Split-Path -Parent (Split-Path -Parent (Get-Command nvcc).Source)
g++ -O3 -march=native -DNDEBUG -DLIMIT_MS=5000 -fopenmp -std=c++17 ../mechanism/trial.cpp "-I$cuda\include" "$cuda\lib\x64\cuda.lib" "$cuda\lib\x64\nvrtc.lib" -o trial.exe
if($LASTEXITCODE){throw "compile"}
python prepare.py $Graphs
if($LASTEXITCODE){throw "input"}
$env:OMP_WAIT_POLICY="PASSIVE"
Push-Location ../mechanism
try {
    ..\priority\trial.exe ../priority/pair.bin ../priority/paired ../priority/pair.jobs
    if($LASTEXITCODE){throw "trial"}
} finally { Pop-Location }
