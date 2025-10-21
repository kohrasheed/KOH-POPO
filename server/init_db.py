import models, database, crud

# Create database tables
models.Base.metadata.create_all(bind=database.engine)

# Create a default admin user
db = database.SessionLocal()

# Check if admin user exists
admin_user = crud.get_user_by_username(db, "admin")
if not admin_user:
    import schemas
    admin_data = schemas.UserCreate(
        username="admin",
        email="admin@koh-popo.com",
        password="changeme123"  # Change this in production!
    )
    admin_user = crud.create_user(db, admin_data)
    admin_user.is_admin = True
    db.commit()
    print("Created admin user (username: admin, password: changeme123)")
else:
    print("Admin user already exists")

db.close()
print("Database initialized successfully!")