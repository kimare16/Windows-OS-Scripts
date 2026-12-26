# Parameters
$endpoint = "10.10.10.2"  # Endpoint of the remote data center (replace with actual IP or hostname)
$iperfPath = "C:\iperf\iperf3.exe"  # Path to iperf executable
$sourceFilePath = "\\DataCenter1\SharedFolder\testfile.txt"  # SMB path of the file to download
$destinationFilePath = "C:\Temp\testfile.txt"  # Local destination to store the file
$thresholdMbps = 50  # Bandwidth threshold in Mbps
$fileTransferThresholdSeconds = 10  # File transfer threshold in seconds
$testIntervalSeconds = 60  # Time interval between tests (60 seconds)
$logFilePath = "C:\Logs\bandwidth_file_transfer_log.txt"  # Path to the log file

# Function to measure bandwidth with iperf
function Measure-Bandwidth {
    param (
        [string]$Endpoint,
        [string]$IperfPath
    )
    
    # Run iperf command
    $iperfResult = & "$IperfPath" -c $Endpoint --format m -t 10 | Out-String
    
    # Parse the bandwidth result
    $bandwidth = ($iperfResult -match 'Mbits/sec\s+(\d+.\d+)' | Out-Null) ; [float]$matches[1]
    
    return $bandwidth
}

# Function to measure file transfer time
function Measure-FileTransfer {
    param (
        [string]$SourcePath,
        [string]$DestinationPath
    )

    # Start the timer
    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

    # Try to copy the file
    try {
        Copy-Item -Path $SourcePath -Destination $DestinationPath -Force
        $stopwatch.Stop()

        # Return the time it took to transfer the file (in seconds)
        return $stopwatch.Elapsed.TotalSeconds
    } catch {
        Write-Output "ERROR: Failed to transfer file. $_"
        return $null
    }
}

# Function to log results and check thresholds
function Monitor-Performance {
    param (
        [float]$Bandwidth,
        [float]$FileTransferTime,
        [string]$LogFilePath,
        [float]$BandwidthThreshold,
        [float]$FileTransferThreshold
    )
    
    # Get the current timestamp
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    
    # Log the results
    $logEntry = "$timestamp - Bandwidth: $Bandwidth Mbps - File Transfer Time: $FileTransferTime seconds"
    Add-Content -Path $LogFilePath -Value $logEntry

    # Check if the bandwidth falls below the threshold
    if ($Bandwidth -lt $BandwidthThreshold) {
        Write-Output "ALERT: Bandwidth dropped below threshold! Current: $Bandwidth Mbps"
        # Trigger alert (e.g., send an email)
    }

    # Check if file transfer time exceeds the threshold
    if ($FileTransferTime -gt $FileTransferThreshold) {
        Write-Output "ALERT: File transfer time exceeded threshold! Current: $FileTransferTime seconds"
        # Trigger alert (e.g., send an email)
    }
}

# Main loop to monitor both bandwidth and file transfer speed
while ($true) {
    # Measure bandwidth
    $bandwidth = Measure-Bandwidth -Endpoint $endpoint -IperfPath $iperfPath

    # Measure file transfer time
    $fileTransferTime = Measure-FileTransfer -SourcePath $sourceFilePath -DestinationPath $destinationFilePath

    # Log and check thresholds
    Monitor-Performance -Bandwidth $bandwidth -FileTransferTime $fileTransferTime `
        -LogFilePath $logFilePath -BandwidthThreshold $thresholdMbps `
        -FileTransferThreshold $fileTransferThresholdSeconds

    # Wait for the next test
    Start-Sleep -Seconds $testIntervalSeconds
}
