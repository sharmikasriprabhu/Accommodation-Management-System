import os
from io import BytesIO

import mysql.connector
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    send_file
)

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image
)


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)
app.secret_key = "hostel_project_secret"


# =========================================================
# MYSQL CONNECTION
# =========================================================

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="0507",
    database="hostel_allocation"
)

cursor = db.cursor()


# =========================================================
# ADMIN LOGIN
# =========================================================

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# =========================================================
# MAIN LOGIN PAGE
# =========================================================

@app.route("/")
def login():
    return render_template("login.html")


# =========================================================
# STUDENT LOGIN PAGE
# =========================================================

@app.route("/student-login")
def student_login_page():
    return render_template("student_login.html")


# =========================================================
# STUDENT LOGIN
# =========================================================

@app.route("/student-login", methods=["POST"])
def student_login():

    username = request.form["username"]
    password = request.form["password"]

    cursor.execute("""
        SELECT
            username,
            student_name,
            ug_pg,
            department,
            studying_year,
            room_no
        FROM student_master
        WHERE username = %s
        AND password = %s
    """, (username, password))

    student = cursor.fetchone()

    if student:

        session["username"] = student[0]
        session["student_name"] = student[1]
        session["ug_pg"] = student[2]
        session["department"] = student[3]
        session["studying_year"] = student[4]
        session["room_no"] = student[5]
        session["role"] = "student"

        return redirect("/student-dashboard")

    return render_template(
        "student_login.html",
        error="Invalid Username or Password"
    )


# =========================================================
# STUDENT DASHBOARD
# =========================================================

@app.route("/student-dashboard")
def student_dashboard():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/")

    username = session["username"]

    # Get latest allocation
    cursor.execute("""
        SELECT
            hostel_name,
            hostel_no,
            floor_no,
            room_no,
            allocation_date
        FROM hostel_allocation
        WHERE username = %s
        ORDER BY allocation_id DESC
        LIMIT 1
    """, (username,))

    allocation = cursor.fetchone()

    return render_template(
        "student_dashboard.html",
        allocation=allocation
    )


# =========================================================
# OLD DASHBOARD SUPPORT
# =========================================================

@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect("/")

    if session.get("role") == "student":
        return redirect("/student-dashboard")

    if session.get("role") == "admin":
        return redirect("/admin-dashboard")

    return redirect("/")


# =========================================================
# ADMIN LOGIN PAGE
# =========================================================

