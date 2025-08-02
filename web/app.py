import os
import sys
import pickle
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from datetime import datetime, timedelta
from collections import defaultdict

# Ensure src.utils is importable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from src.utils import get_daily_log_path

app = Flask(__name__, template_folder='templates')
app.secret_key = 'supersecret'
app.jinja_env.filters['zip'] = zip  # For zipped iteration in templates

# --- Config ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.abspath(os.path.join(SCRIPT_DIR, '..', 'tracked_dirs.txt'))
LOG_FILES_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', 'logs', 'files'))
LOG_APPS_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', 'logs', 'apps'))
LOG_SYSTEM_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', 'logs', 'system'))

def safe_parse_date(date_str, fallback):
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except (TypeError, ValueError):
        return fallback

def get_tracked_dirs():
    if not os.path.exists(CONFIG_FILE):
        open(CONFIG_FILE, 'w').close()
    with open(CONFIG_FILE, "r") as f:
        dirs = [line.strip() for line in f if line.strip()]
    return dirs

def add_tracked_dir(new_dir):
    dirs = get_tracked_dirs()
    if new_dir not in dirs:
        with open(CONFIG_FILE, "a") as f:
            f.write(new_dir + "\n")
        return True
    return False

def remove_tracked_dir(dir_to_remove):
    dirs = get_tracked_dirs()
    dirs = [d for d in dirs if d != dir_to_remove]
    with open(CONFIG_FILE, "w") as f:
        for d in dirs:
            f.write(d + "\n")

def read_all_bin_records(log_dir, start_dt, end_dt):
    records = []
    if not os.path.exists(log_dir):
        return records
    for fname in os.listdir(log_dir):
        fpath = os.path.join(log_dir, fname)
        if os.path.isfile(fpath) and fname.endswith('.bin'):
            with open(fpath, 'rb') as f:
                while True:
                    try:
                        record = pickle.load(f)
                        # Accept either 'timestamp' or 'start_time'
                        ts_str = record.get('timestamp') or record.get('start_time')
                        if not ts_str:
                            continue  # skip records without a usable timestamp
                        try:
                            ts = datetime.fromisoformat(ts_str)
                        except Exception:
                            continue  # skip malformed timestamp
                        if start_dt <= ts < end_dt:
                            records.append(record)
                    except EOFError:
                        break
    return records



@app.route('/')
def index():
    return render_template('index.html')

@app.route('/file-tracker', methods=['GET', 'POST'])
def file_dirs():
    dirs = get_tracked_dirs()
    if request.method == 'POST':
        if 'add' in request.form:
            new_dir = request.form['new_dir'].strip()
            if new_dir and os.path.isdir(new_dir):
                if add_tracked_dir(new_dir):
                    flash(f"Added: {new_dir}", "success")
                else:
                    flash("Directory already tracked.", "warning")
            else:
                flash("Invalid directory path.", "danger")
        elif 'delete' in request.form:
            dir_to_delete = request.form['delete']
            remove_tracked_dir(dir_to_delete)
            flash(f"Removed: {dir_to_delete}", "success")
        return redirect(url_for('file_dirs'))
    return render_template('file_dirs.html', dirs=dirs)

@app.route('/file-tracker/<int:dir_id>')
def file_dir_view(dir_id):
    dirs = get_tracked_dirs()
    if dir_id < 0 or dir_id >= len(dirs):
        flash("Directory not found.", "danger")
        return redirect(url_for('file_dirs'))
    base_dir = dirs[dir_id]
    today = datetime.now()
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    error = None
    start_dt = safe_parse_date(start_date_str, today - timedelta(days=28))
    end_dt = safe_parse_date(end_date_str, today)
    if start_dt > end_dt:
        error = "Start date can't be after end date. Showing last 4 weeks."
        start_dt = today - timedelta(days=28)
        end_dt = today
    start_date = start_dt.strftime('%Y-%m-%d')
    end_date = end_dt.strftime('%Y-%m-%d')
    end_dt = end_dt + timedelta(days=1)
    all_types = ['created', 'modified', 'deleted', 'moved']
    selected_types = request.args.getlist('event_type') or all_types
    records = read_all_bin_records(LOG_FILES_DIR, start_dt, end_dt)
    events = [r for r in records if os.path.normpath(r.get('base_dir', '')) == os.path.normpath(base_dir) and r['event_type'] in selected_types]

    week_counts = [0, 0, 0, 0]
    daily_counts = defaultdict(int)
    now = datetime.now()

    for e in events:
        ts_str = e.get('timestamp') or e.get('start_time')
        if not ts_str:
            continue
        try:
            ts = datetime.fromisoformat(ts_str)
        except Exception:
            continue
        days_ago = (now - ts).days
        if 0 <= days_ago < 28:
            week_index = days_ago // 7
            week_counts[week_index] += 1
        day_label = ts.strftime('%Y-%m-%d')
        daily_counts[day_label] += 1

    week_labels = [f"Week {i+1}" for i in range(4)]
    daily_labels = sorted(daily_counts.keys())
    daily_data = [daily_counts[d] for d in daily_labels]

    return render_template('file_dir_view.html',
        base_dir=base_dir, week_labels=week_labels, week_counts=week_counts,
        events=events, daily_labels=daily_labels, daily_data=daily_data,
        start_date=start_date, end_date=end_date, all_types=all_types, selected_types=selected_types,
        error=error
    )


