$ErrorActionPreference = "Stop"

$ngrokPath = "c:\Users\wrccrq\Documents\trae_projects\kindy\haiyang\ngrok.exe"
$port = 8000
$urlFile = "c:\Users\wrccrq\Documents\trae_projects\kindy\haiyang\ngrok_url.txt"

Write-Host "[*] 正在启动ngrok (端口 $port)..." -ForegroundColor Cyan

$process = Start-Process -FilePath $ngrokPath -ArgumentList "http", $port -WindowStyle Hidden -PassThru

$maxWait = 30
$startTime = Get-Date
$publicUrl = $null

while ((Get-Date) - $startTime -lt (New-TimeSpan -Seconds $maxWait)) {
    try {
        $response = Invoke-RestMethod -Uri "http://127.0.0.1:4040/api/tunnels" -UseBasicParsing -TimeoutSec 3
        $tunnels = $response.tunnels
        
        $httpsTunnel = $tunnels | Where-Object { $_.public_url -like "https://*" } | Select-Object -First 1
        if ($httpsTunnel) {
            $publicUrl = $httpsTunnel.public_url
            break
        }
        
        $httpTunnel = $tunnels | Where-Object { $_.public_url -like "http://*" } | Select-Object -First 1
        if ($httpTunnel) {
            $publicUrl = $httpTunnel.public_url
            break
        }
    }
    catch {
        Start-Sleep -Seconds 2
    }
}

if ($publicUrl) {
    $publicUrl | Out-File -FilePath $urlFile -Encoding utf8
    
    Write-Host ""
    Write-Host "=" * 60 -ForegroundColor Green
    Write-Host "  ngrok 启动成功！" -ForegroundColor Green
    Write-Host "=" * 60 -ForegroundColor Green
    Write-Host ""
    Write-Host "  🌐 公网访问链接: " -NoNewline
    Write-Host $publicUrl -ForegroundColor Yellow
    Write-Host "  📍 本地地址: http://localhost:$port" -ForegroundColor White
    Write-Host "  📄 URL已保存到: $urlFile" -ForegroundColor White
    Write-Host ""
    Write-Host "  ngrok进程ID: $($process.Id)" -ForegroundColor Gray
    Write-Host ""
    Write-Host "=" * 60 -ForegroundColor Green
    Write-Host ""
    Write-Host "提示: 保持此窗口运行，ngrok将持续提供服务" -ForegroundColor Cyan
    Write-Host ""
    
    while ($true) {
        Start-Sleep -Seconds 60
        if (-not $process.HasExited) {
            Write-Host "[$(Get-Date -Format 'HH:mm:ss')] ngrok运行正常 (PID: $($process.Id))" -ForegroundColor Gray
        }
        else {
            Write-Host "ngrok进程已退出！" -ForegroundColor Red
            break
        }
    }
}
else {
    Write-Host ""
    Write-Host "❌ 启动ngrok失败！" -ForegroundColor Red
    Write-Host ""
    Write-Host "可能的原因:" -ForegroundColor Yellow
    Write-Host "  1. ngrok未配置auth token" -ForegroundColor White
    Write-Host "  2. 网络连接问题" -ForegroundColor White
    Write-Host "  3. 4040端口被占用" -ForegroundColor White
    Write-Host ""
    
    if (-not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
    }
    
    exit 1
}
