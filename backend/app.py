import os

from flask import Flask, jsonify
from sqlalchemy import text

from common.models import Book, User  # Register shared models with SQLAlchemy.
from common.seed import initialize_common_tables
from extensions import db
from lessons.param_tampering.routes import bp as param_tampering_blueprint
from lessons.sqli.routes import bp as sqli_blueprint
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
    app.register_blueprint(sqli_blueprint)
    app.register_blueprint(param_tampering_blueprint)
    app.register_blueprint(xss_blueprint)

    with app.app_context():
        try:
            initialize_common_tables()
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
