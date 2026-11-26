import os

from flask import Flask, jsonify
from sqlalchemy import text

from common.models import Book, User  # Register shared models with SQLAlchemy.
from common.progress import init_progress
from common.seed import initialize_common_tables, initialize_lab_tables
from extensions import db
from lessons.arp_spoofing.routes import bp as arp_spoofing_blueprint
from lessons.brute_force.routes import bp as brute_force_blueprint
from lessons.docker_volume.routes import bp as volume_blueprint
from lessons.http_injection.routes import bp as http_injection_blueprint
from lessons.mass_assignment.routes import bp as mass_assignment_blueprint
from lessons.malicious_file_upload.routes import bp as malicious_file_upload_blueprint
from lessons.param_tampering.routes import bp as param_tampering_blueprint
from lessons.sqli.routes import bp as sqli_blueprint
from lessons.idor.routes import bp as idor_blueprint
from lessons.ssrf.routes import bp as ssrf_blueprint
from lessons.traversal.routes import bp as traversal_blueprint
from lessons.xss.routes import bp as xss_blueprint


def create_app():
    app = Flask(__name__)
    database = os.getenv("MYSQL_DATABASE", "app_db")
    username = os.getenv("MYSQL_USER", "app_user")
    password = os.getenv("MYSQL_PASSWORD", "local_password")
    host = os.getenv("MYSQL_HOST", "127.0.0.1")
    port = os.getenv("MYSQL_PORT", "3306")
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mysql+pymysql://{username}:{password}@{host}:{port}/{database}?charset=utf8mb4"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    # Brute Force / Mass Assignment 실습의 진행 상태 쿠키(lab_sid) 발급.
    init_progress(app)

    # kyg: SQL Injection / Parameter Tampering / Reflected XSS / SSRF
    app.register_blueprint(sqli_blueprint)
    app.register_blueprint(idor_blueprint)
    app.register_blueprint(param_tampering_blueprint)
    app.register_blueprint(xss_blueprint)
    app.register_blueprint(ssrf_blueprint)
    # Taewan: HTML Injection / Malicious File Upload / ARP Spoofing
    app.register_blueprint(http_injection_blueprint)
    app.register_blueprint(malicious_file_upload_blueprint)
    app.register_blueprint(arp_spoofing_blueprint)
    # lcw: Directory Traversal / Docker 볼륨 백업 노출
    app.register_blueprint(traversal_blueprint)
    app.register_blueprint(volume_blueprint)
    # kyg_2: Brute Force
    app.register_blueprint(brute_force_blueprint)
    app.register_blueprint(mass_assignment_blueprint)

    with app.app_context():
        try:
            initialize_common_tables()
            initialize_lab_tables()
        except Exception:
            db.session.rollback()
            app.logger.exception("Shared database initialization failed")

    @app.get("/api/health")
    def health():
        try:
            initialize_common_tables()
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok", database="connected")
        except Exception:
            app.logger.exception("Database health check failed")
            return jsonify(status="error", database="disconnected"), 503

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
