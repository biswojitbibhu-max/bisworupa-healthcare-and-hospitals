from flask import Flask, render_template, request, redirect, url_for, flash
from database import get_db, init_db
from datetime import datetime

app = Flask(__name__)


# Needed for Flask flash messages
app.secret_key = "hospital-secret-key"

# Initialize database
init_db()


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():
    return render_template("index.html")


# =========================================================
# ABOUT US
# =========================================================

@app.route("/about-us")
def about_us():
    return render_template("about_us.html")


# =========================================================
# INTERNATIONAL PATIENTS
# =========================================================

@app.route("/international-patients", methods=["GET", "POST"])
def international_patients():

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        country = request.form.get("country")
        treatment = request.form.get("treatment")
        message = request.form.get("message")

        conn = get_db()

        conn.execute("""
            INSERT INTO international_patients
            (name, email, phone, country, treatment, message)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            name,
            email,
            phone,
            country,
            treatment,
            message
        ))

        conn.commit()
        conn.close()

        flash("Your request has been submitted successfully.")

        return redirect(url_for("international_patients"))

    return render_template("international_patients.html")


# =========================================================
# PAY ONLINE
# =========================================================

@app.route("/pay-online", methods=["GET", "POST"])
def pay_online():

    if request.method == "POST":

        patient_name = request.form.get("patient_name")
        phone = request.form.get("phone")
        amount = request.form.get("amount")

        conn = get_db()

        conn.execute("""
            INSERT INTO payments
            (patient_name, phone, amount, payment_status)
            VALUES (?, ?, ?, ?)
        """, (
            patient_name,
            phone,
            amount,
            "Pending"
        ))

        conn.commit()
        conn.close()

        flash("Payment request submitted successfully.")

        return redirect(url_for("pay_online"))

    return render_template("pay_online.html")


# =========================================================
# ONLINE LAB REPORTS
# =========================================================

@app.route("/online-lab-reports", methods=["GET", "POST"])
def online_lab_reports():

    report = None

    if request.method == "POST":

        report_number = request.form.get("report_number")

        conn = get_db()

        report = conn.execute("""
            SELECT *
            FROM lab_reports
            WHERE report_number = ?
        """, (report_number,)).fetchone()

        conn.close()

        if not report:
            flash("Lab report not found.")

    return render_template(
        "online_lab_reports.html",
        report=report
    )


# =========================================================
# CAREERS
# =========================================================

@app.route("/careers")
def careers():

    conn = get_db()

    jobs = conn.execute("""
        SELECT *
        FROM careers
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "careers.html",
        jobs=jobs
    )


# =========================================================
# LOCATION
# =========================================================

@app.route("/location")
def location():
    return render_template("location.html")


# =========================================================
# CONTACT
# =========================================================

