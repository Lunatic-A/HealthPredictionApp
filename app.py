from flask import Flask, render_template, request, redirect, flash
import sqlite3
from datetime import datetime
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from flask import send_file
import pickle

try:
    with open("health_model.pkl", "rb") as f:
        model = pickle.load(f)
except FileNotFoundError:
    model = None

app = Flask(__name__)
app.secret_key = "health_app_secret"

def generate_health_remark(glucose, haemoglobin, cholesterol):

    if model is None:
        return "Model not loaded"

    try:
        prediction = model.predict([
            [
                float(glucose),
                float(haemoglobin),
                float(cholesterol)
            ]
        ])

        return prediction[0]

    except Exception as e:
        print(e)
        return "Prediction unavailable"

@app.route('/', methods=['GET', 'POST'])
def home():

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']
        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        # DOB validation
        selected_date = datetime.strptime(dob, "%Y-%m-%d")
        if selected_date > datetime.now():
            return "Date of Birth cannot be in the future"
        if not fullname:
            return "Name is required"
        if '@' not in email:
            return "Invalid Email"
        try:
            float(glucose)
            float(haemoglobin)
            float(cholesterol)
        except ValueError:
            return "Blood values must be numeric"

        # Generate prediction
        remarks = generate_health_remark(glucose, haemoglobin, cholesterol)

        # Insert into DB
        conn = sqlite3.connect('database.db')
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO patients(
                fullname,
                dob,
                email,
                glucose,
                haemoglobin,
                cholesterol,
                remarks
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol,
            remarks
        ))

        conn.commit()
        conn.close()

        flash("Patient record submitted successfully!")
        return redirect('/records')

    # Fetch records
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()

    conn.close()

    return render_template('index.html', patients=patients)

@app.route('/delete/<int:id>')
def delete_patient(id):

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM patients WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    flash("Patient record deleted successfully!")
    return redirect('/records')

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']
        glucose = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        remarks = generate_health_remark(
            glucose,
            haemoglobin,
            cholesterol
        )

        cursor.execute("""
            UPDATE patients
            SET fullname=?,
                dob=?,
                email=?,
                glucose=?,
                haemoglobin=?,
                cholesterol=?,
                remarks=?
            WHERE id=?
        """,
        (
            fullname,
            dob,
            email,
            glucose,
            haemoglobin,
            cholesterol,
            remarks,
            id
        ))

        conn.commit()
        conn.close()

        flash("Patient record updated successfully!")
        return redirect('/records')

    cursor.execute(
        "SELECT * FROM patients WHERE id=?",
        (id,)
    )

    patient = cursor.fetchone()

    conn.close()

    return render_template(
        'edit.html',
        patient=patient
    )

@app.route('/graph')
def graph():

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT remarks FROM patients")
    data = cursor.fetchall()

    conn.close()

    remarks_count = {}

    for row in data:
        remark = row[0]

        if remark is None or str(remark).strip() == "":
            remark = "Prediction unavailable"

        if remark in remarks_count:
            remarks_count[remark] += 1
        else:
            remarks_count[remark] = 1

    labels = [str(label) for label in remarks_count.keys()]
    values = list(remarks_count.values())

    if not data:
        return "No patient data available for graph"

    plt.figure(figsize=(8, 5))
    plt.bar(labels, values)

    plt.title("Health Prediction Summary")
    plt.xlabel("Prediction")
    plt.ylabel("Number of Patients")

    plt.xticks(rotation=15)

    graph_path = "static/graph.png"

    plt.tight_layout()
    plt.savefig(graph_path)
    plt.close()

    return render_template(
    "graph.html",
    graph_url=graph_path
)

@app.route('/download/<int:id>')
def download_report(id):

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM patients WHERE id=?", (id,))
    patient = cursor.fetchone()
    conn.close()

    if not patient:
        return "Record not found"

    filename = f"patient_{id}.pdf"
    file_path = filename

    c = canvas.Canvas(file_path, pagesize=letter)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(200, 750, "Patient Health Report")

    c.setFont("Helvetica", 12)
    c.drawString(100, 700, f"Name: {patient[1]}")
    c.drawString(100, 680, f"DOB: {patient[2]}")
    c.drawString(100, 660, f"Email: {patient[3]}")
    c.drawString(100, 640, f"Glucose: {patient[4]}")
    c.drawString(100, 620, f"Haemoglobin: {patient[5]}")
    c.drawString(100, 600, f"Cholesterol: {patient[6]}")
    c.drawString(100, 580, f"Remarks: {patient[7]}")

    c.save()

    return send_file(file_path, as_attachment=True)

@app.route('/records')
def records():

    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()

    conn.close()

    return render_template('records.html', patients=patients)

if __name__ == '__main__':
    app.run(debug=True)