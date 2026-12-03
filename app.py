from flask import Flask

from config import Config
from backend.database.db import close_db, init_db
from backend.routes.auth import auth_bp, load_logged_in_user
from backend.routes.core import core_bp
from modules.document_intelligence.routes import doc_intel_bp
from modules.predictive_analysis.routes import predictive_bp
from modules.focus_bloom.routes import focus_bp
from modules.mood_quest.routes import mood_bp
from modules.lia_space.routes import lia_bp
from modules.life_compass.routes import compass_bp
from modules.ai_create.routes import ai_create_bp
from modules.you_profile.routes import you_bp
from modules.connected_universe.routes import universe_bp


def create_app(config_class=Config) -> Flask:
    """Application factory for LIFEOS ORBIT."""
    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static",
    )
    app.config.from_object(config_class)

    init_db(app)

    app.before_request(load_logged_in_user)
    app.teardown_appcontext(close_db)

    app.register_blueprint(auth_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(doc_intel_bp)
    app.register_blueprint(predictive_bp)
    app.register_blueprint(focus_bp)
    app.register_blueprint(mood_bp)
    app.register_blueprint(lia_bp)
    app.register_blueprint(compass_bp)
    app.register_blueprint(ai_create_bp)
    app.register_blueprint(you_bp)
    app.register_blueprint(universe_bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
