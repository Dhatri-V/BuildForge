from app import Application, Notification, OpenSourceOpportunity, Profile, Project, ProjectMember, Task, User, app, db, ensure_schema_columns, get_or_create_skills
from werkzeug.security import generate_password_hash


def seed():
    with app.app_context():
        db.create_all()
        ensure_schema_columns()
        users = [
            ("anya@buildforge.dev", "Anya Shah", "React, Flask, MySQL", "Web Development, Open Source, AI", "Intermediate", "Weekdays", ["React", "Flask", "MySQL", "Python", "Git"]),
            ("rohan@buildforge.dev", "Rohan Mehta", "Python, ML, FastAPI, SQL", "AI, Data Science, Backend", "Advanced", "Weekends", ["Python", "ML", "FastAPI", "SQL", "Git"]),
            ("maya@buildforge.dev", "Maya Iyer", "React, JavaScript, UI/UX", "Web Development, Frontend, Hackathon", "Intermediate", "Flexible", ["React", "JavaScript", "UI/UX", "Git"]),
            ("kabir@buildforge.dev", "Kabir Rao", "Java, SQL, MySQL", "Backend, Open Source", "Beginner", "Flexible", ["Java", "SQL", "MySQL", "Git"]),
        ]
        user_map = {}
        for email, name, stack, interests, level, availability, skills in users:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User(email=email, password_hash=generate_password_hash("password123", method="pbkdf2:sha256"))
                db.session.add(user)
                db.session.flush()
            if not user.profile:
                user.profile = Profile(user_id=user.id, name=name, email=email)
            user.profile.name = name
            user.profile.tech_stack = stack
            user.profile.interests = interests
            user.profile.experience_level = level
            user.profile.availability = availability
            user.profile.github_link = f"https://github.com/{name.split()[0].lower()}"
            user.profile.linkedin_link = f"https://linkedin.com/in/{name.split()[0].lower()}"
            user.skills = get_or_create_skills(skills)
            user_map[email] = user

        db.session.flush()
        projects = [
            (user_map["anya@buildforge.dev"], "Campus Carbon Tracker", "A dashboard that helps college clubs measure event emissions and publish greener alternatives.", "Web Development", "Frontend engineer, Flask API builder", "6 weeks", "Intermediate", "Recruiting", "2026-08-15", "Student Project", "Hybrid", ["React", "Flask", "MySQL"]),
            (user_map["rohan@buildforge.dev"], "Study Buddy Recommender", "A lightweight matching engine for peer study groups using skills, courses, and availability.", "AI", "ML engineer, React developer", "8 weeks", "Intermediate", "Recruiting", "2026-09-01", "Research Prototype", "Remote", ["React", "Python", "ML"]),
            (user_map["maya@buildforge.dev"], "Open Source Issue Navigator", "A curated board for beginner-friendly issues across student-friendly repositories.", "Open Source", "Frontend developer, Git workflow writer", "4 weeks", "Beginner", "Recruiting", "2026-07-30", "Open Source", "Remote", ["React", "JavaScript", "Git"]),
            (user_map["kabir@buildforge.dev"], "Peer Review API", "A Flask and MySQL service that stores project submissions and lightweight mentor comments.", "Backend", "Backend developer, database designer", "5 weeks", "Beginner", "Recruiting", "2026-08-10", "API Service", "Remote", ["Flask", "SQL", "MySQL"]),
            (user_map["anya@buildforge.dev"], "Hackathon Team Finder", "A responsive app that matches students into hackathon teams using skills and availability.", "Hackathon", "React developer, UI/UX designer", "3 weeks", "Beginner", "Recruiting", "2026-07-25", "Hackathon", "In-person", ["React", "UI/UX", "JavaScript"]),
            (user_map["rohan@buildforge.dev"], "Data Science Starter Kit", "A small repository of notebooks, FastAPI examples, and SQL datasets for campus analytics projects.", "Data Science", "Python developer, API contributor", "6 weeks", "Intermediate", "Recruiting", "2026-08-20", "Learning Resource", "Remote", ["Python", "FastAPI", "SQL"]),
        ]
        project_map = {}
        for owner, title, description, domain, roles, duration, difficulty, status, deadline, project_type, location_mode, skills in projects:
            project = Project.query.filter_by(title=title).first()
            if not project:
                project = Project(owner_id=owner.id, title=title, description=description, domain=domain, required_roles=roles, duration=duration, difficulty=difficulty, status=status)
                db.session.add(project)
            project.owner_id = owner.id
            project.description = description
            project.domain = domain
            project.required_roles = roles
            project.duration = duration
            project.difficulty = difficulty
            project.status = status
            project.deadline = deadline
            project.project_type = project_type
            project.location_mode = location_mode
            project.github_link = f"https://github.com/buildforge/{title.lower().replace(' ', '-')}"
            project.demo_link = "https://example.com/demo"
            project.meeting_link = "https://meet.example.com/buildforge"
            project.notes = "Keep scope small, review applicants weekly, and update task status after each milestone."
            project.required_skills = get_or_create_skills(skills)
            project_map[title] = project

        opportunities = [
            ("react-hook-form/react-hook-form", "Improve examples for form validation states", "React, JavaScript", "Beginner", True, "https://github.com/react-hook-form/react-hook-form/issues"),
            ("pallets/flask", "Add documentation example for app factories", "Python, Flask", "Beginner", True, "https://github.com/pallets/flask/issues"),
            ("mysql/mysql-server", "Improve setup docs for sample databases", "MySQL, SQL", "Intermediate", True, "https://github.com/mysql/mysql-server/issues"),
            ("fastapi/fastapi", "Clarify dependency injection tutorial", "Python, FastAPI", "Beginner", True, "https://github.com/fastapi/fastapi/issues"),
            ("scikit-learn/scikit-learn", "Improve beginner dataset examples", "Python, ML", "Intermediate", True, "https://github.com/scikit-learn/scikit-learn/issues"),
            ("firstcontributions/first-contributions", "Refresh Git workflow screenshots", "Git, Open Source", "Beginner", True, "https://github.com/firstcontributions/first-contributions/issues"),
            ("public-apis/public-apis", "Validate beginner API entries", "Git, JavaScript", "Beginner", True, "https://github.com/public-apis/public-apis/issues"),
            ("brave/brave-browser", "Improve UI text for contribution docs", "UI/UX, Git", "Beginner", True, "https://github.com/brave/brave-browser/issues"),
        ]
        for repo, issue, stack, difficulty, good_first, link in opportunities:
            opportunity = OpenSourceOpportunity.query.filter_by(repository_name=repo, issue_title=issue).first()
            if not opportunity:
                opportunity = OpenSourceOpportunity(repository_name=repo, issue_title=issue)
                db.session.add(opportunity)
            opportunity.tech_stack = stack
            opportunity.difficulty = difficulty
            opportunity.good_first_issue = good_first
            opportunity.link = link

        db.session.flush()
        if not Application.query.filter_by(project_id=project_map["Campus Carbon Tracker"].id, applicant_id=user_map["maya@buildforge.dev"].id).first():
            db.session.add(Application(project=project_map["Campus Carbon Tracker"], applicant=user_map["maya@buildforge.dev"], message="I can own the interface and component system."))
        db.session.flush()
        member_pairs = [
            ("Campus Carbon Tracker", "anya@buildforge.dev", "Owner"),
            ("Campus Carbon Tracker", "maya@buildforge.dev", "Frontend engineer"),
            ("Study Buddy Recommender", "rohan@buildforge.dev", "Owner"),
            ("Open Source Issue Navigator", "maya@buildforge.dev", "Owner"),
        ]
        for title, email, role in member_pairs:
            project = project_map[title]
            user = user_map[email]
            if not ProjectMember.query.filter_by(project_id=project.id, user_id=user.id).first():
                db.session.add(ProjectMember(project_id=project.id, user_id=user.id, role=role))

        task_rows = [
            ("Campus Carbon Tracker", "Design dashboard cards", "Done"),
            ("Campus Carbon Tracker", "Build Flask emissions API", "In Progress"),
            ("Campus Carbon Tracker", "Write project README", "To Do"),
            ("Study Buddy Recommender", "Prepare matching dataset", "In Progress"),
            ("Study Buddy Recommender", "Create React recommendation panel", "To Do"),
            ("Open Source Issue Navigator", "Tag good-first issues", "Done"),
        ]
        for title, task_title, status in task_rows:
            project = project_map[title]
            if not Task.query.filter_by(project_id=project.id, title=task_title).first():
                db.session.add(Task(project_id=project.id, title=task_title, status=status))

        notification_rows = [
            ("anya@buildforge.dev", "Maya applied to Campus Carbon Tracker.", "application_submitted"),
            ("maya@buildforge.dev", "You were added to Campus Carbon Tracker.", "application_accepted"),
            ("rohan@buildforge.dev", "New matching project: Data Science Starter Kit.", "new_matching_project"),
        ]
        for email, message, kind in notification_rows:
            user = user_map[email]
            if not Notification.query.filter_by(user_id=user.id, message=message).first():
                db.session.add(Notification(user_id=user.id, message=message, notification_type=kind))
        db.session.commit()
        print("Seeded BuildForge. Demo password: password123")


if __name__ == "__main__":
    seed()
