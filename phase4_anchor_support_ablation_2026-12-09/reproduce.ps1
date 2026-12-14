$ErrorActionPreference = 'Stop'
$env:PYTHONIOENCODING = 'utf-8'
$uvPath = Join-Path $env:USERPROFILE '.local\bin\uv.exe'
if (-not (Test-Path -LiteralPath $uvPath)) { throw 'uv.exe is required.' }
$req = Join-Path $PSScriptRoot '..\ct_artifact\requirements.txt'
foreach ($script in @('run_ablation.py', 'posthoc.py', 'make_figures.py')) {
    & $uvPath run --python 3.13 --with-requirements $req --with matplotlib==3.11.2 python (Join-Path $PSScriptRoot $script)
    if ($LASTEXITCODE -ne 0) { throw "$script failed; inspect the output." }
}
