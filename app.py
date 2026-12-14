import os
import uuid
import sqlite3

from PIL import Image, UnidentifiedImageError
from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    session,
    request,
    flash,
    send_from_directory,
    Response
)
from authlib.integrations.flask_client import OAuth
from dotenv import load_dotenv


# -------------------------
# НАСТРОЙКИ
# -------------------------

load_dotenv()

app = Flask(__name__)

SECRET_KEY = os.environ.get("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("Vercel не передал SECRET_KEY")

app.secret_key = SECRET_KEY

IS_VERCEL = os.environ.get("VERCEL") == "1"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

if IS_VERCEL:
    DATABASE = "/tmp/autozone.db"
    UPLOAD_FOLDER = "/tmp/autozone_uploads"
else:
    DATABASE = os.path.join(BASE_DIR, "autozone.db")
    UPLOAD_FOLDER = os.path.join(
        app.static_folder,
        "uploads"
    )

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = IS_VERCEL

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}

SITE_URL = "https://autozone-ten.vercel.app"


# -------------------------
# GOOGLE SEARCH CONSOLE
# -------------------------

@app.route("/google73d5191da97ad741.html")
def google_verification():
    return Response(
        "google-site-verification: google73d5191da97ad741.html",
        mimetype="text/html"
    )


# -------------------------
# SITEMAP XML
# -------------------------

@app.route("/sitemap.xml")
def sitemap():

    pages = [
        SITE_URL + "/",
        SITE_URL + "/car/ferrari",
        SITE_URL + "/car/renault",
        SITE_URL + "/car/mclaren",
        SITE_URL + "/car/redbull"
    ]

    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    ]

    for page in pages:
        xml.append(f"""
    <url>
        <loc>{page}</loc>
    </url>
""")

    xml.append("</urlset>")

    return Response(
        "\n".join(xml),
        mimetype="application/xml"
    )


# -------------------------
# ROBOTS TXT
# -------------------------

@app.route("/robots.txt")
def robots():

    content = f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""

    return Response(
        content,
        mimetype="text/plain"
    )


