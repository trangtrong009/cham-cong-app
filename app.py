from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime
import os
import calendar

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE_DIR, "attendance.db")

def init_db():

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER,
        date TEXT,
        session TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


@app.route("/")
def index():

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT * FROM employees")
    employees = c.fetchall()

    c.execute("""
    SELECT attendance.id, employees.name, attendance.date, attendance.session
    FROM attendance
    JOIN employees ON employees.id = attendance.employee_id
    ORDER BY attendance.date DESC
    """)

    data = c.fetchall()

    conn.close()

    return render_template(
        "index.html",
        data=data,
        employees=employees
    )

@app.route("/checkin", methods=["POST"])
def checkin():

    employee_id = request.form["employee_id"]
    session = request.form["session"]

    today = datetime.now().strftime("%Y-%m-%d")

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute(
        "INSERT INTO attendance (employee_id,date,session) VALUES (?,?,?)",
        (employee_id,today,session)
    )

    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/employees", methods=["GET","POST"])
def employees():

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    if request.method == "POST":

        name = request.form["name"]

        c.execute(
            "INSERT INTO employees (name) VALUES (?)",
            (name,)
        )

        conn.commit()

    c.execute("SELECT * FROM employees")

    data = c.fetchall()

    conn.close()

    return render_template("employees.html", data=data)

@app.route("/report-detail")
def report_detail():

    month = request.args.get("month")

    if not month:
        month = datetime.now().strftime("%Y-%m")

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    year = int(month.split("-")[0])
    m = int(month.split("-")[1])

    days = calendar.monthrange(year, m)[1]

    day_list = []

    for d in range(1, days+1):

        date = f"{month}-{d:02d}"

        weekday_en = datetime.strptime(date,"%Y-%m-%d").strftime("%a")

        week_map = {
            "Mon":"T2",
            "Tue":"T3",
            "Wed":"T4",
            "Thu":"T5",
            "Fri":"T6",
            "Sat":"T7",
            "Sun":"CN"
        }

        weekday = week_map[weekday_en]

        day_list.append({
            "day":d,
            "weekday":weekday,
            "date":date
        })

    c.execute("SELECT id,name FROM employees")
    employees = c.fetchall()

    c.execute("""
    SELECT employee_id,date,session
    FROM attendance
    WHERE date LIKE ?
    """,(month+"%",))

    records = c.fetchall()

    conn.close()

    data = {}

    for e in employees:

        data[e[0]] = {}

    for r in records:

        emp = r[0]
        date = r[1]
        session = r[2]

        if session == "full":
            val = 1
        else:
            val = 0.5

        data[emp][date] = val

    return render_template(
        "report_detail.html",
        employees=employees,
        day_list=day_list,
        data=data,
        month=month
    )

@app.route("/report-summary")
def report():

    month = datetime.now().strftime("%Y-%m")

    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""
    SELECT employees.name,
           SUM(
               CASE
                   WHEN attendance.session='full' THEN 1
                   ELSE 0.5
               END
           )
    FROM attendance
    JOIN employees
    ON employees.id = attendance.employee_id
    WHERE attendance.date LIKE ?
    GROUP BY employees.name
    """, (month+"%",))

    data = c.fetchall()

    conn.close()

    return render_template("report.html", data=data)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)