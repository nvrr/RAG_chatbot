from app.config.database import SessionLocal
from app.modules.auth.service import cleanup_expired_sessions


def run_cleanup():
    db = SessionLocal()

    try:
        deleted_count = cleanup_expired_sessions(db)
        print(f"Deleted {deleted_count} expired sessions")

    except Exception as error:
        db.rollback()
        print(f"Session cleanup failed: {error}")

    finally:
        db.close()


if __name__ == "__main__":
    run_cleanup()