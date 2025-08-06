from apscheduler.schedulers.background import BackgroundScheduler
from app import aggregate_ips

def start_scheduler():
    scheduler = BackgroundScheduler()
    # Run aggregation every hour
    scheduler.add_job(aggregate_ips, 'interval', hours=1)
    scheduler.start()

# To use: import and call start_scheduler() in app.py
