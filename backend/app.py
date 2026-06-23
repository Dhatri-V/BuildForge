import os
import secrets
import traceback
from datetime import datetime, timezone
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, jsonify, request, session
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from werkzeug.exceptions import HTTPException
from sqlalchemy import func, inspect, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

from ml_recommender import recommend_items

load_dotenv()

db = SQLAlchemy()
PASSWORD_HASH_METHOD = "pbkdf2:sha256"


def utc_now():
    return datetime.now(timezone.utc)


CANONICAL_SKILLS = {
    "python": "Python",
    "sql": "SQL",
    "react": "React",
    "flask": "Flask",
    "fastapi": "FastAPI",
    "javascript": "JavaScript",
    "ml": "ML",
    "machine learning": "ML",
    "java": "Java",
    "c++": "C++",
    "ui/ux": "UI/UX",
    "ui design": "UI/UX",
    "git": "Git",
    "mysql": "MySQL",
}
DOMAIN_ALIASES = {
    "web": {"web", "web development", "frontend", "backend"},
    "web development": {"web", "web development", "frontend", "backend"},
    "ai": {"ai", "ml", "machine learning", "data science"},
    "open source": {"open source", "developer tools"},
    "developer tools": {"developer tools", "open source"},
    "backend": {"backend", "web", "web development"},
    "frontend": {"frontend", "web", "web development"},
    "data science": {"data science", "ai", "ml"},
}


def create_app(config=None):
    app = Flask(__name__)
    default_database = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'buildforge.db')}"
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL", default_database
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    if config:
        app.config.update(config)
    mysql_socket = os.getenv("MYSQL_UNIX_SOCKET", "").strip()
    if mysql_socket and app.config["SQLALCHEMY_DATABASE_URI"].startswith("mysql"):
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"connect_args": {"unix_socket": mysql_socket}}
    app.config["SESSION_COOKIE_SAMESITE"] = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    allowed_origins = [
        origin.strip()
        for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]
    CORS(
        app,
        resources={r"/*": {"origins": allowed_origins}},
        supports_credentials=True,
        allow_headers=["Content-Type"],
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    )
    db.init_app(app)

    if os.getenv("ADMIN_ENABLED", "false").lower() == "true":
        register_admin(app)
    register_schema_guard(app)
    register_routes(app)
    register_error_handlers(app)
    return app


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    profile = db.relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    skills = db.relationship("Skill", secondary="user_skills", back_populates="users")


class Profile(db.Model):
    __tablename__ = "profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    tech_stack = db.Column(db.Text)
    interests = db.Column(db.Text)
    experience_level = db.Column(db.String(50), default="Beginner")
    availability = db.Column(db.String(50), default="Flexible")
    github_link = db.Column(db.String(255))
    linkedin_link = db.Column(db.String(255))
    user = db.relationship("User", back_populates="profile")


class Skill(db.Model):
    __tablename__ = "skills"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    users = db.relationship("User", secondary="user_skills", back_populates="skills")
    projects = db.relationship("Project", secondary="project_required_skills", back_populates="required_skills")


class UserSkill(db.Model):
    __tablename__ = "user_skills"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id"), primary_key=True)


class ProjectRequiredSkill(db.Model):
    __tablename__ = "project_required_skills"
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id"), primary_key=True)


class Project(db.Model):
    __tablename__ = "projects"
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    domain = db.Column(db.String(100), nullable=False)
    required_roles = db.Column(db.Text, nullable=False)
    duration = db.Column(db.String(80), nullable=False)
    difficulty = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), default="Recruiting")
    deadline = db.Column(db.String(80))
    project_type = db.Column(db.String(80))
    location_mode = db.Column(db.String(80))
    github_link = db.Column(db.String(255))
    demo_link = db.Column(db.String(255))
    meeting_link = db.Column(db.String(255))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    owner = db.relationship("User")
    required_skills = db.relationship("Skill", secondary="project_required_skills", back_populates="projects")
    applications = db.relationship("Application", back_populates="project", cascade="all, delete-orphan")
    members = db.relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    tasks = db.relationship("Task", back_populates="project", cascade="all, delete-orphan")


class Application(db.Model):
    __tablename__ = "applications"
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    applicant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(30), default="Pending")
    message = db.Column(db.Text)
    role_applied_for = db.Column(db.String(160))
    relevant_link = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    project = db.relationship("Project", back_populates="applications")
    applicant = db.relationship("User")
    __table_args__ = (db.UniqueConstraint("project_id", "applicant_id", name="uq_project_applicant"),)


