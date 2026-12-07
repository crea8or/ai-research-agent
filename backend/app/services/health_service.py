from sqlalchemy import text
from sqlmodel import Session


def check_database_connection(session: Session) -> bool:
    try:
        session.exec(text("SELECT 1"))
        return True
    except Exception:
        return False
