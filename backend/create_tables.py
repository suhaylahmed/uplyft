from app.db.database import engine, Base
from app.db import models  # IMPORTANT: registers all models

Base.metadata.create_all(bind=engine)
print("✅ Tables created successfully")