class OpenSourceOpportunity(db.Model):
    __tablename__ = "open_source_opportunities"
    id = db.Column(db.Integer, primary_key=True)
    repository_name = db.Column(db.String(160), nullable=False)
    issue_title = db.Column(db.String(220), nullable=False)
    tech_stack = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.String(50), nullable=False)
    good_first_issue = db.Column(db.Boolean, default=True)
    link = db.Column(db.String(255), nullable=False)


class SavedOpportunity(db.Model):
    __tablename__ = "saved_opportunities"
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey("open_source_opportunities.id"), primary_key=True)
    saved_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    status = db.Column(db.String(30), default="Saved")


class ProjectMember(db.Model):
    __tablename__ = "project_members"
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role = db.Column(db.String(160))
    joined_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    project = db.relationship("Project", back_populates="members")
    user = db.relationship("User")
    __table_args__ = (db.UniqueConstraint("project_id", "user_id", name="uq_project_member"),)


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    status = db.Column(db.String(30), default="To Do")
    assignee_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    project = db.relationship("Project", back_populates="tasks")
    assignee = db.relationship("User")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    notification_type = db.Column(db.String(80), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now)
    user = db.relationship("User")


class SearchableModelView(ModelView):
    can_view_details = True
    page_size = 25


class UserAdmin(SearchableModelView):
    column_searchable_list = ["email"]
    column_filters = ["created_at"]
    column_exclude_list = ["password_hash"]
    form_excluded_columns = ["password_hash", "profile", "skills"]


class ProfileAdmin(SearchableModelView):
    column_searchable_list = ["name", "email", "tech_stack", "interests", "experience_level", "availability"]
    column_filters = ["experience_level", "availability"]


class ProjectAdmin(SearchableModelView):
    column_searchable_list = ["title", "description", "domain", "required_roles", "duration", "difficulty", "status", "project_type", "location_mode"]
    column_filters = ["domain", "difficulty", "status", "project_type", "location_mode", "created_at"]


class ApplicationAdmin(SearchableModelView):
    column_searchable_list = ["status", "message", "role_applied_for", "relevant_link"]
    column_filters = ["status", "created_at"]


class OpenSourceOpportunityAdmin(SearchableModelView):
    column_searchable_list = ["repository_name", "issue_title", "tech_stack", "difficulty", "link"]
    column_filters = ["difficulty", "good_first_issue"]


class ProjectMemberAdmin(SearchableModelView):
    column_searchable_list = ["role"]
    column_filters = ["joined_at"]


class TaskAdmin(SearchableModelView):
    column_searchable_list = ["title", "status"]
    column_filters = ["status"]


class NotificationAdmin(SearchableModelView):
    column_searchable_list = ["message", "notification_type"]
    column_filters = ["notification_type", "is_read", "created_at"]


def register_admin(app):
    admin = Admin(app, name="BuildForge Admin", url="/admin")
    admin.add_view(UserAdmin(User, db.session, category="Core"))
    admin.add_view(ProfileAdmin(Profile, db.session, category="Core"))
    admin.add_view(ProjectAdmin(Project, db.session, category="Projects"))
    admin.add_view(ApplicationAdmin(Application, db.session, category="Projects"))
    admin.add_view(ProjectMemberAdmin(ProjectMember, db.session, category="Projects"))
    admin.add_view(TaskAdmin(Task, db.session, category="Projects"))
    admin.add_view(NotificationAdmin(Notification, db.session, category="Core"))
    admin.add_view(OpenSourceOpportunityAdmin(OpenSourceOpportunity, db.session, category="Open Source"))


def split_values(value):
    if not value:
        return []
    if isinstance(value, list):
        items = value
    else:
        items = str(value).replace("\n", ",").split(",")
    return [item.strip().lower() for item in items if item and item.strip()]


def title_values(values):
    return [value.strip().title() for value in values if value.strip()]


def canonical_skill_name(value):
    key = value.strip().lower()
    return CANONICAL_SKILLS.get(key, value.strip())


def get_or_create_skills(skill_names):
    skills = []
    for raw_name in [canonical_skill_name(name) for name in skill_names if name.strip()]:
        skill = Skill.query.filter(func.lower(Skill.name) == raw_name.lower()).first()
        if not skill:
            skill = Skill(name=raw_name)
            db.session.add(skill)
        skills.append(skill)
    return skills


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            return jsonify({"error": "Authentication required"}), 401
        return fn(*args, **kwargs)

    return wrapper


