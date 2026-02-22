import time
import os
import math
import signal
from telemetry_collector import collect_telemetry

LOG_FILE = "logs/bootguard.log"
RISK_THRESHOLD = 0.70  # 70%

# Logistic Regression parameters extracted from trained model
BIAS = -4.73076906
WEIGHTS = [
    0.541020881,      # boot_error_count
    0.395210624,      # disk_error_count
    0.0000376240798,  # mem_free_mb
    0.00117582235,    # swap_used_mb
    4.14566534,       # raid_degraded
    0.0940936810      # root_disk_count
]

FEATURE_ORDER = [
    "boot_error_count",
    "disk_error_count",
    "mem_free_mb",
    "swap_used_mb",
    "raid_degraded",
    "root_disk_count"
]


def timeout_handler(signum, frame):
    raise TimeoutError("BootGuard-AI timed out")


def sigmoid(z: float) -> float:
    # Numerically safe sigmoid
    if z >= 0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    else:
        ez = math.exp(z)
        return ez / (1.0 + ez)


def predict_probability(features_list):
    # features_list must match FEATURE_ORDER and WEIGHTS order
    z = BIAS
    for w, x in zip(WEIGHTS, features_list):
        z += w * float(x)
    return sigmoid(z)


def main():
    start_time = time.time()

    # Safety: max 2 seconds execution
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(2)

    try:
        telemetry = collect_telemetry()
       # telemetry["boot_error_count"] = 10  #simulation test
       # telemetry["disk_error_count"] = 12
        #telemetry["mem_free_mb"] = 500
        #telemetry["raid_degraded"] = 1

        features = [telemetry[k] for k in FEATURE_ORDER]
        probability = predict_probability(features)
        risk_score = probability * 100

        log_entry = (
            f"BootGuard-AI | "
            f"BootErrors={telemetry['boot_error_count']} | "
            f"DiskErrors={telemetry['disk_error_count']} | "
            f"MemFreeMB={telemetry['mem_free_mb']:.2f} | "
            f"SwapUsedMB={telemetry['swap_used_mb']:.2f} | "
            f"RAID={telemetry['raid_degraded']} | "
            f"Disks={telemetry['root_disk_count']} | "
            f"RiskScore={risk_score:.2f}%\n"
        )

        print("\n=== BootGuard-AI Risk Assessment ===")
        print(log_entry.strip())

        if probability >= RISK_THRESHOLD:
            print("⚠️  High Boot Instability Risk Detected")
        else:
            print("✅ Boot Stability Within Normal Range")

        os.makedirs("logs", exist_ok=True)
        with open(LOG_FILE, "a") as f:
            f.write(log_entry)

        execution_time = time.time() - start_time
        print(f"Execution Time: {execution_time:.4f} seconds")

        signal.alarm(0)

    except Exception as e:
        print("BootGuard-AI encountered an error:", e)


if __name__ == "__main__":
    main()
