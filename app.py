import csv
import os
from datetime import datetime

import requests
from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for, jsonify

load_dotenv()

app = Flask(__name__)

CSV_PATH = os.path.join(os.path.dirname(__file__), 'memories.csv')
HEADERS = ['name', 'message', 'timestamp', 'status']


def read_memories():
    """Read memories.csv, handling both old headerless format and new format."""
    memories = []
    if not os.path.exists(CSV_PATH):
        return memories

    with open(CSV_PATH, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        rows = list(reader)

    if not rows:
        return memories

    # Detect if first row is a header row
    first = rows[0]
    if first and first[0].strip().lower() == 'name':
        # New format with headers — skip header row
        data_rows = rows[1:]
        for row in data_rows:
            if len(row) >= 2:
                memories.append({
                    'name': row[0].strip(),
                    'message': row[1].strip(),
                    'timestamp': row[2].strip() if len(row) > 2 else '',
                    'status': row[3].strip() if len(row) > 3 else 'approved',
                })
    else:
        # Old headerless format: name, message
        for row in rows:
            if len(row) >= 2:
                memories.append({
                    'name': row[0].strip(),
                    'message': row[1].strip(),
                    'timestamp': '',
                    'status': 'approved',
                })

    # Only return approved memories
    return [m for m in memories if m['status'] == 'approved']


def write_memory(name, message):
    """Append a new memory with timestamp and approved status."""
    file_exists = os.path.exists(CSV_PATH)
    
    # Check if the file currently has the old headerless format
    needs_migration = False
    if file_exists:
        with open(CSV_PATH, newline='', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)
        if rows and rows[0][0].strip().lower() != 'name':
            needs_migration = True

    if needs_migration:
        # Migrate: read old rows, rewrite with headers
        old_rows = rows
        with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            writer.writerow(HEADERS)
            for row in old_rows:
                if len(row) >= 2:
                    writer.writerow([row[0].strip(), row[1].strip(), '', 'approved'])

    if not file_exists or needs_migration:
        # File freshly created or just migrated — append new row
        with open(CSV_PATH, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            if not file_exists:
                writer.writerow(HEADERS)
            writer.writerow([name, message, datetime.now().isoformat(), 'approved'])
    else:
        # File exists with new format (or was just migrated above)
        with open(CSV_PATH, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            writer.writerow([name, message, datetime.now().isoformat(), 'approved'])


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/remember')
def remember():
    memories = read_memories()
    submitted = request.args.get('submitted', False)
    return render_template('remember.html', memories=memories, submitted=submitted)


@app.route('/submit_memory', methods=['POST'])
def submit_memory():
    name = request.form.get('name', '').strip()
    message = request.form.get('message', '').strip()
    if name and message:
        write_memory(name, message)
    return redirect(url_for('remember', submitted=True))


@app.route('/crisis')
def crisis():
    return render_template('crisis.html')


@app.route('/visit')
def visit():
    return render_template('visit.html')


@app.route('/weather')
def weather():
    """Proxy endpoint for OpenWeatherMap to avoid exposing API key to client."""
    api_key = os.getenv('OPENWEATHER_API_KEY', '')
    if not api_key:
        return jsonify({'error': 'no_key'}), 200

    lat = 43.218389
    lon = -86.104410
    url = (
        f'https://api.openweathermap.org/data/2.5/weather'
        f'?lat={lat}&lon={lon}&appid={api_key}&units=imperial'
    )
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return jsonify(resp.json())
    except requests.RequestException:
        return jsonify({'error': 'fetch_failed'}), 200


if __name__ == '__main__':
    app.run(debug=True)
