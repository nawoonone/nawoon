# Parse cloudflared log for trycloudflare URL and write skill URL
param(
  [string]$LogPath = "logs\tunnel.log",
  [string]$OutPath = "logs\tunnel_url.txt",
  [string]$SkillPath = "logs\kakao_skill_url.txt",
  [int]$WaitSec = 40
)
$ErrorActionPreference = "SilentlyContinue"
$url = $null
$deadline = (Get-Date).AddSeconds($WaitSec)
while ((Get-Date) -lt $deadline) {
  if (Test-Path $LogPath) {
    $text = Get-Content $LogPath -Raw -ErrorAction SilentlyContinue
    if ($text -match 'https://[a-zA-Z0-9-]+\.trycloudflare\.com') {
      $url = $Matches[0]
      break
    }
  }
  Start-Sleep -Seconds 1
}
if ($url) {
  $skill = "$url/kakao/skill"
  Set-Content -Path $OutPath -Value $url -Encoding UTF8
  Set-Content -Path $SkillPath -Value $skill -Encoding UTF8
  Write-Output $skill
  exit 0
}
Write-Output ""
exit 1
