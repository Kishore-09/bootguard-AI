import random
import pandas as pd

def generate_sample():
    boot_error_count = random.randint(0, 10)
    disk_error_count = random.randint(0, 15)
    mem_free_mb = random.uniform(200, 8000)
    swap_used_mb = random.uniform(0, 4000)
    raid_degraded = random.choice([0, 1])
    root_disk_count = random.randint(1, 4)

    # Simple rule-based labeling logic
    if (
        boot_error_count > 5 or
        disk_error_count > 7 or
        mem_free_mb < 800 or
        swap_used_mb > 2500 or
        raid_degraded == 1
    ):
        boot_failure = 1
    else:
        boot_failure = 0

    return [
        boot_error_count,
        disk_error_count,
        mem_free_mb,
        swap_used_mb,
        raid_degraded,
        root_disk_count,
        boot_failure
    ]

def generate_dataset(n=1000):
    data = [generate_sample() for _ in range(n)]
    columns = [
        "boot_error_count",
        "disk_error_count",
        "mem_free_mb",
        "swap_used_mb",
        "raid_degraded",
        "root_disk_count",
        "boot_failure"
    ]
    df = pd.DataFrame(data, columns=columns)
    return df

if __name__ == "__main__":
    df = generate_dataset(1000)
    df.to_csv("data/boot_training_data.csv", index=False)
    print("Dataset generated at data/boot_training_data.csv")
