from backend.app.db.database import SessionLocal
from backend.app.main import create_app
from backend.app.sources.factory import create_configured_source


app = create_app(SessionLocal, source=create_configured_source(), enable_scheduler=True)
