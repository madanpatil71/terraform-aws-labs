# Downloads the Sen1Floods11 hand-labelled chips and split files
# from the public Google Cloud Storage bucket (no login needed).
# Requires Google Cloud SDK (gsutil): https://cloud.google.com/sdk/docs/install
#
# Result layout:
#   data/sen1floods11/HandLabeled/{S1Hand,S2Hand,LabelHand}/*.tif
#   data/sen1floods11/splits/flood_{train,valid,test,bolivia}_data.csv

$ErrorActionPreference = "Stop"

# Resolve the target folder relative to this script, not the current directory
$root = Join-Path $PSScriptRoot "..\data\sen1floods11"
$bucket = "gs://sen1floods11/v1.1"

# Fail early with a clear message if gsutil is missing
if (-not (Get-Command gsutil -ErrorAction SilentlyContinue)) {
    Write-Error "gsutil not found. Install Google Cloud SDK first."
    exit 1
}

New-Item -ItemType Directory -Force -Path "$root\HandLabeled", "$root\splits" | Out-Null

# Image chips: SAR (S1), optical (S2) and hand labels
foreach ($dir in "S1Hand", "S2Hand", "LabelHand") {
    Write-Host "Downloading $dir ..."
    New-Item -ItemType Directory -Force -Path "$root\HandLabeled\$dir" | Out-Null
    gsutil -m rsync -r "$bucket/data/flood_events/HandLabeled/$dir" "$root\HandLabeled\$dir"
    if ($LASTEXITCODE -ne 0) { throw "Download failed for $dir (exit $LASTEXITCODE)" }
}

# Official train / valid / test / Bolivia (held-out country) splits
Write-Host "Downloading split files ..."
gsutil -m cp "$bucket/splits/flood_handlabeled/*.csv" "$root\splits\"
if ($LASTEXITCODE -ne 0) { throw "Split download failed (exit $LASTEXITCODE)" }

Write-Host "Done. Data is in $root"
