# podscan-api-python

Typed Python client for the [Podscan.fm](https://podscan.fm) REST API
([API docs](https://podscan.fm/docs/rest-api)).

This is an independent, community-maintained client. It is not an official
Podscan product.

- **Read-only by design.** Typed methods exist for Podscan's read endpoints only:
  search, lookups, analytics, charts, exports and team data. Nothing creates,
  changes or deletes data. `client.request()` remains available for anything else.
- **Typed results.** Every response is a frozen dataclass, never a raw dict.
- **Unix timestamps everywhere.** All dates in results and parameters are `int`
  seconds (UTC).
- **Rate-limit aware.** Errors are typed, retries are safe, and the
  `X-RateLimit-*` headers are exposed.

## Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Quick start](#quick-start)
- [Core concepts](#core-concepts)
- [Usage examples](#usage-examples)
- [Method reference](#method-reference)
- [Errors, retries and rate limits](#errors-retries-and-rate-limits)
- [Development](#development)

## Installation

Requires Python 3.13+.

```bash
pip install git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

As a dependency in `pyproject.toml`:

```toml
dependencies = [
    "podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git",
]
```

As a dependency in `requirements.txt`:

```
podscan-api-python @ git+https://github.com/Really-Bad-Apps/podscan-api-python.git
```

The only runtime dependency is [httpx](https://www.python-httpx.org/).

## Configuration

Get an API key from your [Podscan dashboard](https://podscan.fm/user/api-tokens).

| Environment variable | Purpose |
|---|---|
| `PODSCAN_API_KEY` | Required. Sent as `Authorization: Bearer <key>`. |
| `PODSCAN_TEAM_ID` | Team ID (`te_…`). Needed only for `client.team` (alerts, lists, reports). `client.teams.list()` shows yours. |
| `PODSCAN_BASE_URL` | Optional. Overrides `https://podscan.fm/api/v1`. Must be `https://`. |

`PodscanClient.from_env()` reads these. To configure the client in code instead,
build a `PodscanConfig`:

```python
from podscan_api import PodscanClient, PodscanConfig

config = PodscanConfig(
    api_key="...",
    team_id="te_...",            # optional
    timeout_seconds=30.0,        # per request
    max_retries=3,               # see "Errors, retries and rate limits"
    max_retry_wait_seconds=60.0, # a longer Retry-After is raised instead of waited out
)
with PodscanClient(config) as client:
    ...
```

| `PodscanConfig` field | Default | Notes |
|---|---|---|
| `api_key` | (none) | Required. Never shown in `repr()`. |
| `team_id` | `None` | Team-scoped methods raise `PodscanConfigError` without it. |
| `base_url` | `https://podscan.fm/api/v1` | Must be https; the key goes out on every request. |
| `timeout_seconds` | `30.0` | `podcasts.rankings()` waits up to 120s; it is a slow endpoint. |
| `max_retries` | `3` | `0` disables retries. |
| `max_retry_wait_seconds` | `60.0` | |
| `user_agent` | `podscan-api-python/<version>` | |

You can also pass your own `httpx.Client` as `PodscanClient(config, http_client=...)`
to use proxies or a mock transport in tests. You then close it yourself.

## Quick start

```python
from podscan_api import EpisodeSearchParams, PodcastSearchParams, PodscanClient

with PodscanClient.from_env() as client:
    page = client.podcasts.search(PodcastSearchParams(query='"true crime"', per_page=10))
    for podcast in page.items:
        print(podcast.podcast_id, podcast.podcast_name, podcast.reach.audience_size)

    hits = client.episodes.search(EpisodeSearchParams(query="openai", search_fields=["transcription"]))
    print(hits.pagination.total, [episode.title for episode in hits.items])

    print(client.last_rate_limit.remaining, "requests left this minute")
```

## Core concepts

**Endpoint groups.** The client exposes one attribute per group: `podcasts`,
`episodes`, `categories`, `teams`, `topics`, `entities`, `sponsors`,
`companies`, `publishers`, `charts`, `stats`, `identity_changes`, `exports` and
`team`. The [method reference](#method-reference) lists every method.

**Parameter models.** Endpoints with more than a couple of options take a
parameter dataclass, for example `PodcastSearchParams` or
`EpisodeSearchParams`. Every field defaults to `None`, which means "not sent;
use Podscan's default". Time filters such as `since` and `before` take Unix
timestamps.

**Transcripts.** Episode methods accept `TranscriptOptions`. Use
`exclude_transcript=True` when you don't need the text, which is much faster.
`transcript_formatter` controls the layout: `paragraph`,
`paragraph_no_timestamps`, `plain_text` or `speaker_segments`.

**Results.** Results are frozen dataclasses. Fields Podscan didn't send are
`None` or empty lists. Most models keep the original payload in `raw`, so any
field not modelled yet is still within reach:
`podcast.raw["some_new_field"]`.

**Pages.** Page-numbered endpoints return `Page[T]`, which has `items`,
`pagination` and `aliases_followed`. `pagination` gives `total`,
`current_page`, `last_page` and `per_page`, plus `has_more`:

```python
from podscan_api import PageParams

page_number = 1
while True:
    page = client.publishers.podcasts("pb_...", PageParams(page=page_number, per_page=50))
    handle(page.items)
    if not page.pagination.has_more:
        break
    page_number += 1
```

`identity_changes` and `exports.deliveries` use cursors instead. They return
`CursorPage[T]`, which has `items`, `next_cursor` and `has_more`.

**Missing data.** A missing record and missing analytics are handled
differently:

- `get()` methods raise `NotFoundError` for an unknown ID.
- Lookups (`find_by_*`, `latest_*`) and Podscan's estimates (`demographics`,
  `brand_safety`) return `None` when Podscan has nothing.
- Batch lookups return one row per input. A miss is a row with no episodes.

**Merged IDs.** If a podcast, person or publisher ID was merged into another,
Podscan answers with the surviving record. `client.last_response.aliases_followed`
(and `Page.aliases_followed`) lists the `requested_id` → `merged_into` pairs,
so you can update stored IDs.

**Plan-gated data.** Some endpoints depend on your Podscan plan or add-ons:
demographics, exports, engagement data and the podcast catalogue export.
Without them Podscan answers 403, raised as `PermissionDeniedError`.

**Safe paths.** IDs are percent-encoded into URL paths, and `.`, `..` and
empty IDs are rejected. Untrusted input, such as IDs from a language model,
can't reach a different endpoint.

## Usage examples

### Podcasts and episodes

```python
from podscan_api import (
    EpisodeSearchParams,
    PodcastEpisodesParams,
    PodscanClient,
    RecentEpisodesParams,
    TranscriptOptions,
)

with PodscanClient.from_env() as client:
    podcast = client.podcasts.get("pd_...")

    # Episodes of a podcast, without transcripts (much faster)
    episodes = client.podcasts.episodes(
        "pd_...",
        PodcastEpisodesParams(per_page=25, transcript=TranscriptOptions(exclude_transcript=True)),
    )

    # Transcript search across all podcasts; since/before are Unix timestamps
    hits = client.episodes.search(
        EpisodeSearchParams(query="openai", search_fields=["transcription"], since=1764547200)
    )

    # One episode with a readable transcript, or the transcript file itself
    episode = client.episodes.get(
        "ep_...", TranscriptOptions(transcript_formatter="paragraph_no_timestamps")
    )
    srt = client.episodes.download_transcript("ep_...", "srt")  # txt | srt | vtt

    # Up to 250 episodes in one request (one request against the rate limit)
    result = client.episodes.bulk(["ep_1", "ep_2"])
    print(result.not_found_ids, result.invalid_ids)

    client.episodes.recent(RecentEpisodesParams(limit=20))
```

### Matching your own RSS data

```python
from podscan_api import FeedDateQuery, FeedGuidQuery

with PodscanClient.from_env() as client:
    client.podcasts.find_by_rss(["https://.../feed.rss"])           # up to 50 feeds
    client.podcasts.find_by_itunes_id("1335814741")                 # None if unknown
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
    if people.guests:
        client.entities.appearances(people.guests[0].entity_id)
```

### Related shows, rankings and charts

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

    client.charts.available_countries()
    client.charts.categories("apple", "us")
    client.charts.chart("spotify", "us", "all")      # platform: apple | spotify
    client.charts.trending("us")
```

### Audience demographics and brand safety

These are Podscan's estimates, not measured audience data. Each method returns
`None` when Podscan has nothing for that show or episode yet.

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

### Topics, people, sponsors, companies and publishers

```python
from podscan_api import EntitySearchParams, PageParams, SearchParams, SponsorPodcastsParams

with PodscanClient.from_env() as client:
    client.topics.trending("weekly", limit=10)
    client.topics.search(SearchParams(query="artificial intelligence"))
    client.topics.related("tp_...")

    people = client.entities.search(EntitySearchParams(query="Sam Altman", role="guest"))
    client.entities.appearances(people.items[0].entity_id, PageParams(per_page=10))
    client.entities.similar("en_...")

    for sponsor in client.sponsors.top(sort="rising", limit=20):
        client.sponsors.get(sponsor.sponsor_id)      # use the en_ ID
    client.sponsors.podcasts("en_...", SponsorPodcastsParams(per_page=20))
    client.sponsors.trend("en_...")                  # sponsored episodes per day

    client.companies.trending(window="weekly")
    client.companies.episodes("co_...")              # one row per mention
    client.companies.mentions_timeseries("co_...")   # daily mentions, 90 days

    client.publishers.search(SearchParams(query="NPR"))
    client.publishers.podcasts("pb_...")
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
    saved_cursor = page.next_cursor                 # store it to resume later

    # Or let the client follow the cursor; each page is one request
    for change in client.identity_changes.iterate(cursor=saved_cursor):
        ...
```

### Bulk exports

These are listings only: the client doesn't download the multi-GB files. Each
export's `download_url` is a presigned link that expires after about two
hours, so list again rather than storing it.

```python
with PodscanClient.from_env() as client:
    listing = client.exports.episodes()          # newest first, plan lookback window
    latest = listing.exports[0]
    print(latest.episode_count, latest.file_size, latest.download_url)
    for export_format in latest.ready_formats():  # e.g. jsonl, jsonl.gz
        print(export_format.name, export_format.size_bytes)

    page = client.exports.deliveries()           # cursor-paged, like identity_changes
```

### Your team

These methods use `PODSCAN_TEAM_ID` (or `PodscanConfig.team_id`).

```python
with PodscanClient.from_env() as client:
    client.teams.list()                          # find your te_ ID
    alerts = client.team.alerts()
    client.team.alert_mentions(alerts.items[0].alert_id)
    client.team.lists()
    report = client.team.reports().items[0]
    client.team.report_status(report.report_id)  # poll until is_ready
```

### Anything else

`client.get(path, params)` and `client.request(RequestSpec(...))` reach any
endpoint without a typed method. They return an `ApiResponse` with the decoded
`data`, `status_code`, `rate_limit` and `aliases_followed`:

```python
response = client.get("/iab-categories")
print(response.data)
```

## Method reference

Methods that return `| None` return `None` when Podscan has no data. Paged
methods return `Page[T]`, and cursor-paged methods return `CursorPage[T]`.

### `client.podcasts`

| Method | Returns | Endpoint |
|---|---|---|
| `get(podcast_id)` | `Podcast` | `GET /podcasts/{id}` |
| `search(PodcastSearchParams)` | `Page[Podcast]` | `GET /podcasts/search` |
| `episodes(podcast_id, PodcastEpisodesParams?)` | `Page[Episode]` | `GET /podcasts/{id}/episodes` |
| `latest_episode(podcast_id, TranscriptOptions?)` | `Episode \| None` | `GET /podcasts/{id}/latest/episode` |
| `find_by_itunes_id(id)` / `find_by_spotify_id(id)` / `find_by_guid(guid)` | `Podcast \| None` | `GET /podcasts/search/by/...` |
| `find_by_rss(feed_urls, fuzzy_match?)` | `list[Podcast]` | `GET /podcasts/search/by/rss` (≤50) |
| `related(podcast_id, similarity_source?)` | `list[Podcast]` | `GET /podcasts/{id}/related_podcasts` |
| `discover(podcast_id, DiscoverParams?)` | `Discovery` | `GET /podcasts/{id}/discover` |
| `audience_overlap(podcast_id, AudienceOverlapParams?)` | `AudienceOverlap` | `GET /podcasts/{id}/audience-overlap` |
| `rankings(RankingsParams?, timeout_seconds=120)` | `PodcastRankings` | `GET /podcasts/rankings` |
| `chart_history(podcast_id, days?)` | `ChartHistory` | `GET /podcasts/{id}/chart-history` |
| `analysis(podcast_id)` | `PodcastAnalysis` | `GET /podcasts/{id}/analysis` |
| `latest_guests(podcast_id)` | `LatestGuests \| None` | `GET /podcasts/{id}/latest/guest` |
| `latest_sponsors(podcast_id)` | `LatestSponsors \| None` | `GET /podcasts/{id}/latest/sponsor` |
| `demographics(podcast_id)` | `Demographics \| None` | `GET /podcasts/{id}/demographics` |
| `brand_safety(podcast_id)` | `PodcastBrandSafety \| None` | `GET /podcasts/{id}/brand-safety` |

### `client.episodes`

| Method | Returns | Endpoint |
|---|---|---|
| `get(episode_id, TranscriptOptions?)` | `Episode` | `GET /episodes/{id}` |
| `search(EpisodeSearchParams)` | `Page[Episode]` | `GET /episodes/search` |
| `recent(RecentEpisodesParams?)` | `list[Episode]` | `GET /episodes/recent` |
| `bulk(episode_ids, TranscriptOptions?)` | `BulkEpisodesResult` | `POST /episodes/bulk` (≤250; ≤25 with word timestamps) |
| `find_by_guid(guids, TranscriptOptions?)` | `list[Episode]` | `GET /episodes/search/by/guid` (≤50) |
| `find_by_enclosure_urls(urls, fuzzy_match?)` | `EnclosureLookup` | `GET /episodes/search/by/enclosure-url` (≤50) |
| `find_by_feed_and_guid(rss_feed, guid)` | `FeedLookup` | `GET /episodes/search/by/feed-and-guid` |
| `find_by_feed_and_guids(list[FeedGuidQuery])` | `list[FeedBatchResult]` | same, batch (≤50) |
| `find_by_feed_and_date(rss_feed, posted_at, tolerance_hours?)` | `FeedLookup` | `GET /episodes/search/by/feed-and-date` (tolerance ≤168h) |
| `find_by_feed_and_dates(list[FeedDateQuery], tolerance_hours?)` | `list[FeedBatchResult]` | same, batch (≤50) |
| `entities(episode_id, role?)` | `EpisodeEntities` | `GET /episodes/{id}/entities` |
| `demographics(episode_id)` | `Demographics \| None` | `GET /episodes/{id}/demographics` |
| `brand_safety(episode_id)` | `EpisodeBrandSafety \| None` | `GET /episodes/{id}/brand-safety` |
| `download_transcript(episode_id, "txt"\|"srt"\|"vtt")` | `str` | `GET /episodes/{id}/transcript/download` |

### Discovery

| Method | Returns | Endpoint |
|---|---|---|
| `topics.trending(timeframe="weekly", limit?)` | `list[Topic]` | `GET /topics/trending` |
| `topics.search(SearchParams)` | `Page[Topic]` | `GET /topics/search` |
| `topics.get(topic_id)` | `Topic` | `GET /topics/{id}` |
| `topics.episodes(topic_id, PageParams?, TranscriptOptions?)` | `Page[Episode]` | `GET /topics/{id}/episodes` |
| `topics.related(topic_id, limit?)` | `list[TopicRef]` | `GET /topics/{id}/related` |
| `entities.search(EntitySearchParams)` | `Page[Entity]` | `GET /entities/search` |
| `entities.get(entity_id)` | `Entity` | `GET /entities/{id}` |
| `entities.appearances(entity_id, PageParams?)` | `Page[EntityAppearance]` | `GET /entities/{id}/appearances` |
| `entities.similar(entity_id, limit?)` | `list[Entity]` | `GET /entities/{id}/similar` |
| `sponsors.top(sort="reach", limit?)` | `list[Sponsor]` | `GET /sponsors` |
| `sponsors.get(sponsor_id)` | `Sponsor` | `GET /sponsors/{en_id}` |
| `sponsors.podcasts(sponsor_id, SponsorPodcastsParams?)` | `Page[SponsoredPodcast]` | `GET /sponsors/{id}/podcasts` |
| `sponsors.trend(sponsor_id, period?)` | `SponsorTrend` | `GET /sponsors/{id}/trend` |
| `companies.trending(window="weekly", limit?)` | `list[Company]` | `GET /companies/trending` |
| `companies.get(company_id)` | `Company` | `GET /companies/{id}` |
| `companies.episodes(company_id, PageParams?)` | `Page[CompanyEpisodeMention]` | `GET /companies/{id}/episodes` |
| `companies.mentions_timeseries(company_id)` | `CompanyTimeseries` | `GET /companies/{id}/mentions/timeseries` |
| `publishers.search(SearchParams)` | `Page[Publisher]` | `GET /publishers/search` |
| `publishers.get(publisher_id)` | `Publisher` | `GET /publishers/{id}` |
| `publishers.podcasts(publisher_id, PageParams?)` | `Page[Podcast]` | `GET /publishers/{id}/podcasts` |

### Charts, catalogue and exports

| Method | Returns | Endpoint |
|---|---|---|
| `charts.available_countries()` | `list[Country]` | `GET /charts/countries/available` |
| `charts.categories(platform, country)` | `list[ChartCategory]` | `GET /charts/{platform}/{cc}/categories` |
| `charts.chart(platform, country, category="all")` | `list[ChartShow]` | `GET /charts/{platform}/{cc}/{category}` |
| `charts.trending(country)` | `list[ChartShow]` | `GET /charts/countries/{cc}/trending` |
| `categories.list()` | `list[Category]` | `GET /categories` |
| `stats.get()` | `PlatformStats` | `GET /stats` |
| `identity_changes.list(cursor?, per_page?)` | `CursorPage[IdentityChange]` | `GET /identity-changes` |
| `identity_changes.iterate(cursor?, per_page?)` | `Iterator[IdentityChange]` | same, follows the cursor lazily |
| `identity_changes.get(change_id)` | `IdentityChange` | `GET /identity-changes/{id}` |
| `exports.episodes()` | `EpisodeExports` | `GET /exports/episodes` |
| `exports.deliveries(cursor?, limit?)` | `CursorPage[ExportDelivery]` | `GET /exports/deliveries` |
| `exports.delivery(delivery_id)` | `ExportDelivery` | `GET /exports/deliveries/{id}` |

### Teams

| Method | Returns | Endpoint |
|---|---|---|
| `teams.list()` | `list[Team]` | `GET /teams` |
| `team.alerts(PageParams?)` | `Page[Alert]` | `GET /teams/{team}/alerts` |
| `team.alert(alert_id)` | `Alert` | `GET /teams/{team}/alerts/{id}` |
| `team.alert_mentions(alert_id, PageParams?)` | `Page[AlertMention]` | `GET /teams/{team}/alerts/{id}/mentions` |
| `team.lists()` | `list[PodcastList]` | `GET /teams/{team}/lists` |
| `team.reports(PageParams?)` | `Page[Report]` | `GET /teams/{team}/reports` |
| `team.report(report_id)` | `Report` | `GET /teams/{team}/reports/{id}` |
| `team.report_status(report_id)` | `ReportStatus` | `GET /teams/{team}/reports/{id}/status` |

Parameter models are exported from `podscan_api`. Result models are exported
from `podscan_api.models`. Each has docstrings listing the accepted values, for
example the `order_by` choices.

## Errors, retries and rate limits

Every error raised by the library is a `PodscanError`:

```
PodscanError
├── PodscanConfigError        bad or missing configuration
├── PodscanTransportError     network failure, timeout, malformed URL
└── PodscanAPIError           the API answered with an error status
    ├── InvalidRequestError       400, 422
    ├── AuthenticationError       401
    ├── PermissionDeniedError     403 (plan, add-on or role)
    ├── NotFoundError             404
    ├── ConflictError             409
    ├── RateLimitError            429
    │   ├── PerMinuteLimitError
    │   ├── DailyLimitError
    │   ├── ConcurrencyLimitError
    │   └── ActionLimitError      per-action caps
    ├── ServiceUnavailableError   503 (data being prepared)
    └── ServerError               other 5xx
```

`PodscanAPIError` carries `status_code`, `error_code`, `retry_after_seconds` and
the decoded `body`.

Retries follow this policy, bounded by `max_retries` and `max_retry_wait_seconds`:

| Condition | Retried automatically? |
|---|---|
| `PerMinuteLimitError`, `ConcurrencyLimitError` | Yes, after `Retry-After`, for any method (a rejected request did nothing) |
| `DailyLimitError`, `ActionLimitError` | No |
| 503, other 5xx, network errors | Reads only: GET and the read-only `POST /episodes/bulk` |
| Anything else | No |

Without a `Retry-After`, the client backs off exponentially (1s, 2s, 4s, ...).
Rejected requests don't count against Podscan's daily quota.

After each call, `client.last_rate_limit` holds the rate-limit headers: `limit`,
`remaining`, `reset`, `concurrency_limit` and `concurrency_current`.

```python
from podscan_api import DailyLimitError, NotFoundError

try:
    podcast = client.podcasts.get("pd_...")
except NotFoundError:
    podcast = None
except DailyLimitError as error:
    print("Out of quota until tomorrow:", error.retry_after_seconds)
```

## Development

> **Note (Python 3.13+):** `python3 -m venv .` writes a `.gitignore` with `*`
> into the venv root. Here that is the project root, so re-creating the venv
> **overwrites this project's `.gitignore`**. If you re-create it, restore the
> tracked file immediately with `git checkout .gitignore`.

```bash
python3.13 -m venv .
source bin/activate                  # On Windows: Scripts\activate
pip install --upgrade -r requirements.txt
pip install -e .

pytest                               # unit tests
mypy src                             # strict type check
black src tests                      # formatting
```

The test suite mocks HTTP with `httpx.MockTransport` and never calls the live
Podscan API. Its fixtures in `tests/fixtures/` are real responses with personal
data removed: emails are replaced and signed download URLs are redacted.

Bump the version in `pyproject.toml` and `src/podscan_api/_version.py` with
every change.

## License

MIT

## Author

Jason Byteforge
