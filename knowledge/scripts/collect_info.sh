#!/bin/bash
# System Information Collection Script
# Collects detailed information about Linux and Windows systems

set -euo pipefail

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="${SCRIPT_DIR}/../collected_info"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="${OUTPUT_DIR}/collect_info_${TIMESTAMP}.log"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    local level=$1
    shift
    local message="$*"
    local color=""
    
    case $level in
        "INFO") color="${GREEN}" ;;
        "WARN") color="${YELLOW}" ;;
        "ERROR") color="${RED}" ;;
        "DEBUG") color="${BLUE}" ;;
    esac
    
    echo -e "${color}[$(date '+%Y-%m-%d %H:%M:%S')] [$level] $message${NC}" | tee -a "$LOG_FILE"
}

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Check if running on Linux or Windows (via WSL/Cygwin)
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        echo "linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        echo "macos"
    elif [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "cygwin" ]]; then
        echo "windows"
    else
        echo "unknown"
    fi
}

# Collect Linux system information
collect_linux_info() {
    local hostname=$(hostname)
    local output_file="${OUTPUT_DIR}/${hostname}_linux_info_${TIMESTAMP}.json"
    
    log "INFO" "Collecting Linux system information for $hostname"
    
    # Create JSON structure
    cat > "$output_file" << EOF
{
    "hostname": "$hostname",
    "timestamp": "$(date -Iseconds)",
    "os_type": "linux",
    "system_info": {
EOF
    
    # System information
    echo '"uname": "'$(uname -a)'"' >> "$output_file"
    echo '},' >> "$output_file"
    
    # Hardware information
    echo '"hardware": {' >> "$output_file"
    
    # CPU information
    if command -v lscpu >/dev/null 2>&1; then
        echo '"cpu":' >> "$output_file"
        lscpu -J | sed '1d;$d' | sed 's/"/\\"/g' | sed 's/^/"/' | sed 's/$/",/' >> "$output_file"
    fi
    
    # Memory information
    if [[ -f /proc/meminfo ]]; then
        echo '"memory": {' >> "$output_file"
        while read -r key value; do
            if [[ $key =~ MemTotal|MemFree|MemAvailable|SwapTotal|SwapFree ]]; then
                echo "\"$key\": \"$value\"," >> "$output_file"
            fi
        done < /proc/meminfo
        echo '},' >> "$output_file"
    fi
    
    # Disk information
    echo '"disk": [' >> "$output_file"
    df -h | grep -E '^/dev/' | while read -r fs size used avail percent mount; do
        echo '{"filesystem": "'$fs'", "size": "'$size'", "used": "'$used'", "available": "'$avail'", "percent": "'$percent'", "mount": "'$mount'"},' >> "$output_file"
    done
    echo '],' >> "$output_file"
    
    # Network interfaces
    echo '"network": [' >> "$output_file"
    ip addr show | grep -E '^[0-9]+:' | while read -r line; do
        interface=$(echo "$line" | cut -d: -f2 | tr -d ' ')
        if [[ -n "$interface" ]]; then
            ip_addr=$(ip addr show "$interface" | grep 'inet ' | awk '{print $2}' | head -1)
            echo '{"interface": "'$interface'", "ip_address": "'$ip_addr'"},' >> "$output_file"
        fi
    done
    echo '],' >> "$output_file"
    
    # Software information
    echo '"software": {' >> "$output_file"
    
    # OS information
    if [[ -f /etc/os-release ]]; then
        echo '"os_release": {' >> "$output_file"
        while IFS='=' read -r key value; do
            if [[ $key =~ ^[A-Z_]+$ ]]; then
                echo "\"$key\": \"${value//\"/\\\"}\"," >> "$output_file"
            fi
        done < /etc/os-release
        echo '},' >> "$output_file"
    fi
    
    # Installed packages
    if command -v dpkg >/dev/null 2>&1; then
        echo '"package_manager": "apt",' >> "$output_file"
        echo '"package_count": "'$(dpkg --get-selections | wc -l)'",' >> "$output_file"
    elif command -v rpm >/dev/null 2>&1; then
        echo '"package_manager": "rpm",' >> "$output_file"
        echo '"package_count": "'$(rpm -qa | wc -l)'",' >> "$output_file"
    fi
    
    # Services
    echo '"services": [' >> "$output_file"
    systemctl list-units --type=service --state=running | grep -E '^.service' | while read -r unit load active sub description; do
        if [[ $unit =~ \.service$ ]]; then
            service_name=$(echo "$unit" | awk '{print $1}')
            echo '{"name": "'$service_name'", "load": "'$load'", "active": "'$active'", "sub": "'$sub'", "description": "'$description'"},' >> "$output_file"
        fi
    done
    echo ']' >> "$output_file"
    
    # Close JSON structure
    echo '},' >> "$output_file"
    
    # Security information
    echo '"security": {' >> "$output_file"
    
    # Users
    echo '"users": [' >> "$output_file"
    cat /etc/passwd | cut -d: -f1 | while read -r user; do
        if [[ "$user" != "nobody" && "$user" != "root" ]]; then
            echo '"'$user'",' >> "$output_file"
        fi
    done
    echo '],' >> "$output_file"
    
    # SSH configuration
    if [[ -f /etc/ssh/sshd_config ]]; then
        echo '"ssh_config": {' >> "$output_file"
        while read -r key value; do
            if [[ $key =~ ^[A-Za-z] && ! $key =~ ^# ]]; then
                echo "\"$key\": \"$value\"," >> "$output_file"
            fi
        done < /etc/ssh/sshd_config
        echo '}' >> "$output_file"
    fi
    
    # Close security section
    echo '},' >> "$output_file"
    
    # Performance metrics
    echo '"performance": {' >> "$output_file"
    
    # Load average
    if [[ -f /proc/loadavg ]]; then
        load_avg=$(cat /proc/loadavg | cut -d' ' -f1-3)
        echo '"load_average": "'$load_avg'",' >> "$output_file"
    fi
    
    # Uptime
    if command -v uptime >/dev/null 2>&1; then
        uptime_info=$(uptime -p 2>/dev/null || uptime)
        echo '"uptime": "'$uptime_info'"' >> "$output_file"
    fi
    
    # Close performance section
    echo '}' >> "$output_file"
    
    # Close main JSON structure
    echo '}' >> "$output_file"
    
    log "INFO" "Linux system information saved to $output_file"
}

# Collect Windows system information (via PowerShell)
collect_windows_info() {
    local hostname=$(hostname)
    local output_file="${OUTPUT_DIR}/${hostname}_windows_info_${TIMESTAMP}.json"
    
    log "INFO" "Collecting Windows system information for $hostname"
    
    # Check if PowerShell is available
    if ! command -v powershell.exe >/dev/null 2>&1 && ! command -v pwsh >/dev/null 2>&1; then
        log "ERROR" "PowerShell not available for Windows information collection"
        return 1
    fi
    
    # Determine PowerShell command
    local ps_cmd="powershell.exe"
    if command -v pwsh >/dev/null 2>&1; then
        ps_cmd="pwsh"
    fi
    
    # Create PowerShell script
    local ps_script="$OUTPUT_DIR/collect_windows_info.ps1"
    cat > "$ps_script" << 'EOF'
# Windows System Information Collection Script
$hostname = $env:COMPUTERNAME
$timestamp = Get-Date -Format "yyyy-MM-ddTHH:mm:ss"

# Create JSON structure
$json = @{
    hostname = $hostname
    timestamp = $timestamp
    os_type = "windows"
    system_info = @{
        computer_system = Get-CimInstance -ClassName Win32_ComputerSystem | Select-Object -Property *
        operating_system = Get-CimInstance -ClassName Win32_OperatingSystem | Select-Object -Property *
        bios = Get-CimInstance -ClassName Win32_BIOS | Select-Object -Property *
    }
    hardware = @{
        processors = Get-CimInstance -ClassName Win32_Processor | Select-Object -Property *
        memory = Get-CimInstance -ClassName Win32_PhysicalMemory | Select-Object -Property *
        disks = Get-CimInstance -ClassName Win32_LogicalDisk | Select-Object -Property *
        network_adapters = Get-CimInstance -ClassName Win32_NetworkAdapter | Where-Object {$_.NetConnectionStatus -eq 2} | Select-Object -Property *
    }
    software = @{
        installed_programs = Get-CimInstance -ClassName Win32_Product | Select-Object -Property Name,Version,Vendor
        services = Get-CimInstance -ClassName Win32_Service | Select-Object -Property *
        processes = Get-CimInstance -ClassName Win32_Process | Select-Object -Property Name,ProcessId,PageFileUsage,WorkingSetSize
    }
    security = @{
        local_users = Get-CimInstance -ClassName Win32_UserAccount | Where-Object {$_.LocalAccount -eq $true} | Select-Object -Property Name,FullName,Disabled
        local_groups = Get-CimInstance -ClassName Win32_Group | Where-Object {$_.LocalAccount -eq $true} | Select-Object -Property Name,Description
        shares = Get-CimInstance -ClassName Win32_Share | Select-Object -Property Name,Path,Description
    }
    performance = @{
        cpu_usage = Get-Counter '\Processor(_Total)\% Processor Time' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty CounterSamples | Select-Object -Property CookedValue
        memory_usage = Get-Counter '\Memory\Available MBytes' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty CounterSamples | Select-Object -Property CookedValue
        disk_usage = Get-Counter '\LogicalDisk(_Total)\% Free Space' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty CounterSamples | Select-Object -Property CookedValue
    }
}

# Convert to JSON and output
$json | ConvertTo-Json -Depth 4
EOF
    
    # Execute PowerShell script
    log "INFO" "Executing PowerShell information collection script"
    "$ps_cmd" -ExecutionPolicy Bypass -File "$ps_script" | Out-File -FilePath "$output_file" -Encoding UTF8
    
    # Clean up PowerShell script
    rm -f "$ps_script"
    
    log "INFO" "Windows system information saved to $output_file"
}

# Collect network information
collect_network_info() {
    local hostname=$(hostname)
    local output_file="${OUTPUT_DIR}/${hostname}_network_info_${TIMESTAMP}.json"
    
    log "INFO" "Collecting network information for $hostname"
    
    cat > "$output_file" << EOF
{
    "hostname": "$hostname",
    "timestamp": "$(date -Iseconds)",
    "network_interfaces": [
EOF
    
    # Network interface information
    if command -v ip >/dev/null 2>&1; then
        # Linux with ip command
        ip addr show | grep -E '^[0-9]+:' | while read -r line; do
            interface=$(echo "$line" | cut -d: -f2 | tr -d ' ')
            if [[ -n "$interface" ]]; then
                ip_addr=$(ip addr show "$interface" | grep 'inet ' | awk '{print $2}' | head -1)
                mac_addr=$(ip link show "$interface" | grep 'link/ether' | awk '{print $2}')
                status=$(ip link show "$interface" | grep 'state' | awk '{print $9}' || echo "unknown")
                
                echo '{' >> "$output_file"
                echo '"interface": "'$interface'",' >> "$output_file"
                echo '"ip_address": "'$ip_addr'",' >> "$output_file"
                echo '"mac_address": "'$mac_addr'",' >> "$output_file"
                echo '"status": "'$status'"' >> "$output_file"
                echo '},' >> "$output_file"
            fi
        done
    elif command -v ifconfig >/dev/null 2>&1; then
        # Linux with ifconfig
        ifconfig | grep -E '^[a-zA-Z]' | while read -r line; do
            interface=$(echo "$line" | cut -d: -f1 | tr -d ' ')
            if [[ -n "$interface" ]]; then
                ip_addr=$(ifconfig "$interface" | grep 'inet ' | awk '{print $2}' | head -1)
                mac_addr=$(ifconfig "$interface" | grep 'ether' | awk '{print $2}' || echo "")
                status=$(ifconfig "$interface" | grep 'UP' && echo "up" || echo "down")
                
                echo '{' >> "$output_file"
                echo '"interface": "'$interface'",' >> "$output_file"
                echo '"ip_address": "'$ip_addr'",' >> "$output_file"
                echo '"mac_address": "'$mac_addr'",' >> "$output_file"
                echo '"status": "'$status'"' >> "$output_file"
                echo '},' >> "$output_file"
            fi
        done
    fi
    
    # Remove trailing comma and close array
    sed -i '$ s/,$//' "$output_file"
    echo '],' >> "$output_file"
    
    # Network routes
    echo '"routes": [' >> "$output_file"
    if command -v ip >/dev/null 2>&1; then
        ip route show | while read -r route; do
            echo '{"route": "'$route'"},' >> "$output_file"
        done
    fi
    sed -i '$ s/,$//' "$output_file"
    echo ']' >> "$output_file"
    
    # Close JSON
    echo '}' >> "$output_file"
    
    log "INFO" "Network information saved to $output_file"
}

# Generate summary report
generate_summary() {
    local summary_file="${OUTPUT_DIR}/collection_summary_${TIMESTAMP}.json"
    
    log "INFO" "Generating collection summary"
    
    # Count collected files
    local linux_files=$(find "$OUTPUT_DIR" -name "*_linux_info_*.json" 2>/dev/null | wc -l)
    local windows_files=$(find "$OUTPUT_DIR" -name "*_windows_info_*.json" 2>/dev/null | wc -l)
    local network_files=$(find "$OUTPUT_DIR" -name "*_network_info_*.json" 2>/dev/null | wc -l)
    local total_files=$((linux_files + windows_files + network_files))
    
    cat > "$summary_file" << EOF
{
    "collection_timestamp": "$(date -Iseconds)",
    "collection_summary": {
        "linux_hosts": $linux_files,
        "windows_hosts": $windows_files,
        "network_info_files": $network_files,
        "total_files": $total_files,
        "output_directory": "$OUTPUT_DIR"
    },
    "collected_files": [
EOF
    
    # List all collected files
    find "$OUTPUT_DIR" -name "*_info_${TIMESTAMP}.json" 2>/dev/null | while read -r file; do
        echo '"'$file'",' >> "$summary_file"
    done
    
    # Remove trailing comma and close JSON
    sed -i '$ s/,$//' "$summary_file"
    echo ']' >> "$summary_file"
    echo '}' >> "$summary_file"
    
    log "INFO" "Collection summary saved to $summary_file"
    log "INFO" "Collection completed: $total_files files collected"
}

# Main function
main() {
    log "INFO" "Starting system information collection"
    log "INFO" "Output directory: $OUTPUT_DIR"
    
    # Detect operating system
    local os_type=$(detect_os)
    log "INFO" "Detected OS type: $os_type"
    
    # Collect information based on OS type
    case $os_type in
        "linux")
            collect_linux_info
            collect_network_info
            ;;
        "windows")
            collect_windows_info
            collect_network_info
            ;;
        "macos")
            log "WARN" "macOS detected, using Linux collection method"
            collect_linux_info
            collect_network_info
            ;;
        *)
            log "ERROR" "Unsupported OS type: $os_type"
            exit 1
            ;;
    esac
    
    # Generate summary
    generate_summary
    
    log "INFO" "System information collection completed successfully"
    log "INFO" "All files saved in: $OUTPUT_DIR"
}

# Handle script arguments
case "${1:-}" in
    "linux")
        collect_linux_info
        collect_network_info
        generate_summary
        ;;
    "windows")
        collect_windows_info
        collect_network_info
        generate_summary
        ;;
    "network")
        collect_network_info
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [linux|windows|network|help]"
        echo "  linux   - Collect Linux system information"
        echo "  windows - Collect Windows system information"
        echo "  network - Collect network information only"
        echo "  help    - Show this help message"
        echo ""
        echo "If no argument is provided, the script will auto-detect the OS"
        exit 0
        ;;
    "")
        main
        ;;
    *)
        log "ERROR" "Unknown argument: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac
