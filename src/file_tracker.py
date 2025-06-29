import os
import pickle
import platform
import subprocess
from datetime import datetime, timedelta
import logging
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time
from src.utils import write_binary_record, get_daily_log_path
import fnmatch
"""
file_tracker.py

Cross-platform file system event tracker for macOS and Linux.

Features:
- Tracks multiple directories (from an absolute-path config file).
- Efficient binary logging with daily file rotation.
- Automatic cleanup of logs older than a configurable number of days.
- Filtering support to ignore specified file types or patterns.
- Git integration: auto-commits changes if the directory is a git repo.
- Verbose debug prints for easy troubleshooting.

Usage:
    python file_tracker.py

Author: Aryann Jain
"""

# --- Configuration ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, 'tracked_dirs.txt')
LOG_DIR = os.environ.get('LOG_DIR', 'logs/files')
DAYS_TO_KEEP = int(os.environ.get('DAYS_TO_KEEP', 30))
IGNORE_PATTERNS = os.environ.get('IGNORE_PATTERNS', '.tmp,.DS_Store,logs/,logs/files/,*.bin').split(',')

# --- Logging setup ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

# --- Utility functions ---
def get_tracked_dirs(config_path=CONFIG_FILE):
    print("Looking for tracked_dirs.txt in:", config_path)
    if not os.path.exists(config_path):
        print(f"Config file {config_path} does not exist. Creating an empty one.")
        open(config_path, 'w').close()
    with open(config_path, "r") as f:
        dirs = [line.strip() for line in f if line.strip()]
    print(f"Tracked directories: {dirs}")
    return dirs

def should_ignore(path):
    basename = os.path.basename(path)
    for pattern in IGNORE_PATTERNS:
        if fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(basename, pattern):
            return True
    return False

def cleanup_old_logs(log_dir, days_to_keep=DAYS_TO_KEEP):
    if not os.path.exists(log_dir):
        return
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    for filename in os.listdir(log_dir):
        file_path = os.path.join(log_dir, filename)
        if os.path.isfile(file_path):
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            if file_mtime < cutoff_date:
                try:
                    os.remove(file_path)
                    logging.info(f"Removed old log: {file_path}")
                except Exception as e:
                    logging.error(f"Error removing {file_path}: {e}")

def git_commit_change(directory, file_path, event_type):
    try:
        rel_path = os.path.relpath(file_path, directory)
        if event_type == 'deleted':
            subprocess.run(['git', 'rm', '--ignore-unmatch', rel_path], cwd=directory, check=True)
        else:
            subprocess.run(['git', 'add', rel_path], cwd=directory, check=True)
        commit_msg = f"Auto-commit: {event_type} {os.path.basename(file_path)} at {datetime.now().isoformat()}"
        subprocess.run(['git', 'commit', '-m', commit_msg], cwd=directory, check=True)
        logging.info(f"Committed {event_type} for {file_path} to git in {directory}.")
    except Exception as e:
        logging.error(f"Git commit failed for {file_path} in {directory}: {e}")

def log_file_event(event_type, src_path, base_dir, dest_path=None):
    if should_ignore(src_path) or (dest_path and should_ignore(dest_path)):
        print(f"DEBUG: Ignored {src_path} or {dest_path} due to ignore patterns.")
        return
    record = {
        'event_type': event_type,
        'src_path': src_path,
        'dest_path': dest_path,
        'base_dir': base_dir,
        'timestamp': datetime.now().isoformat(),
        'os': platform.system()
    }
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        filepath = get_daily_log_path(LOG_DIR)
        write_binary_record(filepath, record)
        print(f"DEBUG: Logged event: {event_type} | {src_path}" + (f" -> {dest_path}" if dest_path else ""))
        # Version control integration
        if os.path.isdir(os.path.join(base_dir, '.git')):
            if event_type == 'moved' and dest_path:
                git_commit_change(base_dir, src_path, 'deleted')
                git_commit_change(base_dir, dest_path, 'created')
            else:
                git_commit_change(base_dir, src_path, event_type)
    except Exception as e:
        logging.error(f"Failed to log file event: {e}")

# --- Event Handler ---
class FileEventHandler(FileSystemEventHandler):
    def __init__(self, base_dir):
        super().__init__()
        self.base_dir = base_dir
    def on_created(self, event):
        print(f"DEBUG: Created {event.src_path}")
        log_file_event('created', event.src_path, self.base_dir)
    def on_modified(self, event):
        print(f"DEBUG: Modified {event.src_path}")
        log_file_event('modified', event.src_path, self.base_dir)
    def on_deleted(self, event):
        print(f"DEBUG: Deleted {event.src_path}")
        log_file_event('deleted', event.src_path, self.base_dir)
    def on_moved(self, event):
        print(f"DEBUG: Moved {event.src_path} -> {event.dest_path}")
        log_file_event('moved', event.src_path, self.base_dir, event.dest_path)

# --- Main loop ---
def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    cleanup_old_logs(LOG_DIR, DAYS_TO_KEEP)
    observers = []
    tracked_dirs = get_tracked_dirs()
    for directory in tracked_dirs:
        print(f"DEBUG: Checking directory {directory}")
        if os.path.isdir(directory):
            event_handler = FileEventHandler(directory)
            observer = Observer()
            observer.schedule(event_handler, directory, recursive=True)
            observer.start()
            observers.append(observer)
            logging.info(f"Tracking: {directory}")
        else:
            logging.warning(f"Directory does not exist: {directory}")
    if not observers:
        print("No valid directories to track. Exiting.")
        return
    print("File tracker running. Waiting for events...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        for observer in observers:
            observer.stop()
        for observer in observers:
            observer.join()
        logging.info("File tracker stopped by user.")

if __name__ == "__main__":
    main()
