
import sqlite3

from pathlib import Path
from flask import (
    Flask, render_template, request,
    send_from_directory, redirect, url_for, abort
)
from werkzeug.utils import secure_filename

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "database" / "site.db"
RESOURCES = BASE_DIR / "static" / "resources"

app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB

ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "webp", "tex", "pdf"
}


# BASE DE DATOS

def init_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    RESOURCES.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                filename TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Incorporar archivos que ya estaban en la carpeta
        existing = {
            row[0] for row in connection.execute(
                "SELECT filename FROM resources"
            ).fetchall()
        }

        for file in RESOURCES.iterdir():
            if file.is_file() and allowed_file(file.name):
                if file.name not in existing:
                    connection.execute("""
                        INSERT OR IGNORE INTO resources
                        (title, filename, category)
                        VALUES (?, ?, ?)
                    """, (
                        file.stem,
                        file.name,
                        get_category(file.name)
                    ))


# VALIDACIONES

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def get_category(filename):
    extension = Path(filename).suffix.lower()

    if extension in [".png", ".jpg", ".jpeg", ".webp"]:
        return "Imagen"

    if extension == ".tex":
        return "LaTeX"

    return "PDF"


# LISTAR RECURSOS

def get_resources():
    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        rows = connection.execute("""
            SELECT id, title, filename, category
            FROM resources
            ORDER BY created_at DESC, id DESC
        """).fetchall()

    return [dict(row) for row in rows]

# PAGINA PRINCIPAL

@app.route("/")
def home():
    return render_template(
        "index.html",
        resources=get_resources()
    )


# FORMULARIO DE CONTACTO

@app.route("/contact", methods=["POST"])
def contact():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()

    if not name or not email or not message:
        return "Completa todos los campos.", 400

    with sqlite3.connect(DATABASE) as connection:
        connection.execute("""
            INSERT INTO messages (name, email, message)
            VALUES (?, ?, ?)
        """, (name, email, message))

    return redirect(url_for("home") + "#contact")


# SUBIR RECURSOS SIN CONTRASEÑA

@app.route("/upload-resource", methods=["POST"])
def upload_resource():
    title = request.form.get("title", "").strip()

    if not title:
        return "Escribe un título para la publicación.", 400

    if len(title) > 100:
        return "El título no puede superar los 100 caracteres.", 400

    if "file" not in request.files:
        return "No se seleccionó ningún archivo.", 400

    uploaded_file = request.files["file"]

    if uploaded_file.filename == "":
        return "Selecciona un archivo.", 400

    if not allowed_file(uploaded_file.filename):
        return "Formato de archivo no permitido.", 400

    filename = secure_filename(uploaded_file.filename)

    if not filename:
        return "Nombre de archivo no válido.", 400

    RESOURCES.mkdir(parents=True, exist_ok=True)

    destination = RESOURCES / filename
    stem = destination.stem
    suffix = destination.suffix
    counter = 1

    # Evitar sobrescribir archivos existentes
    while destination.exists():
        filename = f"{stem}_{counter}{suffix}"
        destination = RESOURCES / filename
        counter += 1

    uploaded_file.save(destination)

    try:
        with sqlite3.connect(DATABASE) as connection:
            connection.execute("""
                INSERT INTO resources (title, filename, category)
                VALUES (?, ?, ?)
            """, (title, filename, get_category(filename)))

    except Exception:
        destination.unlink(missing_ok=True)
        raise

    return redirect(url_for("home") + "#resources")


# ELIMINAR RECURSOS

@app.route("/delete-resource/<int:resource_id>", methods=["POST"])
def delete_resource(resource_id):

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        resource = connection.execute("""
            SELECT filename
            FROM resources
            WHERE id = ?
        """, (resource_id,)).fetchone()

        if resource is None:
            abort(404)

        filename = resource["filename"]

        if not allowed_file(filename):
            abort(400)

        file_path = (RESOURCES / filename).resolve()

        # Comprobar que el archivo pertenece a la carpeta de recursos
        if file_path.parent != RESOURCES.resolve():
            abort(400)

        if file_path.is_file():
            file_path.unlink()

        connection.execute("""
            DELETE FROM resources
            WHERE id = ?
        """, (resource_id,))

    return redirect(url_for("home") + "#resources")


# DESCARGAR RECURSOS

@app.route("/resources/<path:filename>")
def download_resource(filename):
    safe_name = secure_filename(filename)

    if not safe_name or safe_name != filename:
        abort(404)

    if not allowed_file(safe_name):
        abort(404)

    return send_from_directory(
        RESOURCES,
        safe_name,
        as_attachment=True
    )


# ARCHIVOS DEMASIADO GRANDES

@app.errorhandler(413)
def file_too_large(error):
    return "El archivo supera el límite de 20 MB.", 413


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5003)
