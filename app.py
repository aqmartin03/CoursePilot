# This file's purpose is to start Flask and to handle web requests.
from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime
import json

app = Flask(__name__)

def get_courses(connection):
    cursor = connection.execute("""
        SELECT courses.course_id,
               courses.course_code,
               semesters.name
        FROM courses
        JOIN semesters
            ON courses.semester_id = semesters.semester_id;
    """)
    return cursor.fetchall()

def get_semesters(connection):
    cursor = connection.execute(
        "SELECT semester_id, name FROM semesters"
    )
    return cursor.fetchall()

def get_assignments(connection):
    cursor = connection.execute("""
        SELECT assignments.title,
               assignments.due_date,
               courses.course_code,
               assignments.estimated_hours,
               assignments.importance,
               assignments.completed,
               assignments.assignment_id
        FROM assignments
        JOIN courses
            ON assignments.course_id = courses.course_id
        ORDER BY assignments.due_date;
    """)
    return cursor.fetchall()

def calculate_priority(due_date, importance, estimated_hours, today=None):
    if today is None:
        today = datetime.today().date()

    due = datetime.strptime(due_date, "%Y-%m-%d").date()
    days_until_due = (due - today).days

    if days_until_due <= 0:
        urgency_score = 10
    elif days_until_due <= 3:
        urgency_score = 7
    elif days_until_due <= 7:
        urgency_score = 4
    else:
        urgency_score = 1

    importance_score = int(importance) * 2
    effort_score = min(float(estimated_hours), 5)

    return urgency_score + importance_score + effort_score

@app.route("/api/courses")
def api_courses():
    connection = sqlite3.connect("coursepilot.db")
    courses = get_courses(connection)
    connection.close()

    return jsonify([
        {
            "course_id": course[0],
            "course_code": course[1],
            "semester": course[2]
        }
        for course in courses
    ])

@app.route("/api/semesters")
def api_semesters():
    connection = sqlite3.connect("coursepilot.db")
    semesters = get_semesters(connection)
    connection.close()

    return jsonify([
        {
            "semester_id": semester[0],
            "name": semester[1]
        }
        for semester in semesters
    ])

@app.route("/api/assignments", methods=["GET", "POST"])
def api_assignments():
    connection = sqlite3.connect("coursepilot.db")
    connection.execute("PRAGMA foreign_keys = ON")

    if request.method == "POST":
        data = request.get_json()
        title = data.get("title", "").strip()
        due_date = data.get("due_date", "").strip()
        course_id = data.get("course_id")
        estimated_hours = data.get("estimated_hours")
        importance = data.get("importance")

        if not title or not due_date:
            connection.close()
            return jsonify({"error": "Title and due date are required."}), 400

        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            connection.close()
            return jsonify({
                "error": "Due date must be a valid date."
            }), 400

        try:
            course_id = int(course_id)
            estimated_hours = float(estimated_hours)
            importance = int(importance)
            if estimated_hours <= 0:
                connection.close()
                return jsonify({
                    "error": "Estimated hours must be greater than zero."
                }), 400

            if importance < 1 or importance > 5:
                connection.close()
                return jsonify({
                    "error": "Importance must be between 1 and 5."
                }), 400
        except (TypeError, ValueError):
            connection.close()
            return jsonify({
                "error": "Assignment values are invalid."
            }), 400

        cursor = connection.execute(
            "SELECT course_id FROM courses WHERE course_id = ?",
            (course_id,)
        )
        if cursor.fetchone() is None:
            connection.close()
            return jsonify({
                "error": "The selected course does not exist."
            }), 400

        connection.execute(
            """
            INSERT INTO assignments (course_id, title, due_date, estimated_hours, importance)
            VALUES (?, ?, ?, ?, ?)
            """,
            (course_id, title, due_date, estimated_hours, importance)
        )
        connection.commit()
        connection.close()
        return jsonify({"message": "Assignment created."}), 201
    
    assignments = get_assignments(connection)

    assignments = [
        assignment + (
            calculate_priority(
                assignment[1],
                assignment[4],
                assignment[3]
            ),
        )
        for assignment in assignments
    ]

    assignments.sort(
        key=lambda assignment: (
            not assignment[5],
            assignment[7]
        ),
        reverse=True
    )

    priority_rank = 0
    assignment_data = []

    for assignment in assignments:
        if not assignment[5]:
            priority_rank += 1
            rank = priority_rank
        else:
            rank = None

        cursor = connection.execute(
            """
            SELECT course_id
            FROM assignments
            WHERE assignment_id = ?
            """,
            (assignment[6],)
        )
        course_id = cursor.fetchone()[0]

        assignment_data.append({
            "title": assignment[0],
            "due_date": assignment[1],
            "course_code": assignment[2],
            "course_id": course_id,
            "estimated_hours": assignment[3],
            "importance": assignment[4],
            "completed": bool(assignment[5]),
            "assignment_id": assignment[6],
            "priority": assignment[7],
            "priority_rank": rank
        })

    connection.close()

    return jsonify(assignment_data)

