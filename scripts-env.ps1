$ClimateShieldRoot = $PSScriptRoot
$ClimateShieldLocal = Join-Path $ClimateShieldRoot '.local'
New-Item -ItemType Directory -Path "$ClimateShieldLocal/tmp","$ClimateShieldLocal/pip-cache" -Force | Out-Null
$env:TEMP = Join-Path $ClimateShieldLocal 'tmp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path $ClimateShieldLocal 'pip-cache'
$env:PYTHONPATH = Join-Path $ClimateShieldRoot 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
