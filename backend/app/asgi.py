from backend.app.db.database import SessionLocal
from backend.app.main import create_app


app = create_app(SessionLocal, enable_scheduler=True)