@app.route("/api/assignments/<int:assignment_id>/toggle", methods=["POST"])
def toggle_assignment_api(assignment_id):
    connection = sqlite3.connect("coursepilot.db")
    cursor = connection.execute(
        """
        UPDATE assignments
        SET completed = CASE completed
            WHEN 0 THEN 1
            ELSE 0
        END
        WHERE assignment_id = ?
        """,
        (assignment_id,)
    )

    if cursor.rowcount == 0:
        connection.close()
        return jsonify({
            "error": "Assignment not found."
        }), 404

    connection.commit()

    cursor = connection.execute(
        "SELECT completed FROM assignments WHERE assignment_id = ?",
        (assignment_id,)
    )

    completed = cursor.fetchone()[0]
    connection.close()

    return jsonify({
        "assignment_id": assignment_id,
        "completed": bool(completed)
    })

@app.route("/api/assignments/<int:assignment_id>", methods=["PATCH"])
def update_assignment_api(assignment_id):
    connection = sqlite3.connect("coursepilot.db")
    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    due_date = data.get("due_date", "").strip()
    estimated_hours = data.get("estimated_hours")
    importance = data.get("importance")
    course_id = data.get("course_id")

    if not title or not due_date:
        connection.close()
        return jsonify({
            "error": "Title and due date are required."
        }), 400

    try:
        datetime.strptime(due_date, "%Y-%m-%d")
        estimated_hours = float(estimated_hours)
        importance = int(importance)
        course_id = int(course_id)

        if estimated_hours <= 0:
            connection.close()
            return jsonify({
                "error": "Estimated hours must be greater than zero."
            }), 400

        if importance < 1 or importance > 5:
            connection.close()
            return jsonify({
                "error": "Assignment values are invalid."
            }), 400

        course_cursor = connection.execute(
            "SELECT course_id FROM courses WHERE course_id = ?",
            (course_id,)
        )

        if course_cursor.fetchone() is None:
            connection.close()
            return jsonify({
                "error": "The selected course does not exist."
            }), 400

        cursor = connection.execute(
            """
            UPDATE assignments
            SET course_id = ?,
                title = ?,
                due_date = ?,
                estimated_hours = ?,
                importance = ?
            WHERE assignment_id = ?
            """,
            (
                course_id,
                title,
                due_date,
                estimated_hours,
                importance,
                assignment_id
            )
        )
        if cursor.rowcount == 0:
            connection.close()
            return jsonify({
                "error": "Assignment not found."
            }), 400

        connection.commit()
        connection.close()

        return jsonify({
            "message": "Assignment updated.",
            "assignment_id": assignment_id
        })

    except (TypeError, ValueError):
        connection.close()
        return jsonify({
            "error": "Assignment values are invalid."
        }), 400

@app.route("/api/canvas/sample")
def canvas_sample():
    with open("data/canvas_sample.json", "r") as file:
        canvas_data = json.load(file)

    return jsonify(canvas_data)