# -------------------------
# БАЗА ДАННЫХ
# -------------------------

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                nickname TEXT NOT NULL,
                avatar_url TEXT
            )
        """)


init_db()


def get_user(email):
    with get_db() as db:
        return db.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()


# -------------------------
# GOOGLE OAUTH
# -------------------------

oauth = OAuth(app)

google = oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url=(
        "https://accounts.google.com/.well-known/openid-configuration"
    ),
    client_kwargs={
        "scope": "openid email profile"
    }
)


# -------------------------
# ДАННЫЕ О БОЛИДАХ
# -------------------------

CARS = {
    "ferrari": {
        "name": "Ferrari F2004",
        "driver": "Михаэль Шумахер",
        "year": "2004",
        "team": "Scuderia Ferrari",
        "engine": "Ferrari 053 V10",
        "description": (
            "Легендарный болид Ferrari, на котором Михаэль Шумахер "
            "провёл один из самых успешных сезонов в истории Формулы-1."
        ),
        "achievements": (
            "Победа в чемпионате пилотов и Кубке конструкторов 2004 года."
        ),
        "image": "ferrari.jpg"
    },

    "renault": {
        "name": "Renault R25",
        "driver": "Фернандо Алонсо",
        "year": "2005",
        "team": "Mild Seven Renault F1 Team",
        "engine": "Renault RS25 V10",
        "description": (
            "Болид, который помог Фернандо Алонсо завоевать "
            "первый чемпионский титул Формулы-1."
        ),
        "achievements": (
            "Чемпионский титул пилота и Кубок конструкторов 2005 года."
        ),
        "image": "renault.jpg"
    },

    "mclaren": {
        "name": "McLaren MP4/4",
        "driver": "Айртон Сенна",
        "year": "1988",
        "team": "McLaren Honda",
        "engine": "Honda RA168E V6 Turbo",
        "description": (
            "Один из самых знаменитых болидов Формулы-1. "
            "В сезоне 1988 года команда McLaren доминировала в чемпионате."
        ),
        "achievements": (
            "Чемпионский титул Айртона Сенны и Кубок конструкторов 1988 года."
        ),
        "image": "mclaren.jpg"
    },

    "redbull": {
        "name": "Red Bull RB19",
        "driver": "Макс Ферстаппен",
        "year": "2023",
        "team": "Oracle Red Bull Racing",
        "engine": "Honda RBPT V6 Turbo Hybrid",
        "description": (
            "Доминирующий болид сезона 2023 года, "
            "на котором Макс Ферстаппен установил множество рекордов."
        ),
        "achievements": (
            "Победа в чемпионате пилотов и Кубке конструкторов 2023 года."
        ),
        "image": "redbull.jpg"
    }
}


# -------------------------
# ГЛАВНАЯ СТРАНИЦА
# -------------------------

@app.route("/")
def index():
    return render_template("index.html")


# -------------------------
# СТРАНИЦЫ БОЛИДОВ
# -------------------------

@app.route("/car/<car_id>")
def car_details(car_id):

    car = CARS.get(car_id)

    if car is None:
        return "Болид не найден", 404

    return render_template(
        "car.html",
        car=car
    )


# -------------------------
# ВХОД ЧЕРЕЗ GOOGLE
# -------------------------

@app.route("/login")
def login():

    if not os.getenv("GOOGLE_CLIENT_ID"):
        return "Не настроен GOOGLE_CLIENT_ID", 500

    if not os.getenv("GOOGLE_CLIENT_SECRET"):
        return "Не настроен GOOGLE_CLIENT_SECRET", 500

    redirect_uri = url_for(
        "google_callback",
        _external=True
    )

    return google.authorize_redirect(redirect_uri)


@app.route("/authorize")
def google_callback():

    token = google.authorize_access_token()

    user_info = token.get("userinfo")

    if not user_info:
        user_info = google.userinfo()

    if not user_info:
        return "Не удалось получить данные Google", 400

    email = user_info.get("email")

    if not email:
        return "Google не вернул электронную почту", 400

    google_name = user_info.get("name") or "Гонщик"
    google_picture = user_info.get("picture") or ""

    with get_db() as db:
        db.execute("""
            INSERT OR IGNORE INTO users (
                email,
                nickname,
                avatar_url
            )
            VALUES (?, ?, ?)
        """, (email, google_name, google_picture))

    user = get_user(email)

    session["user"] = {
        "email": email,
        "name": user["nickname"],
        "picture": user["avatar_url"]
    }

    return redirect(url_for("profile"))


# -------------------------
# ПРОФИЛЬ
# -------------------------

@app.route("/profile")
def profile():

    if "user" not in session:
        return redirect(url_for("index"))

    user = get_user(session["user"]["email"])

    if not user:
        session.pop("user", None)
        return redirect(url_for("index"))

    return render_template(
        "profile.html",
        user=user
    )


# -------------------------
# ИЗМЕНЕНИЕ НИКНЕЙМА
# -------------------------

@app.route("/profile/update", methods=["POST"])
def update_profile():

    if "user" not in session:
        return redirect(url_for("index"))

    email = session["user"]["email"]
    nickname = request.form.get("nickname", "").strip()

    if not nickname or len(nickname) > 30:
        flash("Никнейм должен содержать от 1 до 30 символов.")
        return redirect(url_for("profile"))

    with get_db() as db:
        db.execute("""
            UPDATE users
            SET nickname = ?
            WHERE email = ?
        """, (nickname, email))

    session["user"]["name"] = nickname

    flash("Никнейм успешно изменён!")

    return redirect(url_for("profile"))


# -------------------------
# ЗАГРУЗКА АВАТАРКИ
# -------------------------

@app.route("/profile/upload-avatar", methods=["POST"])
def upload_avatar():

    if "user" not in session:
        return redirect(url_for("index"))

    file = request.files.get("avatar")

    if not file or not file.filename:
        flash("Сначала выбери фотографию.")
        return redirect(url_for("profile"))

    try:
        image = Image.open(file.stream)
        image_format = image.format

        if image_format not in ALLOWED_FORMATS:
            flash("Поддерживаются JPG, PNG, WEBP и GIF.")
            return redirect(url_for("profile"))

        image.verify()

        extension = {
            "JPEG": ".jpg",
            "PNG": ".png",
            "WEBP": ".webp",
            "GIF": ".gif"
        }[image_format]

        filename = str(uuid.uuid4()) + extension
        filepath = os.path.join(UPLOAD_FOLDER, filename)

        file.stream.seek(0)

        image = Image.open(file.stream)
        image.save(filepath)
        image.close()

        if IS_VERCEL:
            avatar_url = url_for(
                "uploaded_avatar",
                filename=filename
            )
        else:
            avatar_url = url_for(
                "static",
                filename="uploads/" + filename
            )

        email = session["user"]["email"]

        with get_db() as db:
            db.execute("""
                UPDATE users
                SET avatar_url = ?
                WHERE email = ?
            """, (avatar_url, email))

        session["user"]["picture"] = avatar_url

        flash("Аватарка успешно изменена!")

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError
    ):
        flash("Не удалось загрузить изображение.")

    return redirect(url_for("profile"))


# -------------------------
# ВЫДАЧА ЗАГРУЖЕННЫХ АВАТАРОК
# -------------------------

@app.route("/uploads/<filename>")
def uploaded_avatar(filename):

    return send_from_directory(
        UPLOAD_FOLDER,
        filename
    )


# -------------------------
# ВЫХОД ИЗ АККАУНТА
# -------------------------

@app.route("/logout")
def logout():

    session.pop("user", None)

    return redirect(url_for("index"))


# -------------------------
# ОБРАБОТКА СЛИШКОМ БОЛЬШИХ ФАЙЛОВ
# -------------------------

@app.errorhandler(413)
def file_too_large(error):

    flash("Файл слишком большой. Максимальный размер — 5 МБ.")

    return redirect(url_for("profile"))


# -------------------------
# ЗАПУСК ЛОКАЛЬНО
# -------------------------

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
