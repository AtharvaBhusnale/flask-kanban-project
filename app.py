import os
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    current_user,
    login_required,
)

# --- App Configuration ---
app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SECRET_KEY"] = "a_very_secret_key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
    basedir, "projects.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# --- Login Manager Setup ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"  # Redirect to 'login' route if not logged in
login_manager.login_message = "You must be logged in to access this page."
login_manager.login_message_category = "info"


# --- Database Models ---
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    projects = db.relationship("Project", backref="author", lazy=True)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    tasks = db.relationship(
        "Task", backref="project", lazy=True, cascade="all, delete-orphan"
    )


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.String(200), nullable=False)
    status = db.Column(
        db.String(20), nullable=False, default="todo"
    )  # 'todo', 'in_progress', 'done'
    project_id = db.Column(db.Integer, db.ForeignKey("project.id"), nullable=False)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# --- Authentication Routes ---
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username")).first()
        if user and user.password == request.form.get("password"):
            login_user(user, remember=True)
            return redirect(url_for("dashboard"))
        flash("Invalid username or password", "danger")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        # Check if user already exists
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("Username already exists. Please choose a different one.", "warning")
            return redirect(url_for("register"))

        # (Note: In a real app, hash the password!)
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# --- Main Application Routes ---
@app.route("/")
@login_required
def dashboard():
    projects = Project.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", projects=projects)


@app.route("/project/new", methods=["POST"])
@login_required
def new_project():
    project_name = request.form.get("project_name")
    if project_name and project_name.strip():
        new_proj = Project(name=project_name, user_id=current_user.id)
        db.session.add(new_proj)
        db.session.commit()
        flash("New project created!", "success")
    else:
        flash("Project name cannot be empty.", "warning")
    return redirect(url_for("dashboard"))


@app.route("/project/<int:project_id>")
@login_required
def view_project(project_id):
    project = Project.query.get_or_404(project_id)

    # Security check: ensure current user owns this project
    if project.user_id != current_user.id:
        flash("Access denied. This is not your project.", "danger")
        return redirect(url_for("dashboard"))

    tasks_todo = Task.query.filter_by(project_id=project_id, status="todo").all()
    tasks_in_progress = Task.query.filter_by(
        project_id=project_id, status="in_progress"
    ).all()
    tasks_done = Task.query.filter_by(project_id=project_id, status="done").all()

    return render_template(
        "project_view.html",
        project=project,
        tasks_todo=tasks_todo,
        tasks_in_progress=tasks_in_progress,
        tasks_done=tasks_done,
    )


@app.route("/project/<int:project_id>/add_task", methods=["POST"])
@login_required
def add_task(project_id):
    project = Project.query.get_or_404(project_id)
    if project.user_id != current_user.id:
        return redirect(url_for("dashboard"))  # Access denied

    task_content = request.form.get("task_content")
    if task_content and task_content.strip():
        new_task = Task(content=task_content, project_id=project_id)
        db.session.add(new_task)
        db.session.commit()
    else:
        flash("Task content cannot be empty.", "warning")
    return redirect(url_for("view_project", project_id=project_id))


@app.route("/task/move/<int:task_id>/<string:new_status>")
@login_required
def move_task(task_id, new_status):
    task = Task.query.get_or_404(task_id)

    # Security check
    if task.project.user_id != current_user.id:
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard"))

    if new_status in ["todo", "in_progress", "done"]:
        task.status = new_status
        db.session.commit()
    return redirect(url_for("view_project", project_id=task.project_id))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # Create database tables if they don't exist
    app.run(debug=True)
