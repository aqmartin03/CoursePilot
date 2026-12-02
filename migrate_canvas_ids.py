import sqlite3

connection = sqlite3.connect("coursepilot.db")

course_columns = {
    row[1]
    for row in connection.execute("PRAGMA table_info(courses)")   
}

assignment_columns = {
    row[1]
    for row in connection.execute("PRAGMA table_info(assignments)")
}

if "canvas_course_id" not in course_columns:
    connection.execute(
        "ALTER TABLE courses ADD COLUMN canvas_course_id INTEGER"
    )

if "canvas_assignment_id" not in assignment_columns:
    connection.execute(
        "ALTER TABLE assignments ADD COLUMN canvas_assignment_id INTEGER"
    )

connection.commit()
connection.close()

print("Canvas ID columns added successfully.")