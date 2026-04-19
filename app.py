from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
import sqlite3
import os
import joblib
import traceback

# --- Config ---
app = Flask(__name__)
app.secret_key = "change_this_secret_key"

# DB path (use the same filename you already use)
DB_PATH = os.path.join(os.path.dirname(__file__), "patient_management.db")

# Load model (ensure model.pkl exists in project folder)
model = joblib.load("model.pkl")

# ---------- DB helpers ----------
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    conn = get_db_connection()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT,
        symptoms TEXT,
        history TEXT,
        hereditary TEXT,
        date_registered TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        appointment_date TEXT,
        doctor_name TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        risk_level TEXT,
        prediction TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );

    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        name TEXT,
        age INTEGER,
        pregnancies INTEGER,
        glucose REAL,
        blood_pressure REAL,
        skin_thickness REAL,
        insulin REAL,
        bmi REAL,
        diabetes_pedigree_function REAL,
        result TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    );
    """)
    conn.commit()
    conn.close()

# create tables on first run
init_db()

# ---------- ROUTES ----------
@app.route("/")
def home():
    return redirect(url_for("login"))

# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash("Login successful!", "success")
            return redirect(url_for("patients_list"))
        else:
            flash("Invalid username or password", "danger")
            return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

# ---------------- PATIENT REGISTRATION ----------------
@app.route("/register", methods=["GET", "POST"])
def register_patient():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "0").strip()
        gender = request.form.get("gender", "").strip()
        symptoms = request.form.get("symptoms", "").strip()
        history = request.form.get("history", "").strip()
        hereditary = request.form.get("hereditary", "").strip()

        if not name or not age:
            flash("Name and Age are required.", "danger")
            return redirect(url_for("register_patient"))

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO patients (name, age, gender, symptoms, history, hereditary) VALUES (?, ?, ?, ?, ?, ?)",
            (name, int(age), gender, symptoms, history, hereditary)
        )
        conn.commit()
        conn.close()
        flash("Patient registered successfully.", "success")
        return redirect(url_for("patients_list"))

    return render_template("registration.html")

# ---------------- PATIENTS LIST ----------------
@app.route("/patients")
def patients_list():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM patients ORDER BY date_registered DESC").fetchall()
    conn.close()
    return render_template("patients.html", patients=rows)

# ---------------- VIEW PATIENT ----------------
@app.route("/patients/<int:patient_id>")
def view_patient(patient_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    # prediction history for this patient
    predictions = conn.execute("""
        SELECT id, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, diabetes_pedigree_function, result, created_at
        FROM predictions WHERE patient_id = ? ORDER BY created_at DESC
    """, (patient_id,)).fetchall()
    conn.close()

    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients_list"))

    return render_template("view_patient.html", patient=patient, predictions=predictions)

# ---------------- EDIT PATIENT ----------------
@app.route("/patients/<int:patient_id>/edit", methods=["GET", "POST"])
def edit_patient(patient_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()

    if not patient:
        conn.close()
        flash("Patient not found.", "danger")
        return redirect(url_for("patients_list"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age", "0").strip()
        gender = request.form.get("gender", "").strip()
        symptoms = request.form.get("symptoms", "").strip()
        history = request.form.get("history", "").strip()
        hereditary = request.form.get("hereditary", "").strip()

        if not name or not age:
            flash("Name and Age are required.", "danger")
            return redirect(url_for("edit_patient", patient_id=patient_id))

        conn.execute(
            "UPDATE patients SET name=?, age=?, gender=?, symptoms=?, history=?, hereditary=? WHERE id=?",
            (name, int(age), gender, symptoms, history, hereditary, patient_id)
        )
        conn.commit()
        conn.close()

        flash("Patient updated successfully.", "success")
        return redirect(url_for("patients_list"))

    conn.close()
    return render_template("edit_patient.html", patient=patient)

# ---------------- DELETE PATIENT ----------------
@app.route("/patients/<int:patient_id>/delete", methods=["POST"])
def delete_patient(patient_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()

    flash("Patient deleted successfully.", "info")
    return redirect(url_for("patients_list"))

# ---------------- PREDICTION (clean single flow) ----------------
@app.route('/predict_form/<int:patient_id>')
def show_predict_form(patient_id):
    """Render the prediction input form for a patient (GET)."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    patient = conn.execute("SELECT id, name, age, gender FROM patients WHERE id = ?", (patient_id,)).fetchone()
    conn.close()
    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients_list"))

    # patient is sqlite3.Row, pass to template
    return render_template("predict.html", patient=patient)


