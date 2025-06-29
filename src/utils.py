# utils.py
import pickle
import os
from datetime import datetime

def write_binary_record(filepath, record):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'ab') as f:
        pickle.dump(record, f)

def read_binary_records(filepath):
    records = []
    with open(filepath, 'rb') as f:
        while True:
            try:
                record = pickle.load(f)
                records.append(record)
            except EOFError:
                break
    return records

def get_daily_log_path(log_dir, date=None):
    if date is None:
        date = datetime.now().strftime('%Y-%m-%d')
    return os.path.join(log_dir, f'{date}.bin')
