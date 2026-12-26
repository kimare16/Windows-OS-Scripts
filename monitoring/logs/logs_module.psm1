using namespace System.Security.Cryptography

# Generate TraceID once per module import
if (-not $Script:TraceID) {
    $rng = New-Object RNGCryptoServiceProvider
    $bytes = New-Object byte[] 16
    $rng.GetBytes($bytes)
    $Script:TraceID = [BitConverter]::ToString($bytes).Replace("-", "").ToLower()
}

function Write-Log {
    param (
        [Parameter(Mandatory = $true)]
        [ValidateSet("INFO", "WARNING", "ERROR", "DEBUG")]
        [string]$Level,

        [Parameter(Mandatory = $true)]
        [string]$Source,

        [Parameter(Mandatory = $true)]
        [string]$Action,

        [Parameter()]
        [string]$UserID,
		
        [Parameter()]
        [string]$Message = $null, 

        [Parameter()]
        [hashtable]$Metadata = @{},

        [Parameter()]
        [string]$Status
		
    )

    # Timestamp
    $Timestamp =(Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    $logTimestamp = Get-Date -Format 'HHmm_ddMMyyyy'

    # Auto-generate Span ID if not provided
    if (-not $SpanID) {
        $rng = New-Object RNGCryptoServiceProvider
        $bytes = New-Object byte[] 8
        $rng.GetBytes($bytes)
        $SpanID = [BitConverter]::ToString($bytes).Replace("-", "").ToLower()
    }

    # Log file setup
    $LogDir = "D:\ptp-automation\logs\"
    $runId = if ($env:GITHUB_RUN_ID) { $env:GITHUB_RUN_ID } else { $logTimestamp }
    $logFileName = "$Source-Logs_run-$runId.json"
    $LogFile = Join-Path -Path $LogDir -ChildPath $logFileName

    # Final structured log
    $LogEntry = [ordered]@{
        timestamp     = $Timestamp
        level         = $Level
        source        = $Source
        action        = $Action
        status        = $Status
        userid        = $UserID
        traceid       = $Script:TraceID
        spanid        = $SpanID
        message       = $Message
        metadata      = $Metadata
    }

    # One-liner JSON
    $LogJson = $LogEntry | ConvertTo-Json -Depth 10 -Compress

    # Ensure output dir
    if (-not (Test-Path -Path $LogDir)) {
        New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
    }

    # Write to file
    Add-Content -Path $LogFile -Value $LogJson
}

Export-ModuleMember -Function Write-Log
