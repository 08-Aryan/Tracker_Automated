import logging
import psutil
import pickle
import time
import os
from datetime import datetime
from datetime import timedelta
import yaml
import platform
import subprocess
import sys
from src.utils import write_binary_record, get_daily_log_path
"""
system_tracker.py

A cross-platform system resource tracker for macOS and Linux.

Features:
- Logs CPU, RAM, disk, and battery usage every N minutes (default: 15).
- Efficient binary logging with automatic cleanup of old files.
- Minimal resource impact (<40MB RAM, negligible CPU/power).
- Modular design for easy maintenance and extension.

Usage:
    python src/system_tracker.py

Configuration:
- Adjust the logging interval by changing SYSTEM_INTERVAL in the script.
- Log files are stored in logs/system/ and cleaned up after 30 days.

Functions:
- collect_stats(): Gathers system and battery stats.
- log_stats(data, log_dir): Appends stats to a daily binary log.
- cleanup_old_logs(log_dir, days_to_keep): Deletes logs older than N days.

Testing:
- See test_system_tracker.py for automated tests of log cleanup and log data correctness.

Exiting:
- Use Ctrl+C to exit cleanly; script handles KeyboardInterrupt.

Author: Aryann Jain
"""
# Configure logging for troubleshooting and debugging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
# Load configuration from a YAML file
def load_config():
    try:
        with open('config/settings.yaml', 'r') as f:
            config = yaml.safe_load(f)
            logging.info('Configuration loaded successfully')
            return config
    except Exception as e:
        logging.error(f'Failed to load configuration: {e}')
        raise

def get_battery_info():
    system = platform.system()
    if system == "Linux":
        battery = psutil.sensors_battery()
        if battery:
            return {
                'battery_percent': battery.percent,
                'power_plugged': battery.power_plugged
            }
        else:
            return {
                'battery_percent': None,
                'power_plugged': None
            }
    # For MacOs and we have used pmset to get battery info
    elif system == "Darwin":
        try:
            output = subprocess.check_output(
                ["pmset", "-g", "batt"], text = True
            )
            for line in output.splitlines():
                if "%" in line:
                    percent_str = line.split('\t')[-1].split(';')[0].strip()
                    percent = int(percent_str.replace('%', ''))
                    charging = "charging" in line.lower()
                    return {
                        'battery_percent': percent,
                        'power_plugged': charging
                    }
        except Exception as e:
            logging.warning(f"Could not get battery info on macOS: {e}")
        return {
            'battery_percent': None,
            'power_plugged': None
        }
    else:
        return {
            'battery_percent': None,
            'power_plugged': None
        }
# Function to collect system metrics
def collect_stats():
    try:
        stats = {
            'timestamp': datetime.now().isoformat(),
            'os': platform.system(),
            'cpu_percent': psutil.cpu_percent(interval=None),
            'ram_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
        }
        stats.update(get_battery_info())
        logging.debug(f'Collected stats: {stats}')
        return stats
    except Exception as e:
        logging.error(f'Error collecting system stats: {e}')
        return None
def log_stats(data, log_dir):
    if data is None:
        logging.warning('No data to log')
        return
    filepath = get_daily_log_path(log_dir)
    try:
        write_binary_record(filepath, data)
        logging.info(f'Successfully logged data to {filepath}')
    except Exception as e:
        logging.error(f'Failed to write log data: {e}')
# Function to clean up old log files
def cleanup_old_logs(log_dir, days_to_keep=30):
    cutoff_date = datetime.now() - timedelta(days=days_to_keep)
    removed_files = []
    for filename in os.listdir(log_dir):
        file_path = os.path.join(log_dir, filename)
        if os.path.isfile(file_path):
            file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            if file_mtime < cutoff_date:
                try:
                    os.remove(file_path)
                    removed_files.append(file_path)
                    print(f"Removed old log: {file_path}")
                except Exception as e:
                    print(f"Error removing {file_path}: {e}")
    return removed_files
# Script main function to be called every 15 minutes
def main():
    config = load_config()
    interval = config['trackers'].get('system_interval', 900)  
    log_dir = 'logs/system'
    # create the directory if it does not exist
    os.makedirs(log_dir, exist_ok=True)
    logging.info(f'System tracker started. Logging every {interval} seconds.')
    # Old log cleanup
    cleanup_old_logs(log_dir, days_to_keep=30)
    try: 
        while True:
            stats = collect_stats()
            log_stats(stats, log_dir)
            time.sleep(interval)
    except KeyboardInterrupt:
        logging.info('System tracker stopped by user.')
        sys.exit(0)
if __name__ == "__main__":
    main()
