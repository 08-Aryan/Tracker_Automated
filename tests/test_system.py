import os
import pickle
from datetime import datetime, timedelta
from src.system_tracker import cleanup_old_logs, log_stats, collect_stats

def test_cleanup_old_logs():
    test_dir = "logs/test_system"
    os.makedirs(test_dir, exist_ok=True)
    # Create a dummy old file
    old_file = os.path.join(test_dir, "old.bin")
    with open(old_file, "w") as f:
        f.write("test")
    old_time = datetime.now() - timedelta(days=40)
    os.utime(old_file, (old_time.timestamp(), old_time.timestamp()))
    # Create a recent file
    recent_file = os.path.join(test_dir, "recent.bin")
    with open(recent_file, "w") as f:
        f.write("test")
    # Run cleanup
    cleanup_old_logs(test_dir, days_to_keep=30)
    assert not os.path.exists(old_file), "Old file was not deleted!"
    assert os.path.exists(recent_file), "Recent file was deleted by mistake!"
    print("Cleanup function test passed.")

def test_log_stats_and_data():
    test_dir = "logs/test_system"
    os.makedirs(test_dir, exist_ok=True)
    # Use the actual log file name format
    test_file = os.path.join(test_dir, f"{datetime.now().strftime('%Y-%m-%d')}.bin")
    if os.path.exists(test_file):
        os.remove(test_file)
    stats = collect_stats()
    log_stats(stats, test_dir)
    with open(test_file, "rb") as f:
        loaded_stats = pickle.load(f)
    # Check that keys exist and values are reasonable
    assert isinstance(loaded_stats, dict), "Logged data is not a dictionary."
    for key in ['timestamp', 'os', 'cpu_percent', 'ram_percent', 'disk_percent', 'battery_percent', 'power_plugged']:
        assert key in loaded_stats, f"Key {key} missing in logged data."
    assert 0 <= loaded_stats['cpu_percent'] <= 100, "CPU percent out of range."
    assert 0 <= loaded_stats['ram_percent'] <= 100, "RAM percent out of range."
    assert 0 <= loaded_stats['disk_percent'] <= 100, "Disk percent out of range."
    print("Log stats and data correctness test passed.")

if __name__ == "__main__":
    test_cleanup_old_logs()
    test_log_stats_and_data()
    print("All tests passed successfully.")