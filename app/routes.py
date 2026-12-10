import os
import uuid
from functools import wraps
from flask import abort
from app.extensions import db
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.utils import secure_filename
from app.models import User

main = Blueprint("main", __name__)
def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped_view(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)

        return view(*args, **kwargs)

    return wrapped_view
@main.route("/create-student", methods=["GET", "POST"])
@admin_required
def create_student():

    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        email = request.form.get("email", "").strip().lower()

        if not display_name or not email:
            flash("Заповніть усі поля.")
            return redirect(url_for("main.create_student"))

        existing_user = User.query.filter(
            db.or_(
                User.email == email,
                User.username == email
            )
        ).first()

        if existing_user:
            flash("Користувач із такою поштою вже існує.")
            return redirect(url_for("main.create_student"))

        student = User(
            username=email,
            email=email,
            display_name=display_name,
            role="student",
            is_activated=False
        )

        db.session.add(student)
        db.session.commit()

        serializer = URLSafeTimedSerializer(
            current_app.config["SECRET_KEY"]
        )

        token = serializer.dumps(
            email,
            salt="student-activation"
        )

        activation_url = url_for(
            "main.activate_student",
            token=token,
            _external=True
        )

        return render_template(
            "create_student.html",
            activation_url=activation_url,
            created_name=display_name
        )

    return render_template("create_student.html")
@main.route("/activate/<token>", methods=["GET", "POST"])
def activate_student(token):

    serializer = URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"]
    )

    try:
        email = serializer.loads(
            token,
            salt="student-activation",
            max_age=86400
        )

    except SignatureExpired:
        return "Посилання для активації прострочене.", 400

    except BadSignature:
        return "Недійсне посилання.", 400

    student = User.query.filter_by(email=email).first()

    if not student:
        return "Користувача не знайдено.", 404

    if student.is_activated:
        flash("Цей акаунт уже активований.")
        return redirect(url_for("main.login"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash("Пароль має містити щонайменше 8 символів.")
            return render_template("set_password.html")

        if password != confirm_password:
            flash("Паролі не збігаються.")
            return render_template("set_password.html")

        student.set_password(password)
        db.session.commit()

        flash("Акаунт активовано! Тепер можете увійти.")
        return redirect(url_for("main.login"))

    return render_template("set_password.html")
@main.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()

        if user and user.is_activated and user.check_password(password):
            login_user(user)
            flash("Ви успішно увійшли!")

            if user.role == "admin":
                return redirect(url_for("main.index"))

            return redirect(url_for("main.index"))

        flash("Неправильний логін або пароль.")

    return render_template("login.html")

@main.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Ви вийшли з облікового запису.")
    return redirect(url_for("main.login"))

@main.route("/")
def index():
    return render_template("index.html")

@main.route("/lessons")
@login_required
def lessons():

    lessons_list = [
        {
            "id": 1,
            "title": "Introduction to Git and GitHub",
            "description": "Знайомство з Git і GitHub: основи контролю версій, створення репозиторіїв та робота з кодом.",
            "category": "GIT & GITHUB",
            "video_id": "bG-TN6BsG0I"
        },
        {
            "id": 2,
            "title": "Python: List, Dict, Turtle",
            "description": "Робота зі списками,кортежем та словниками Python.",
            "category": "LIST, DICT, TURLE",
            "video_id": "DOOhdhk9OYs"
        }
    ]

    return render_template(
        "lessons.html",
        lessons=lessons_list
    )


@main.route("/materials")
@login_required
def materials():

    materials_list = [
        {
            "title": "Git Basics",
            "category": "Git & GitHub",
            "description": "Основи системи контролю версій Git.",
            "url": "https://git-scm.com/docs",
            "type": "Documentation"
        },
        {
            "title": "GitHub Guides",
            "category": "Git & GitHub",
            "description": "Робота з репозиторіями та GitHub.",
            "url": "https://docs.github.com/",
            "type": "Guide"
        },
        {
            "title": "Python Documentation",
            "category": "Python",
            "description": "Офіційна документація Python.",
            "url": "https://docs.python.org/3/",
            "type": "Documentation"
        },
        {
            "title": "Python Tutorial",
            "category": "Python",
            "description": "Навчальний посібник з основ Python.",
            "url": "https://docs.python.org/3/tutorial/",
            "type": "Tutorial"
        },
        {
            "title": "HTML Reference",
            "category": "HTML & CSS",
            "description": "Довідник HTML-елементів.",
            "url": "https://developer.mozilla.org/en-US/docs/Web/HTML",
            "type": "Reference"
        },
        {
            "title": "CSS Reference",
            "category": "HTML & CSS",
            "description": "Довідник CSS-властивостей.",
            "url": "https://developer.mozilla.org/en-US/docs/Web/CSS",
            "type": "Reference"
        }
    ]

    return render_template(
        "materials.html",
        materials=materials_list
    )


@main.route("/git-cheatsheet")
def git_cheatsheet():
    return render_template("git_cheatsheet.html")

ALLOWED_EXTENSIONS = {"py", "html", "css", "js", "zip"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@main.route("/homework", methods=["GET", "POST"])
@login_required
def homework():

    if request.method == "POST":

        if "file" not in request.files:
            flash("Файл не знайдено.")
            return redirect(url_for("main.homework"))

        file = request.files["file"]

        if file.filename == "":
            flash("Ви не обрали файл.")
            return redirect(url_for("main.homework"))

        if file and allowed_file(file.filename):

            original_name = secure_filename(file.filename)

            unique_name = f"{uuid.uuid4().hex}_{original_name}"

            upload_path = os.path.join(
                current_app.config["UPLOAD_FOLDER"],
                unique_name
            )

            file.save(upload_path)

            flash("Домашнє завдання успішно надіслано!")

            return redirect(url_for("main.homework"))

        flash("Недопустимий формат файлу.")

        return redirect(url_for("main.homework"))

    return render_template("homework.html")
