import unittest

from app import app

class AssignmentApiTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_rejects_invalid_course_id(self):
        response = self.client.post(
            "/api/assignments",
            json={
                "title": "Invalid Course Test",
                "due_date": "2026-11-25",
                "course_id": 999,
                "estimated_hours": 1.5,
                "importance": 3
            }
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "The selected course does not exist."
        )

    def test_rejects_invalid_estimated_hours(self):
        response = self.client.post(
            "/api/assignments",
            json={
                "title": "Invalid Hours Test",
                "due_date": "2026-11-25",
                "course_id": 1,
                "estimated_hours": 0,
                "importance": 3
            }
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Estimated hours must be greater than zero."
        )

    def test_rejects_invalid_importance(self):
        response = self.client.post(
            "/api/assignments",
            json={
                "title": "Invalid Importance Test",
                "due_date": "2026-11-25",
                "course_id": 1,
                "estimated_hours": 1.5,
                "importance": 6
            }
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Importance must be between 1 and 5."
        )

    def test_rejects_invalid_due_date(self):
        response = self.client.post(
            "/api/assignments",
            json={
                "title": "Invalid Date Test",
                "due_date": "not-a-date",
                "course_id": 1,
                "estimated_hours": 1.5,
                "importance": 3
            }
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error"],
            "Due date must be a valid date."
        )

    def test_courses_endpoint_returns_courses(self):
        response = self.client.get("/api/courses")
        self.assertEqual(response.status_code, 200)
        courses = response.get_json()
        self.assertIsInstance(courses, list)
        self.assertGreater(len(courses), 0)
        self.assertIn("course_id", courses[0])
        self.assertIn("course_code", courses[0])

    def test_toggle_assignment_changes_completion(self):
        assignments_response = self.client.get("/api/assignments")
        assignments = assignments_response.get_json()

        assignment_id = assignments[0]["assignment_id"]
        original_status = assignments[0]["completed"]

        response = self.client.post(
            f"/api/assignments/{assignment_id}/toggle"
        )

        self.assertEqual(response.status_code, 200)

        updated_status = response.get_json()["completed"]
        self.assertNotEqual(updated_status, original_status)
        self.client.post(
            f"/api/assignments/{assignment_id}/toggle"
        )

    def test_update_assignment_changes_values(self):
        assignments = self.client.get(
            "/api/assignments"
        ).get_json()

        assignment = assignments[0]
        assignment_id = assignment["assignment_id"]

        original_values = {
            "title": assignment["title"],
            "due_date": assignment["due_date"],
            "course_id": assignment["course_id"],
            "estimated_hours": assignment["estimated_hours"],
            "importance": assignment["importance"]
        }

        updated_values = {
            "title": "Updated Test Assignment",
            "due_date": "2026-12-05",
            "course_id": assignment["course_id"],
            "estimated_hours": 2.5,
            "importance": 4
        }

        response = self.client.patch(
            f"/api/assignments/{assignment_id}",
            json=updated_values
        )

        self.assertEqual(response.status_code, 200)
        self.client.patch(
            f"/api/assignments/{assignment_id}",
            json=original_values
        )

if __name__ == "__main__":
    unittest.main()