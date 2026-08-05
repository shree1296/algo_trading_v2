$ErrorActionPreference = "SilentlyContinue"

$Output = "startup_shutdown_report.txt"

if (Test-Path $Output) {
    Remove-Item $Output
}

function Section($title)
{
    Add-Content $Output ""
    Add-Content $Output "============================================================"
    Add-Content $Output $title
    Add-Content $Output "============================================================"
    Add-Content $Output ""
}

function SearchPattern($title,$pattern)
{
    Section $title

    Get-ChildItem -Recurse -Filter *.py |
    Select-String -Pattern $pattern |
    Sort-Object Path,LineNumber |
    ForEach-Object{

        Add-Content $Output ""
        Add-Content $Output ("FILE : " + $_.Path)
        Add-Content $Output ("LINE : " + $_.LineNumber)
        Add-Content $Output $_.Line.Trim()

    }
}

Write-Host ""
Write-Host "Scanning project..."
Write-Host ""

#############################################################

SearchPattern "ENTRY POINTS (__main__)" '__name__\s*==\s*["'']__main__["'']'

SearchPattern "ASYNCIO.RUN" 'asyncio\.run\s*\('

SearchPattern "UVICORN.RUN" 'uvicorn\.run\s*\('

SearchPattern "FASTAPI APP" 'FastAPI\s*\('

SearchPattern "LIFECYCLE MANAGER CREATION" 'LifecycleManager\s*\('

SearchPattern "BOOTSTRAP CALLS" '\.bootstrap\s*\('

SearchPattern "INITIALIZE CALLS" '\.initialize\s*\('

SearchPattern "SHUTDOWN METHODS" 'shutdown\s*\('

SearchPattern "BEGIN_SHUTDOWN" 'begin_shutdown\s*\('

SearchPattern "KEYBOARD INTERRUPT" 'KeyboardInterrupt'

SearchPattern "SIGNAL HANDLERS" 'signal\.signal|add_signal_handler'

SearchPattern "EVENT BUS CREATION" 'EventBus\s*\('

SearchPattern "WEBSOCKET START" 'websocket|WebSocket'

SearchPattern "MARKET FEED START" 'start_market|market_feed|MarketFeed|Ticker|KiteTicker'

SearchPattern "RUN FOREVER" 'run_forever|serve_forever|while\s+True'

SearchPattern "UVICORN MAIN" 'uvicorn'

#############################################################

Section "TOP LEVEL MAIN FILES"

Get-ChildItem -Recurse *.py |
Where-Object {

    $_.FullName -notmatch "\\venv\\" -and
    $_.FullName -notmatch "\\site-packages\\"

} |
Sort-Object Length -Descending |
Select-Object FullName,Length |
Format-Table -AutoSize |
Out-String |
Add-Content $Output

#############################################################

Write-Host ""
Write-Host "Done."
Write-Host ""
Write-Host "Report saved to:"
Write-Host ""
Write-Host $Output
Write-Host ""