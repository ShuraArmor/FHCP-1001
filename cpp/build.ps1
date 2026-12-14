# Build the CUDA driver / NVRTC host program. Kernels are loaded at runtime.
$ErrorActionPreference = "Stop"
$cuda = Split-Path -Parent (Split-Path -Parent (Get-Command nvcc).Source)
$build = Join-Path $PSScriptRoot "build"
New-Item -ItemType Directory -Force -Path $build | Out-Null
g++ -O3 -march=native -DNDEBUG -DLIMIT_MS=5000 -fopenmp -std=c++17 -Wall -Wextra `
    "$PSScriptRoot/src/complete.cpp" "-I$cuda/include" `
    "$cuda/lib/x64/cuda.lib" "$cuda/lib/x64/nvrtc.lib" -o "$build/complete.exe"
if ($LASTEXITCODE) { throw "C++ compilation failed" }
