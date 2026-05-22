from app.db.database import SessionLocal
from app.db.crud import UserCRUD, DashboardMetricCRUD
from app.db import models

db = SessionLocal()
try:
    user = db.query(models.User).first()
    if user:
        print("Found user:", user.email)
        try:
            metric = DashboardMetricCRUD.get_by_user(db, user.id)
            print("Metric:", metric)
        except Exception as e:
            print("Metric error:", type(e).__name__, str(e))
except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    db.close()
