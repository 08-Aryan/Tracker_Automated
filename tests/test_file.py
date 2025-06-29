import os
import pickle
import time
import tempfile
import shutil
from datetime import datetime

# Path to your log directory (adjust if needed)
LOG_DIR = 'logs/files'

def get_today_logfile():
    date_str = datetime.now().strftime('%Y-%m-%d')
    return os.path.join(LOG_DIR, f'{date_str}.bin')

def read_all_events(logfile):
    events = []
    if not os.path.exists(logfile):
        print("Log file does not exist yet.")
        return events
    with open(logfile, 'rb') as f:
        while True:
            try:
                events.append(pickle.load(f))
            except EOFError:
                break
    return events

def test_file_events(tracked_dir):
    # Create a temp subdirectory for safe testing
    test_dir = os.path.join(tracked_dir, "file_tracker_test")
    os.makedirs(test_dir, exist_ok=True)
    test_file = os.path.join(test_dir, "testfile.txt")
    moved_file = os.path.join(test_dir, "testfile_renamed.txt")
    
    # 1. Create
    with open(test_file, "w") as f:
        f.write("hello world")
    time.sleep(2)  # Give the tracker time to log
    
    # 2. Modify
    with open(test_file, "a") as f:
        f.write("\nmore text")
    time.sleep(2)
    
    # 3. Move
    os.rename(test_file, moved_file)
    time.sleep(2)
    
    # 4. Delete
    os.remove(moved_file)
    time.sleep(2)
    
    # Read log and check for events
    logfile = get_today_logfile()
    events = read_all_events(logfile)
    print(f"Total events logged today: {len(events)}")
    found = {'created': False, 'modified': False, 'moved': False, 'deleted': False}
    for event in events:
        if event.get('src_path', '').endswith("testfile.txt") and event['event_type'] == 'created':
            found['created'] = True
        if event.get('src_path', '').endswith("testfile.txt") and event['event_type'] == 'modified':
            found['modified'] = True
        if event.get('src_path', '').endswith("testfile.txt") and event['event_type'] == 'moved':
            found['moved'] = True
        if event.get('src_path', '').endswith("testfile_renamed.txt") and event['event_type'] == 'deleted':
            found['deleted'] = True

    print("Event detection summary:", found)
    assert all(found.values()), "Not all file events were detected! Check tracker setup and permissions."
    
    # Clean up
    shutil.rmtree(test_dir)
    print("Test directory cleaned up.")

if __name__ == "__main__":
    # Make sure this matches your tracked_dirs.txt entry
    TRACKED_DIR = "/Users/basketballking/Desktop/Projects"
    test_file_events(TRACKED_DIR)
