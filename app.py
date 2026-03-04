from flask import Flask, render_template, request, redirect, url_for, session, send_file
import sqlite3
import uuid
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter

app = Flask(__name__)
app.secret_key = "secret_key"


# ---------------- DATABASE SETUP ----------------
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Students table
    c.execute('''CREATE TABLE IF NOT EXISTS students (
        username TEXT PRIMARY KEY,
        password TEXT
    )''')

    # Admin table
    c.execute('''CREATE TABLE IF NOT EXISTS admins (
        username TEXT PRIMARY KEY,
        password TEXT
    )''')

    # Grievances table
    c.execute('''CREATE TABLE IF NOT EXISTS grievances (
        id TEXT PRIMARY KEY,
        name TEXT,
        department TEXT,
        description TEXT,
        status TEXT,
        date TEXT
    )''')

    # Default accounts
    c.execute("INSERT OR IGNORE INTO students VALUES (?, ?)", ("student", "1234"))
    c.execute("INSERT OR IGNORE INTO admins VALUES (?, ?)", ("admin", "admin123"))

    conn.commit()
    conn.close()


init_db()


# ---------------- HOME ----------------
@app.route('/')
def index():
    return render_template("index.html")


# ---------------- LOGIN PAGE ----------------
@app.route('/login')
def login():
    return render_template("login.html")


# ---------------- STUDENT LOGIN ----------------
@app.route('/student-login', methods=['GET', 'POST'])
def student_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM students WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['student'] = username
            return redirect(url_for('student_dashboard'))
        else:
            return "Invalid Student Credentials"

    return render_template("student_login.html")


# ---------------- ADMIN LOGIN ----------------
@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM admins WHERE username=? AND password=?", (username, password))
        admin = c.fetchone()
        conn.close()

        if admin:
            session['admin'] = username
            return redirect(url_for('admin_dashboard'))
        else:
            return "Invalid Admin Credentials"

    return render_template("admin_login.html")


# ---------------- STUDENT DASHBOARD ----------------
@app.route('/student-dashboard')
def student_dashboard():
    if 'student' not in session:
        return redirect(url_for('student_login'))
    return render_template("student_dashboard.html")


# ---------------- REGISTER COMPLAINT ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'student' not in session:
        return redirect(url_for('student_login'))

    if request.method == 'POST':
        grievance_id = "GRV-" + str(uuid.uuid4())[:6].upper()
        name = request.form['name']
        department = request.form['department']
        description = request.form['description']
        status = "Pending"
        date = datetime.now().strftime("%Y-%m-%d %H:%M")

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("INSERT INTO grievances VALUES (?, ?, ?, ?, ?, ?)",
                  (grievance_id, name, department, description, status, date))
        conn.commit()
        conn.close()

        # PROFESSIONAL SUCCESS PAGE
        return render_template("success.html", tracking_id=grievance_id)

    return render_template("register.html")


# ---------------- TRACK COMPLAINT ----------------
@app.route('/track', methods=['GET', 'POST'])
def track():
    if 'student' not in session:
        return redirect(url_for('student_login'))

    data = None
    if request.method == 'POST':
        tracking_id = request.form['tracking_id']

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute("SELECT * FROM grievances WHERE id=?", (tracking_id,))
        data = c.fetchone()
        conn.close()

    return render_template("track.html", data=data)


# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin-dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM grievances")
    data = c.fetchall()
    conn.close()

    return render_template("admin_dashboard.html", data=data)


# ---------------- UPDATE STATUS ----------------
@app.route('/update/<id>/<status>')
def update_status(id, status):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("UPDATE grievances SET status=? WHERE id=?", (status, id))
    conn.commit()
    conn.close()

    return redirect(url_for('admin_dashboard'))


# ---------------- DOWNLOAD PDF ----------------
@app.route('/download/<id>')
def download_pdf(id):
    if 'admin' not in session:
        return redirect(url_for('admin_login'))

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("SELECT * FROM grievances WHERE id=?", (id,))
    data = c.fetchone()
    conn.close()

    if not data:
        return "No record found"

    filename = f"{id}.pdf"

    doc = SimpleDocTemplate(filename, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph("Grievance Report", styles['Title']))
    elements.append(Spacer(1, 20))

    table_data = [
        ["Tracking ID", data[0]],
        ["Name", data[1]],
        ["Department", data[2]],
        ["Description", data[3]],
        ["Status", data[4]],
        ["Date", data[5]],
    ]

    table = Table(table_data)
    elements.append(table)

    doc.build(elements)

    return send_file(filename, as_attachment=True)


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)