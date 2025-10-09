import psycopg2
import os
from contextlib import contextmanager

@contextmanager
def get_db_connection():
    conn = psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB", "postgres"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
    )
    try:
        yield conn
    finally:
        conn.close()

def upsert_repository(repo):
    """Insert or update a single repository"""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO repositories (id, name, owner, stars, last_updated)
                VALUES (%s, %s, %s, %s, NOW())
                ON CONFLICT (id) DO UPDATE SET
                    stars = EXCLUDED.stars,
                    last_updated = NOW()
            """, (repo['id'], repo['name'], repo['owner'], repo['stars']))
        conn.commit()

def batch_upsert_repositories(repos):
    """Insert or update multiple repositories in a single transaction"""
    if not repos:
        return
        
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            # Use execute_values for better performance with multiple inserts
            from psycopg2.extras import execute_values
            execute_values(
                cur,
                """
                INSERT INTO repositories (id, name, owner, stars, last_updated)
                VALUES %s
                ON CONFLICT (id) DO UPDATE SET
                    stars = EXCLUDED.stars,
                    last_updated = NOW()
                """,
                [(repo['id'], repo['name'], repo['owner'], repo['stars']) for repo in repos],
                template="(%s, %s, %s, %s, NOW())",
                page_size=100
            )
        conn.commit()

def get_repository_count():
    """Get the current count of repositories in the database"""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM repositories")
            return cur.fetchone()[0]