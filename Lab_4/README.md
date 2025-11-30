# Distributed Key-Value Store with Single-Leader Replication

### Course: Network Programming

### Group: FAF-231

### Author: Alexandru Rudoi

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Source Directory Structure](#source-directory-structure)
3. [Core Concepts](#core-concepts)
4. [Architecture](#architecture)
5. [Docker Configuration](#docker-configuration)
6. [Implementation Details](#implementation-details)
7. [API Endpoints](#api-endpoints)
8. [Testing Strategy](#testing-strategy)
9. [Performance Analysis](#performance-analysis)
10. [Conclusion](#conclusion)

---

## Project Overview

This laboratory work implements a **distributed key-value store** using **single-leader replication** with **semi-synchronous writes**. The system demonstrates fundamental distributed systems concepts including replication, quorum-based consensus, concurrent request handling, and network fault tolerance.

### Key Features

- **Single-Leader Architecture:** One leader node accepts all writes, five followers replicate data
- **Semi-Synchronous Replication:** Write operations wait for configurable quorum (e.g., 3/5 followers)
- **Concurrent Request Handling:** FastAPI with async/await for high-performance operations
- **Network Lag Simulation:** Random delays (0-1000ms) simulate realistic network conditions
- **High Availability:** System tolerates minority follower failures (up to 2/5 with quorum=3)
- **Performance Testing:** Comprehensive integration tests with latency analysis and visualization

### Technical Highlights

- **Python FastAPI** for high-performance async HTTP server
- **Docker Compose** orchestration with health checks and proper startup ordering
- **Semi-synchronous replication** balancing consistency and performance
- **Quorum-based writes** ensuring data durability without full synchronization overhead
- **Professional performance visualization** with matplotlib (latency distributions, quorum analysis)

---

---

## Source Directory Structure

```
Lab_4/
├── app/
│   ├── main.py                    # FastAPI application with replication logic
│   ├── Dockerfile                 # Container image for leader and followers
│   ├── entrypoint.sh              # Container startup script
│   └── requirements.txt           # Python dependencies (FastAPI, httpx)
├── tests/
│   ├── test_integration.py        # Integration tests with performance analysis
│   ├── run_all_tests.py           # Test orchestration script
│   ├── Dockerfile.test            # Test runner container
│   └── requirements.txt           # Test dependencies (pytest, matplotlib)
├── test-results/                  # Auto-generated test outputs
│   ├── test_execution.log         # Detailed test execution log
│   ├── quorum_vs_latency.png      # Quorum performance analysis plot
│   └── performance_analysis.png   # Comprehensive 6-subplot performance report
├── docker-compose.yml             # Service orchestration (1 leader + 5 followers + test-runner)
├── .env                           # Environment configuration
├── .gitignore                     # Git ignore patterns
└── README.md                      # This documentation
```

### File Descriptions

- **main.py:** Core FastAPI application implementing the key-value store, single-leader replication logic, semi-synchronous writes with quorum, and network delay simulation (~150 lines)
- **test_integration.py:** Comprehensive integration tests covering basic operations, concurrent writes, consistency checks, and performance analysis with visualization (~470 lines)
- **docker-compose.yml:** Orchestrates 7 containers (1 leader, 5 followers, 1 test-runner) with YAML anchors for DRY configuration (~90 lines, down from 146)
- **entrypoint.sh:** Bash script that starts FastAPI with correct role (leader/follower) based on environment variables

---

## Core Concepts

### What is Latency?

**Latency** is the time delay between initiating an operation and receiving its completion. In distributed systems:

- **Write Latency:** Time from client sending write request to receiving confirmation
- **Replication Latency:** Time for data to propagate from leader to followers
- **Network Latency:** Time for messages to travel between nodes

**Example:** If a client writes `key=user_123, value=Alice` at `t=0ms` and receives success at `t=542ms`, the write latency is **542ms**.

### What is a Quorum?

A **quorum** is the minimum number of nodes that must acknowledge an operation for it to be considered successful.

**In this lab:**
- Total followers: **5**
- Quorum setting: **3** (configurable via `WRITE_QUORUM`)
- Meaning: Leader waits for **at least 3 followers** to confirm replication before returning success

**Why quorums matter:**
- **Too low (quorum=1):** Fast but risky—data might be lost if that one follower fails
- **Too high (quorum=5):** Slow and brittle—one slow/failed follower blocks all writes
- **Optimal (quorum=3):** Balances speed and durability—tolerates 2 follower failures

### Single-Leader Replication

An architecture pattern where:
1. **One leader node** accepts all write operations
2. **Multiple follower nodes** replicate data from the leader
3. **Followers can serve reads** (may be slightly stale)

**Advantages:**
- Simple and predictable (no write conflicts)
- Easy to reason about consistency
- Scales read operations horizontally

**Trade-offs:**
- Leader is a single point of failure (mitigated with leader election in production)
- Write operations don't scale beyond leader capacity

### Semi-Synchronous Replication

A replication strategy that balances consistency and performance:

**Fully Synchronous (slow, strong consistency):**
```
Client → Leader → Wait for ALL 5 followers → Success
Latency: MAX(all follower delays) ≈ 900-1000ms
```

**Asynchronous (fast, weak consistency):**
```
Client → Leader → Success immediately
Latency: ~5ms (no waiting)
Risk: Data loss if leader crashes before replication
```

**Semi-Synchronous (balanced):**
```
Client → Leader → Wait for QUORUM (3/5 followers) → Success
Latency: 3rd fastest follower ≈ 500-700ms
Guarantee: Data survives on 4 nodes (leader + 3 followers)
```

---

## Architecture

### System Topology

```
                                    Client
                                      |
                                   [WRITE]
                                      ↓
                            ┌─────────────────────┐
                            │   Leader :8000      │
                            │  (Main FastAPI App) │
                            └─────────────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
               [REPLICATE]       [REPLICATE]       [REPLICATE]
                    │                 │                 │
         ┌──────────▼──────┐   ┌─────▼──────┐   ┌─────▼──────┐
         │ Follower-1:8000 │   │Follower-2  │   │Follower-3  │
         │  (FastAPI App)  │   │  :8000     │   │  :8000     │
         └─────────────────┘   └────────────┘   └────────────┘
                    │                 │                 │
         ┌──────────▼──────┐   ┌─────▼──────┐
         │ Follower-4:8000 │   │Follower-5  │
         │  (FastAPI App)  │   │  :8000     │
         └─────────────────┘   └────────────┘

              │                  │                  │
              └──────────────────┴──────────────────┘
                             [Quorum = 3]
                    Wait for any 3 followers to confirm
```

### Data Flow: Write Operation

```
1. Client → POST /write {"key": "user_1", "value": "Alice"}
                ↓
2. Leader receives request
                ↓
3. Leader stores in local dictionary: store["user_1"] = "Alice"
                ↓
4. Leader initiates CONCURRENT replication to 5 followers
                ↓
   ┌────────────┬────────────┬────────────┬────────────┬────────────┐
   │ Follower-1 │ Follower-2 │ Follower-3 │ Follower-4 │ Follower-5 │
   │ delay=180ms│ delay=450ms│ delay=620ms│ delay=820ms│ delay=950ms│
   └────────────┴────────────┴────────────┴────────────┴────────────┘
                ↓
5. Leader uses asyncio.as_completed() to process responses as they arrive
                ↓
   t=180ms → Follower-1 confirms ✓ (count=1)
   t=450ms → Follower-2 confirms ✓ (count=2)
   t=620ms → Follower-3 confirms ✓ (count=3) ← QUORUM REACHED!
                ↓
6. Leader immediately returns success to client (latency=620ms)
                ↓
7. Follower-4 and Follower-5 continue replicating in background
```

### Read Operation

```
Client → GET /read/user_1
           ↓
    [Can query ANY node]
           ↓
   ┌───────┴────────┐
   │                │
Leader          Follower-X
   │                │
   └───────┬────────┘
           ↓
    Return value from local store
           ↓
    {"key": "user_1", "value": "Alice"}
```

---

## Docker Configuration

### Dockerfile (app/Dockerfile)

The Dockerfile sets up a Python FastAPI environment optimized for high-performance async operations.

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN chmod +x entrypoint.sh
EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
```

**Build Process:**
1. Use Python 3.12 slim image for smaller footprint
2. Set `/app` as working directory
3. Install FastAPI, httpx, uvicorn (async dependencies)
4. Copy application code
5. Make entrypoint script executable
6. Expose port 8000 for HTTP API
7. Use entrypoint script to configure leader vs follower role

### Entrypoint Script (app/entrypoint.sh)

```bash
#!/bin/bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

Simple script that starts the FastAPI application with Uvicorn ASGI server, binding to all interfaces on port 8000.

### Docker Compose Configuration

Uses **YAML anchors** for DRY (Don't Repeat Yourself) configuration:

```yaml
x-healthcheck: &healthcheck
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 5s
  timeout: 3s
  retries: 5
  start_period: 10s

x-follower-service: &follower-service
  build:
    context: ./app
  environment:
    - ROLE=follower
    - WRITE_QUORUM=3
    - MIN_DELAY=0
    - MAX_DELAY=1000
  healthcheck: *healthcheck
  networks:
    - kv-network

services:
  leader:
    build:
      context: ./app
    ports:
      - "8000:8000"
    environment:
      - ROLE=leader
      - FOLLOWER_URLS=http://follower-1:8000,http://follower-2:8000,...
      - WRITE_QUORUM=3
      - MIN_DELAY=0
      - MAX_DELAY=1000
    healthcheck: *healthcheck
    networks:
      - kv-network

  follower-1:
    <<: *follower-service
  
  follower-2:
    <<: *follower-service
  
  # ... followers 3-5 ...

  test-runner:
    build:
      context: ./tests
      dockerfile: Dockerfile.test
    depends_on:
      leader: {condition: service_healthy}
      follower-1: {condition: service_healthy}
      # ... all followers must be healthy
    environment:
      - DOCKER_ENV=true
    volumes:
      - ./test-results:/app/test-results
    networks:
      - kv-network
```

**Key Features:**
- **Health checks** ensure services are ready before test-runner starts
- **YAML anchors** (`&healthcheck`, `*follower-service`) reduce repetition from 146 to 90 lines
- **Dependency management** via `depends_on` with health conditions
- **Volume mount** persists test results and plots to host machine
- **Network isolation** via `kv-network` bridge network

### Running the Project

**Start All Services:**
```bash
cd Lab_4
docker compose up --build
```

**Output:**
```
✓ Container leader         Healthy
✓ Container follower-1     Healthy
✓ Container follower-2     Healthy
✓ Container follower-3     Healthy
✓ Container follower-4     Healthy
✓ Container follower-5     Healthy
✓ Container test-runner    Running tests...
```

**View Logs:**
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f leader
docker compose logs -f test-runner
```

**Stop Services:**
```bash
docker compose down
```

**Access Leader API:**
```bash
# From host machine
curl http://localhost:8000/health

# From inside Docker network
curl http://leader:8000/health
```

---

## Quick Start

1. **Prerequisites**: Docker and Docker Compose

2. **Start the system and run tests**:
```bash
docker compose up --build
```

This will:
- Build the leader and follower containers
- Start 1 leader + 5 followers
- Run integration tests automatically
- Generate performance plots in `test-results/`

3. **Stop the system**:
```bash
docker compose down
```

---

## Implementation Details

### Core Data Structures

#### In-Memory Store
```python
store: Dict[str, str] = {}
store_lock = asyncio.Lock()
```

The key-value store is implemented as a simple Python dictionary protected by an async lock for thread-safe concurrent access.

#### Environment Configuration
```python
ROLE = os.getenv("ROLE", "follower")           # "leader" or "follower"
FOLLOWER_URLS = os.getenv("FOLLOWER_URLS", "").split(",")
WRITE_QUORUM = int(os.getenv("WRITE_QUORUM", 3))
MIN_DELAY = int(os.getenv("MIN_DELAY", 0))
MAX_DELAY = int(os.getenv("MAX_DELAY", 1000))
```

### FastAPI Application Setup

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI application startup/shutdown."""
    logger.info(f"Starting KV Store as {ROLE.upper()}")
    if ROLE == "leader":
        logger.info(f"Followers: {FOLLOWER_URLS}")
        logger.info(f"Write Quorum: {WRITE_QUORUM}")
    yield
    logger.info("Shutting down KV Store")

app = FastAPI(lifespan=lifespan)
```

The `lifespan` context manager handles application initialization and cleanup, logging important configuration on startup.

### Replication Functions

#### `replicate_to_follower(url: str, key: str, value: str) -> bool`

Replicates a single key-value pair to one follower with network delay simulation.

```python
async def replicate_to_follower(url: str, key: str, value: str) -> bool:
    """Replicate a write to a single follower with simulated network delay."""
    try:
        # Simulate network latency
        delay = random.randint(MIN_DELAY, MAX_DELAY) / 1000.0  # Convert to seconds
        await asyncio.sleep(delay)
        
        # Send replication request
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{url}/replicate",
                json={"key": key, "value": value}
            )
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Replication to {url} failed: {e}")
        return False
```

**Key Points:**
- Random delay between `MIN_DELAY` and `MAX_DELAY` milliseconds
- HTTP POST to follower's `/replicate` endpoint
- Returns `True` on success, `False` on any failure
- 5-second timeout prevents hanging on slow followers

#### `replicate_to_followers(key: str, value: str) -> int`

Concurrently replicates to all followers, waiting only for quorum.

```python
async def replicate_to_followers(key: str, value: str) -> int:
    """Replicate to followers concurrently, return early when quorum reached."""
    tasks = [replicate_to_follower(url, key, value) for url in FOLLOWER_URLS]
    successful_count = 0
    
    # Process results as they complete (not in order!)
    for coro in asyncio.as_completed(tasks):
        success = await coro
        if success:
            successful_count += 1
            # Early return: quorum reached, don't wait for slower followers
            if successful_count >= WRITE_QUORUM:
                logger.info(f"Quorum reached ({successful_count}/{len(FOLLOWER_URLS)})")
                break
    
    return successful_count
```

**Key Points:**
- `asyncio.as_completed()` processes results as they arrive (not in order)
- Breaks immediately when quorum is reached
- **Semi-synchronous behavior:** Waits for quorum, not all followers
- Remaining followers continue replicating in background

### API Endpoints Implementation

#### POST /write (Leader-only)

```python
@app.post("/write")
async def write(kv: KeyValue):
    """Leader-only: Write key-value and replicate to followers."""
    if ROLE != "leader":
        raise HTTPException(status_code=403, detail="Only leader can accept writes")
    
    # Write locally first
    async with store_lock:
        store[kv.key] = kv.value
    
    # Replicate to followers with quorum requirement
    replicated_count = await replicate_to_followers(kv.key, kv.value)
    
    if replicated_count < WRITE_QUORUM:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to meet write quorum ({replicated_count}/{WRITE_QUORUM})"
        )
    
    return {
        "success": True,
        "message": f"Write successful, replicated to {replicated_count} followers",
        "replicated_count": replicated_count
    }
```

**Write Flow:**
1. Check if node is leader (403 error if not)
2. Write to local store with lock protection
3. Concurrently replicate to all followers
4. Wait until quorum confirms or all fail
5. Return success if quorum met, 500 error otherwise

#### POST /replicate (Follower-only)

```python
@app.post("/replicate")
async def replicate(kv: KeyValue):
    """Follower-only: Receive replicated data from leader."""
    async with store_lock:
        store[kv.key] = kv.value
    return {"status": "replicated"}
```

**Replication Flow:**
1. Receive key-value from leader
2. Write to local store with lock protection
3. Return confirmation

#### GET /read/{key} (All nodes)

```python
@app.get("/read/{key}")
async def read(key: str):
    """Read value for key from local store (works on leader and followers)."""
    async with store_lock:
        value = store.get(key)
    
    if value is None:
        raise HTTPException(status_code=404, detail=f"Key '{key}' not found")
    
    return {"key": key, "value": value}
```

**Read Flow:**
1. Check local store with lock protection
2. Return value if found, 404 if not
3. **Note:** Followers may have stale data if not in quorum

#### GET /dump (All nodes)

```python
@app.get("/dump")
async def dump():
    """Return all stored key-value pairs."""
    async with store_lock:
        return {"store": dict(store)}
```

Returns entire store for debugging and consistency checking.

#### GET /health (All nodes)

```python
@app.get("/health")
async def health():
    """Health check endpoint for Docker health checks."""
    return {"status": "healthy", "role": ROLE}
```

Used by Docker Compose health checks to ensure service is ready.

---

## API Endpoints

### Leader-Only Endpoints

#### POST /write

Write a key-value pair. Leader replicates to followers and waits for quorum.

**Request:**
```bash
curl -X POST http://localhost:8000/write \
  -H 'Content-Type: application/json' \
  -d '{"key":"user_1","value":"Alice"}'
```

**Success Response (200 OK):**
```json
{
  "success": true,
  "message": "Write successful, replicated to 3 followers",
  "replicated_count": 3
}
```

**Failure Response (500 Internal Server Error):**
```json
{
  "detail": "Failed to meet write quorum (2/3)"
}
```

**Error Response (403 Forbidden) - if called on follower:**
```json
{
  "detail": "Only leader can accept writes"
}
```

### All Nodes Endpoints

#### GET /read/{key}

Read a value by key from the node's local store.

**Request:**
```bash
# Read from leader
curl http://localhost:8000/read/user_1

# Read from follower (may be stale!)
curl http://follower-1:8000/read/user_1
```

**Success Response (200 OK):**
```json
{
  "key": "user_1",
  "value": "Alice"
}
```

**Not Found Response (404):**
```json
{
  "detail": "Key 'user_1' not found"
}
```

#### GET /dump

Get all key-value pairs in the node's local store.

**Request:**
```bash
curl http://localhost:8000/dump
```

**Response:**
```json
{
  "store": {
    "user_1": "Alice",
    "user_2": "Bob",
    "user_3": "Charlie"
  }
}
```

#### GET /health

Health check endpoint for Docker and monitoring.

**Request:**
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "role": "leader"
}
```

---

## Testing Strategy

The test suite (`tests/test_integration.py`) comprehensively validates the distributed system's correctness and performance.

### Test Setup

```python
# Detect Docker environment
if os.getenv("DOCKER_ENV") == "true":
    LEADER_URL = "http://leader:8000"
    FOLLOWER_URLS = [f"http://follower-{i}:8000" for i in range(1, 6)]
else:
    # Local testing
    LEADER_URL = "http://localhost:8000"
    FOLLOWER_URLS = [f"http://localhost:800{i}" for i in range(1, 6)]
```

### Test 1: Basic Write and Read

**Purpose:** Verify fundamental write-read operations work correctly.

```python
@pytest.mark.asyncio
async def test_basic_write_read():
    """Test basic write to leader and read from all nodes."""
    async with httpx.AsyncClient() as client:
        # Write to leader
        response = await client.post(
            f"{LEADER_URL}/write",
            json={"key": "test_key", "value": "test_value"}
        )
        assert response.status_code == 200
        
        # Read from leader
        response = await client.get(f"{LEADER_URL}/read/test_key")
        assert response.json()["value"] == "test_value"
        
        # Read from all followers
        for follower_url in FOLLOWER_URLS:
            response = await client.get(f"{follower_url}/read/test_key")
            assert response.json()["value"] == "test_value"
```

**Validates:**
- ✅ Leader accepts writes
- ✅ Write succeeds with quorum
- ✅ Leader has correct value
- ✅ All followers eventually receive data

### Test 2: Concurrent Writes

**Purpose:** Verify system handles simultaneous writes correctly.

```python
@pytest.mark.asyncio
async def test_concurrent_writes():
    """Test handling of concurrent write requests."""
    async with httpx.AsyncClient() as client:
        tasks = [
            client.post(
                f"{LEADER_URL}/write",
                json={"key": "concurrent_key", "value": f"value_{i}"}
            )
            for i in range(10)
        ]
        results = await asyncio.gather(*tasks)
        
        # All writes should succeed
        for result in results:
            assert result.status_code == 200
```

**Validates:**
- ✅ Leader handles concurrent requests
- ✅ Async lock prevents race conditions
- ✅ Last write wins (correct overwrite behavior)

### Test 3: Follower Write Protection

**Purpose:** Ensure followers correctly reject write attempts.

```python
@pytest.mark.asyncio
async def test_follower_write_protection():
    """Followers should reject write requests."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{FOLLOWER_URLS[0]}/write",
            json={"key": "test", "value": "test"}
        )
        assert response.status_code == 403  # Forbidden
```

**Validates:**
- ✅ Single-leader architecture enforced
- ✅ Followers properly configured with ROLE=follower

### Test 4: Performance Analysis

**Purpose:** Measure latency characteristics and data consistency.

```python
@pytest.mark.asyncio
async def test_performance_analysis():
    """Comprehensive performance and consistency testing."""
    latencies = []
    keys = [f"perf_key_{i}" for i in range(100)]
    
    # Perform 100 writes in batches of 10
    for batch in range(10):
        tasks = []
        for i in range(10):
            start = time.time()
            # ... perform write ...
            latency = (time.time() - start) * 1000  # Convert to ms
            latencies.append(latency)
    
    # Calculate statistics
    avg_latency = statistics.mean(latencies)
    p95_latency = statistics.quantiles(latencies, n=20)[18]
    
    # Check consistency across all nodes
    # ... verify all followers have all keys ...
    
    # Generate performance plots
    generate_performance_plots(latencies, consistency_results, keys)
```

**Validates:**
- ✅ System handles sustained load (100 writes)
- ✅ Latency within acceptable bounds
- ✅ Eventual consistency across all followers
- ✅ Quorum mechanism working correctly

**Generated Outputs:**
- `test_execution.log` - Detailed execution timeline
- `quorum_vs_latency.png` - Quorum size vs latency analysis
- `performance_analysis.png` - 6-subplot comprehensive report

---

## Performance Analysis

### Test Execution Results

After running `docker compose up --build`, the test-runner generates comprehensive performance data:

```
=========================== test session starts ============================
tests/test_integration.py::test_basic_write_read PASSED
tests/test_integration.py::test_concurrent_writes PASSED
tests/test_integration.py::test_follower_write_protection PASSED
tests/test_integration.py::test_performance_analysis PASSED
============================== 4 passed in 15.3s ===========================
```

### Latency Statistics (WRITE_QUORUM=3, delay=[0-1000ms])

```
Latency Statistics:
  Average:  565ms
  Median:   547ms
  Min:      170ms
  Max:      964ms
  P95:      874ms
  P99:      964ms
```

**Analysis:**
- **Average ~565ms:** Typical write completes in half a second
- **P95 ~874ms:** 95% of writes complete under 900ms
- **Wide range (170-964ms):** Reflects network delay variability
- **Median < Average:** Distribution is right-skewed (some very slow writes)

### Consistency Results

```
Consistency Summary:
  Consistent followers: 5/5
  Total inconsistencies: 0
```

All followers eventually replicate all data, demonstrating:
- ✅ **Quorum mechanism works:** Writes don't proceed without 3 confirmations
- ✅ **Eventual consistency:** Slower followers catch up after quorum returns
- ✅ **No data loss:** All 100 test writes fully replicated

### Generated Visualizations

#### 1. Quorum vs. Latency Analysis (`quorum_vs_latency.png`)

This plot shows how different quorum settings affect write latency:

![Quorum vs Latency](assets/quorum_vs_latency.png)

**Key Insights:**
- **Quorum=1:** ~200ms average (waits for fastest follower)
- **Quorum=3:** ~565ms average (actual test configuration)
- **Quorum=5:** ~900ms average (waits for slowest follower)
- **P99 increases dramatically:** High quorums wait for slow outliers

**Trade-off:** Lower quorum = faster writes but less durability guarantee

#### 2. Performance Analysis Report (`performance_analysis.png`)

Six-subplot comprehensive analysis:

![Performance Analysis](assets/performance_analysis.png)

**Subplot 1: Latency Distribution**
- Histogram showing latency spread
- Most writes cluster around 400-700ms
- Long tail extends to 950ms (slow network delays)

**Subplot 2: Latency Over Time**
- Line plot of all 100 writes
- Shows variance between batches
- No degradation over time (good!)

**Subplot 3: Box Plot**
- Median: 547ms
- IQR: 400-700ms
- Outliers above 900ms

**Subplot 4: Percentile Analysis**
- Bar chart: P50, P75, P90, P95, P99
- Clearly shows performance guarantees

**Subplot 5: Consistency Check**
- All 5 followers at 100% consistency
- Green bars indicate healthy replication

**Subplot 6: Statistics Summary Table**
- Tabular view of all metrics
- Easy reference for documentation

### Performance Comparison

| Configuration | Avg Latency | P95 Latency | Consistency | Fault Tolerance |
|--------------|-------------|-------------|-------------|-----------------|
| Quorum=1 | ~200ms | ~400ms | Weak | None (data loss risk) |
| **Quorum=3** | **~565ms** | **~874ms** | **Strong** | **2 failures** |
| Quorum=5 | ~900ms | ~980ms | Strongest | 4 failures |

**Conclusion:** Quorum=3 provides optimal balance between performance and reliability for a 5-follower system.

### Understanding the Results

**Why does latency vary so much?**
- Random network delays (0-1000ms) simulate real-world conditions
- Some followers randomly get very slow delays (>900ms)
- Quorum mechanism allows returning early (don't wait for slowest)

**Why are all followers eventually consistent?**
- Semi-synchronous replication continues even after quorum
- Followers that didn't make quorum keep replicating in background
- Test waits 1 second for stragglers before consistency check

**What happens if a follower fails?**
- With quorum=3, system tolerates 2 failures
- Writes succeed as long as 3 of 5 followers confirm
- Failed followers can rejoin later (would need catchup mechanism in production)

---

## Conclusion

This laboratory work successfully implements a distributed key-value store with **single-leader replication** and **semi-synchronous writes**. The system demonstrates core distributed systems concepts:

---

## Bibliography

1. **FastAPI Documentation** - Modern, high-performance web framework for building APIs  
   https://fastapi.tiangolo.com/

2. **Docker Documentation** - Containerization and orchestration  
   https://docs.docker.com/

3. **Python asyncio Documentation** - Asynchronous I/O, event loop, and coroutines  
   https://docs.python.org/3/library/asyncio.html

4. **Martin Kleppmann - "Designing Data-Intensive Applications"** - Chapter on Replication  
   O'Reilly Media, 2017

5. **Distributed Systems Concepts** - Single-leader replication patterns  
   MIT 6.824: Distributed Systems Course Materials

6. **Quorum-based Systems** - Understanding consensus mechanisms  
   https://en.wikipedia.org/wiki/Quorum_(distributed_computing)

7. **httpx Documentation** - Async HTTP client library for Python  
   https://www.python-httpx.org/

8. **pytest Documentation** - Testing framework with async support  
   https://docs.pytest.org/

9. **matplotlib Documentation** - Visualization library for Python  
   https://matplotlib.org/

10. **Docker Compose YAML Specification** - Multi-container orchestration  
    https://docs.docker.com/compose/compose-file/
