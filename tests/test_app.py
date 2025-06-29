import os
import pickle
from datetime import datetime, timedelta
from src.app_tracker import cleanup_old_logs, log_app_usage, get_active_app

def test_cleanup_old_logs():
    """
    Test that cleanup_old_logs deletes files older than days_to_keep.
    """
    test_dir = "logs/test_apps"
    os.makedirs(test_dir, exist_ok=True)
    # Create an old file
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

def test_log_app_usage_and_data():
    """
    Test that log_app_usage writes correct data and can be read back.
    """
    test_dir = "logs/test_apps"
    os.makedirs(test_dir, exist_ok=True)
    test_file = os.path.join(test_dir, f"{datetime.now().strftime('%Y-%m-%d')}.bin")
    if os.path.exists(test_file):
        os.remove(test_file)
    # Create a fake app usage record
    record = {
        'app_name': 'TestApp',
        'start_time': datetime.now().isoformat(),
        'end_time': (datetime.now() + timedelta(seconds=10)).isoformat(),
        'duration_sec': 10,
        'os': 'TestOS'
    }
    log_app_usage(record,test_dir)
    # Read back the data
    with open(test_file, "rb") as f:
        loaded_record = pickle.load(f)
    assert isinstance(loaded_record, dict), "Logged data is not a dictionary."
    for key in ['app_name', 'start_time', 'end_time', 'duration_sec', 'os']:
        assert key in loaded_record, f"Key {key} missing in logged data."
    assert loaded_record['app_name'] == 'TestApp', "App name mismatch."
    print("Log app usage and data correctness test passed.")

def test_get_active_app():
    """
    Test that get_active_app returns a string (app name) or None.
    """
    app_name = get_active_app()
    assert isinstance(app_name, (str, type(None))), "get_active_app did not return a string or None."
    print(f"get_active_app() returned: {app_name}")

if __name__ == "__main__":
    test_cleanup_old_logs()
    test_log_app_usage_and_data()
    test_get_active_app()
    print("All tests passed successfully.")