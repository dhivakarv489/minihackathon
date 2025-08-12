import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()

app = Flask(__name__)
app.secret_key = "supersecret"

# MongoDB setup
client = MongoClient(os.getenv("mongodb+srv://dhivakar:dhivakar123@cluster0.m7qoysg.mongodb.net/"))
db = client


[os.getenv("DB_NAME")]
applications = db.applications

# File upload folder
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

# Admin credentials
ADMIN_USER = os.getenv("ADMIN_USER")
ADMIN_PASS = os.getenv("ADMIN_PASS")

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/apply", methods=["GET", "POST"])
def apply():
    if request.method == "POST":
        name = request.form.get("name")
        course = request.form.get("course")
        file = request.files.get("document")

        if not name or not course or not file:
            flash("All fields are required!", "error")
            return redirect(url_for("apply"))

        if not allowed_file(file.filename):
            flash("File type not allowed!", "error")
            return redirect(url_for("apply"))

        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

        app_id = applications.insert_one({
            "name": name,
            "course": course,
            "file": filename,
            "status": "Pending"
        }).inserted_id

        flash("Application submitted successfully!", "success")
        return redirect(url_for("status", app_id=str(app_id)))

    return render_template("apply.html")

@app.route("/status/<app_id>")
def status(app_id):
    application = applications.find_one({"_id": ObjectId(app_id)})
    if not application:
        return "Application not found", 404
    return render_template("status.html", application=application)

@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if "admin_logged_in" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        app_id = request.form.get("app_id")
        action = request.form.get("action")
        status = "Approved" if action == "approve" else "Rejected"
        applications.update_one({"_id": ObjectId(app_id)}, {"$set": {"status": status}})
        flash("Application updated!", "success")
        return redirect(url_for("admin"))

    all_apps = list(applications.find())
    return render_template("admin.html", applications=all_apps)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username == ADMIN_USER and password == ADMIN_PASS:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        flash("Invalid credentials", "error")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Logged out", "info")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
