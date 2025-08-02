
# Automated Cross-Platform Activity Monitoring & Reporting System

## Project Overview and Goals

This project provides a modular, extensible Python system for macOS and Linux that:
- Tracks application usage, system resource activity, and file changes
- Logs data in efficient binary files
- Provides a web dashboard for analysis and visualization
- Sends automated email reports summarizing activity
- Is designed for easy expansion with advanced features

The goal is to deliver a robust, maintainable, and cross-platform activity monitoring solution suitable for real-world use and future growth.

---

## Setup Instructions

### 1. **Clone the Repository**
```bash
git clone 
cd activity_monitoring_project
```

### 2. **Create and Activate a Virtual Environment**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. **Install Python Dependencies**
```bash
pip install -r requirements.txt
```
- **macOS only:**  
  ```bash
  pip install pyobjc
  ```
- **Linux only:**  
  Install `xdotool` using your package manager:
  ```bash
  sudo apt install xdotool
  ```

### 4. **Edit Configuration**
- Update `config/settings.yaml` with your email, directories to monitor, and other settings.

### 5. **Run the Project**
- Start the trackers:
  ```bash
  python src/system_tracker.py
  python src/app_tracker.py
  python src/file_tracker.py
  ```
- Launch the web dashboard:
  ```bash
  python web/app.py
  ```
- (Optional) Set up cron jobs for automated email reports.

---

## Folder Structure

```
project_root/
├── src/
│   ├── app_tracker.py          # Tracks active applications/windows
│   ├── system_tracker.py       # Monitors CPU, RAM, and disk usage
│   ├── file_tracker.py         # Monitors file system changes
│   ├── email_reporter.py       # Generates and sends email reports
│   ├── utils.py                # Utility functions for logging, etc.
├── logs/
│   ├── apps/                   # Daily app usage logs
│   ├── system/                 # Daily system resource logs
│   └── filewatch/              # Daily file event logs
├── web/
│   ├── app.py                  # Flask web dashboard entry point
│   ├── templates/              # HTML templates for the dashboard
│   └── static/                 # Static files (CSS, JS, images)
├── config/
│   └── settings.yaml           # Centralized configuration file
├── requirements.txt            # Python dependencies
├── README.md                   # Project documentation
└── .gitignore                  # Files and folders to ignore in git
```

---

## Main Files

- **src/system_tracker.py**: Collects and logs system resource usage.
- **src/app_tracker.py**: Tracks active applications/windows.
- **src/file_tracker.py**: Monitors specified directories for file changes.
- **src/email_reporter.py**: Summarizes logs and sends email reports.
- **web/app.py**: Runs the Flask web dashboard for data visualization.
- **config/settings.yaml**: Stores configuration for trackers, email, and scheduling.


# Note: Run scripts as modules
