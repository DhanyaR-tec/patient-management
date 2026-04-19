from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
import joblib
model = joblib.load("model.pkl")
app = Flask(__name__)
app.secret_key = "change_this_secret_key"

# ---------- DB helpers ----------
DB_PATH = os.path.join(os.path.dirname(__file__), "patient_management.db")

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
    conn.close()

    if not patient:
        flash("Patient not found.", "danger")
        return redirect(url_for("patients_list"))

    return render_template("view_patient.html", patient=patient)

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

# ---------------- PREDICTION (Placeholder) ----------------
@app.route('/predict/<int:patient_id>')
def predict_patient(patient_id):
    conn = sqlite3.connect("patient_management.db")
    cursor = conn.cursor()

    # fetch patient details
    cursor.execute("""SELECT name, age, pregnancies, glucose, blood_pressure, 
                      skin_thickness, insulin, bmi, diabetes_pedigree_function 
                      FROM patients WHERE id=?""", (patient_id,))
    patient = cursor.fetchone()
    conn.close()

    if patient:
        # unpack data
        name, age, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf = patient

        # prepare features for model
        features = [[pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf, age]]
        prediction = model.predict(features)[0]

        result = "Diabetic" if prediction == 1 else "Non-Diabetic"

        return render_template("result.html", prediction=result, name=name, age=age)
    else:
        return "Patient not found!"
@app.route('/predict_form')
def show_predict_form():
    if "user_id" not in session:
        return redirect(url_for("login"))
    return render_template("predict.html")    
@app.route('/predict', methods=['POST'])
def predict():
    try:
        # Get form data
        name = request.form['name']
        age = int(request.form['age'])
        pregnancies = int(request.form['pregnancies'])
        glucose = float(request.form['glucose'])
        blood_pressure = float(request.form['blood_pressure'])
        skin_thickness = float(request.form['skin_thickness'])
        insulin = float(request.form['insulin'])
        bmi = float(request.form['bmi'])
        dpf = float(request.form['diabetes_pedigree_function'])

        # Features for prediction
        features = [[pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf, age]]
        prediction = model.predict(features)[0]

        result = "Diabetic" if prediction == 1 else "Non-Diabetic"

        # Save to database
        conn = sqlite3.connect("patient_management.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO predictions 
            (name, age, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, diabetes_pedigree_function, result)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, age, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf, result))
        conn.commit()
        conn.close()

        # Show result page
        return render_template("result.html", prediction=result, name=name, age=age)

    except Exception as e:
        return f"Error occurred: {str(e)}"

# Route to fetch a patient's prediction details
@app.route('/predict_patient/<int:patient_id>')
def show_predict_patient(patient_id):   # ✅ changed function name
    conn = sqlite3.connect("patient_management.db")
    cursor = conn.cursor()

    # fetch patient details
    cursor.execute("""
        SELECT name, age, pregnancies, glucose, blood_pressure,
               skin_thickness, insulin, bmi, diabetes_pedigree_function
        FROM patients WHERE id = ?
    """, (patient_id,))
    patient = cursor.fetchone()
    conn.close()

    if patient:
        return render_template("predict_patient.html", patient=patient)
    else:
        return f"No patient found with ID {patient_id}"
    patient = cursor.fetchone()
    conn.close()

    if patient:
        # unpack data
        name, age, pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf = patient

        # prepare features for model
        features = [[pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, dpf, age]]
        prediction = model.predict(features)[0]

        result = "Diabetic" if prediction == 1 else "Non-Diabetic"

        # show result page
        return render_template("result.html", prediction=result, name=name, age=age)
    else:
        return "Patient not found!"          

    







# ---------------- RUN ----------------
def create_predictions_table():
    conn = get_db_connection()
    conn.execute("""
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
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );
    """)
    conn.commit()
    conn.close()
if __name__ == "__main__":
    app.run(debug=True)    
    
    