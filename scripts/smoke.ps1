$ErrorActionPreference = "Stop"

$health = Invoke-RestMethod -Uri "http://localhost:8015/health" -Method Get
if ($health.status -ne "ok") {
    throw "Health check failed"
}

Invoke-RestMethod `
    -Uri "http://localhost:8015/observe/test-event" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"test_name":"SmokeTest","step_name":"observer smoke"}' | Out-Null

Write-Output "Smoke OK"
