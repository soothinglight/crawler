import psycopg2
import os
import csv

def dump_repositories():
    conn = psycopg2.connect(
        dbname=os.getenv("POSTGRES_DB", "postgres"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", "postgres"),
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
    )
    cur = conn.cursor()
    
    # Get count first
    cur.execute("SELECT COUNT(*) FROM repositories")
    count = cur.fetchone()[0]
    print(f"Dumping {count} repositories to CSV...")
    
    cur.execute("SELECT id, name, owner, stars, last_updated FROM repositories ORDER BY stars DESC")
    rows = cur.fetchall()
    
    with open("repositories.csv", "w", newline='', encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "name", "owner", "stars", "last_updated"])
        writer.writerows(rows)
    
    print(f"Successfully dumped {len(rows)} repositories to repositories.csv")
    cur.close()
    conn.close()

if __name__ == "__main__":
    dump_repositories()