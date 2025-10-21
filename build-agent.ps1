# Build script to create koh-agent.exe binary for Windows
Set-Location agent
go build -o koh-agent.exe main.go
Write-Host "✅ Built koh-agent.exe binary successfully" -ForegroundColor Green