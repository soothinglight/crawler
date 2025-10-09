import os
import requests
import time
import random
from datetime import datetime, timedelta
from app.db import upsert_repository, batch_upsert_repositories, get_repository_count

GITHUB_API_URL = "https://api.github.com/graphql"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
MAX_REPOS = 100_000

def generate_search_queries():
    """Generate diverse search queries to bypass the 1000 result limit"""
    queries = []
    
    # Different star ranges to get diverse repositories
    star_ranges = [
        "stars:1..10", "stars:11..50", "stars:51..100", "stars:101..500",
        "stars:501..1000", "stars:1001..5000", "stars:5001..10000", "stars:>10000"
    ]
    
    # Different languages to diversify results
    languages = [
        "language:JavaScript", "language:Python", "language:Java", "language:TypeScript",
        "language:C++", "language:C#", "language:PHP", "language:Ruby", "language:Go",
        "language:Rust", "language:Swift", "language:Kotlin", "language:Scala",
        "language:HTML", "language:CSS", "language:Shell", "language:C"
    ]
    
    # Different creation date ranges
    current_year = datetime.now().year
    date_ranges = []
    for year in range(2008, current_year + 1):  # GitHub started in 2008
        date_ranges.append(f"created:{year}-01-01..{year}-12-31")
    
    # Combine different criteria
    for star_range in star_ranges:
        queries.append(star_range)
        
    for language in languages:
        for star_range in star_ranges[:4]:  # Use fewer star ranges with languages
            queries.append(f"{language} {star_range}")
    
    for date_range in date_ranges[-5:]:  # Last 5 years
        for star_range in star_ranges[:3]:
            queries.append(f"{date_range} {star_range}")
    
    # Add some topic-based queries
    topics = ["web", "mobile", "api", "framework", "library", "tool", "game", "ai", "ml", "data"]
    for topic in topics:
        queries.append(f"topic:{topic} stars:>1")
    
    return queries

def fetch_repositories_with_query(query, headers, max_per_query=1000):
    """Fetch repositories for a specific search query"""
    repos_fetched = 0
    cursor = None
    
    while repos_fetched < max_per_query:
        graphql_query = """
        query ($searchQuery: String!, $cursor: String) {
          search(query: $searchQuery, type: REPOSITORY, first: 100, after: $cursor) {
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
        variables = {"searchQuery": query, "cursor": cursor}
        
        try:
            response = requests.post(
                GITHUB_API_URL,
                json={"query": graphql_query, "variables": variables},
                headers=headers,
                timeout=30
            )
            
            if response.status_code != 200:
                print(f"GitHub API error for query '{query}': {response.status_code}")
                break

            data = response.json()
            if "errors" in data:
                print(f"GitHub API errors for query '{query}': {data['errors']}")
                break

            repos = data["data"]["search"]["nodes"]
            if not repos:
                break
            
            # Batch process repositories for better performance
            valid_repos = []
            for repo in repos:
                if repo and repo.get("databaseId"):
                    valid_repos.append({
                        "id": repo["databaseId"],
                        "name": repo["name"],
                        "owner": repo["owner"]["login"],
                        "stars": repo["stargazerCount"]
                    })
            
            if valid_repos:
                batch_upsert_repositories(valid_repos)
            
            repos_fetched += len(repos)
            
            # Check rate limit
            rate_limit = data["data"]["rateLimit"]
            if rate_limit["remaining"] < 5:
                reset_time = rate_limit["resetAt"]
                print(f"Rate limit low ({rate_limit['remaining']}). Waiting until {reset_time}...")
                reset_epoch = int(time.mktime(time.strptime(reset_time[:19], "%Y-%m-%dT%H:%M:%S")))
                now_epoch = int(time.time())
                wait_seconds = max(0, reset_epoch - now_epoch + 10)
                time.sleep(wait_seconds)
            
            # Pagination
            page_info = data["data"]["search"]["pageInfo"]
            if not page_info["hasNextPage"]:
                break
            cursor = page_info["endCursor"]
            
            # Small delay to be respectful
            time.sleep(0.1)
            
        except Exception as e:
            print(f"Error fetching repositories for query '{query}': {e}")
            time.sleep(5)
            break
    
    return repos_fetched

def fetch_repositories():
    headers = {"Authorization": f"Bearer {GITHUB_TOKEN}"}
    total_fetched = 0
    
    # Generate diverse search queries
    search_queries = generate_search_queries()
    random.shuffle(search_queries)  # Randomize order
    
    print(f"Generated {len(search_queries)} search queries to bypass 1000 result limit")
    
    for i, query in enumerate(search_queries):
        if total_fetched >= MAX_REPOS:
            break
            
        print(f"Processing query {i+1}/{len(search_queries)}: '{query}'")
        remaining_needed = MAX_REPOS - total_fetched
        max_per_query = min(1000, remaining_needed)
        
        fetched = fetch_repositories_with_query(query, headers, max_per_query)
        total_fetched += fetched
        
        print(f"Fetched {fetched} repos from this query. Total: {total_fetched}/{MAX_REPOS}")
        
        if fetched == 0:
            continue
            
        # Brief pause between queries
        time.sleep(1)
    
    print(f"Crawling completed. Total repositories processed: {total_fetched}")
    
    # Get final count from database
    final_count = get_repository_count()
    print(f"Total unique repositories in database: {final_count}")

if __name__ == "__main__":
    fetch_repositories()