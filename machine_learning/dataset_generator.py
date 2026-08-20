import os
import pandas as pd
import numpy as np

def generate_telemetry_dataset(output_path: str, num_samples: int = 10000):
    """
    Generates a realistic synthetic telemetry dataset representing normal operations 
    and memory leak failure states.
    """
    np.random.seed(42)
    
    # Features definition
    # 1. heap_memory_growth_rate (MB/s) - normal is low, leak is high
    # 2. gc_frequency_deviation (Hz) - normal is low, leak is high (GC thrashing)
    # 3. active_thread_count_overflow (count) - normal is low, leak has thread accumulation
    # 4. memory_swap_usage (%) - normal is near 0%, leak starts using swap space
    # 5. cpu_usage (%) - normal is variable, leak has sustained high CPU due to GC thrashing
    # 6. disk_write_latency (ms) - baseline metric, generally independent of memory leak
    
    # We will generate 85% normal samples and 15% leak anomaly samples
    num_anomalies = int(num_samples * 0.15)
    num_normals = num_samples - num_anomalies
    
    # --- Generate Normal Data ---
    normal_growth = np.random.normal(loc=12.4, scale=3.0, size=num_normals)  # ~12.4 MB/s
    normal_gc_dev = np.random.normal(loc=0.3, scale=0.1, size=num_normals)   # ~0.3 Hz
    normal_threads = np.random.normal(loc=1200, scale=150, size=num_normals)  # ~1200 threads
    normal_swap = np.random.normal(loc=0.1, scale=0.05, size=num_normals)     # ~0.1%
    normal_cpu = np.random.normal(loc=35.0, scale=10.0, size=num_normals)     # ~35%
    normal_disk = np.random.normal(loc=2.5, scale=0.8, size=num_normals)      # ~2.5 ms
    
    # Ensure physical boundaries (positive values)
    normal_growth = np.clip(normal_growth, 0.5, None)
    normal_gc_dev = np.clip(normal_gc_dev, 0.01, None)
    normal_threads = np.clip(normal_threads, 100, None)
    normal_swap = np.clip(normal_swap, 0.0, 100.0)
    normal_cpu = np.clip(normal_cpu, 1.0, 100.0)
    normal_disk = np.clip(normal_disk, 0.1, None)
    
    # --- Generate Anomaly Data (Memory Leaks / Impending Failures) ---
    anomaly_growth = np.random.normal(loc=88.4, scale=15.0, size=num_anomalies)  # ~88.4 MB/s
    anomaly_gc_dev = np.random.normal(loc=12.4, scale=2.5, size=num_anomalies)   # ~12.4 Hz
    anomaly_threads = np.random.normal(loc=8402, scale=1200, size=num_anomalies) # ~8402 threads
    anomaly_swap = np.random.normal(loc=2.4, scale=0.8, size=num_anomalies)      # ~2.4%
    anomaly_cpu = np.random.normal(loc=82.0, scale=8.0, size=num_anomalies)      # ~82%
    anomaly_disk = np.random.normal(loc=5.8, scale=2.0, size=num_anomalies)      # ~5.8 ms
    
    anomaly_growth = np.clip(anomaly_growth, 40.0, None)
    anomaly_gc_dev = np.clip(anomaly_gc_dev, 5.0, None)
    anomaly_threads = np.clip(anomaly_threads, 3000, None)
    anomaly_swap = np.clip(anomaly_swap, 0.5, 100.0)
    anomaly_cpu = np.clip(anomaly_cpu, 50.0, 100.0)
    anomaly_disk = np.clip(anomaly_disk, 0.1, None)
    
    # Combine features
    growth = np.concatenate([normal_growth, anomaly_growth])
    gc_dev = np.concatenate([normal_gc_dev, anomaly_gc_dev])
    threads = np.concatenate([normal_threads, anomaly_threads])
    swap = np.concatenate([normal_swap, anomaly_swap])
    cpu = np.concatenate([normal_cpu, anomaly_cpu])
    disk = np.concatenate([normal_disk, anomaly_disk])
    
    # Target label: 0 for normal, 1 for anomaly (failure imminent)
    labels = np.concatenate([np.zeros(num_normals), np.ones(num_anomalies)])
    
    # Create DataFrame
    df = pd.DataFrame({
        "heap_memory_growth_rate": growth,
        "gc_frequency_deviation": gc_dev,
        "active_thread_count_overflow": threads,
        "memory_swap_usage": swap,
        "cpu_usage": cpu,
        "disk_write_latency": disk,
        "failure_target": labels
    })
    
    # Shuffle dataset
    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    
    # Ensure directory exists and write CSV
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Generated telemetry dataset with {num_samples} records. Saved to: {output_path}")

if __name__ == "__main__":
    dataset_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset")
    csv_file = os.path.join(dataset_dir, "training_data.csv")
    generate_telemetry_dataset(csv_file)
