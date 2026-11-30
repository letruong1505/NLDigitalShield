# Dang ban cap nhat app phu huynh len Cloudflare R2 (bucket nam-linh-updates).
# Chay tren may cua ban, da dang nhap wrangler (npx wrangler login).
# Vi du:
#   .\publish_update.ps1 -Apk ".\out\NamLinhShield-Phuhuynh-0.5.1.apk" -VersionName "0.5.1" -VersionCode 11
param(
    [Parameter(Mandatory = $true)][string]$Apk,
    [Parameter(Mandatory = $true)][string]$VersionName,
    [Parameter(Mandatory = $true)][int]$VersionCode
)
$ErrorActionPreference = "Stop"
$bucket = "nam-linh-updates"
$prefix = "digitalshield-android"
$pub = "https://pub-ccfe83f2b7834443814836e1985185b3.r2.dev/$prefix"
$name = Split-Path $Apk -Leaf
$sha = (Get-FileHash $Apk -Algorithm SHA256).Hash.ToLower()
$json = @{ versionCode = $VersionCode; versionName = $VersionName; apk = "$pub/$name"; sha256 = $sha } | ConvertTo-Json -Compress
$tmp = Join-Path $env:TEMP "latest.json"
[IO.File]::WriteAllText($tmp, $json, (New-Object Text.UTF8Encoding $false))
npx wrangler r2 object put "$bucket/$prefix/$name" --file $Apk --remote
npx wrangler r2 object put "$bucket/$prefix/latest.json" --file $tmp --remote --content-type application/json
Write-Host "Da dang: $pub/latest.json"
