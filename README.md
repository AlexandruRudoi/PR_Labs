# Network Programming Course

## Overview

This repository contains laboratory work for the Network Programming course, implementing progressively complex networked systems from basic HTTP servers to distributed databases. Each lab builds on fundamental networking concepts while introducing advanced topics in concurrent programming, real-time communication, and distributed systems.

---

## Laboratory Works

### [Lab 1: HTTP File Server with TCP Sockets](Lab_1/)

**Topics:** TCP Sockets, HTTP Protocol, File Serving

A custom HTTP file server built from scratch using Python's socket library, demonstrating the fundamentals of:
- Low-level TCP socket programming
- HTTP/1.1 protocol implementation
- MIME type handling (HTML, PNG, PDF)
- Directory listing generation
- Custom 404 error pages
- Request/response logging

**Key Technologies:** Python sockets, HTTP protocol, TCP/IP

**Skills Developed:**
- Understanding HTTP request/response cycle
- Binary file transfer over TCP
- Protocol implementation from scratch
- Error handling in network applications

---

### [Lab 2: Concurrent HTTP Server](Lab_2/)

**Topics:** Multithreading, Race Conditions, Rate Limiting

Extends Lab 1 with concurrent request handling, exploring the challenges of thread-safe programming:
- Thread pool implementation for handling multiple clients
- Thread-safe hit counter using locks
- Race condition demonstration and mitigation
- Token bucket rate limiting (5 req/sec per IP)
- Performance comparison: single-threaded vs multi-threaded

**Key Technologies:** Python threading, locks, semaphores

**Skills Developed:**
- Concurrent programming patterns
- Thread synchronization mechanisms
- Race condition identification and prevention
- Rate limiting algorithms
- Performance benchmarking

**Results:** 10x performance improvement with 10 concurrent threads

---

### [Lab 3: Memory Scramble - Concurrent Multiplayer Game](Lab_3/)

**Topics:** WebSockets, Real-time Communication, Async Programming

A networked multiplayer variant of the Memory/Concentration card game with concurrent gameplay:
- **Concurrent gameplay:** Multiple players flip cards simultaneously (not turn-based)
- **Real-time updates:** WebSocket-based watch mechanism for instant board changes
- **Thread-safe game state:** Atomic operations with proper synchronization
- **Map function:** Batch card transformations
- **TypeScript implementation:** Strong typing with comprehensive tests

**Key Technologies:** TypeScript, Express.js, Promises, async/await

**Skills Developed:**
- Asynchronous programming with Promises
- Complex concurrency control (deadlock prevention)
- Real-time event notification systems
- State synchronization across clients
- Comprehensive testing of concurrent systems

**Testing:** 47 test cases with 200+ assertions, 100% code coverage

---

### [Lab 4: Distributed Key-Value Store](Lab_4/)

**Topics:** Distributed Systems, Replication, Consensus

A distributed key-value database implementing single-leader replication with semi-synchronous writes:
- **Single-leader architecture:** One leader + 5 followers
- **Semi-synchronous replication:** Configurable write quorum (e.g., 3/5)
- **Fault tolerance:** System tolerates minority failures (2/5 with quorum=3)
- **Network simulation:** Random delays (0-1000ms) for realistic conditions
- **Performance analysis:** Comprehensive latency and consistency testing

**Key Technologies:** Python FastAPI, Docker Compose, asyncio, matplotlib

**Skills Developed:**
- Distributed system design patterns
- Quorum-based consensus mechanisms
- Async I/O for concurrent operations
- Docker orchestration with health checks
- Performance visualization and analysis

**Results:** 
- Average write latency: ~565ms (with quorum=3)
- 100% eventual consistency across all replicas
- Handles 100+ concurrent writes successfully

---

## Technology Stack

| Lab | Language | Framework | Key Libraries | Containerization |
|-----|----------|-----------|---------------|------------------|
| Lab 1 | Python | - | socket, threading | Docker Compose |
| Lab 2 | Python | - | threading, locks | Docker Compose |
| Lab 3 | TypeScript | Express.js | Promises, async/await | Docker Compose |
| Lab 4 | Python | FastAPI | httpx, asyncio, matplotlib | Docker Compose |

---

## Key Concepts Covered

### Networking Fundamentals
- TCP/IP socket programming
- HTTP protocol implementation
- Request/response patterns
- MIME types and content negotiation

### Concurrent Programming
- Multithreading and thread pools
- Async/await and Promises
- Race conditions and synchronization
- Locks, semaphores, and atomic operations
- Deadlock prevention strategies

### Distributed Systems
- Single-leader replication
- Semi-synchronous writes
- Quorum-based consensus
- Eventual consistency
- Fault tolerance and high availability

### Software Engineering
- Docker containerization
- Docker Compose orchestration
- Comprehensive testing strategies
- Performance benchmarking
- Logging and observability
- Code documentation

---

## Running the Projects

Each lab includes its own README with detailed instructions. General pattern:

```bash
# Navigate to lab directory
cd Lab_X

# Run with Docker
docker compose up --build

# Or run locally (check individual README)
python server.py  # Labs 1-2
npm start         # Lab 3
uvicorn main:app  # Lab 4
```

---

## Learning Progression

```
Lab 1: HTTP Basics
  ↓
  Understand protocol fundamentals, request/response cycle
  
Lab 2: Concurrency
  ↓
  Handle multiple clients, thread safety, race conditions
  
Lab 3: Real-time & Async
  ↓
  Async programming, complex state synchronization
  
Lab 4: Distribution
  ↓
  Replication, consensus, fault tolerance
```

---

## Author

**Alexandru Rudoi**  
Group FAF-231  
Technical University of Moldova  
Network Programming Course  
2024-2025 Academic Year

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
