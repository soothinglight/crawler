import os
import requests
import time
from app.db import upsert_repository

GITHUB_API_URL = "https://api.github.com/graphql"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
MAX_REPOS = 100_000

def fetch_repositories():
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
    total_fetched = 0
    cursor = None

    while total_fetched < MAX_REPOS:
        query = """
        query ($cursor: String) {
          search(query: "stars:>0", type: REPOSITORY, first: 100, after: $cursor) {
            nodes {
              ... on Repository {
                databaseId
                name
                owner { login }
                stargazerCount
              }
            }
            pageInfo {
              endCursor
              hasNextPage
            }
          }
          rateLimit {
            remaining
            resetAt
          }
        }
        """
        variables = {"cursor": cursor}
        response = requests.post(
            GITHUB_API_URL,
            json={"query": query, "variables": variables},
            headers=headers
        )
        if response.status_code != 200:
            print(f"GitHub API error: {response.status_code} {response.text}")
            time.sleep(10)
            continue

        data = response.json()
        if "errors" in data:
            print(f"GitHub API errors: {data['errors']}")
            time.sleep(10)
            continue

        repos = data["data"]["search"]["nodes"]
        for repo in repos:
            upsert_repository({
                "id": repo["databaseId"],
                "name": repo["name"],
                "owner": repo["owner"]["login"],
                "stars": repo["stargazerCount"]
            })
        total_fetched += len(repos)
        print(f"Fetched {total_fetched} repositories...")

        # Pagination
        page_info = data["data"]["search"]["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = page_info["endCursor"]

        # Rate limit handling
        rate_limit = data["data"]["rateLimit"]
        if rate_limit["remaining"] < 10:
            reset_time = rate_limit["resetAt"]
            print(f"Rate limit low. Waiting until {reset_time}...")
            # Convert reset_time (ISO8601) to epoch seconds
            reset_epoch = int(time.mktime(time.strptime(reset_time[:19], "%Y-%m-%dT%H:%M:%S")))
            now_epoch = int(time.time())
            wait_seconds = max(0, reset_epoch - now_epoch)
            time.sleep(wait_seconds + 5)

if __name__ == "__main__":
    fetch_repositories()