@app.route("/contact")
def contact():

    conn = get_db()

    contact_info = conn.execute("""
        SELECT *
        FROM contact_info
        LIMIT 1
    """).fetchone()

    conn.close()

    return render_template(
        "contact.html",
        contact_info=contact_info
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    conn = get_db()

    patients = conn.execute("""
        SELECT COUNT(*) AS count
        FROM patients
    """).fetchone()["count"]

    doctors = conn.execute("""
        SELECT COUNT(*) AS count
        FROM doctors
    """).fetchone()["count"]

    appointments = conn.execute("""
        SELECT COUNT(*) AS count
        FROM appointments
    """).fetchone()["count"]

    medicines = conn.execute("""
        SELECT COUNT(*) AS count
        FROM medicines
    """).fetchone()["count"]

    recent_appointments = conn.execute("""
        SELECT
            appointments.*,
            patients.name AS patient_name,
            doctors.name AS doctor_name
        FROM appointments

        JOIN patients
            ON appointments.patient_id = patients.id

        JOIN doctors
            ON appointments.doctor_id = doctors.id

        ORDER BY
            appointments.appointment_date DESC,
            appointments.appointment_time DESC

        LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        patients=patients,
        doctors=doctors,
        appointments=appointments,
        medicines=medicines,
        recent_appointments=recent_appointments
    )


# =========================================================
# PATIENTS
# =========================================================

@app.route("/patients")
def patients():

    conn = get_db()

    patients = conn.execute("""
        SELECT *
        FROM patients
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "patients.html",
        patients=patients
    )


# =========================================================
# ADD PATIENT
# =========================================================

@app.route("/patients/add", methods=["GET", "POST"])
def add_patient():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        disease = request.form.get("disease", "").strip()

        if not name or not age or not gender:

            flash(
                "Name, age and gender are required.",
                "danger"
            )

            return render_template(
                "add_patient.html"
            )

        try:
            age = int(age)

            if age < 0:
                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid age.",
                "danger"
            )

            return render_template(
                "add_patient.html"
            )

        conn = get_db()

        conn.execute("""
            INSERT INTO patients (
                name,
                age,
                gender,
                phone,
                email,
                address,
                disease
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            age,
            gender,
            phone,
            email,
            address,
            disease
        ))

        conn.commit()
        conn.close()

        flash(
            "Patient added successfully!",
            "success"
        )

        return redirect(
            url_for("patients")
        )

    return render_template(
        "add_patient.html"
    )


# =========================================================
# DELETE PATIENT
# =========================================================

@app.route(
    "/patients/delete/<int:id>",
    methods=["GET", "POST"]
)
def delete_patient(id):

    conn = get_db()

    patient = conn.execute("""
        SELECT id
        FROM patients
        WHERE id = ?
    """, (id,)).fetchone()

    if not patient:

        conn.close()

        flash(
            "Patient not found.",
            "danger"
        )

        return redirect(
            url_for("patients")
        )

    # Delete appointments belonging to patient
    conn.execute("""
        DELETE FROM appointments
        WHERE patient_id = ?
    """, (id,))

    # Delete bills belonging to patient
    conn.execute("""
        DELETE FROM bills
        WHERE patient_id = ?
    """, (id,))

    # Delete patient
    conn.execute("""
        DELETE FROM patients
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    flash(
        "Patient deleted successfully!",
        "success"
    )

    return redirect(
        url_for("patients")
    )


# =========================================================
# DOCTORS
# =========================================================

@app.route("/doctors")
def doctors():

    conn = get_db()

    doctors = conn.execute("""
        SELECT *
        FROM doctors
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "doctors.html",
        doctors=doctors
    )


# =========================================================
# ADD DOCTOR
# =========================================================

@app.route("/doctors/add", methods=["GET", "POST"])
def add_doctor():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        specialization = request.form.get(
            "specialization",
            ""
        ).strip()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        if not name or not specialization:

            flash(
                "Name and specialization are required.",
                "danger"
            )

            return render_template(
                "add_doctor.html"
            )

        conn = get_db()

        conn.execute("""
            INSERT INTO doctors (
                name,
                specialization,
                phone,
                email
            )
            VALUES (?, ?, ?, ?)
        """, (
            name,
            specialization,
            phone,
            email
        ))

        conn.commit()
        conn.close()

        flash(
            "Doctor added successfully!",
            "success"
        )

        return redirect(
            url_for("doctors")
        )

    return render_template(
        "add_doctor.html"
    )


# =========================================================
# DELETE DOCTOR
# =========================================================

@app.route(
    "/doctors/delete/<int:id>",
    methods=["GET", "POST"]
)
def delete_doctor(id):

    conn = get_db()

    doctor = conn.execute("""
        SELECT id
        FROM doctors
        WHERE id = ?
    """, (id,)).fetchone()

    if not doctor:

        conn.close()

        flash(
            "Doctor not found.",
            "danger"
        )

        return redirect(
            url_for("doctors")
        )

    # Delete doctor's appointments
    conn.execute("""
        DELETE FROM appointments
        WHERE doctor_id = ?
    """, (id,))

    # Delete doctor
    conn.execute("""
        DELETE FROM doctors
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    flash(
        "Doctor deleted successfully!",
        "success"
    )

    return redirect(
        url_for("doctors")
    )


# =========================================================
# APPOINTMENTS
# =========================================================

@app.route("/appointments")
def appointments():

    conn = get_db()

    appointments = conn.execute("""
        SELECT
            appointments.*,
            patients.name AS patient_name,
            doctors.name AS doctor_name,
            doctors.specialization
        FROM appointments
        JOIN patients
            ON appointments.patient_id = patients.id
        JOIN doctors
            ON appointments.doctor_id = doctors.id
        ORDER BY
            appointments.appointment_date DESC,
            appointments.appointment_time DESC
    """).fetchall()

    conn.close()

    return render_template(
        "appointments.html",
        appointments=appointments
    )


# =========================================================
# ADD APPOINTMENT
# =========================================================

@app.route(
    "/appointments/add",
    methods=["GET", "POST"]
)
def add_appointment():

    conn = get_db()

    patients = conn.execute("""
        SELECT *
        FROM patients
        ORDER BY name
    """).fetchall()

    doctors = conn.execute("""
        SELECT *
        FROM doctors
        ORDER BY name
    """).fetchall()

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id"
        )

        doctor_id = request.form.get(
            "doctor_id"
        )

        appointment_date = request.form.get(
            "date"
        )

        appointment_time = request.form.get(
            "time"
        )

        if (
            not patient_id
            or not doctor_id
            or not appointment_date
            or not appointment_time
        ):

            conn.close()

            flash(
                "All appointment fields are required.",
                "danger"
            )

            return render_template(
                "add_appointment.html",
                patients=patients,
                doctors=doctors
            )

        # Check patient
        patient = conn.execute("""
            SELECT id
            FROM patients
            WHERE id = ?
        """, (patient_id,)).fetchone()

        if not patient:

            conn.close()

            flash(
                "Patient not found.",
                "danger"
            )

            return render_template(
                "add_appointment.html",
                patients=patients,
                doctors=doctors
            )

        # Check doctor
        doctor = conn.execute("""
            SELECT id
            FROM doctors
            WHERE id = ?
        """, (doctor_id,)).fetchone()

        if not doctor:

            conn.close()

            flash(
                "Doctor not found.",
                "danger"
            )

            return render_template(
                "add_appointment.html",
                patients=patients,
                doctors=doctors
            )

        # Check whether doctor is already booked
        existing = conn.execute("""
            SELECT id
            FROM appointments
            WHERE doctor_id = ?
            AND appointment_date = ?
            AND appointment_time = ?
            AND status != 'Cancelled'
        """, (
            doctor_id,
            appointment_date,
            appointment_time
        )).fetchone()

        if existing:

            conn.close()

            flash(
                "Doctor is already booked at this date and time.",
                "danger"
            )

            return render_template(
                "add_appointment.html",
                patients=patients,
                doctors=doctors
            )

        conn.execute("""
            INSERT INTO appointments (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            patient_id,
            doctor_id,
            appointment_date,
            appointment_time,
            "Scheduled"
        ))

        conn.commit()
        conn.close()

        flash(
            "Appointment booked successfully!",
            "success"
        )

        return redirect(
            url_for("appointments")
        )

    conn.close()

    return render_template(
        "add_appointment.html",
        patients=patients,
        doctors=doctors
    )


# =========================================================
# DELETE APPOINTMENT
# =========================================================

@app.route(
    "/appointments/delete/<int:id>",
    methods=["GET", "POST"]
)
def delete_appointment(id):

    conn = get_db()

    appointment = conn.execute("""
        SELECT id
        FROM appointments
        WHERE id = ?
    """, (id,)).fetchone()

    if not appointment:

        conn.close()

        flash(
            "Appointment not found.",
            "danger"
        )

        return redirect(
            url_for("appointments")
        )

    conn.execute("""
        DELETE FROM appointments
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    flash(
        "Appointment deleted successfully!",
        "success"
    )

    return redirect(
        url_for("appointments")
    )


# =========================================================
# MEDICINES
# =========================================================

@app.route("/medicines")
def medicines():

    conn = get_db()

    medicines = conn.execute("""
        SELECT *
        FROM medicines
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "medicines.html",
        medicines=medicines
    )


# =========================================================
# ADD MEDICINE
# =========================================================

@app.route(
    "/medicines/add",
    methods=["GET", "POST"]
)
def add_medicine():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        category = request.form.get(
            "category",
            ""
        ).strip()

        quantity = request.form.get(
            "quantity",
            "0"
        ).strip()

        price = request.form.get(
            "price",
            "0"
        ).strip()

        if not name:

            flash(
                "Medicine name is required.",
                "danger"
            )

            return render_template(
                "add_medicine.html"
            )

        try:

            quantity = int(quantity)
            price = float(price)

            if quantity < 0 or price < 0:
                raise ValueError

        except ValueError:

            flash(
                "Please enter a valid quantity and price.",
                "danger"
            )

            return render_template(
                "add_medicine.html"
            )

        conn = get_db()

        conn.execute("""
            INSERT INTO medicines (
                name,
                category,
                quantity,
                price
            )
            VALUES (?, ?, ?, ?)
        """, (
            name,
            category,
            quantity,
            price
        ))

        conn.commit()
        conn.close()

        flash(
            "Medicine added successfully!",
            "success"
        )

        return redirect(
            url_for("medicines")
        )

    return render_template(
        "add_medicine.html"
    )


# =========================================================
# DELETE MEDICINE
# =========================================================

@app.route(
    "/medicines/delete/<int:id>",
    methods=["GET", "POST"]
)
def delete_medicine(id):

    conn = get_db()

    medicine = conn.execute("""
        SELECT id
        FROM medicines
        WHERE id = ?
    """, (id,)).fetchone()

    if not medicine:

        conn.close()

        flash(
            "Medicine not found.",
            "danger"
        )

        return redirect(
            url_for("medicines")
        )

    conn.execute("""
        DELETE FROM medicines
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    flash(
        "Medicine deleted successfully!",
        "success"
    )

    return redirect(
        url_for("medicines")
    )


# =========================================================
# BILLING
# =========================================================

@app.route("/billing")
def billing():

    conn = get_db()

    bills = conn.execute("""
        SELECT
            bills.*,
            patients.name AS patient_name
        FROM bills
        JOIN patients
            ON bills.patient_id = patients.id
        ORDER BY bill_date DESC
    """).fetchall()

    conn.close()

    return render_template(
        "billing.html",
        bills=bills
    )


# =========================================================
# ADD BILL
# =========================================================

@app.route(
    "/billing/add",
    methods=["GET", "POST"]
)
def add_bill():

    conn = get_db()

    patients = conn.execute("""
        SELECT *
        FROM patients
        ORDER BY name
    """).fetchall()

    if request.method == "POST":

        patient_id = request.form.get(
            "patient_id"
        )

        amount = request.form.get(
            "amount",
            ""
        ).strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        if not patient_id or not amount:

            conn.close()

            flash(
                "Patient and amount are required.",
                "danger"
            )

            return render_template(
                "add_bill.html",
                patients=patients
            )

        try:

            amount = float(amount)

            if amount < 0:
                raise ValueError

        except ValueError:

            conn.close()

            flash(
                "Please enter a valid amount.",
                "danger"
            )

            return render_template(
                "add_bill.html",
                patients=patients
            )

        patient = conn.execute("""
            SELECT id
            FROM patients
            WHERE id = ?
        """, (patient_id,)).fetchone()

        if not patient:

            conn.close()

            flash(
                "Patient not found.",
                "danger"
            )

            return render_template(
                "add_bill.html",
                patients=patients
            )

        bill_date = datetime.now().strftime(
            "%Y-%m-%d"
        )

        conn.execute("""
            INSERT INTO bills (
                patient_id,
                amount,
                description,
                bill_date,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            patient_id,
            amount,
            description,
            bill_date,
            "Unpaid"
        ))

        conn.commit()
        conn.close()

        flash(
            "Bill created successfully!",
            "success"
        )

        return redirect(
            url_for("billing")
        )

    conn.close()

    return render_template(
        "add_bill.html",
        patients=patients
    )


# =========================================================
# DELETE BILL
# =========================================================

@app.route(
    "/billing/delete/<int:id>",
    methods=["GET", "POST"]
)
def delete_bill(id):

    conn = get_db()

    bill = conn.execute("""
        SELECT id
        FROM bills
        WHERE id = ?
    """, (id,)).fetchone()

    if not bill:

        conn.close()

        flash(
            "Bill not found.",
            "danger"
        )

        return redirect(
            url_for("billing")
        )

    conn.execute("""
        DELETE FROM bills
        WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    flash(
        "Bill deleted successfully!",
        "success"
    )

    return redirect(
        url_for("billing")
    )


# =========================================================
# 404 PAGE
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return """
        <h1>404 - Page Not Found</h1>
        <p>The requested page does not exist.</p>
        <a href="/">Go to Home</a>
    """, 404


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000, debug=True)