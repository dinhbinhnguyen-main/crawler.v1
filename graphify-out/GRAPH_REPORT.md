# Graph Report - crawler.v1  (2026-12-22)

## Corpus Check
- Corpus is ~13,222 words - fits in a single context window. You may not need a graph.

## Summary
- 507 nodes · 991 edges · 24 communities (8 shown, 16 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 108 edges (avg confidence: 0.9)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Database & Core Constants
- DOM Extraction & Blacklist Rules
- Camoufox Browser Worker
- Article Entity & Repository
- Python Package Dependencies
- Blacklist Author Service
- CLI Runner & Argument Parser
- Main Window & Crawler Config UI
- Qt Entity Table Model
- Article & Manager Services
- Articles Table Tab
- Blacklist Controller
- Base & Blacklist Repositories
- Qt Filter Proxy & Models
- Article Controller
- Application Entry & DI Wiring
- Blacklist Phone Repo & Mock Data
- Robot Thread Manager
- Redis Cache Driver
- Blacklist Phone Tab
- Blacklist Author Tab
- Base Entity & Timestamps
- Base Data Tab Widget

## God Nodes (most connected - your core abstractions)
1. `RedisDriver` - 33 edges
2. `RepositoryManager` - 31 edges
3. `ServiceManager` - 29 edges
4. `Articles` - 26 edges
5. `ControllerManager` - 25 edges
6. `Extractor` - 22 edges
7. `ArticleController` - 21 edges
8. `ArticleRepository` - 21 edges
9. `CamoufoxWorker` - 20 edges
10. `ArticleService` - 20 edges

## Surprising Connections (you probably didn't know these)
- `run_crawler_cli()` --calls--> `ControllerManager`  [EXTRACTED]
  main-cli.py → src/controllers/manager_controllers.py
- `run_crawler_cli()` --calls--> `RedisDriver`  [EXTRACTED]
  main-cli.py → src/drivers/redis_driver.py
- `run_crawler_cli()` --calls--> `RepositoryManager`  [EXTRACTED]
  main-cli.py → src/repositories/manager_repositories.py
- `run_crawler_cli()` --calls--> `ServiceManager`  [EXTRACTED]
  main-cli.py → src/services/manager_services.py
- `run_stats_cli()` --calls--> `ControllerManager`  [EXTRACTED]
  main-cli.py → src/controllers/manager_controllers.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Browser Automation and Fingerprinting Stack** — requirements_camoufox, requirements_playwright, requirements_browserforge, requirements_apify_fingerprint_datapoints, requirements_ua_parser, requirements_screeninfo [INFERRED 0.85]
- **Desktop GUI Stack (PySide6)** — requirements_pyside6, requirements_pyside6_addons, requirements_pyside6_essentials, requirements_shiboken6 [INFERRED 0.95]
- **Persistence and Serialization Stack** — requirements_sqlalchemy, requirements_redis, requirements_orjson, requirements_pyyaml, requirements_lxml [INFERRED 0.75]

## Communities (24 total, 16 thin omitted)

### Community 0 - "Database & Core Constants"
Cohesion: 0.07
Nodes (4): DatabaseManager, QtDatabase, ColoredFormatter, get_logger()

### Community 1 - "DOM Extraction & Blacklist Rules"
Cohesion: 0.07
Nodes (7): CssSelector, Extractor, check_database_author_ids(), check_live_dom(), check_url_extraction_logic(), main(), TestExtractor

### Community 3 - "Article Entity & Repository"
Cohesion: 0.09
Nodes (3): Articles, ArticleRepository, test_undo_and_deferred_delete()

### Community 4 - "Python Package Dependencies"
Cohesion: 0.10
Nodes (27): apify_fingerprint_datapoints (0.12.0), browserforge (1.2.4), camoufox (0.4.11), click (8.3.3), greenlet (3.5.0), lxml (6.1.0), numpy (2.4.4), orjson (3.11.8) (+19 more)

### Community 6 - "CLI Runner & Argument Parser"
Cohesion: 0.13
Nodes (10): build_parser(), main(), parse_keywords(), resolve_profiles(), run_articles_cli(), run_blacklist_cli(), run_crawler_cli(), run_open_browser_cli() (+2 more)

### Community 11 - "Blacklist Controller"
Cohesion: 0.15
Nodes (3): BlacklistController, ControllerManager, ServiceManager

### Community 12 - "Base & Blacklist Repositories"
Cohesion: 0.14
Nodes (3): BaseRepository, BlacklistAuthorIdRepository, BlacklistPhoneRepository

### Community 16 - "Blacklist Phone Repo & Mock Data"
Cohesion: 0.20
Nodes (4): BlacklistPhones, generate_random_phone(), generate_random_uid(), run_seeder()

## Knowledge Gaps
- **12 isolated node(s):** `click (8.3.3)`, `greenlet (3.5.0)`, `lxml (6.1.0)`, `numpy (2.4.4)`, `orjson (3.11.8)` (+7 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 226 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ControllerManager` connect `Blacklist Controller` to `CLI Runner & Argument Parser`, `Main Window & Crawler Config UI`, `Qt Filter Proxy & Models`, `Article Controller`, `Application Entry & DI Wiring`, `Robot Thread Manager`, `Redis Cache Driver`, `Blacklist Phone Tab`, `Blacklist Author Tab`, `Base Data Tab Widget`?**
  _High betweenness centrality (0.165) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `RedisDriver` (e.g. with `ArticleController` and `ControllerManager`) actually correct?**
  _`RedisDriver` has 5 INFERRED edges - model-reasoned connections that need verification._
- **What connects `click (8.3.3)`, `greenlet (3.5.0)`, `lxml (6.1.0)` to the rest of the system?**
  _12 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Database & Core Constants` be split into smaller, more focused modules?**
  _Cohesion score 0.06509803921568627 - nodes in this community are weakly interconnected._
- **Why does `RepositoryManager` connect `Application Entry & DI Wiring` to `Database & Core Constants`, `Article Entity & Repository`, `Blacklist Author Service`, `CLI Runner & Argument Parser`, `Article & Manager Services`, `Blacklist Controller`, `Base & Blacklist Repositories`, `Blacklist Phone Repo & Mock Data`, `Redis Cache Driver`?**
  _High betweenness centrality (0.145) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `RepositoryManager` (e.g. with `RedisDriver` and `DatabaseManager`) actually correct?**
  _`RepositoryManager` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Should `DOM Extraction & Blacklist Rules` be split into smaller, more focused modules?**
  _Cohesion score 0.07308970099667775 - nodes in this community are weakly interconnected._