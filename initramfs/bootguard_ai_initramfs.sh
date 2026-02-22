#!/bin/sh
# BootGuard-AI initramfs early-boot risk scorer
# Writes results to kernel log: dmesg | grep BootGuard-AI

PREREQ=""

prereqs() { echo "$PREREQ"; }

case "$1" in
  prereqs) prereqs; exit 0 ;;
esac

# Fail-open: never block boot
KMSG="/dev/kmsg"

log_kmsg() {
  # Busybox echo may differ; keep it simple
  if [ -w "$KMSG" ]; then
    echo "$1" > "$KMSG"
  fi
}

# --- Collect features (best-effort) ---

# 1) boot_error_count: count "error" in dmesg
BOOT_ERR=0
if command -v dmesg >/dev/null 2>&1; then
  BOOT_ERR="$(dmesg 2>/dev/null | awk 'BEGIN{c=0} {line=tolower($0); if (index(line,"error")>0) c++} END{print c+0}')"
fi

# 2) disk_error_count: count common I/O error patterns
DISK_ERR=0
if command -v dmesg >/dev/null 2>&1; then
  DISK_ERR="$(dmesg 2>/dev/null | awk '
    BEGIN{c=0}
    {
      line=tolower($0)
      if (index(line,"i/o error")>0) c++
      else if (line ~ /sd[a-z].*error/) c++
    }
    END{print c+0}
  ')"
fi

# 3) mem_free_mb: MemAvailable from /proc/meminfo
MEM_FREE_MB=0
if [ -r /proc/meminfo ]; then
  MEM_FREE_MB="$(awk '/^MemAvailable:/ {printf "%.2f", $2/1024}' /proc/meminfo 2>/dev/null)"
fi

# 4) swap_used_mb: SwapTotal - SwapFree
SWAP_USED_MB=0
if [ -r /proc/meminfo ]; then
  SWAP_USED_MB="$(awk '
    /^SwapTotal:/ {t=$2}
    /^SwapFree:/  {f=$2}
    END{
      if (t=="" || f=="") {print 0}
      else {printf "%.2f", (t-f)/1024}
    }' /proc/meminfo 2>/dev/null)"
fi

# 5) raid_degraded: check /proc/mdstat for degraded hints
RAID_DEG=0
if [ -r /proc/mdstat ]; then
  if grep -qi "degraded" /proc/mdstat 2>/dev/null; then
    RAID_DEG=1
  else
    # Common mdadm indicator: missing member shows as [_U] or [U_]
    if grep -q "\[[_U][U_]\]" /proc/mdstat 2>/dev/null; then
      RAID_DEG=1
    fi
  fi
fi

# 6) root_disk_count: count physical block devices in /sys/block (exclude loop/ram/sr)
DISK_COUNT=0
if [ -d /sys/block ]; then
  DISK_COUNT="$(ls /sys/block 2>/dev/null | awk '
    BEGIN{c=0}
    {
      dev=$0
      if (dev ~ /^loop/) next
      if (dev ~ /^ram/) next
      if (dev ~ /^sr/) next
      c++
    }
    END{print c+0}
  ')"
fi

# --- Logistic regression inference (weights from your trained model) ---
# Schema order:
# [boot_error_count, disk_error_count, mem_free_mb, swap_used_mb, raid_degraded, root_disk_count]

BIAS="-4.73076906"
W1="0.541020881"
W2="0.395210624"
W3="0.0000376240798"
W4="0.00117582235"
W5="4.14566534"
W6="0.0940936810"

# Compute z, prob, risk using awk (sigmoid)
RESULT="$(awk -v b="$BIAS" \
  -v w1="$W1" -v w2="$W2" -v w3="$W3" -v w4="$W4" -v w5="$W5" -v w6="$W6" \
  -v x1="$BOOT_ERR" -v x2="$DISK_ERR" -v x3="$MEM_FREE_MB" -v x4="$SWAP_USED_MB" -v x5="$RAID_DEG" -v x6="$DISK_COUNT" \
  'BEGIN{
     z = b + (w1*x1) + (w2*x2) + (w3*x3) + (w4*x4) + (w5*x5) + (w6*x6);
     # Numerically stable sigmoid
     if (z >= 0) { e = exp(-z); p = 1/(1+e); }
     else        { e = exp(z);  p = e/(1+e); }
     risk = p * 100;
     printf "z=%.6f p=%.6f risk=%.2f", z, p, risk;
  }')"

# Log to kernel ring buffer
log_kmsg "[BootGuard-AI] BootErrors=$BOOT_ERR DiskErrors=$DISK_ERR MemFreeMB=$MEM_FREE_MB SwapUsedMB=$SWAP_USED_MB RAID=$RAID_DEG Disks=$DISK_COUNT $RESULT"

# Persist result for MOTD display (best-effort)

echo "$RESULT" > /boot/bootguard.last 2>/dev/null


exit 0
