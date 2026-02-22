import subprocess
import re

def get_boot_error_count():
    try:
        output = subprocess.check_output(["dmesg"], text=True)
        errors = re.findall(r'error', output, re.IGNORECASE)
        return len(errors)
    except:
        return 0

def get_disk_error_count():
    try:
        output = subprocess.check_output(["dmesg"], text=True)
        disk_errors = re.findall(r'(sd[a-z].*error|I/O error)', output, re.IGNORECASE)
        return len(disk_errors)
    except:
        return 0

def get_memory_info():
    mem_free_mb = 0
    swap_used_mb = 0

    try:
        with open("/proc/meminfo") as f:
            data = f.read()

        mem_free = re.search(r"MemAvailable:\s+(\d+)", data)
        swap_total = re.search(r"SwapTotal:\s+(\d+)", data)
        swap_free = re.search(r"SwapFree:\s+(\d+)", data)

        if mem_free:
            mem_free_mb = int(mem_free.group(1)) / 1024

        if swap_total and swap_free:
            swap_used_mb = (int(swap_total.group(1)) - int(swap_free.group(1))) / 1024

    except:
        pass

    return mem_free_mb, swap_used_mb

def get_raid_status():
    try:
        with open("/proc/mdstat") as f:
            data = f.read()
        if "degraded" in data.lower():
            return 1
        else:
            return 0
    except:
        return 0

def get_root_disk_count():
    try:
        output = subprocess.check_output(["lsblk", "-d", "-n"], text=True)
        disks = output.strip().split("\n")
        return len(disks)
    except:
        return 1

def collect_telemetry():
    return {
        "boot_error_count": get_boot_error_count(),
        "disk_error_count": get_disk_error_count(),
        "mem_free_mb": get_memory_info()[0],
        "swap_used_mb": get_memory_info()[1],
        "raid_degraded": get_raid_status(),
        "root_disk_count": get_root_disk_count()
    }

if __name__ == "__main__":
    telemetry = collect_telemetry()
    print("\nCollected Telemetry:\n")
    for key, value in telemetry.items():
        print(f"{key}: {value}")
