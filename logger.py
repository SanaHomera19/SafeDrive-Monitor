import os
from datetime import datetime

LOG_FILE = "logs/drowsiness_log.txt"

# Make sure directory exists
os.makedirs("logs", exist_ok=True)

def write_log(event):
    """Write logs with timestamp."""
    with open(LOG_FILE, "a") as f:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        f.write(f"[{timestamp}] - {event}\n")