def register_schema_guard(app):
    @app.before_request
    def ensure_schema_before_api_request():
        if request.method == "OPTIONS" or request.path in {"/", "/api/health"}:
            return None
        if not request.path.startswith("/api/") or app.config.get("_BUILDFORGE_SCHEMA_READY"):
            return None
        try:
            db.create_all()
            ensure_schema_columns()
            app.config["_BUILDFORGE_SCHEMA_READY"] = True
        except SQLAlchemyError as error:
            db.session.rollback()
            print("DATABASE ERROR:", repr(error), flush=True)
            traceback.print_exc()
            return jsonify({"error": "Database schema error. Run flask --app app init-db, then restart Flask."}), 500
        return None


def register_error_handlers(app):
    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        print("DATABASE ERROR:", repr(error), flush=True)
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error": "Database error. Check that MySQL is running and the buildforge database exists."}), 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return error
        print("BACKEND ERROR:", repr(error), flush=True)
        traceback.print_exc()
        return jsonify({"error": "Backend error. Check the Flask terminal for details."}), 500

    @app.errorhandler(404)
    def handle_not_found(error):
        return jsonify({"error": "Endpoint not found"}), 404


def serialize_user(user):
    profile = user.profile
    return {
        "id": user.id,
        "email": user.email,
        "name": profile.name if profile else user.email.split("@")[0],
        "profile": serialize_profile(profile, user) if profile else None,
    }


def serialize_profile(profile, user):
    return {
        "name": profile.name,
        "email": profile.email,
        "skills": [skill.name for skill in user.skills],
        "tech_stack": profile.tech_stack or "",
        "interests": profile.interests or "",
        "experience_level": profile.experience_level,
        "availability": profile.availability,
        "github_link": profile.github_link or "",
        "linkedin_link": profile.linkedin_link or "",
    }


def serialize_project(project, viewer=None):
    application = None
    if viewer:
        application = Application.query.filter_by(project_id=project.id, applicant_id=viewer.id).first()
    return {
        "id": project.id,
        "viewer_id": viewer.id if viewer else None,
        "owner_id": project.owner_id,
        "owner_name": project.owner.profile.name if project.owner.profile else project.owner.email,
        "title": project.title,
        "description": project.description,
        "domain": project.domain,
        "required_roles": project.required_roles,
        "required_skills": [skill.name for skill in project.required_skills],
        "duration": project.duration,
        "difficulty": project.difficulty,
        "status": project.status,
        "deadline": project.deadline or "",
        "project_type": project.project_type or "",
        "location_mode": project.location_mode or "",
        "github_link": project.github_link or "",
        "demo_link": project.demo_link or "",
        "meeting_link": project.meeting_link or "",
        "notes": project.notes or "",
        "members": [serialize_member(member) for member in project.members],
        "tasks": [serialize_task(task) for task in project.tasks],
        "progress": project_progress(project),
        "applications_count": len(project.applications),
        "application_status": application.status if application else None,
        "created_at": project.created_at.isoformat(),
    }


def serialize_member(member):
    return {
        "id": member.id,
        "user_id": member.user_id,
        "name": member.user.profile.name if member.user.profile else member.user.email,
        "email": member.user.email,
        "role": member.role or "Member",
    }


def serialize_task(task):
    return {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "assignee": task.assignee.profile.name if task.assignee and task.assignee.profile else None,
    }


def project_progress(project):
    if not project.tasks:
        return 0
    done = len([task for task in project.tasks if task.status == "Done"])
    return round((done / len(project.tasks)) * 100)


def serialize_notification(notification):
    return {
        "id": notification.id,
        "message": notification.message,
        "notification_type": notification.notification_type,
        "is_read": notification.is_read,
        "created_at": notification.created_at.isoformat(),
    }


def create_notification(user_id, message, notification_type):
    db.session.add(Notification(user_id=user_id, message=message, notification_type=notification_type))


def serialize_application(application):
    return {
        "id": application.id,
        "status": application.status,
        "message": application.message or "",
        "role_applied_for": application.role_applied_for or "",
        "relevant_link": application.relevant_link or "",
        "created_at": application.created_at.isoformat(),
        "project": serialize_project(application.project),
        "applicant": serialize_user(application.applicant),
        "applicant_profile": serialize_profile(application.applicant.profile, application.applicant)
        if application.applicant.profile
        else None,
    }


