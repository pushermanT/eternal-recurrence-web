"""
Eternal Recurrence - Web App
Flask backend for daily reflection
"""

import os
import sqlite3
import random
from datetime import datetime, date
from pathlib import Path
from flask import Flask, render_template, jsonify, request

app = Flask(__name__)

# Database path - use /var/data on Render, local directory otherwise
if os.path.exists('/var/data'):
    DATABASE_PATH = Path('/var/data/eternal_recurrence.db')
else:
    DATABASE_PATH = Path(__file__).parent / "eternal_recurrence.db"

# Nietzsche quotes
NIETZSCHE_QUOTES = [
    "He who has a why to live can bear almost any how.",
    "To live is to suffer, to survive is to find some meaning in the suffering.",
    "That which does not kill us makes us stronger.",
    "You must have chaos within you to give birth to a dancing star.",
    "The individual has always had to struggle to keep from being overwhelmed by the tribe.",
    "There are no facts, only interpretations.",
    "Without music, life would be a mistake.",
    "He who fights with monsters should look to it that he himself does not become a monster.",
    "And if you gaze long into an abyss, the abyss also gazes into you.",
    "The secret of reaping the greatest fruitfulness and the greatest enjoyment from life is to live dangerously.",
    "Amor fati - love your fate.",
]


def get_db():
    """Get database connection"""
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT UNIQUE NOT NULL,
            rating TEXT NOT NULL,
            note TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# Initialize database on startup
init_db()


@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')


@app.route('/api/today', methods=['GET'])
def get_today():
    """Get today's entry"""
    today = date.today().isoformat()
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM entries WHERE date = ?", (today,))
    entry = cursor.fetchone()
    conn.close()

    if entry:
        return jsonify({
            'exists': True,
            'date': entry['date'],
            'rating': entry['rating'],
            'note': entry['note']
        })
    else:
        return jsonify({
            'exists': False,
            'date': today
        })


@app.route('/api/entry', methods=['POST'])
def save_entry():
    """Save or update an entry"""
    data = request.json
    entry_date = data.get('date', date.today().isoformat())
    rating = data.get('rating')
    note = data.get('note', '').strip() or None

    if not rating or rating not in ('regret', 'neutral', 'affirm'):
        return jsonify({'error': 'Invalid rating'}), 400

    conn = get_db()
    cursor = conn.cursor()

    # Check if entry exists
    cursor.execute("SELECT id FROM entries WHERE date = ?", (entry_date,))
    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
            UPDATE entries SET rating = ?, note = ? WHERE date = ?
        """, (rating, note, entry_date))
    else:
        cursor.execute("""
            INSERT INTO entries (date, rating, note) VALUES (?, ?, ?)
        """, (entry_date, rating, note))

    conn.commit()
    conn.close()

    return jsonify({'success': True})


@app.route('/api/calendar/<int:year>/<int:month>', methods=['GET'])
def get_calendar(year, month):
    """Get entries for a month"""
    conn = get_db()
    cursor = conn.cursor()

    date_prefix = f"{year:04d}-{month:02d}"
    cursor.execute("""
        SELECT date, rating, note FROM entries
        WHERE date LIKE ?
        ORDER BY date
    """, (f"{date_prefix}%",))

    entries = {row['date']: {'rating': row['rating'], 'note': row['note']}
               for row in cursor.fetchall()}
    conn.close()

    return jsonify(entries)


@app.route('/api/entry/<date_str>', methods=['GET'])
def get_entry(date_str):
    """Get a specific entry"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM entries WHERE date = ?", (date_str,))
    entry = cursor.fetchone()
    conn.close()

    if entry:
        return jsonify({
            'exists': True,
            'date': entry['date'],
            'rating': entry['rating'],
            'note': entry['note']
        })
    else:
        return jsonify({'exists': False})


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get statistics"""
    conn = get_db()
    cursor = conn.cursor()

    # Total counts
    cursor.execute("""
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN rating = 'regret' THEN 1 ELSE 0 END) as regret,
            SUM(CASE WHEN rating = 'neutral' THEN 1 ELSE 0 END) as neutral,
            SUM(CASE WHEN rating = 'affirm' THEN 1 ELSE 0 END) as affirm
        FROM entries
    """)
    counts = cursor.fetchone()

    # Day of week breakdown
    cursor.execute("""
        SELECT
            CAST(strftime('%w', date) AS INTEGER) as dow,
            rating,
            COUNT(*) as count
        FROM entries
        GROUP BY dow, rating
    """)

    days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    dow_stats = {day: {'regret': 0, 'neutral': 0, 'affirm': 0} for day in days}

    for row in cursor.fetchall():
        day_name = days[row['dow']]
        dow_stats[day_name][row['rating']] = row['count']

    conn.close()

    return jsonify({
        'total': counts['total'] or 0,
        'regret': counts['regret'] or 0,
        'neutral': counts['neutral'] or 0,
        'affirm': counts['affirm'] or 0,
        'day_of_week': dow_stats,
        'quote': random.choice(NIETZSCHE_QUOTES)
    })


if __name__ == '__main__':
    print("=" * 50)
    print("Eternal Recurrence")
    print("=" * 50)
    print("\nOpen in browser: http://localhost:5050")
    print("\nPress Ctrl+C to stop\n")
    app.run(debug=True, host='0.0.0.0', port=5050)