@app.route("/admin-login")
def admin_login_page():
    return render_template("admin_login.html")


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route("/admin-login", methods=["POST"])
def admin_login():

    username = request.form["username"]
    password = request.form["password"]

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:

        session["username"] = username
        session["role"] = "admin"
        session["admin_name"] = "Administrator"

        return redirect("/admin-dashboard")

    return render_template(
        "admin_login.html",
        error="Invalid Admin Username or Password"
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin-dashboard")
def admin_dashboard():

    if "username" not in session:
        return redirect("/admin-login")

    if session.get("role") != "admin":
        return redirect("/")

    # Total Hostels
    cursor.execute("""
        SELECT COUNT(DISTINCT hostel_no)
        FROM hostel_master
    """)
    total_hostels = cursor.fetchone()[0]

    # Total Rooms
    cursor.execute("""
        SELECT COUNT(*)
        FROM hostel_master
    """)
    total_rooms = cursor.fetchone()[0]

    # Allocated Students
    cursor.execute("""
        SELECT COUNT(*)
        FROM hostel_allocation
    """)
    allocated_students = cursor.fetchone()[0]

    # Completely Empty Rooms
    cursor.execute("""
        SELECT COUNT(*)
        FROM hostel_master
        WHERE room_count = 0
    """)
    available_rooms = cursor.fetchone()[0]

    # Occupied Rooms
    cursor.execute("""
        SELECT COUNT(*)
        FROM hostel_master
        WHERE room_count > 0
    """)
    occupied_rooms = cursor.fetchone()[0]

    return render_template(
        "admin_dashboard.html",
        total_hostels=total_hostels,
        total_rooms=total_rooms,
        allocated_students=allocated_students,
        available_rooms=available_rooms,
        occupied_rooms=occupied_rooms
    )


# =========================================================
# HOSTEL MASTER
# =========================================================

@app.route("/hostel-master")
def hostel_master():

    if "username" not in session:
        return redirect("/")

    if session.get("role") != "admin":
        return redirect("/student-dashboard")

    return render_template("hostel_master.html")


# =========================================================
# SAVE HOSTEL
# =========================================================

@app.route("/save-hostel", methods=["POST"])
def save_hostel():

    if session.get("role") != "admin":
        return redirect("/")

    academic_year = request.form["academic_year"]
    hostel_no = request.form["hostel_no"]
    hostel_name = request.form["hostel_name"]
    floor_no = request.form["floor_no"]
    room_no = request.form["room_no"]
    room_count = request.form["room_count"]

    cursor.execute("""
        INSERT INTO hostel_master
        (
            hostel_no,
            academic_year,
            hostel_name,
            floor_no,
            room_no,
            room_count
        )
        VALUES (%s,%s,%s,%s,%s,%s)
    """, (
        hostel_no,
        academic_year,
        hostel_name,
        floor_no,
        room_no,
        room_count
    ))

    db.commit()

    return redirect("/hostel-master")


# =========================================================
# STUDENT MASTER
# =========================================================

@app.route("/student-master")
def student_master():

    if "username" not in session:
        return redirect("/")

    if session.get("role") != "admin":
        return redirect("/student-dashboard")

    return render_template("student_master.html")


# =========================================================
# SAVE STUDENT
# =========================================================

@app.route("/save-student", methods=["POST"])
def save_student():

    if session.get("role") != "admin":
        return redirect("/")

    username = request.form["username"]
    password = request.form["password"]
    student_name = request.form["student_name"]
    ug_pg = request.form["ug_pg"]
    department = request.form["department"]
    studying_year = request.form["studying_year"]
    room_no = request.form["room_no"]

    cursor.execute("""
        INSERT INTO student_master
        (
            username,
            password,
            student_name,
            ug_pg,
            department,
            studying_year,
            room_no
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (
        username,
        password,
        student_name,
        ug_pg,
        department,
        studying_year,
        room_no
    ))

    db.commit()

    return redirect("/student-master")


# =========================================================
# STUDENT LIST
# =========================================================

@app.route("/student-list")
def student_list():

    if "username" not in session:
        return redirect("/")

    if session.get("role") != "admin":
        return redirect("/")

    cursor.execute("""
        SELECT
            username,
            student_name,
            ug_pg,
            department,
            studying_year,
            room_no
        FROM student_master
        ORDER BY student_name
    """)

    students = cursor.fetchall()

    return render_template(
        "student_list.html",
        students=students
    )


# =========================================================
# HOSTEL ALLOCATION PAGE
# =========================================================

@app.route("/allocation")
def allocation():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/admin-dashboard")

    cursor.execute("""
        SELECT DISTINCT hostel_name
        FROM hostel_master
        ORDER BY hostel_name
    """)

    hostels = cursor.fetchall()

    return render_template(
        "allocation.html",
        hostels=hostels
    )


# =========================================================
# AVAILABLE ROOMS
# =========================================================

@app.route("/available-rooms", methods=["POST"])
def available_rooms():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/")

    hostel_name = request.form["hostel_name"]
    floor_no = request.form["floor_no"]

    cursor.execute("""
        SELECT
            hostel_no,
            room_no,
            room_count
        FROM hostel_master
        WHERE hostel_name = %s
        AND floor_no = %s
        AND room_count < 4
        ORDER BY CAST(room_no AS UNSIGNED)
    """, (
        hostel_name,
        floor_no
    ))

    rooms = cursor.fetchall()

    return render_template(
        "available_rooms.html",
        hostel=hostel_name,
        rooms=rooms
    )


# =========================================================
# ALLOCATE ROOM
# =========================================================

@app.route("/allocate-room", methods=["POST"])
def allocate_room():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/")

    username = session["username"]

    hostel_no = request.form["hostel_no"]
    room_no = request.form["room_no"]

    # Get room details
    cursor.execute("""
        SELECT
            academic_year,
            hostel_name,
            floor_no,
            room_count
        FROM hostel_master
        WHERE hostel_no = %s
        AND room_no = %s
        LIMIT 1
    """, (
        hostel_no,
        room_no
    ))

    room = cursor.fetchone()

    if room is None:
        return "Room not found."

    academic_year = room[0]
    hostel_name = room[1]
    floor_no = room[2]
    room_count = room[3]

    # Room capacity
    if room_count >= 4:
        return "This room is already full."

    # Check existing allocation
    cursor.execute("""
        SELECT allocation_id
        FROM hostel_allocation
        WHERE username = %s
        LIMIT 1
    """, (username,))

    existing = cursor.fetchone()

    if existing:
        return "You have already allocated a room."

    # Update room count
    cursor.execute("""
        UPDATE hostel_master
        SET room_count = room_count + 1
        WHERE hostel_no = %s
        AND room_no = %s
        AND room_count < 4
    """, (
        hostel_no,
        room_no
    ))

    if cursor.rowcount == 0:
        db.rollback()
        return "Room is full or unavailable."

    # Save transaction
    cursor.execute("""
        INSERT INTO hostel_allocation
        (
            username,
            academic_year,
            hostel_name,
            hostel_no,
            floor_no,
            room_no,
            allocation_date
        )
        VALUES (%s,%s,%s,%s,%s,%s,CURDATE())
    """, (
        username,
        academic_year,
        hostel_name,
        hostel_no,
        floor_no,
        room_no
    ))

    # Update student room number
    cursor.execute("""
        UPDATE student_master
        SET room_no = %s
        WHERE username = %s
    """, (
        room_no,
        username
    ))

    db.commit()

    # Update session
    session["room_no"] = room_no

    return redirect("/my-room")


# =========================================================
# MY PROFILE
# =========================================================

@app.route("/my-profile")
def my_profile():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/")

    username = session["username"]

    cursor.execute("""
        SELECT
            s.username,
            s.student_name,
            s.ug_pg,
            s.department,
            s.studying_year,
            a.hostel_name,
            a.hostel_no,
            a.floor_no,
            a.room_no
        FROM student_master s
        LEFT JOIN hostel_allocation a
            ON s.username = a.username
        WHERE s.username = %s
        ORDER BY a.allocation_id DESC
        LIMIT 1
    """, (username,))

    student = cursor.fetchone()

    return render_template(
        "my_profile.html",
        student=student
    )


# =========================================================
# MY ROOM
# =========================================================

@app.route("/my-room")
def my_room():

    if "username" not in session:
        return redirect("/student-login")

    if session.get("role") != "student":
        return redirect("/")

    username = session["username"]

    cursor.execute("""
        SELECT
            academic_year,
            hostel_name,
            hostel_no,
            floor_no,
            room_no,
            allocation_date
        FROM hostel_allocation
        WHERE username = %s
        ORDER BY allocation_id DESC
        LIMIT 1
    """, (username,))

    room = cursor.fetchone()

    return render_template(
        "my_room.html",
        room=room
    )


# =========================================================
# ALLOCATION HISTORY
# =========================================================

@app.route("/history")
def history():

    if "username" not in session:
        return redirect("/admin-login")

    if session.get("role") != "admin":
        return redirect("/student-dashboard")

    cursor.execute("""
        SELECT
            username,
            hostel_name,
            hostel_no,
            floor_no,
            room_no,
            allocation_date
        FROM hostel_allocation
        ORDER BY allocation_date DESC,
                 allocation_id DESC
    """)

    data = cursor.fetchall()

    return render_template(
        "history.html",
        data=data
    )


# =========================================================
# REPORT PAGE - HOSTEL WISE
# =========================================================

@app.route("/report")
def report():

    if "username" not in session:
        return redirect("/admin-login")

    if session.get("role") != "admin":
        return redirect("/")

    # Get all hostels
    cursor.execute("""
        SELECT DISTINCT
            hostel_no,
            hostel_name
        FROM hostel_master
        ORDER BY hostel_no
    """)

    hostels = cursor.fetchall()

    return render_template(
        "report.html",
        hostels=hostels
    )


# =========================================================
# DOWNLOAD / VIEW HOSTEL-WISE PDF REPORT
# =========================================================

@app.route("/download-report")
def download_report():

    if "username" not in session:
        return redirect("/admin-login")

    if session.get("role") != "admin":
        return redirect("/")

    # -----------------------------------------------------
    # Get selected hostel number
    # -----------------------------------------------------

    hostel_no_selected = request.args.get("hostel_no")

    if not hostel_no_selected:
        return redirect("/report")

    # -----------------------------------------------------
    # Get selected hostel name
    # -----------------------------------------------------

    cursor.execute("""
        SELECT DISTINCT
            hostel_name
        FROM hostel_master
        WHERE hostel_no = %s
        LIMIT 1
    """, (hostel_no_selected,))

    hostel_result = cursor.fetchone()

    if hostel_result is None:
        return "Hostel not found."

    selected_hostel_name = hostel_result[0]

    # -----------------------------------------------------
    # Get allocation data for selected hostel only
    # -----------------------------------------------------

    cursor.execute("""
        SELECT
            s.student_name,
            a.username,
            a.hostel_name,
            a.hostel_no,
            a.floor_no,
            a.room_no,
            a.allocation_date
        FROM hostel_allocation a
        LEFT JOIN student_master s
            ON a.username = s.username
        WHERE a.hostel_no = %s
        ORDER BY a.allocation_date DESC,
                 a.allocation_id DESC
    """, (hostel_no_selected,))

    reports = cursor.fetchall()

    # =====================================================
    # A4 PORTRAIT
    # =====================================================

    A4_WIDTH = 210 * mm
    A4_HEIGHT = 297 * mm

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=(A4_WIDTH, A4_HEIGHT),
        rightMargin=10 * mm,
        leftMargin=10 * mm,
        topMargin=8 * mm,
        bottomMargin=10 * mm
    )

    # =====================================================
    # STYLES
    # =====================================================

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=15,
        leading=18,
        spaceAfter=4
    )

    hostel_style = ParagraphStyle(
        "HostelStyle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=11,
        leading=14,
        spaceAfter=5
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=9,
        leading=11,
        spaceAfter=8
    )

    story = []

    # =====================================================
    # COLLEGE LOGO - FULL PRINTABLE WIDTH
    # =====================================================

    logo_path = os.path.join(
        app.root_path,
        "static",
        "images",
        "college_logo.png"
    )

    if os.path.exists(logo_path):

        image_reader = ImageReader(logo_path)

        original_width, original_height = image_reader.getSize()

        logo_width = doc.width

        logo_height = (
            logo_width * original_height / original_width
        )

        logo = Image(
            logo_path,
            width=logo_width,
            height=logo_height
        )

        logo.hAlign = "CENTER"

        story.append(logo)

        story.append(
            Spacer(1, 6)
        )

    # =====================================================
    # REPORT TITLE
    # =====================================================

    story.append(
        Paragraph(
            "HOSTEL ROOM ALLOCATION REPORT",
            title_style
        )
    )

    # =====================================================
    # HOSTEL NAME
    # =====================================================

    story.append(
        Paragraph(
            "Hostel: "
            + str(selected_hostel_name)
            + " ("
            + str(hostel_no_selected)
            + ")",
            hostel_style
        )
    )

    story.append(
        Paragraph(
            "Allocated Student Details",
            subtitle_style
        )
    )

    # =====================================================
    # TABLE HEADER
    # =====================================================

    table_data = [
        [
            "S.No",
            "Student Name",
            "Username",
            "Hostel No",
            "Floor",
            "Room",
            "Date"
        ]
    ]

    # =====================================================
    # TABLE DATA
    # =====================================================

    for index, row in enumerate(reports, start=1):

        student_name = row[0] if row[0] else "-"
        username = row[1] if row[1] else "-"
        hostel_name = row[2] if row[2] else "-"
        hostel_no = row[3] if row[3] else "-"
        floor_no = row[4]
        room_no = row[5] if row[5] else "-"
        allocation_date = row[6] if row[6] else "-"

        # Floor display
        if floor_no == 0:

            floor_display = "Ground"

        elif floor_no == 1:

            floor_display = "First"

        elif floor_no == 2 and hostel_name == "Main Hostel":

            floor_display = "Sports Wing"

        else:

            floor_display = str(floor_no)

        table_data.append([
            str(index),
            student_name,
            username,
            hostel_no,
            floor_display,
            room_no,
            str(allocation_date)
        ])

    # =====================================================
    # TABLE
    # =====================================================

    table = Table(
        table_data,

        colWidths=[
            12 * mm,
            42 * mm,
            27 * mm,
            25 * mm,
            27 * mm,
            20 * mm,
            27 * mm
        ],

        repeatRows=1
    )

    table.setStyle(
        TableStyle([

            # Header background
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#8b2332")
            ),

            # Header text
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),

            # Header font
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),

            # Font size
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                7
            ),

            # Center alignment
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),

            # Vertical alignment
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),

            # Grid
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.grey
            ),

            # Alternate row background
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#f4f7fb")
                ]
            ),

            # Padding
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                4
            ),

            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                4
            )
        ])
    )

    story.append(table)

    story.append(
        Spacer(1, 8)
    )

    # =====================================================
    # TOTAL
    # =====================================================

    story.append(
        Paragraph(
            "Total Allocated Students in "
            + str(selected_hostel_name)
            + ": "
            + str(len(reports)),
            styles["Normal"]
        )
    )

    # =====================================================
    # BUILD PDF
    # =====================================================

    doc.build(story)

    buffer.seek(0)

    # =====================================================
    # SAFE FILE NAME
    # =====================================================

    safe_hostel_name = "".join(
        c if c.isalnum() or c in (" ", "_", "-") else "_"
        for c in str(selected_hostel_name)
    )

    safe_hostel_name = safe_hostel_name.replace(" ", "_")

    filename = (
        safe_hostel_name
        + "_Allocation_Report.pdf"
    )

    # =====================================================
    # VIEW OR DOWNLOAD
    # =====================================================

    preview = request.args.get("preview") == "1"

    return send_file(
        buffer,
        as_attachment=not preview,
        download_name=filename,
        mimetype="application/pdf"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)