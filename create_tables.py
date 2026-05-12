# from app.db.session import engine, Base

# # IMPORT ALL MODELS
# from app.db.models import *

# Base.metadata.create_all(bind=engine)

# print("Tables created successfully!")

# from app.db.session import Base
# from app.db.models import *

# print(Base.metadata.tables.keys())


# import secrets
# print(secrets.token_hex(32))

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

print(pwd_context.hash("passadmin1"))
print(pwd_context.hash("passadmin2"))
print(pwd_context.hash("passadmin3"))
