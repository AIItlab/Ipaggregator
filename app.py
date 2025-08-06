import os
import re
import ipaddress
import requests
from flask import Flask, render_template, request, redirect, url_for, session

# from scheduler import start_scheduler
# start_scheduler()

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Change for production

ADMIN_USERNAME = 'Admin'
ADMIN_PASSWORD = 'Test123'
IP_FILE = 'https://apps.jazeeraairways.com/ipaggregator/aggregated_ips.txt'
SOURCE_URLS = [
    "http://www.ciarmy.com/list/ci-badguys.txt",
    "https://www.spamhaus.org/drop/drop.txt"
]


def validate_ip(ip):
    try:
        ipaddress.ip_address(ip)
        return True
    except ValueError:
        return False

def read_ips():
    if not os.path.exists(IP_FILE):
        return []
    with open(IP_FILE) as f:
        return [line.strip() for line in f if line.strip()]

def write_ips(ip_list):
    with open(IP_FILE, 'w') as f:
        for ip in sorted(set(ip_list)):
            f.write(f"{ip}\n")

def aggregate_ips():
    existing_ips = set(read_ips())
    new_ips = set()
    for url in SOURCE_URLS:
        try:
            resp = requests.get(url, timeout=10)
            resp.raise_for_status()
            for line in resp.text.splitlines():
                line = line.strip()
                if not line or line.startswith('#') or line.startswith(';'):
                    continue
                ip = line.split()[0]
                if validate_ip(ip) and ip not in existing_ips:
                    new_ips.add(ip)
        except Exception:
            continue
    if new_ips:
        all_ips = existing_ips.union(new_ips)
        write_ips(all_ips)
        return f"Added {len(new_ips)} new IPs."
    return "No new IPs found."

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    ip_list = read_ips()
    message = request.args.get('message')
    error = request.args.get('error')
    # Pagination logic
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
    per_page = 100
    total = len(ip_list)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_ips = ip_list[start:end]
    total_pages = (total + per_page - 1) // per_page
    return render_template(
        'dashboard.html',
        ip_list=paginated_ips,
        message=message,
        error=error,
        page=page,
        total_pages=total_pages
    )

@app.route('/aggregate', methods=['POST'])
def aggregate():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    message = aggregate_ips()
    return redirect(url_for('dashboard', message=message))

@app.route('/insert', methods=['POST'])
def insert():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    new_ip = request.form['new_ip'].strip()
    ip_list = read_ips()
    if not validate_ip(new_ip):
        return redirect(url_for('dashboard', error='Invalid IP address'))
    if new_ip in ip_list:
        return redirect(url_for('dashboard', error='IP already exists'))
    ip_list.append(new_ip)
    write_ips(ip_list)
    return redirect(url_for('dashboard', message='IP added'))

@app.route('/update', methods=['POST'])
def update():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    old_ip = request.form['old_ip'].strip()
    new_ip = request.form['new_ip'].strip()
    ip_list = read_ips()
    if not validate_ip(new_ip):
        return redirect(url_for('dashboard', error='Invalid IP address'))
    if new_ip in ip_list and new_ip != old_ip:
        return redirect(url_for('dashboard', error='IP already exists'))
    ip_list = [new_ip if ip == old_ip else ip for ip in ip_list]
    write_ips(ip_list)
    return redirect(url_for('dashboard', message='IP updated'))

@app.route('/delete/<ip>')
def delete(ip):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    ip_list = read_ips()
    if ip in ip_list:
        ip_list.remove(ip)
        write_ips(ip_list)
        return redirect(url_for('dashboard', message='IP deleted'))
    return redirect(url_for('dashboard', error='IP not found'))

@app.route('/search', methods=['POST'])
def search():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    search_ip = request.form['search_ip'].strip()
    ip_list = read_ips()
    filtered = [ip for ip in ip_list if search_ip in ip]
    # Pagination for search results
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
    per_page = 100
    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    paginated_ips = filtered[start:end]
    total_pages = (total + per_page - 1) // per_page
    return render_template(
        'dashboard.html',
        ip_list=paginated_ips,
        message=f"Search results for '{search_ip}'",
        page=page,
        total_pages=total_pages
    )

# if __name__ == "__main__":
#     from scheduler import start_scheduler
#     start_scheduler()
#     app.run(debug=True)
