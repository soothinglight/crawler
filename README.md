# GitHub Crawler

This project crawls GitHub repositories using the GraphQL API to collect star counts and store them in a PostgreSQL database. It's designed to efficiently collect data on 100,000 repositories while respecting GitHub's rate limits and API constraints.

## Key Features

- **Bypasses GitHub's 1000 search result limit** by using multiple diverse search queries
- **Efficient batch processing** for database operations
- **Rate limit handling** with automatic backoff and retry mechanisms
- **Duplicate handling** using PostgreSQL's UPSERT functionality
- **Comprehensive logging** for monitoring progress
- **CI/CD pipeline** with GitHub Actions

## Architecture

The solution follows clean architecture principles with clear separation of concerns:

- `app/crawler.py` - Core crawling logic with rate limiting and pagination
- `app/db.py` - Database abstraction layer with batch operations
- `app/schema.sql` - Database schema definition
- `scripts/migrate.py` - Database migration runner
- `scripts/dump_db.py` - Data export utility

## How It Works

### Overcoming the 1000 Result Limit

GitHub's search API has a hard limit of 1000 results per query. To collect 100,000 repositories, the crawler:

1. **Generates diverse search queries** using different criteria:
   - Star ranges (1-10, 11-50, 51-100, etc.)
   - Programming languages (JavaScript, Python, Java, etc.)
   - Creation date ranges (by year)
   - Topics (web, mobile, api, etc.)

2. **Executes multiple queries** to gather repositories from different segments
3. **Handles duplicates** automatically using PostgreSQL's ON CONFLICT clause
4. **Batches database operations** for optimal performance

### Rate Limit Management

- Monitors GitHub's rate limit in real-time
- Automatically waits when approaching limits
- Implements exponential backoff for errors
- Respects GitHub's guidelines for API usage

## Database Schema

```sql
CREATE TABLE repositories (
    id BIGINT PRIMARY KEY,           -- GitHub's internal repository ID
    name TEXT NOT NULL,              -- Repository name
    owner TEXT NOT NULL,             -- Repository owner/organization
    stars INTEGER NOT NULL,          -- Current star count
    last_updated TIMESTAMP NOT NULL  -- When this record was last updated
);
```

The schema is designed for:
- **Efficient updates**: Primary key on GitHub's stable repository ID
- **Upsert operations**: Handle duplicate repositories gracefully
- **Time tracking**: Monitor when data was last refreshed
- **Future extensibility**: Easy to add new columns

## Scaling Considerations

### For 500 Million Repositories

If scaling to 500 million repositories, I would implement:

1. **Distributed Architecture**
   - Multiple worker processes/containers
   - Message queue (Redis/RabbitMQ) for work distribution
   - Horizontal scaling across multiple machines

2. **Database Optimizations**
   - Database sharding by repository ID ranges
   - Read replicas for data export operations
   - Partitioning by creation date or star count ranges
   - Connection pooling (PgBouncer)

3. **Enhanced Search Strategy**
   - More granular search queries (smaller star ranges)
   - Geographic/language-based distribution
   - Time-based crawling (recent vs. historical)
   - Priority queues for high-value repositories

4. **Infrastructure**
   - Container orchestration (Kubernetes)
   - Auto-scaling based on API rate limits
   - Monitoring and alerting (Prometheus/Grafana)
   - Data pipeline orchestration (Airflow)

5. **Storage Strategy**
   - Data lake for raw API responses
   - Separate OLTP and OLAP systems
   - Compressed storage for historical data

### Schema Evolution for Additional Metadata

The current schema can evolve to support richer metadata:

```sql
-- Core repositories table (unchanged)
CREATE TABLE repositories (
    id BIGINT PRIMARY KEY,
    name TEXT NOT NULL,
    owner TEXT NOT NULL,
    stars INTEGER NOT NULL,
    last_updated TIMESTAMP NOT NULL
);

-- Issues tracking
CREATE TABLE repository_issues (
    repository_id BIGINT REFERENCES repositories(id),
    total_issues INTEGER NOT NULL,
    open_issues INTEGER NOT NULL,
    closed_issues INTEGER NOT NULL,
    last_updated TIMESTAMP NOT NULL,
    PRIMARY KEY (repository_id)
);

-- Pull requests tracking
CREATE TABLE repository_pull_requests (
    repository_id BIGINT REFERENCES repositories(id),
    total_prs INTEGER NOT NULL,
    open_prs INTEGER NOT NULL,
    closed_prs INTEGER NOT NULL,
    merged_prs INTEGER NOT NULL,
    last_updated TIMESTAMP NOT NULL,
    PRIMARY KEY (repository_id)
);

-- Individual issues (for detailed tracking)
CREATE TABLE issues (
    id BIGINT PRIMARY KEY,
    repository_id BIGINT REFERENCES repositories(id),
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    state TEXT NOT NULL,
    comments_count INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    last_crawled TIMESTAMP NOT NULL
);

-- Individual pull requests
CREATE TABLE pull_requests (
    id BIGINT PRIMARY KEY,
    repository_id BIGINT REFERENCES repositories(id),
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    state TEXT NOT NULL,
    comments_count INTEGER NOT NULL,
    review_comments_count INTEGER NOT NULL,
    commits_count INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    last_crawled TIMESTAMP NOT NULL
);

-- Comments (for both issues and PRs)
CREATE TABLE comments (
    id BIGINT PRIMARY KEY,
    issue_id BIGINT REFERENCES issues(id),
    pull_request_id BIGINT REFERENCES pull_requests(id),
    author TEXT NOT NULL,
    body TEXT,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    CHECK ((issue_id IS NULL) != (pull_request_id IS NULL))
);

-- CI checks
CREATE TABLE ci_checks (
    id BIGINT PRIMARY KEY,
    pull_request_id BIGINT REFERENCES pull_requests(id),
    name TEXT NOT NULL,
    status TEXT NOT NULL,
    conclusion TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    last_updated TIMESTAMP NOT NULL
);
```

### Efficient Update Strategy

For handling incremental updates (e.g., PR comments growing from 10 to 20):

1. **Incremental Crawling**
   - Track `last_crawled` timestamps
   - Use GitHub's `updated_at` filters
   - Only fetch changed resources

2. **Differential Updates**
   - Compare current vs. previous state
   - Update only changed fields
   - Batch similar operations

3. **Event-Driven Architecture**
   - GitHub webhooks for real-time updates
   - Queue-based processing
   - Eventual consistency model

4. **Optimized Queries**
   - Indexes on frequently queried columns
   - Partial indexes for active records
   - Materialized views for aggregations

## Running the Project

### Local Development
```bash
# Install dependencies
pip install -r requirements.txt

# Set up PostgreSQL and environment variables
export POSTGRES_HOST=localhost
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=your_password
export GITHUB_TOKEN=your_github_token

# Run migration
python scripts/migrate.py

# Start crawling
python -m app.crawler

# Export data
python scripts/dump_db.py
```

### GitHub Actions
The project includes a complete CI/CD pipeline that:
1. Sets up PostgreSQL service container
2. Installs dependencies
3. Runs database migrations
4. Executes the crawler
5. Exports data as CSV artifact

## Performance Characteristics

- **Crawl Speed**: ~1000 repositories per minute (limited by GitHub rate limits)
- **Database Performance**: Batch inserts of 100 records per transaction
- **Memory Usage**: Minimal - processes repositories in small batches
- **Storage**: ~100KB per 1000 repositories (compressed)

## Monitoring and Observability

The crawler provides comprehensive logging:
- Progress tracking with repository counts
- Rate limit monitoring
- Error handling and retry logic
- Final statistics and database counts