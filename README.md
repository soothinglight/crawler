# GitHub Crawler

This project crawls GitHub repositories using the GitHub GraphQL API, stores their star counts in a PostgreSQL database, and exports the data as a CSV file.

## Features

- Fetches up to 100,000 repositories and their star counts
- Handles GitHub API rate limits and pagination
- Stores data in a normalized Postgres table
- Exports results to CSV as a GitHub Actions artifact

## Running Locally

1. Set up a local Postgres instance.
2. Set the following environment variables:
    - `POSTGRES_HOST`
    - `POSTGRES_PORT`
    - `POSTGRES_USER`
    - `POSTGRES_PASSWORD`
    - `POSTGRES_DB`
    - `GITHUB_TOKEN` (create a personal access token)
3. Install dependencies:
    ```
    pip install -r requirements.txt
    ```
4. Run the migration:
    ```
    python scripts/migrate_db.py
    ```
5. Run the crawler:
    ```
    python app/crawler.py
    ```
6. Export to CSV:
    ```
    python scripts/dump_db.py
    ```

## CI/CD

- On every push or pull request, the workflow:
    1. Spins up Postgres
    2. Runs migration
    3. Crawls GitHub
    4. Dumps data to CSV
    5. Uploads CSV as an artifact

## Notes

- The workflow uses the default `${{ secrets.GITHUB_TOKEN }}` for API access.
- The database schema is in `app/schema.sql`.