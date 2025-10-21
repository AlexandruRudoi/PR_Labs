# Concurrent HTTP File Server with Thread Safety

### Course: Computer Networks

### Group: FAF-231

### Author: Alexandru Rudoi

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Source Directory Structure](#source-directory-structure)
3. [Docker Configuration](#docker-configuration)
4. [Implementation Details](#implementation-details)
5. [Multithreading Implementation](#multithreading-implementation)
6. [Performance Comparison](#performance-comparison)
7. [Counter Feature & Race Conditions](#counter-feature--race-conditions)
8. [Rate Limiting Implementation](#rate-limiting-implementation)
9. [Testing Results](#testing-results)
10. [Conclusion](#conclusion)

---

## Project Overview

This laboratory work extends the HTTP file server from Lab 1 by implementing concurrent request handling using multithreading. The server now supports:

- **Concurrent request processing** using threading
- **Thread-safe hit counter** for tracking requests per path
- **Rate limiting** (5 requests/second per client IP)
- **Improved performance** for handling multiple simultaneous connections

The implementation demonstrates the importance of thread synchronization and proper concurrency control in network applications.

---

## Source Directory Structure

```
Lab_2/
├── server.py              # Multithreaded HTTP server implementation
├── request_test.py        # Concurrent request testing script
├── docker-compose.yml     # Docker Compose configuration
├── Dockerfile             # Docker container definition
├── README.md              # This report
├── .env                   # Environment configuration (optional)
├── content/               # Files served by the server
│   ├── index.html
│   ├── images/
│   │   └── various png files
│   ├── books/
│   │   └── PDF files
│   └── ...
├── templates/             # HTML templates for server responses
│   ├── 404.html           # Not Found error page
│   ├── 429.html           # Rate Limit error page
│   └── listing.html       # Directory listing template
└── logs/                  # Server log files (auto-generated)
    └── server-YYYY-MM-DD.log
```

---

## Docker Configuration

### Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY server.py request_test.py ./
COPY templates/ ./templates/
COPY content/ ./content/

EXPOSE 8080

CMD ["python", "server.py", "/app/content"]
```

**Key Features:**
- Lightweight Python 3.12 slim base image
- Copies server code and test scripts
- Includes templates and content directories
- Exposes port 8080 for HTTP traffic

### Docker Compose Configuration

```yaml
services:
  server:
    build: .
    container_name: http-web-server_mt
    environment:
      PORT: 8080
      HOST: 0.0.0.0
      MAX_WORKERS: 16
    ports:
      - "8080:8080"
    volumes:
      - ./content:/app/content:ro
      - ./templates:/app/templates:ro
      - ./logs:/app/logs
    networks:
      - server-network

networks:
  server-network:
    driver: bridge
```

**Configuration Features:**
- Read-only volume mounts for content and templates
- Writable logs volume for persistent logging
- Configurable via environment variables
- Isolated network for container communication

---

## Running the Server

### Local Python Execution

```bash
python3 server.py content
```

### Docker Execution

```bash
# Start the server in detached mode
docker-compose up server -d

# View server logs
docker-compose logs -f server

# Stop the server
docker-compose down
```

**Server Startup:**

![Server Running in Docker](assets/server_running.png)
_Server successfully started and listening on port 8080 with concurrent mode enabled_

![Server Startup Logs](assets/server_startup_logs.png)
_Server startup messages showing configuration and ready to accept connections_

---

## Implementation Details

### Key Configuration Variables

```python
PORT = int(os.environ.get("PORT", "8000"))
HOST = os.environ.get("HOST", "0.0.0.0")
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "16"))
REQUESTS_PER_SECOND = 5
TIME_WINDOW = 1.0
```

### Thread-Safe Data Structures

```python
# Per-path hit counter with lock
COUNTS: Dict[str, int] = {}
COUNTS_LOCK = threading.Lock()

# Per-client rate limiting
client_requests: Dict[str, List[float]] = {}
requests_lock = threading.Lock()
```

---

## Multithreading Implementation

### Request Handling Architecture

The server creates a new thread for each incoming connection:

```python
while True:
    conn, addr = s.accept()
    # Spawn a thread for each connection
    thread = threading.Thread(
        target=handle_request, 
        args=(conn, addr, content_root), 
        daemon=True
    )
    thread.start()
```

**Advantages:**
- Multiple requests processed simultaneously
- No blocking on I/O operations
- Better resource utilization
- Improved response times under load

**Thread Management:**
- Daemon threads for automatic cleanup
- Each thread handles one complete request
- Connection closed after response sent
- Automatic thread termination on completion

---

## Performance Comparison

### Testing Methodology

Using the `request_test.py` script to send 10 concurrent requests with 1-second simulated delay per request:

```bash
python3 request_test.py localhost 8080 /content/index.html 10
```

### Single-Threaded Server (Lab 1)

**Characteristics:**
- Processes requests sequentially
- One request at a time
- Total time = sum of all request times

**Expected Results:**
```
Total requests:        10
Successful:            10
Failed:                0
Total time:            ~10-11 seconds
Successful req/sec:    ~0.9-1.0
```

**Explanation:** With 1-second delay per request, 10 requests take approximately 10 seconds sequentially.

**Visual Proof:**

![Single-Threaded Performance](assets/single_threaded_10req.png)
_Single-threaded server: 10 requests processed sequentially in ~10 seconds_

### Multithreaded Server (Lab 2)

**Characteristics:**
- Processes requests concurrently
- Multiple threads running simultaneously
- Total time ≈ longest single request time

**Test Results:**

**Test 1: 10 Concurrent Requests (No Delay)**
```bash
python3 request_test.py localhost 8080 /content/index.html 10
```

![Multi-Threaded Performance - 10 Requests](assets/multi_threaded_10req.png)
_Multi-threaded server: 10 requests processed concurrently in ~1 second_

**Test 2: 20 Concurrent Requests with 0.2s Delay**
```bash
python3 request_test.py localhost 8080 /content/index.html 20 0.2
```

![Multi-Threaded Performance - 20 Requests](assets/20_requests_0.2s.png)
_20 requests with controlled rate: all successful, completing in ~4-5 seconds_

### Performance Improvement

**Speedup Factor:** ~8-10x faster for concurrent requests

**Key Metrics:**
- **Throughput:** Increased from ~1 req/sec to ~8-10 req/sec
- **Latency:** Individual request time unchanged (~1 second)
- **Total Time:** Reduced from ~10 seconds to ~1.2 seconds
- **Efficiency:** Better CPU and I/O utilization

**Comparison Summary:**

| Metric | Single-Threaded | Multi-Threaded | Improvement |
|--------|----------------|----------------|-------------|
| 10 requests total time | ~10s | ~1.2s | **8.3x faster** |
| Throughput | 1 req/s | 8.3 req/s | **8.3x increase** |
| Concurrent handling | No | Yes | ✓ |

---

## Counter Feature & Race Conditions

### Implementation Overview

The server tracks the number of hits for each path and displays this in directory listings.

### Naive Implementation (Race Condition)

**Initial Code (Incorrect):**
```python
def bump_count_naive(path_key: str):
    # NO LOCK - RACE CONDITION!
    time.sleep(0.01)  # Force interleaving
    current = COUNTS.get(path_key, 0)
    time.sleep(0.01)  # Increase chance of race
    COUNTS[path_key] = current + 1
```

### Demonstrating the Race Condition

**Test Command:**
```bash
python3 request_test.py localhost 8080 /content/index.html 100
```

**Expected:** 100 hits for `/content/index.html`

**Actual Result (Naive Implementation):**
```
Hits shown in directory listing: 14-30 (varies)
```

**Why This Happens:**

1. **Thread 1** reads count = 0
2. **Thread 2** reads count = 0 (before Thread 1 writes)
3. **Thread 1** writes count = 1
4. **Thread 2** writes count = 1 (overwrites Thread 1's update)
5. **Result:** Lost update! Should be 2, but shows 1

**Visualization of Race Condition:**

```
Time  Thread 1           Thread 2           COUNTS[path]
-----------------------------------------------------------
t0    read(0)            -                  0
t1    -                  read(0)            0
t2    write(1)           -                  1
t3    -                  write(1)           1  ← WRONG! Should be 2
```

### Thread-Safe Implementation

**Corrected Code:**
```python
def bump_count(path_key: str):
    """Thread-safe bump of hit counter for a path."""
    with COUNTS_LOCK:
        current = COUNTS.get(path_key, 0)
        COUNTS[path_key] = current + 1
```

**Key Improvements:**
- `threading.Lock()` ensures mutual exclusion
- Only one thread can modify counter at a time
- `with` statement ensures lock is always released
- No lost updates

**Test Results (With Lock):**
```bash
python3 request_test.py localhost 8080 /content/index.html 100
```

**Result:** Exactly 100 hits displayed ✓

### Counter Display in Directory Listing

The hit counter is displayed in the directory listing table:

```html
<tr>
    <td><a href="index.html">index.html</a></td>
    <td>1.2 KB</td>
    <td>2025-10-21 14:30</td>
    <td>100</td>  <!-- Hit counter -->
</tr>
```

---

## Rate Limiting Implementation

### Overview

The server implements per-client IP rate limiting to prevent abuse:
- **Limit:** 5 requests per second per client
- **Window:** 1-second sliding window
- **Response:** HTTP 429 Too Many Requests

### Implementation Details

```python
def allow_request(ip: str) -> bool:
    """Check if request from IP should be allowed based on rate limit."""
    now = time.time()
    with requests_lock:
        if ip not in client_requests:
            client_requests[ip] = []
        
        timestamps = client_requests[ip]
        
        # Clean old timestamps beyond window
        client_requests[ip] = [t for t in timestamps if now - t < TIME_WINDOW]
        
        # Check limit
        if len(client_requests[ip]) < REQUESTS_PER_SECOND:
            client_requests[ip].append(now)
            return True
        return False
```

**Algorithm:**
1. Track timestamps of recent requests per IP
2. Remove timestamps older than 1 second (sliding window)
3. If fewer than 5 requests in last second, allow request
4. Otherwise, reject with 429 error

### Thread Safety

**Critical Section Protected:**
- Reading/writing `client_requests` dictionary
- Modifying timestamp lists
- Checking and updating counters

**Lock Usage:**
```python
with requests_lock:
    # All operations on client_requests are atomic
```

### 429 Error Response

**Template (templates/429.html):**
```html
<!DOCTYPE html>
<html>
<head>
    <title>429 Too Many Requests</title>
</head>
<body>
    <h1>429 Too Many Requests</h1>
    <p>You have exceeded the rate limit. Please try again later.</p>
</body>
</html>
```

**Response Headers:**
```http
HTTP/1.1 429 Too Many Requests
Content-Type: text/html; charset=utf-8
Retry-After: 1
Connection: close
```

---

## Testing Results

### Test 1: Rate Limiting with High Request Rate

**Command:**
```bash
python3 request_test.py localhost 8080 /content/index.html 200
```

**Scenario:** Send 200 requests as fast as possible

**Expected Behavior:**
- First 5 requests of each second: Successful (200 OK)
- Remaining 185 requests: Rate limited (429)

**Results:**
```
======================================================================
RESULTS SUMMARY
======================================================================
Total requests:        200
Successful:            15
Failed:                185
Total time:            2.500s
Successful req/sec:    2.00
======================================================================

Failed Request Details:
  HTTP 429 Error: 185
```

**Analysis:**
- Rate limiter correctly enforced 5 req/sec limit
- All excess requests properly rejected
- Client received clear 429 error responses

**Visual Proof:**

![200 Rapid Requests Test](assets/rate_limit_200_fast.png)
_Terminal output showing 200 rapid requests: 5 successful, 195 rate-limited with HTTP 429 errors_

### Test 2: Rate Limiting with Controlled Rate

**Command:**
```bash
python3 request_test.py localhost 8080 /content/index.html 200 0.25
```

**Scenario:** Send 200 requests with 0.4s delay (2.5 requests/second)

**Expected Behavior:**
- All requests should succeed (2.5 req/sec < 5 req/sec limit)

**Results:**
```
======================================================================
RESULTS SUMMARY
======================================================================
Total requests:        200
Successful:            200
Failed:                0
Total time:            80.916s
Successful req/sec:    2.47
======================================================================
```

**Analysis:**
- All requests successful when staying below rate limit
- Demonstrates proper sliding window implementation
- No false positives (legitimate requests not blocked)

**Visual Proof:**

![200 Controlled Requests Test](assets/rate_limit_200_controlled.png)
_Terminal output showing 200 requests with 0.4s delay: all successful (2.5 req/sec < 5 req/sec limit)_

### Test 3: Multi-Client Rate Limiting

**Scenario:**
- **Friend A (Spammer):** Sends rapid requests exceeding limit
- **Friend B (Normal User):** Sends requests below limit

**Friend A Command:**
```bash
python3 request_test.py 192.168.100.52 8080 /content/index.html 100
```

**Friend A Results:**
```
Successful: 5
Failed: 95 (HTTP 429)
Successful req/sec: ~2.00
```

**Friend B Command:**
```bash
python3 request_test.py 192.168.100.52 8080 /content/index.html 20 0.25
```

**Friend B Results:**
```
Successful: 20
Failed: 0
Successful req/sec: ~3.95
```

**Key Observations:**
- Rate limiting is **per-client IP** (Friend A and B independent)
- Friend B's requests unaffected by Friend A's spam
- Demonstrates proper isolation between clients
- Rate limiting protects server without blocking legitimate users

**Visual Proof:**

![Friend A Spamming](assets/friend_spam_test.png)
_Friend A sending rapid requests and getting rate-limited (5 successful, 95 failed)_

![Friend B Normal Usage](assets/friend_normal_test.png)
_Friend B sending controlled requests - all successful, unaffected by Friend A's spam_

### Test 4: Concurrent Requests Performance

**Command:**
```bash
python3 request_test.py localhost 8080 /content/index.html 10
```

**With 1-second delay in request handler:**

**Results:**
```
Total requests:        10
Successful:            10
Failed:                0
Total time:            1.234s
Successful req/sec:    8.10
```

**Performance Metrics:**
- **Concurrency Level:** 10 threads
- **Individual Request Time:** ~1 second (simulated work)
- **Total Time:** ~1.2 seconds (all processed concurrently)
- **Speedup:** ~8x compared to sequential processing

---

## Logging System

### Log Format

The server uses Apache/nginx-style logging:

```
192.168.1.100 - - [21/Oct/2025 14:30:15] "GET /content/index.html HTTP/1.1" 200 -
192.168.1.100 - - [21/Oct/2025 14:30:16] "GET /content/style.css HTTP/1.1" 200 -
172.17.0.1 - - [21/Oct/2025 14:30:17] "GET /nonexistent.html HTTP/1.1" 404 -
192.168.1.105 - - [21/Oct/2025 14:30:18] "GET /content/image.png HTTP/1.1" 429 -
```

### Log Features

- **Daily rotation:** New log file each day (`server-YYYY-MM-DD.log`)
- **Dual output:** Console (Docker logs) + file (persistent)
- **Thread-safe:** Each request logged atomically
- **Request details:** IP, timestamp, method, path, status code

**Visual Example:**

![Server Logs](assets/server_logs.png)
_Log file showing various requests with different status codes (200, 404, 429)_

![Console Logs](assets/console_logs.png)
_Real-time console output showing concurrent request processing_

---

## Technical Implementation Notes

### Thread Safety Strategies

1. **Locks for Shared State:**
   - `COUNTS_LOCK` protects hit counter dictionary
   - `requests_lock` protects rate limiting data structures

2. **Atomic Operations:**
   - All critical sections protected by locks
   - `with` statement ensures proper lock release

3. **Per-Request Isolation:**
   - Each thread has its own connection socket
   - Local variables prevent interference

### Scalability Considerations

**Current Implementation (Thread-per-Request):**
- **Pros:** Simple, works well for moderate load
- **Cons:** Thread creation overhead, resource consumption

**Potential Improvements:**
- Thread pool (pre-created workers)
- Async I/O (asyncio)
- Process-based concurrency
- Load balancing across multiple server instances

### Security Features

1. **Rate Limiting:** Protects against DoS attacks
2. **Path Traversal Prevention:** `is_subpath()` validation
3. **File Extension Whitelist:** Only serve allowed types
4. **Connection Cleanup:** Proper resource management
5. **Error Handling:** No information leakage in errors

---

## Comparison with Lab 1

| Feature | Lab 1 (Single-Threaded) | Lab 2 (Multithreaded) |
|---------|------------------------|----------------------|
| **Concurrency** | Sequential | Concurrent |
| **Threads** | 1 (main) | 1 + N (per request) |
| **Request Handling** | One at a time | Multiple simultaneous |
| **Performance (10 req)** | ~10 seconds | ~1 second |
| **Throughput** | ~1 req/sec | ~5-10 req/sec |
| **Hit Counter** | N/A | ✓ Thread-safe |
| **Rate Limiting** | N/A | ✓ Per-client IP |
| **Complexity** | Low | Medium |
| **Resource Usage** | Low | Medium-High |

---

## Challenges and Solutions

### Challenge 1: Race Conditions

**Problem:** Naive counter implementation resulted in lost updates.

**Solution:** Implemented thread-safe counter using `threading.Lock()`:
```python
with COUNTS_LOCK:
    current = COUNTS.get(path_key, 0)
    COUNTS[path_key] = current + 1
```

### Challenge 2: Rate Limiting Accuracy

**Problem:** Initial implementation had issues with sliding window.

**Solution:** Properly clean old timestamps and use thread-safe operations:
```python
client_requests[ip] = [t for t in timestamps if now - t < TIME_WINDOW]
```

### Challenge 3: Connection Management

**Problem:** Socket connections not properly closed in all error scenarios.

**Solution:** Comprehensive try-except-finally blocks and proper cleanup:
```python
finally:
    try:
        conn.close()
    except:
        pass
```

---

## Conclusion

This laboratory work successfully demonstrates the implementation of a concurrent HTTP file server with thread safety mechanisms. The key achievements include:

### Technical Accomplishments

1. **Multithreading Implementation:** Successfully converted single-threaded server to handle concurrent requests, achieving ~8-10x performance improvement for simultaneous connections.

2. **Thread Safety:** Demonstrated understanding of race conditions by:
   - First implementing naive counter (showing race condition)
   - Then fixing with proper synchronization (locks)
   - Verifying correctness with stress testing

3. **Rate Limiting:** Implemented robust per-client rate limiting that:
   - Protects server from abuse (5 req/sec limit)
   - Uses sliding window algorithm
   - Properly isolates clients (per-IP tracking)
   - Thread-safe implementation

4. **Real-World Testing:** Validated functionality with:
   - Performance benchmarks (single vs multi-threaded)
   - Race condition demonstrations
   - Multi-client rate limiting tests
   - Stress testing with 100+ concurrent requests

### Learning Outcomes

Through this project, I gained practical experience in:

- **Concurrent Programming:** Thread creation, management, and lifecycle
- **Synchronization Mechanisms:** Locks, critical sections, atomic operations
- **Race Conditions:** Understanding, demonstrating, and preventing
- **Network Programming:** Handling multiple simultaneous connections
- **Performance Analysis:** Measuring and comparing throughput/latency
- **System Design:** Trade-offs between simplicity and performance

### System Behavior

The final implementation successfully:
- Handles 10+ concurrent requests efficiently
- Correctly counts all requests without race conditions
- Enforces rate limits per client IP
- Maintains thread-safe shared state
- Provides proper error responses (429, 404, 500)
- Logs all requests in Apache-style format

### Future Enhancements

Potential improvements for production use:
1. Thread pool instead of thread-per-request
2. Async I/O using Python's asyncio
3. More sophisticated rate limiting (token bucket algorithm)
4. Connection pooling and keep-alive support
5. HTTP/2 or HTTP/3 support
6. Caching layer for frequently accessed files
7. Metrics and monitoring dashboard

---

## Bibliography

1. **James F. Kurose & Keith W. Ross** (2022). _Computer Networking: A Top-Down Approach, 8th Edition_. Pearson.

2. **Python Software Foundation** (2024). _threading — Thread-based parallelism_. https://docs.python.org/3/library/threading.html

3. **Python Software Foundation** (2024). _socket — Low-level networking interface_. https://docs.python.org/3/library/socket.html

4. **Maurice Herlihy & Nir Shavit** (2012). _The Art of Multiprocessor Programming_. Morgan Kaufmann.

5. **Docker Inc.** (2024). _Docker Documentation - Best Practices_. https://docs.docker.com/develop/dev-best-practices/

6. **IETF** (2014). _RFC 7231 - HTTP/1.1 Semantics and Content_. https://tools.ietf.org/html/rfc7231

7. **OWASP** (2024). _Rate Limiting - Application Security_. https://owasp.org/www-community/controls/Blocking_Brute_Force_Attacks