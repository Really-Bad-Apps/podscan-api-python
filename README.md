# podscan-api-python

Typed Python client for the [Podscan.fm](https://podscan.fm) REST API
([API docs](https://podscan.fm/docs/rest-api)).

This is an independent, community-maintained client. It is not an official
Podscan product.

## Installation

```bash
pip install git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

### As a dependency in pyproject.toml
```toml
dependencies = [
    "podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git",
]
```

### As a dependency in requirements.txt
```
podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

## Configuration

Get an API key from your [Podscan dashboard](https://podscan.fm/user/api-tokens).

| Variable | Purpose |
|---|---|
| `PODSCAN_API_KEY` | API key, sent as `Authorization: Bearer <key>` |
| `PODSCAN_TEAM_ID` | Team ID (`te_…`), needed for team endpoints (alerts, lists, reports) |

## Usage

```python
from podscan_api import (
    DailyLimitError,
    EpisodeSearchParams,
    FeedDateQuery,
    FeedGuidQuery,
    PodcastEpisodesParams,
    PodcastSearchParams,
    PodscanClient,
    TranscriptOptions,
)

with PodscanClient.from_env() as client:
    # Full-text search: AND / OR / NOT, "exact phrases", word*, "a b"~5
    page = client.podcasts.search(PodcastSearchParams(query='"true crime"', per_page=10))
    for podcast in page.items:
        print(podcast.podcast_id, podcast.podcast_name, podcast.reach.audience_size)

    # Episodes of a podcast, without transcripts (much faster)
    episodes = client.podcasts.episodes(
        "pd_...",
        PodcastEpisodesParams(per_page=25, transcript=TranscriptOptions(exclude_transcript=True)),
    )

    # Transcript search across all podcasts
    hits = client.episodes.search(
        EpisodeSearchParams(query="openai", search_fields=["transcription"])
    )

    # One episode with a readable transcript
    episode = client.episodes.get(
        "ep_...", TranscriptOptions(transcript_formatter="paragraph_no_timestamps")
    )

    # Up to 250 episodes in one request
    result = client.episodes.bulk(["ep_1", "ep_2"])

    print(client.last_rate_limit.remaining)
```

### Matching your own RSS data

```python
with PodscanClient.from_env() as client:
    by_audio = client.episodes.find_by_enclosure_urls(["https://.../episode.mp3"])  # up to 50
    by_guid = client.episodes.find_by_feed_and_guid("https://.../feed.rss", "<guid>")
    # posted_at is a Unix timestamp; may return several candidates
    by_date = client.episodes.find_by_feed_and_date("https://.../feed.rss", 1571131286, 24)
    # Batch forms: up to 50 rows per request, one result per row, in order
    rows = client.episodes.find_by_feed_and_guids(
        [FeedGuidQuery("https://.../feed.rss", "<guid>"), FeedGuidQuery("https://.../b.rss", "<guid>")]
    )
    for row in rows:
        print(row.guid, [episode.episode_id for episode in row.lookup.episodes])
    client.episodes.find_by_feed_and_dates(
        [FeedDateQuery("https://.../feed.rss", 1571131286)], tolerance_hours=24
    )
    client.podcasts.find_by_rss(["https://.../feed.rss"])
```

### Who is on a podcast

```python
with PodscanClient.from_env() as client:
    analysis = client.podcasts.analysis("pd_...")   # guests, hosts, sponsors + episode counts
    for guest in analysis.guests:
        print(guest.name, guest.company, guest.episode_count)

    client.podcasts.latest_guests("pd_...")          # None if no episode had guests
    client.podcasts.latest_sponsors("pd_...")        # None if no episode was sponsored

    people = client.episodes.entities("ep_...")      # hosts / guests / sponsors with en_ IDs
    client.entities.appearances(people.guests[0].entity_id)
```

### Related shows and rankings

```python
from podscan_api import AudienceOverlapParams, DiscoverParams, RankingsParams

with PodscanClient.from_env() as client:
    similar = client.podcasts.related("pd_...")      # full Podcast records

    overlap = client.podcasts.audience_overlap("pd_...", AudienceOverlapParams(limit=10))
    if not overlap.results:
        print(overlap.source.reason)                 # e.g. insufficient_listener_data

    # Slow endpoint: waits up to 120s by default instead of the client's 30s
    top = client.podcasts.rankings(RankingsParams(min_score=90, limit=50))
    print(top.total_count, [p.podcast_name for p in top.podcasts])

    history = client.podcasts.chart_history("pd_...", days=30)   # days 7-30
    print(history.overall)                           # e.g. strongly_up
    for trend in history.trends:
        print(trend.platform, trend.category, trend.first_rank, "->", trend.last_rank)

    # Vector-similar shows; unknown index names fall back to "content"
    found = client.podcasts.discover("pd_...", DiscoverParams(limit=10))
    for match in found.podcasts:
        print(match.similarity_score, match.podcast.podcast_name)
```

### Audience demographics and brand safety

Podscan's estimates, not measured audience data. Each method returns None when
Podscan has nothing for that show or episode yet.

```python
with PodscanClient.from_env() as client:
    audience = client.podcasts.demographics("pd_...")
    if audience:
        print(audience.age, audience.gender_skew, audience.purchasing_power)
        for share in audience.geographic_distribution:
            print(share.label, share.percentage)

    safety = client.podcasts.brand_safety("pd_...")   # GARM, last 10 assessed episodes
    if safety:
        print(safety.aggregation.max_risk_level, safety.aggregation.most_common_recommendation)

    client.episodes.demographics("ep_...")            # adds a reason per headline field
    verdict = client.episodes.brand_safety("ep_...")
    if verdict:
        print(verdict.overall.advertiser_recommendation)
        for category in verdict.categories:
            print(category.name, category.risk_level, category.timestamps)
```

### Catalogue statistics and identity changes

```python
with PodscanClient.from_env() as client:
    stats = client.stats.get()
    print(stats.total_podcasts, stats.active_podcasts, stats.active_window_days)
    for item in stats.top_hosting_companies_active[:5]:   # largest first
        print(item.name, item.count)

    # Log of ID and publisher changes, oldest first, paged by cursor
    page = client.identity_changes.list(per_page=100)
    for change in page.items:
        print(change.subject_id, change.change_type, change.field_name, change.after)
    if page.has_more:
        page = client.identity_changes.list(cursor=page.next_cursor)

    # Or let the client follow the cursor; each page is one request
    for change in client.identity_changes.iterate(cursor=saved_cursor):
        ...
```

### Bulk exports

Listings only: the client does not download the multi-GB files. Each export's
`download_url` is a presigned link that expires after about two hours, so list
again rather than storing it.

```python
with PodscanClient.from_env() as client:
    listing = client.exports.episodes()          # newest first, plan lookback window
    latest = listing.exports[0]
    print(latest.episode_count, latest.file_size, latest.download_url)
    for export_format in latest.ready_formats():  # e.g. jsonl, jsonl.gz
        print(export_format.name, export_format.size_bytes)

    page = client.exports.deliveries()           # cursor-paged, like identity_changes
```

### Discovery, charts and your team

```python
from podscan_api import EntitySearchParams, PageParams, SearchParams

with PodscanClient.from_env() as client:
    client.topics.trending("weekly", limit=10)
    client.topics.search(SearchParams(query="artificial intelligence"))
    people = client.entities.search(EntitySearchParams(query="Sam Altman", role="guest"))
    client.entities.appearances(people.items[0].entity_id, PageParams(per_page=10))
    client.sponsors.top(sort="rising", limit=20)       # then sponsors.get(s.sponsor_id)
    client.companies.trending(window="weekly")
    client.publishers.search(SearchParams(query="NPR"))
    client.charts.trending("us")

    # Drill-downs from an ID you already have
    client.publishers.podcasts("pb_...")
    client.sponsors.podcasts("en_...")              # shows a sponsor advertised on
    client.sponsors.trend("en_...")                 # sponsored episodes per day
    client.companies.episodes("co_...")             # one row per mention
    client.companies.mentions_timeseries("co_...")  # daily mentions, 90 days
    client.entities.similar("en_...")
    client.topics.related("tp_...")
    client.charts.categories("apple", "us")

    # Team endpoints use PODSCAN_TEAM_ID (read-only methods for now)
    client.team.alerts()
    client.team.lists()
    client.team.reports()
```

All dates are Unix timestamps (UTC), in models and in parameters such as
`since` / `before`. Every model keeps the original payload in `raw` for fields
not modelled yet, and `client.get(path, params)` reaches any endpoint that has no
typed method yet.

### Errors and rate limits

Errors are typed (`AuthenticationError`, `NotFoundError`, `PermissionDeniedError`,
`InvalidRequestError`, ...). Rate limits raise subclasses of `RateLimitError`:

| Error | Retried automatically? |
|---|---|
| `PerMinuteLimitError`, `ConcurrencyLimitError` | Yes, after `Retry-After` (any method: a rejected request did nothing) |
| `DailyLimitError` | No |
| `ActionLimitError` (per-action caps such as deep scans) | No |

503 responses (data being prepared) and other 5xx / network errors are retried
for reads only. Configure with `PodscanConfig(max_retries=..., max_retry_wait_seconds=...)`.

### Merged IDs

When a podcast, person or publisher ID was merged into another, Podscan answers
with the surviving record. `client.last_response.aliases_followed` lists the
`requested_id` → `merged_into` pairs so you can update stored IDs.

## Development

### Setup

> **Note (Python 3.13+):** `python3 -m venv .` writes a `.gitignore` with `*`
> into the venv root, which is the project root under this convention, so
> re-creating the venv here **overwrites this project's `.gitignore`**. If you
> re-create the venv, restore the tracked file immediately:
> `git checkout .gitignore`.

```bash
# Create virtual environment (Python 3.13+)
python3.13 -m venv .

# Activate virtual environment
source bin/activate  # On Windows: Scripts\activate

# Install dependencies
pip install --upgrade -r requirements.txt
pip install -e .

# Run tests
pytest
```

The test suite mocks HTTP and never calls the live Podscan API.

## License

MIT

## Author

Jason Byteforge
