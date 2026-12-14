$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'
$uvPath = Join-Path $env:USERPROFILE '.local\bin\uv.exe'
if (-not (Test-Path -LiteralPath $uvPath)) { throw 'uv.exe is required; install uv or use the pinned environment in run_manifest.json.' }
$experimentScript = Join-Path $PSScriptRoot 'run_experiment.py'
$analysisScript = Join-Path $PSScriptRoot 'analyze_results.py'
& $uvPath run --python 3.13 --with numpy==2.5.5 --with scipy==1.18.1 --with pillow --with matplotlib==3.11.2 python $experimentScript --prepare --run
if ($LASTEXITCODE -ne 0) { throw 'Experiment failed; inspect the output.' }
& $uvPath run --python 3.13 --with numpy==2.5.5 --with scipy==1.18.1 --with pillow --with matplotlib==3.11.2 python $analysisScript
if ($LASTEXITCODE -ne 0) { throw 'Analysis failed; inspect the output.' }
