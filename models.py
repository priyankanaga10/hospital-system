import sqlite3


def get_connection():
    conn = sqlite3.connect("hospital.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():

    conn = get_connection()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS doctors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        specialization TEXT,
        consult_time INTEGER,
        password TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS patients(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT,
        doctor_id INTEGER,
        token_number INTEGER,
        email TEXT,
        status TEXT DEFAULT 'Waiting'
    )
    """)

    conn.commit()
    conn.close()


# ---------------- ADD DOCTOR ----------------

def add_doctor(name, specialization, consult_time, password):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO doctors (name, specialization, consult_time, password)
    VALUES (?, ?, ?, ?)
    """, (name, specialization, consult_time, password))

    conn.commit()
    conn.close()


# ---------------- GET DOCTORS ----------------

def get_all_doctors():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM doctors")

    doctors = cursor.fetchall()

    conn.close()

    return doctors


# ---------------- ADD PATIENT ----------------
def add_patient(name, phone, doctor_id, email):

    conn = get_connection()
    c = conn.cursor()

    # last token for this doctor
    c.execute("""
    SELECT MAX(token_number)
    FROM patients
    WHERE doctor_id = ?
    """, (doctor_id,))

    last_token = c.fetchone()[0]

    if last_token is None:
        token = 1
    else:
        token = last_token + 1

    c.execute("""
    INSERT INTO patients (name, phone, doctor_id, token_number, email)
    VALUES (?, ?, ?, ?, ?)
    """, (name, phone, doctor_id, token, email))

    conn.commit()

    # count patients ahead
    c.execute("""
    SELECT COUNT(*)
    FROM patients
    WHERE doctor_id = ?
    AND status = 'Waiting'
    AND token_number < ?
    """, (doctor_id, token))

    patients_ahead = c.fetchone()[0]

    # get consult time
    c.execute("""
    SELECT consult_time
    FROM doctors
    WHERE id = ?
    """, (doctor_id,))

    consult_time = c.fetchone()[0]

    waiting_time = patients_ahead * consult_time

    conn.close()

    return token, patients_ahead, waiting_time

   

# ---------------- GET PATIENTS ----------------

def get_all_patients():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        p.id,
        p.name,
        p.phone,
        p.email,
        p.token_number,
        p.status,
        p.doctor_id,
        d.name AS doctor_name,
        d.consult_time,

        (
            SELECT COUNT(*)
            FROM patients p2
            WHERE p2.doctor_id = p.doctor_id
            AND p2.status = 'Waiting'
            AND p2.token_number < p.token_number
        ) * d.consult_time AS waiting_time

    FROM patients p
    JOIN doctors d ON p.doctor_id = d.id
    WHERE p.status = 'Waiting'
    ORDER BY p.doctor_id, p.token_number
    """)

    patients = cursor.fetchall()

    conn.close()

    return patients


# ---------------- COMPLETE PATIENT ----------------

def complete_patient(patient_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE patients
    SET status='Completed'
    WHERE id=?
    """, (patient_id,))

    conn.commit()
    conn.close()