def score_project_for_user(project, user):
    user_skills = {skill.name.lower() for skill in user.skills}
    required = {skill.name.lower() for skill in project.required_skills}
    interests = set(split_values(user.profile.interests if user.profile else ""))
    score = len(user_skills & required) * 10
    domain_matches = DOMAIN_ALIASES.get(project.domain.lower(), {project.domain.lower()})
    if interests & domain_matches:
        score += 8
    if not user_skills and project.difficulty == "Beginner":
        score += 4
    if project.status == "Recruiting":
        score += 2
    return score


def score_user_for_project(user, project):
    user_skills = {skill.name.lower() for skill in user.skills}
    required = {skill.name.lower() for skill in project.required_skills}
    score = len(user_skills & required) * 10
    profile = user.profile
    domain_matches = DOMAIN_ALIASES.get(project.domain.lower(), {project.domain.lower()})
    if profile and set(split_values(profile.interests)) & domain_matches:
        score += 8
    if profile and profile.availability and profile.availability.lower() != "unavailable":
        score += 4
    return score


def score_opportunity_for_user(opportunity, user):
    user_skills = {skill.name.lower() for skill in user.skills}
    tech = set(split_values(opportunity.tech_stack))
    score = len(user_skills & tech) * 10
    if opportunity.good_first_issue:
        score += 3
    return score


def user_recommendation_text(user):
    profile = user.profile
    if not profile:
        return ""
    return " ".join(
        [
            " ".join(skill.name for skill in user.skills),
            profile.tech_stack or "",
            profile.interests or "",
            profile.experience_level or "",
        ]
    )


def project_recommendation_text(project):
    return " ".join(
        [
            project.title,
            project.description,
            project.domain,
            project.required_roles,
            " ".join(skill.name for skill in project.required_skills),
            project.difficulty,
        ]
    )


def opportunity_recommendation_text(opportunity):
    return " ".join(
        [
            opportunity.repository_name,
            opportunity.issue_title,
            opportunity.tech_stack,
            opportunity.difficulty,
        ]
    )


def reason_from_matches(user, target_text, label):
    interests = user.profile.interests if user.profile and user.profile.interests else ""
    user_terms = split_values(",".join([skill.name for skill in user.skills]) + "," + interests)
    target = target_text.lower()
    matches = [term for term in user_terms if term and term in target]
    if matches:
        return f"Recommended because your {', '.join(title_values(matches[:3]))} match this {label}."
    return f"Recommended because this {label} is close to your profile."


def attach_ml_scores(user, items, text_fn, label, fallback_score_fn):
    user_text = user_recommendation_text(user)
    item_texts = [text_fn(item) for item in items]
    ml_results = recommend_items(user_text, item_texts)
    enriched = []
    for item, result in zip(items, ml_results):
        fallback = fallback_score_fn(item, user)
        percentage = result.get("score", 0)
        if percentage == 0 and fallback:
            percentage = min(100, fallback * 5)
        enriched.append(
            {
                "item": item,
                "score": fallback,
                "match_score": percentage,
                "why_it_matches": reason_from_matches(user, text_fn(item), label),
            }
        )
    return sorted(enriched, key=lambda entry: (entry["match_score"], entry["score"]), reverse=True)


def ensure_schema_columns():
    checks = [
        ("projects", "deadline", "ALTER TABLE projects ADD COLUMN deadline VARCHAR(80)"),
        ("projects", "project_type", "ALTER TABLE projects ADD COLUMN project_type VARCHAR(80)"),
        ("projects", "location_mode", "ALTER TABLE projects ADD COLUMN location_mode VARCHAR(80)"),
        ("projects", "github_link", "ALTER TABLE projects ADD COLUMN github_link VARCHAR(255)"),
        ("projects", "demo_link", "ALTER TABLE projects ADD COLUMN demo_link VARCHAR(255)"),
        ("projects", "meeting_link", "ALTER TABLE projects ADD COLUMN meeting_link VARCHAR(255)"),
        ("projects", "notes", "ALTER TABLE projects ADD COLUMN notes TEXT"),
        ("applications", "role_applied_for", "ALTER TABLE applications ADD COLUMN role_applied_for VARCHAR(160)"),
        ("applications", "relevant_link", "ALTER TABLE applications ADD COLUMN relevant_link VARCHAR(255)"),
        ("saved_opportunities", "status", "ALTER TABLE saved_opportunities ADD COLUMN status VARCHAR(30) DEFAULT 'Saved'"),
    ]
    inspector = inspect(db.engine)
    for table_name, column_name, statement in checks:
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if column_name not in columns:
            db.session.execute(text(statement))
    db.session.commit()


