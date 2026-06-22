import os
import sys
import tempfile
import unittest


BACKEND_DIR = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, BACKEND_DIR)

from app import ProjectMember, create_app, db  # noqa: E402


class ApiFlowTest(unittest.TestCase):
    def setUp(self):
        handle, self.database_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "SQLALCHEMY_DATABASE_URI": f"sqlite:///{self.database_path}",
            }
        )
        with self.app.app_context():
            db.create_all()
        self.owner = self.app.test_client()
        self.applicant = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        os.remove(self.database_path)

    @staticmethod
    def signup(client, email, name):
        response = client.post(
            "/api/auth/signup",
            json={"email": email, "name": name, "password": "password123"},
        )
        assert response.status_code == 201
        return response.get_json()["user"]

    def test_project_application_and_profile_integrity(self):
        owner = self.signup(self.owner, "owner@example.com", "Owner")
        applicant = self.signup(self.applicant, "applicant@example.com", "Applicant")

        project_response = self.owner.post(
            "/api/projects",
            json={
                "title": "Working project",
                "description": "A complete integration test project.",
                "domain": "Web Development",
                "required_roles": "Developer",
                "required_skills": "React, Flask",
                "duration": "4 weeks",
                "difficulty": "Beginner",
                "status": "Recruiting",
            },
        )
        self.assertEqual(project_response.status_code, 201)
        project_id = project_response.get_json()["id"]

        application_response = self.applicant.post(
            f"/api/projects/{project_id}/apply",
            json={"role_applied_for": "Developer", "message": "Ready to contribute."},
        )
        self.assertEqual(application_response.status_code, 201)
        application_id = application_response.get_json()["id"]

        accepted = self.owner.put(f"/api/applications/{application_id}", json={"status": "Accepted"})
        self.assertEqual(accepted.status_code, 200)
        with self.app.app_context():
            self.assertIsNotNone(ProjectMember.query.filter_by(project_id=project_id, user_id=applicant["id"]).first())

        rejected = self.owner.put(f"/api/applications/{application_id}", json={"status": "Rejected"})
        self.assertEqual(rejected.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(ProjectMember.query.filter_by(project_id=project_id, user_id=applicant["id"]).first())

        updated_profile = self.applicant.put(
            "/api/profile",
            json={"name": "Applicant Updated", "email": "updated@example.com", "skills": "React"},
        )
        self.assertEqual(updated_profile.status_code, 200)
        self.applicant.post("/api/auth/logout")
        self.assertEqual(
            self.applicant.post("/api/auth/login", json={"email": "applicant@example.com", "password": "password123"}).status_code,
            401,
        )
        self.assertEqual(
            self.applicant.post("/api/auth/login", json={"email": "updated@example.com", "password": "password123"}).status_code,
            200,
        )

        closed_project = self.owner.post(
            "/api/projects",
            json={
                "title": "Closed project",
                "description": "No longer recruiting.",
                "domain": "Backend",
                "required_roles": "Developer",
                "duration": "2 weeks",
                "difficulty": "Beginner",
                "status": "Ongoing",
            },
        ).get_json()
        self.assertEqual(self.applicant.post(f"/api/projects/{closed_project['id']}/apply", json={}).status_code, 409)


if __name__ == "__main__":
    unittest.main()
