from flask import Flask, render_template, request, redirect, session
from models import *

from flask_mail import Mail, Message

app = Flask(__name__)
app.secret_key = "hospital_secret"

create_tables()

# EMAIL CONFIG
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "priyankanaga10@gmail.com"
app.config["MAIL_PASSWORD"] = "dvai tvml qopp nkil"

mail = Mail(app)


# ---------------- EMAIL NOTIFICATION ----------------

def notify_patient(patient, patients_ahead):

    email = patient["email"]
    token = patient["token_number"]

    if patients_ahead >= 3:
        message = f"""
Hello,

Your token number {token} is registered.

There are {patients_ahead} patients ahead of you.

Estimated waiting time: about 30 minutes.
"""

    elif patients_ahead == 1 or patients_ahead == 2:
        message = f"""
Hello,

Your turn is coming soon.

Estimated waiting time: about 10 minutes.

Please reach the hospital waiting area.
"""

    else:
        message = f"""
Hello,

Your token number {token} is next.

Please be ready and reach doctor room within 5 minutes.
"""

    msg = Message(
        "Hospital Queue Notification",
        sender="priyankanaga10@gmail.com",
        recipients=[email]
    )

    msg.body = message

    mail.send(msg)
def send_registration_email(email, token, patients_ahead, waiting_time):

    msg = Message(
        "Hospital Token Registered",
        sender="priyankanaga10@gmail.com",
        recipients=[email]
    )

    msg.body = f"""
Hello,

Your token number is {token}

Patients before you: {patients_ahead}

Estimated waiting time: {waiting_time} minutes.

Please wait until your turn.

Thank you.
"""

    mail.send(msg)

# ---------------- HOME ----------------

@app.route("/")
def home():

    doctors = get_all_doctors()
    patients = get_all_patients()

    doctor_count = len(doctors)

    # only waiting patients
    waiting_patients = [p for p in patients if p["status"] == "Waiting"]

    patient_count = len(waiting_patients)

    # current token = first waiting patient
    if waiting_patients:
        current_token = waiting_patients[0]["token_number"]
    else:
        current_token = 0

    waiting = patient_count

    return render_template(
        "dashboard.html",
        doctor_count=doctor_count,
        patient_count=patient_count,
        current_token=current_token,
        waiting=waiting
    )


# ---------------- ADD DOCTOR ----------------

@app.route("/add_doctor", methods=["GET","POST"])
def add_doctor_route():

    if request.method == "POST":

        add_doctor(
            request.form["name"],
            request.form["specialization"],
            request.form["consult_time"],
            request.form["password"]
        )

        return redirect("/view_doctors")

    return render_template("add_doctor.html")


# ---------------- VIEW DOCTORS ----------------

@app.route("/view_doctors")
def view_doctors():

    doctors = get_all_doctors()

    return render_template("view_doctors.html", doctors=doctors)


# ---------------- ADD PATIENT ----------------

@app.route("/add_patient", methods=["GET","POST"])
def add_patient_route():

    doctors = get_all_doctors()

    if request.method == "POST":

        name = request.form["name"]
        phone = request.form["phone"]
        doctor_id = request.form["doctor_id"]
        email = request.form["email"]
        token, patients_ahead, waiting_time = add_patient(name, phone, doctor_id, email)
        send_registration_email(email, token, patients_ahead, waiting_time)
 

        # send initial notification
        patients = get_all_patients()

        doctor_patients = [p for p in patients if p["doctor_id"] == int(doctor_id)]

        patients_ahead = len(doctor_patients) - 1

        notify_patient(
            {"email": email, "token_number": token},
            patients_ahead
        )

        return f"Patient Registered! Your token number is {token}"

    return render_template("add_patient.html", doctors=doctors)


# ---------------- VIEW PATIENTS ----------------

@app.route("/view_patients")
def view_patients():

    patients = get_all_patients()

    return render_template("view_patients.html", patients=patients)


# ---------------- DOCTOR LOGIN ----------------

@app.route("/doctor_login", methods=["GET","POST"])
def doctor_login():

    if request.method == "POST":

        name = request.form["name"]
        password = request.form["password"]

        doctors = get_all_doctors()

        for doctor in doctors:

            if doctor["name"] == name and doctor["password"] == password:

                session["doctor_id"] = doctor["id"]

                return redirect("/doctor_dashboard")

        return "Invalid Login"

    return render_template("doctor_login.html")


# ---------------- DOCTOR DASHBOARD ----------------
@app.route("/doctor_dashboard", methods=["GET","POST"])
def doctor_dashboard():

    if "doctor_id" not in session:
        return redirect("/doctor_login")

    doctor_id = session["doctor_id"]

    patients = get_all_patients()

    # filter only this doctor patients
    patients = [p for p in patients if p["doctor_id"] == doctor_id]

    if request.method == "POST":

        if patients:
            complete_patient(patients[0]["id"])

        patients = get_all_patients()
        patients = [p for p in patients if p["doctor_id"] == doctor_id]

        for index, patient in enumerate(patients):

            patients_ahead = index
            notify_patient(patient, patients_ahead)

    next_patient = patients[0] if patients else None
    current_token = next_patient["token_number"] if next_patient else 0


    return render_template(
        "doctor_dashboard.html",
        next_patient=next_patient
    )

@app.route("/tokens")
def tokens():
    data = get_current_patient()
    return render_template("current_tokens.html", data=data)
#----dusplay-----
@app.route("/display")
def display():

    patients = get_all_patients()

    next_patient = patients[0] if patients else None

    current_token = next_patient["token_number"] if next_patient else 0

    return render_template(
        "display.html",
        current_token=current_token,
        next_patient=next_patient
    )
#--complete---------------------
@app.route("/complete_patient/<int:patient_id>")
def complete_patient_route(patient_id):

    complete_patient(patient_id)

    return redirect("/view_patients")
#-------------get current pataint
def get_current_patient():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT doctors.name AS doctor_name,
               MIN(patients.token_number) AS current_token
        FROM patients
        JOIN doctors ON patients.doctor_id = doctors.id
        WHERE patients.status = 'Waiting'
        GROUP BY patients.doctor_id
    """)

    data = cursor.fetchall()

    conn.close()

    return data
#----------------------------token--
@app.route("/current_tokens")
def current_tokens():

    data = get_current_patient()

    return render_template(
        "current_tokens.html",
        data=data
    )

# ---------------- RUN ----------------

import os
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
