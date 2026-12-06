from app.config.database import SessionLocal
from app.modules.roles.seed import seed_roles_and_permissions


def main():
    db = SessionLocal()

    try:
        seed_roles_and_permissions(db)
        print("Roles and permissions seeded successfully")

    finally:
        db.close()


if __name__ == "__main__":
    main()