def register_routes(app):
    @app.get("/")
    def root():
        return jsonify({"message": "BuildForge API is running", "health": "/api/health"})

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/auth/signup")
    def signup():
        data = request.get_json() or {}
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        name = data.get("name", "").strip() or email.split("@")[0]
        if not email or not password:
            return jsonify({"error": "Email and password are required"}), 400
        if User.query.filter_by(email=email).first():
            return jsonify({"error": "Email already registered"}), 409
        user = User(email=email, password_hash=generate_password_hash(password, method=PASSWORD_HASH_METHOD))
        profile = Profile(user=user, name=name, email=email)
        db.session.add_all([user, profile])
        db.session.commit()
        session["user_id"] = user.id
        return jsonify({"user": serialize_user(user)}), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json() or {}
        user = User.query.filter_by(email=data.get("email", "").strip().lower()).first()
        if not user or not check_password_hash(user.password_hash, data.get("password", "")):
            return jsonify({"error": "Invalid credentials"}), 401
        session["user_id"] = user.id
        return jsonify({"user": serialize_user(user)})

    @app.post("/api/auth/logout")
    def logout():
        session.clear()
        return jsonify({"message": "Logged out"})

    @app.get("/api/auth/me")
    def me():
        user = current_user()
        return jsonify({"user": serialize_user(user) if user else None})

    @app.get("/api/profile")
    @login_required
    def get_profile():
        user = current_user()
        return jsonify(serialize_profile(user.profile, user))

    @app.put("/api/profile")
    @login_required
    def update_profile():
        user = current_user()
        data = request.get_json() or {}
        profile = user.profile or Profile(user=user, email=user.email, name=user.email.split("@")[0])
        name = data.get("name", profile.name).strip()
        email = data.get("email", user.email).strip().lower()
        if not name or not email or "@" not in email:
            return jsonify({"error": "A valid name and email are required"}), 400
        existing_user = User.query.filter(func.lower(User.email) == email, User.id != user.id).first()
        if existing_user:
            return jsonify({"error": "Email already registered"}), 409
        user.email = email
        profile.name = name
        profile.email = email
        profile.tech_stack = data.get("tech_stack", profile.tech_stack)
        profile.interests = data.get("interests", profile.interests)
        profile.experience_level = data.get("experience_level", profile.experience_level)
        profile.availability = data.get("availability", profile.availability)
        profile.github_link = data.get("github_link", profile.github_link)
        profile.linkedin_link = data.get("linkedin_link", profile.linkedin_link)
        user.skills = get_or_create_skills(split_values(data.get("skills", [])))
        db.session.add(profile)
        db.session.commit()
        return jsonify(serialize_profile(profile, user))

    @app.get("/api/projects")
    @login_required
    def list_projects():
        viewer = current_user()
        query = Project.query
        search = request.args.get("search", "").strip()
        domain = request.args.get("domain", "").strip()
        difficulty = request.args.get("difficulty", "").strip()
        duration = request.args.get("duration", "").strip()
        skill = request.args.get("skill", "").strip()
        if search:
            query = query.filter(or_(Project.title.ilike(f"%{search}%"), Project.description.ilike(f"%{search}%")))
        if domain:
            query = query.filter(Project.domain.ilike(f"%{domain}%"))
        if difficulty:
            query = query.filter(Project.difficulty == difficulty)
        if duration:
            query = query.filter(Project.duration.ilike(f"%{duration}%"))
        projects = query.order_by(Project.created_at.desc()).all()
        if skill:
            projects = [project for project in projects if skill.lower() in {item.name.lower() for item in project.required_skills}]
        return jsonify([serialize_project(project, viewer) for project in projects])

    @app.get("/api/projects/<int:project_id>")
    @login_required
    def get_project(project_id):
        project = db.get_or_404(Project, project_id)
        return jsonify(serialize_project(project, current_user()))

    @app.post("/api/projects")
    @login_required
    def create_project():
        data = request.get_json() or {}
        required = ["title", "description", "domain", "required_roles", "duration", "difficulty"]
        missing_fields = [field for field in required if not data.get(field)]
        if missing_fields:
            return jsonify({"error": f"Missing required project fields: {', '.join(missing_fields)}"}), 400
        project = Project(
            owner_id=current_user().id,
            title=data["title"],
            description=data["description"],
            domain=data["domain"],
            required_roles=data["required_roles"],
            duration=data["duration"],
            difficulty=data["difficulty"],
            status=data.get("status", "Recruiting"),
            deadline=data.get("deadline"),
            project_type=data.get("project_type"),
            location_mode=data.get("location_mode"),
            github_link=data.get("github_link"),
            demo_link=data.get("demo_link"),
            meeting_link=data.get("meeting_link"),
            notes=data.get("notes"),
            required_skills=get_or_create_skills(split_values(data.get("required_skills", []))),
        )
        db.session.add(project)
        db.session.commit()
        return jsonify(serialize_project(project, current_user())), 201

    @app.post("/api/projects/<int:project_id>/apply")
    @login_required
    def apply_to_project(project_id):
        user = current_user()
        project = db.get_or_404(Project, project_id)
        if project.owner_id == user.id:
            return jsonify({"error": "Owners cannot apply to their own project"}), 400
        if project.status != "Recruiting":
            return jsonify({"error": "This project is not accepting applications"}), 409
        existing = Application.query.filter_by(project_id=project.id, applicant_id=user.id).first()
        if existing:
            return jsonify(serialize_application(existing))
        data = request.get_json() or {}
        application = Application(
            project_id=project.id,
            applicant_id=user.id,
            message=data.get("message"),
            role_applied_for=data.get("role_applied_for"),
            relevant_link=data.get("relevant_link"),
        )
        db.session.add(application)
        create_notification(project.owner_id, f"{user.profile.name if user.profile else user.email} applied to {project.title}.", "application_submitted")
        db.session.commit()
        return jsonify(serialize_application(application)), 201

    @app.get("/api/projects/<int:project_id>/applicants")
    @login_required
    def view_applicants(project_id):
        project = db.get_or_404(Project, project_id)
        if project.owner_id != current_user().id:
            return jsonify({"error": "Only the project owner can view applicants"}), 403
        return jsonify([serialize_application(item) for item in project.applications])

    @app.put("/api/applications/<int:application_id>")
    @login_required
    def update_application(application_id):
        application = db.get_or_404(Application, application_id)
        if application.project.owner_id != current_user().id:
            return jsonify({"error": "Only the project owner can update applications"}), 403
        status = (request.get_json() or {}).get("status")
        if status not in {"Accepted", "Rejected", "Pending"}:
            return jsonify({"error": "Invalid status"}), 400
        previous_status = application.status
        application.status = status
        if status == "Accepted":
            member = ProjectMember.query.filter_by(project_id=application.project_id, user_id=application.applicant_id).first()
            if not member:
                db.session.add(
                    ProjectMember(
                        project_id=application.project_id,
                        user_id=application.applicant_id,
                        role=application.role_applied_for or "Member",
                    )
                )
            if previous_status != "Accepted":
                create_notification(application.applicant_id, f"Your application to {application.project.title} was accepted.", "application_accepted")
                create_notification(application.project.owner_id, f"{application.applicant.profile.name if application.applicant.profile else application.applicant.email} joined {application.project.title}.", "member_joined")
        elif status == "Rejected":
            ProjectMember.query.filter_by(
                project_id=application.project_id, user_id=application.applicant_id
            ).delete()
            if previous_status != "Rejected":
                create_notification(application.applicant_id, f"Your application to {application.project.title} was rejected.", "application_rejected")
        elif status == "Pending":
            ProjectMember.query.filter_by(
                project_id=application.project_id, user_id=application.applicant_id
            ).delete()
        db.session.commit()
        return jsonify(serialize_application(application))

    @app.get("/api/notifications")
    @login_required
    def notifications():
        items = Notification.query.filter_by(user_id=current_user().id).order_by(Notification.created_at.desc()).limit(12).all()
        return jsonify([serialize_notification(item) for item in items])

    @app.post("/api/opportunities/<int:opportunity_id>/save")
    @login_required
    def save_opportunity(opportunity_id):
        db.get_or_404(OpenSourceOpportunity, opportunity_id)
        user = current_user()
        saved = SavedOpportunity.query.filter_by(user_id=user.id, opportunity_id=opportunity_id).first()
        if not saved:
            saved = SavedOpportunity(user_id=user.id, opportunity_id=opportunity_id)
            db.session.add(saved)
            create_notification(user.id, "Open-source opportunity saved to portfolio.", "opportunity_saved")
            db.session.commit()
        return jsonify({"saved": True})

    @app.get("/api/portfolio")
    @login_required
    def portfolio():
        user = current_user()
        memberships = ProjectMember.query.filter_by(user_id=user.id).all()
        accepted_projects = [member.project for member in memberships]
        created_completed = Project.query.filter_by(owner_id=user.id, status="Completed").all()
        saved = SavedOpportunity.query.filter_by(user_id=user.id).all()
        skills = [skill.name for skill in user.skills]
        project_titles = [project.title for project in accepted_projects + created_completed]
        summary = (
            f"{user.profile.name if user.profile else user.email} has contributed to "
            f"{len(project_titles)} projects using {', '.join(skills[:5]) or 'their current skill set'}."
        )
        return jsonify(
            {
                "accepted_projects": [serialize_project(project, user) for project in accepted_projects],
                "completed_projects": [serialize_project(project, user) for project in created_completed],
                "skills_used": skills,
                "saved_opportunities": [item.opportunity_id for item in saved],
                "summary": summary,
            }
        )

    @app.get("/api/applications/mine")
    @login_required
    def my_applications():
        applications = Application.query.filter_by(applicant_id=current_user().id).order_by(Application.created_at.desc()).all()
        return jsonify([serialize_application(item) for item in applications])

    @app.get("/api/dashboard")
    @login_required
    def dashboard():
        user = current_user()
        created_projects = Project.query.filter_by(owner_id=user.id).order_by(Project.created_at.desc()).all()
        applications = Application.query.filter_by(applicant_id=user.id).order_by(Application.created_at.desc()).all()
        candidates = [project for project in Project.query.filter(Project.owner_id != user.id).all() if project.status == "Recruiting"]
        project_matches = attach_ml_scores(user, candidates, project_recommendation_text, "project", score_project_for_user)
        recommended_projects = [
            {
                "score": match["score"],
                "match_score": match["match_score"],
                "why_it_matches": match["why_it_matches"],
                **serialize_project(match["item"], user),
            }
            for match in project_matches[:6]
        ]
        teammate_pool = [candidate for candidate in User.query.filter(User.id != user.id).all() if candidate.profile]
        recommended_teammates = []
        for project in created_projects:
            scored = sorted(
                [
                    {"score": score_user_for_project(candidate, project), "project_title": project.title, "user": serialize_user(candidate)}
                    for candidate in teammate_pool
                ],
                key=lambda item: item["score"],
                reverse=True,
            )
            recommended_teammates.extend([item for item in scored[:3] if item["score"] > 0])
        opportunity_matches = attach_ml_scores(
            user,
            OpenSourceOpportunity.query.all(),
            opportunity_recommendation_text,
            "open-source opportunity",
            lambda opportunity, viewer: score_opportunity_for_user(opportunity, viewer),
        )
        opportunities = [
            {
                "score": match["score"],
                "match_score": match["match_score"],
                "id": match["item"].id,
                "repository_name": match["item"].repository_name,
                "issue_title": match["item"].issue_title,
                "tech_stack": title_values(split_values(match["item"].tech_stack)),
                "difficulty": match["item"].difficulty,
                "good_first_issue": match["item"].good_first_issue,
                "link": match["item"].link,
                "why_it_matches": match["why_it_matches"],
            }
            for match in opportunity_matches[:6]
        ]
        return jsonify(
            {
                "recommended_projects": recommended_projects,
                "recommended_teammates": recommended_teammates[:6],
                "recommended_opportunities": opportunities,
                "applications": [serialize_application(item) for item in applications],
                "created_projects": [serialize_project(item, user) for item in created_projects],
                "notifications": [serialize_notification(item) for item in Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(5).all()],
            }
        )

    @app.cli.command("init-db")
    def init_db():
        try:
            db.create_all()
            ensure_schema_columns()
        except SQLAlchemyError as error:
            db.session.rollback()
            raise SystemExit(
                "Could not create tables. Start MySQL, create the buildforge database, "
                "and verify DATABASE_URL=mysql+pymysql://root:password@localhost:3306/buildforge."
            ) from error
        print("Database tables created.")


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
