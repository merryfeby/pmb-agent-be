from app.db.session import engine, Base

# IMPORT ALL MODELS
from app.db.models import *

Base.metadata.create_all(bind=engine)

print("Tables created successfully!")