@app.route('/compare-dirs', methods=['GET'])
def compare_dirs():
    dirs = get_tracked_dirs()
    selected_dirs = request.args.getlist('dirs')
    today = datetime.now()
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    error = None
    start_dt = safe_parse_date(start_date_str, today - timedelta(days=6))
    end_dt = safe_parse_date(end_date_str, today)
    if start_dt > end_dt:
        error = "Start date can't be after end date. Showing last 7 days."
        start_dt = today - timedelta(days=6)
        end_dt = today
    start_date = start_dt.strftime('%Y-%m-%d')
    end_date = end_dt.strftime('%Y-%m-%d')
    end_dt = end_dt + timedelta(days=1)
    date_labels = [(start_dt + timedelta(days=i)).strftime('%Y-%m-%d') for i in range((end_dt-start_dt).days)]
    datasets = []
    colors = ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF', '#FF9F40']
    for i, d in enumerate(selected_dirs):
        records = read_all_bin_records(LOG_FILES_DIR, start_dt, end_dt)
        events = [r for r in records if os.path.normpath(r.get('base_dir', '')) == os.path.normpath(d)]
        daily_counts = defaultdict(int)
        for e in events:
            ts_str = e.get('timestamp') or e.get('start_time')
            if not ts_str:
                continue
            try:
                ts = datetime.fromisoformat(ts_str)
            except Exception:
                continue
            day_label = ts.strftime('%Y-%m-%d')
            daily_counts[day_label] += 1
        data = [daily_counts[dl] for dl in date_labels]
        datasets.append({
            'label': d,
            'data': data,
            'borderColor': colors[i % len(colors)],
            'fill': False
        })
    return render_template('compare_dirs.html', date_labels=date_labels, datasets=datasets, dirs=dirs, selected_dirs=selected_dirs, start_date=start_date, end_date=end_date, error=error)