@app.route('/predict_diabetes', methods=['POST'])
def predict_diabetes():
    """Handle form submission: run model, save to predictions table, show result."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        # read form inputs (names must match predict.html)
        patient_id = int(request.form['patient_id'])
        pregnancies = float(request.form.get('pregnancies', 0))
        glucose = float(request.form.get('glucose', 0))
        blood_pressure = float(request.form.get('blood_pressure', 0))
        skin_thickness = float(request.form.get('skin_thickness', 0))
        insulin = float(request.form.get('insulin', 0))
        bmi = float(request.form.get('bmi', 0))
        dpf = float(request.form.get('diabetes_pedigree_function', 0))
        age = float(request.form.get('age', 0))

        # Prepare features - make sure the order matches model training
        X = [[pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf, age]]
        raw = model.predict(X)[0]
        prediction_text = "Diabetic" if int(raw) == 1 else "Non-Diabetic"

        # Save into predictions table (linked to patient_id)
        conn = get_db_connection()
        conn.execute("""
            INSERT INTO predictions
            (patient_id, name, age, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, diabetes_pedigree_function, result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            patient_id,
            request.form.get('name', ''),
            int(age),
            int(pregnancies),
            float(glucose),
            float(blood_pressure),
            float(skin_thickness),
            float(insulin),
            float(bmi),
            float(dpf),
            prediction_text
        ))
        conn.commit()
        conn.close()

        # fetch patient basic info for display
        conn = get_db_connection()
        patient = conn.execute("SELECT id, name, age FROM patients WHERE id = ?", (patient_id,)).fetchone()
        conn.close()

        payload = {
            "pregnancies": pregnancies, "glucose": glucose, "blood_pressure": blood_pressure,
            "skin_thickness": skin_thickness, "insulin": insulin, "bmi": bmi, "dpf": dpf, "age": age
        }

        return render_template("result.html", prediction=prediction_text, patient=patient, payload=payload)

    except Exception as e:
        traceback.print_exc()
        flash(f"Error during prediction: {e}", "danger")
        return redirect(url_for("patients_list"))

# ---------------- APPOINTMENTS ----------------
@app.route("/appointments/new", methods=["GET", "POST"])
def appointment_new():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        patient_id = request.form["patient_id"]
        appointment_date = request.form["appointment_date"]
        doctor_name = request.form["doctor_name"]

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO appointments (patient_id, appointment_date, doctor_name) VALUES (?, ?, ?)",
            (patient_id, appointment_date, doctor_name)
        )
        conn.commit()
        conn.close()
        flash("Appointment scheduled.", "success")
        return redirect(url_for("appointments_list"))

    conn = get_db_connection()
    pts = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    conn.close()
    return render_template("appointment_new.html", patients=pts)

@app.route("/appointments")
def appointments_list():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    rows = conn.execute("""
        SELECT a.id, a.patient_id, a.appointment_date, a.doctor_name, p.name AS patient_name
        FROM appointments a
        LEFT JOIN patients p ON p.id = a.patient_id
        ORDER BY a.appointment_date DESC
    """).fetchall()
    conn.close()
    return render_template("appointments.html", appointments=rows)

# ---------------- REPORTS ----------------
@app.route("/reports")
def reports_list():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    rows = conn.execute("""
        SELECT r.id, r.risk_level, r.prediction, r.created_at, p.name AS patient_name
        FROM reports r
        LEFT JOIN patients p ON p.id = r.patient_id
        ORDER BY r.created_at DESC
    """).fetchall()
    conn.close()
    return render_template("reports.html", reports=rows)

@app.route("/reports/new", methods=["GET", "POST"])
def report_new():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        patient_id = request.form["patient_id"]
        risk_level = request.form["risk_level"]
        prediction = request.form["prediction"]

        conn = get_db_connection()
        conn.execute(
            "INSERT INTO reports (patient_id, risk_level, prediction) VALUES (?, ?, ?)",
            (patient_id, risk_level, prediction)
        )
        conn.commit()
        conn.close()
        flash("Report created successfully.", "success")
        return redirect(url_for("reports_list"))

    conn = get_db_connection()
    patients = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    conn.close()
    return render_template("report_new.html", patients=patients)

@app.route("/reports/<int:report_id>/edit", methods=["GET", "POST"])
def edit_report(report_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    report = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()

    if not report:
        conn.close()
        flash("Report not found.", "danger")
        return redirect(url_for("reports_list"))

    if request.method == "POST":
        patient_id = request.form["patient_id"]
        risk_level = request.form["risk_level"]
        prediction = request.form["prediction"]

        conn.execute(
            "UPDATE reports SET patient_id=?, risk_level=?, prediction=? WHERE id=?",
            (patient_id, risk_level, prediction, report_id)
        )
        conn.commit()
        conn.close()

        flash("Report updated successfully.", "success")
        return redirect(url_for("reports_list"))

    patients = conn.execute("SELECT id, name FROM patients ORDER BY name").fetchall()
    conn.close()
    return render_template("edit_report.html", report=report, patients=patients)

@app.route("/reports/<int:report_id>/delete", methods=["POST"])
def delete_report(report_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))
    conn.commit()
    conn.close()
    

    flash("Report deleted successfully.", "info")
    return redirect(url_for("reports_list"))

# ---------------- RUN ----------------
if __name__ == "__main__":
    # ensure predictions table exists (init_db already created it, but keep safe)
    init_db()
    app.run(debug=True)