@app.route("/api/canvas/import-sample/<int:semester_id>", methods=["POST"])
def import_canvas_sample(semester_id):
    with open("data/canvas_sample.json", "r") as file:
        canvas_data = json.load(file)

    connection = sqlite3.connect("coursepilot.db")

    semester = connection.execute(
        "SELECT semester_id FROM semesters WHERE semester_id = ?",
        (semester_id,)
    ).fetchone()

    if semester is None:
        connection.close()
        return jsonify({
            "error": "Semester not found."
        }), 404

    imported_courses = 0
    imported_assignments = 0

    for canvas_course in canvas_data["courses"]:
        existing_course = connection.execute(
            """
            SELECT course_id
            FROM courses
            WHERE canvas_course_id = ?
            """,
            (canvas_course["canvas_course_id"],)
        ).fetchone()

        if existing_course:
            course_id = existing_course[0]
        else:
            cursor = connection.execute(
                """
                INSERT INTO courses
                    (
                        semester_id,
                        course_code,
                        course_name,
                        canvas_course_id
                    )
                VALUES (?, ?, ?, ?)
                """,
                (
                    semester_id,
                    canvas_course["course_code"],
                    canvas_course["course_name"],
                    canvas_course["canvas_course_id"]
                )
            )

            course_id = cursor.lastrowid
            imported_courses += 1

        for canvas_assignment in canvas_course["assignments"]:
            existing_assignment = connection.execute(
                """
                SELECT assignment_id
                FROM assignments
                WHERE canvas_assignment_id = ?
                """,
                (canvas_assignment["canvas_assignment_id"],)
            ).fetchone()

            if existing_assignment is None:
                connection.execute(
                    """
                    INSERT INTO assignments
                        (
                            course_id,
                            title,
                            due_date,
                            estimated_hours,
                            importance,
                            canvas_assignment_id
                        )
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        course_id,
                        canvas_assignment["title"],
                        canvas_assignment["due_date"],
                        canvas_assignment["estimated_hours"],
                        canvas_assignment["importance"],
                        canvas_assignment["canvas_assignment_id"]
                    )
                )
                imported_assignments += 1

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Sample Canvas data imported.",
        "courses_imported": imported_courses,
        "assignments_imported": imported_assignments
    })

@app.route("/", methods=["GET", "POST"])
def home():
    course_error = None
    semester_error = None
    assignment_error = None
    connection = sqlite3.connect("coursepilot.db")
    connection.execute("PRAGMA foreign_keys = ON")
    if request.method == "POST":
        action = request.form.get("action")
        # Add course section
        if action == "add_course":

            course_code = request.form["course_code"].strip()
            course_name = request.form["course_name"].strip()
            semester_id = None
            try:
                semester_id = int(request.form["semester_id"])
            except ValueError:
                course_error = "Please select a valid semester."

            if semester_id is not None:
                cursor = connection.execute(
                    "SELECT semester_id FROM semesters WHERE semester_id = ?",
                    (semester_id,)
                )
                semester = cursor.fetchone()
                if semester is None:
                    course_error = "The selected semester does not exist."

            print("Course Code:", course_code)
            print("Course Name:", course_name)
            print("Semester ID:", semester_id)

            if not course_code or not course_name:
                course_error = "Course code and course name are required."
            if course_error is None:
                print("Course information is valid.")

                connection.execute(
                    """
                    INSERT INTO courses (semester_id, course_code, course_name)
                    VALUES (?, ?, ?)
                    """,
                    (semester_id, course_code, course_name)
                )
                connection.commit()
        # Add semester section
        elif action == "add_semester":
            semester_name = request.form["semester_name"].strip()
            start_date = request.form["start_date"].strip()
            end_date = request.form["end_date"].strip()
            print(f"Semester Name: {semester_name}")
            print(f"Start Date: {start_date}")
            print(f"End Date: {end_date}")
            if not semester_name:
                semester_error = "Semester name is required."
            try:
                start = datetime.strptime(start_date, "%Y-%m-%d").date()
                end = datetime.strptime(end_date, "%Y-%m-%d").date()
                if end <= start:
                    semester_error = "End date must be after start date."
            except ValueError:
                semester_error = "Please enter valid dates."

            if semester_error is None:
                connection.execute(
                    """
                    INSERT INTO semesters (name, start_date, end_date)
                    VALUES (?, ?, ?)
                    """,
                    (semester_name, start_date, end_date)
                )
                connection.commit()
            # Add assignment section
        elif action == "add_assignment":
            title = request.form["assignment_title"].strip()
            due_date = request.form["assignment_due_date"].strip()
            course_id = request.form["assignment_course_id"]
            estimated_hours = request.form["estimated_hours"]
            importance = request.form["importance"]
            if not title:
                assignment_error = "Assignment title is required."
            try:
                course_id = int(course_id)
                estimated_hours = float(estimated_hours)
                importance = int(importance)
                if estimated_hours <= 0:
                    assignment_error = "Estimated hours must be greater than zero."
                if importance < 1 or importance > 5:
                    assignment_error = "Importance must be between 1 and 5."
            except ValueError:
                assignment_error = "Please enter valid assignment information."
            if assignment_error is None:
                connection.execute(
                    """
                    INSERT INTO assignments (course_id, title, due_date, estimated_hours, importance)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (course_id, title, due_date, estimated_hours, importance)
                )
                connection.commit()

        elif action == "toggle_assignment":
            assignment_id = request.form["assignment_id"]
            connection.execute(
                """
                UPDATE assignments
                SET completed = CASE completed
                    WHEN 0 THEN 1
                    ELSE 0
                END
                WHERE assignment_id = ?
                """,
                (assignment_id,)
            )
            connection.commit()
    app_name = "CoursePilot"
    
    courses = get_courses(connection)
    semesters = get_semesters(connection)
    assignments = get_assignments(connection)

    assignments = [
        assignment + (
            calculate_priority(
                # due date
                assignment[1],
                # importance 
                assignment[4],
                # estimated hours
                assignment[3]
            ),
        )
        for assignment in assignments
    ]

    assignments.sort(
        key=lambda assignment: (
            not assignment[5],
            assignment[7]
        ),
        reverse=True
    )

    connection.close()

    return render_template(
        "index.html",
        name=app_name,
        courses=courses,
        semesters=semesters,
        assignments=assignments,
        course_error=course_error,
        semester_error=semester_error,
        assignment_error=assignment_error
    )