@app.route('/app-report')
def app_report():
    today = datetime.now()
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    error = None
    start_dt = safe_parse_date(start_date_str, today - timedelta(days=6))
    end_dt = safe_parse_date(end_date_str, today)
    if start_dt > end_dt:
        error = "Start date can't be after end date. Showing last 7 days."
        start_dt = today - timedelta(days=6)
        end_dt = today
    start_date = start_dt.strftime('%Y-%m-%d')
    end_date = end_dt.strftime('%Y-%m-%d')
    end_dt = end_dt + timedelta(days=1)
    records = read_all_bin_records(LOG_APPS_DIR, start_dt, end_dt)
    app_durations = defaultdict(float)
    day_totals = defaultdict(float)
    week_totals = [0, 0, 0, 0]
    now = datetime.now()
    num_days = (end_dt - start_dt).days
    app_daily = defaultdict(lambda: [0]*num_days)
    day_labels = [(start_dt + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(num_days)]
    for r in records:
        app = r.get('app_name', 'Unknown')
        app_durations[app] += r.get('duration_sec', 0)
        ts_str = r.get('timestamp') or r.get('start_time')
        if not ts_str:
            continue
        ts = datetime.fromisoformat(ts_str)
        day = ts.strftime('%Y-%m-%d')
        if day in day_labels:
            idx = day_labels.index(day)
            app_daily[app][idx] += r.get('duration_sec', 0) / 3600
            day_totals[day] += r.get('duration_sec', 0)
            days_ago = (now - ts).days
        if 0 <= days_ago < 28:
            week_index = days_ago // 7
            week_totals[week_index] += r.get('duration_sec', 0)

    labels = list(app_durations.keys())
    data = [round(app_durations[l]/3600, 2) for l in labels]
    week_labels = [f"Week {i+1}" for i in range(4)]
    week_data = [round(w/3600, 2) for w in week_totals]
    most_used = max(app_durations, key=app_durations.get) if app_durations else None
    datasets = []
    colors = [
        'rgba(255,99,132,0.7)', 'rgba(54,162,235,0.7)',
        'rgba(255,206,86,0.7)', 'rgba(75,192,192,0.7)',
        'rgba(153,102,255,0.7)', 'rgba(255,159,64,0.7)'
    ]
    for i, app in enumerate(labels):
        datasets.append({
            'label': app,
            'data': [round(x, 2) for x in app_daily[app]],
            'borderColor': colors[i % len(colors)],
            'fill': False
        })
    return render_template('app_report.html',
        labels=labels, data=data, day_labels=day_labels, week_labels=week_labels,
        week_data=week_data, most_used=most_used, datasets=datasets,
        start_date=start_date, end_date=end_date, error=error
    )

@app.route('/system-tracker')
def system_report():
    today = datetime.now()
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')
    error = None
    start_dt = safe_parse_date(start_date_str, today - timedelta(days=6))
    end_dt = safe_parse_date(end_date_str, today)
    if start_dt > end_dt:
        error = "Start date can't be after end date. Showing last 7 days."
        start_dt = today - timedelta(days=6)
        end_dt = today
    start_date = start_dt.strftime('%Y-%m-%d')
    end_date = end_dt.strftime('%Y-%m-%d')
    end_dt = end_dt + timedelta(days=1)
    records = read_all_bin_records(LOG_SYSTEM_DIR, start_dt, end_dt)
    now = datetime.now()
    week_cpu, week_ram, week_disk, week_battery = [[], [], [], []], [[], [], [], []], [[], [], [], []], [[], [], [], []]
    daily_cpu, daily_ram, daily_disk, daily_battery = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for r in records:
        ts = datetime.fromisoformat(r['timestamp'])
        days_ago = (now - ts).days
        if 0 <= days_ago < 28:
            week_index = days_ago // 7
            week_cpu[week_index].append(r.get('cpu_percent', 0))
            week_ram[week_index].append(r.get('ram_percent', 0))
            week_disk[week_index].append(r.get('disk_percent', 0))
            if r.get('battery_percent') is not None:
                week_battery[week_index].append(r.get('battery_percent'))
            day_label = ts.strftime('%Y-%m-%d')
            daily_cpu[day_label].append(r.get('cpu_percent', 0))
            daily_ram[day_label].append(r.get('ram_percent', 0))
            daily_disk[day_label].append(r.get('disk_percent', 0))
            if r.get('battery_percent') is not None:
                daily_battery[day_label].append(r.get('battery_percent'))
    week_labels = [f"Week {i+1}" for i in range(4)]
    avg = lambda x: round(sum(x)/len(x), 2) if x else 0
    week_cpu_avg = [avg(w) for w in week_cpu]
    week_ram_avg = [avg(w) for w in week_ram]
    week_disk_avg = [avg(w) for w in week_disk]
    week_battery_avg = [avg(w) for w in week_battery]
    daily_labels = sorted(daily_cpu.keys())
    daily_cpu_avg = [avg(daily_cpu[d]) for d in daily_labels]
    daily_ram_avg = [avg(daily_ram[d]) for d in daily_labels]
    daily_disk_avg = [avg(daily_disk[d]) for d in daily_labels]
    daily_battery_avg = [avg(daily_battery[d]) for d in daily_labels]
    log_files = sorted([f for f in os.listdir(LOG_SYSTEM_DIR) if f.endswith('.bin')])
    return render_template(
        'system_report.html',
        week_labels=week_labels, week_cpu_avg=week_cpu_avg, week_ram_avg=week_ram_avg,
        week_disk_avg=week_disk_avg, week_battery_avg=week_battery_avg,
        daily_labels=daily_labels, daily_cpu_avg=daily_cpu_avg, daily_ram_avg=daily_ram_avg,
        daily_disk_avg=daily_disk_avg, daily_battery_avg=daily_battery_avg,
        log_files=log_files, start_date=start_date, end_date=end_date, error=error
    )

@app.route('/system-tracker/download/<filename>')
def download_system_log(filename):
    return send_from_directory(LOG_SYSTEM_DIR, filename, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
