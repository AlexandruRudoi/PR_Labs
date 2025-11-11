# HTTP File Server with TCP Sockets

### Course: Network Programming

### Group: FAF-231

### Author: Alexandru Rudoi

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Source Directory Structure](#source-directory-structure)
3. [Docker Configuration](#docker-configuration)
4. [Running the Server](#running-the-server)
5. [Running the Client](#running-the-client)
6. [File Requests Examples](#file-requests-examples)
7. [Directory Listing](#directory-listing)
8. [Client Download Examples](#client-download-examples)
9. [Logging System](#logging-system)

---

## Project Overview

This project implements an HTTP file server using TCP sockets in Python, with a custom client for downloading files. The server supports serving HTML, PNG, and PDF files with proper MIME types and includes features like directory listing, 404 error pages, and request logging.

## Source Directory Structure

```
Lab_1/
├── server.py              # HTTP server implementation
├── client.py              # HTTP client implementation
├── docker-compose.yml     # Docker Compose configuration
├── Dockerfile             # Docker container definition
├── README.md              # This report
├── content/               # Files served by the server
│   ├── index.html
│   ├── UTM_Logo.png
│   ├── books/
│   │   ├── Pro C# 7 With .NET and .NET Core.pdf
│   │   └── The+48+Laws+Of+Power.pdf
│   └── ...
├── templates/             # HTML templates for server responses
│   ├── 404.html
│   └── listing.html
├── client_saves/          # Directory for client downloads
├── logs/                  # Server log files
└── assets/               # Screenshots for this report
```

## Docker Configuration

### Dockerfile

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY server.py client.py ./
COPY templates/ ./templates/
COPY content/ ./content/
EXPOSE 8080
```

### Docker Compose

```yaml
services:
  server:
    build: .
    container_name: http-web-server
    environment:
      PORT: 8080
      HOST: 0.0.0.0
    ports:
      - "8080:8080"
    volumes:
      - ./content:/app/content:ro
      - ./templates:/app/templates:ro
      - ./logs:/app/logs
    command: ["python", "server.py", "/app/content"]
    networks:
      - server-network

  client:
    build: .
    entrypoint: ["python", "client.py"]
    volumes:
      - ./client_saves:/app/client_saves
    depends_on:
      - server
    networks:
      - server-network
```

## Running the Server

### Local Python Execution

```bash
python server.py content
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

![Server running in Docker](assets/server_docker.png)
_Server successfully running in Docker container_

![Server startup logs](assets/server_logs.png)
_Server startup messages and configuration_

## Running the Client

### Local Python Execution

```bash
python client.py localhost 8080 /UTM_Logo.png client_saves
```

### Docker Execution

```bash
docker-compose run client server 8080 /UTM_Logo.png /app/client_saves
```

![Client execution](assets/client_running.png)
_Client successfully downloading files from server_

## File Requests Examples

### 1. Inexistent File (404 Error)

![404 Error Page](assets/404_error.png)
_Custom 404 error page when requesting non-existent files_

### 2. HTML File Request

![HTML File Display](assets/html_file.png)
_HTML file served with proper content-type and displayed in browser_

### 3. PDF File Request

![PDF File Display](assets/pdf_file.png)
_PDF file served and displayed in browser_

### 4. PNG Image Request

![PNG Image Display](assets/png_image.png)
_PNG image served with proper MIME type_

### Multiple Requests for HTML with Images

![HTML with Image](assets/html_image_requests.png)
![HTML with Image Requests](assets/html_image_requests2.png)
_Browser making multiple requests: one for HTML content and one for embedded image_

## Directory Listing

The server automatically generates directory listings for folders:

![Root Directory Listing](assets/directory_listing.png)
_Root directory showing available files and subdirectories_

![Subdirectory Listing](assets/subdirectory_listing.png)
_Books subdirectory showing PDF files with file sizes and timestamps_

## Client Download Examples

### Successful File Downloads

![Client Downloads](assets/client_downloads.png)
_Client successfully downloading various file types_

### Saved Files Directory

![Saved Files](assets/saved_files.png)
_Files saved by client in the specified directory with duplicate handling_

### Duplicate File Handling

![Duplicate Handling](assets/duplicate_files.png)
_Client automatically handles duplicate files by adding (1), (2), etc._

## Accessing Friend's Server (Local Network)

The client can be used to connect to and download files from other servers on the local network. This demonstrates the network communication capabilities and real-world usage scenarios.

### Network Configuration

![Network Configuration](assets/ipconfig.png)
_Local network configuration showing IP addresses of both machines_

### Connecting to Friend's Server

Using the client to connect to friend's server on the same local network:

```bash
# Connect to friend's server on local network
python client.py 192.168.1.105 8080 /UTM_Logo.png client_saves
```

![Friend Server Request](assets/friend_server_request.png)
_Client request and server response when downloading from friend's server_

**Network Setup:**
- Both machines connected to same WiFi network (192.168.1.0/24)
- Friend's server running on IP: 192.168.1.105:8080
- Successfully downloaded files from remote server to local directory

This demonstrates real peer-to-peer file sharing capabilities using the custom HTTP implementation.

## Logging System

The server implements also a file logging system:

### File Logs (Persistent)

![File Logs](assets/file_logs.png)
_Daily log files saved locally with Apache-style request logging_

### Log File Contents

```
2025-10-13 14:30:15 - Server started - Serving: /app/content on 0.0.0.0:8080
172.18.0.1 - - [13/Oct/2025 14:30:22] "GET / HTTP/1.1" 200 -
172.18.0.1 - - [13/Oct/2025 14:30:25] "GET /UTM_Logo.png HTTP/1.1" 200 -
172.18.0.1 - - [13/Oct/2025 14:30:30] "GET /nonexistent.html HTTP/1.1" 404 -
```

---

## Features Implemented

**HTTP Server with TCP Sockets**

- Custom HTTP/1.1 implementation
- Support for GET requests
- Proper MIME type detection
- Connection handling and cleanup

**File Serving Capabilities**

- HTML files with proper rendering
- PNG images with correct headers
- PDF files for browser display
- File extension validation

**Directory Operations**

- Automatic directory listing generation
- Navigation with parent directory links
- File size and timestamp display
- Path traversal protection

**Error Handling**

- Custom 404 error pages
- 405 Method Not Allowed responses
- 500 Internal Server Error handling
- Graceful connection cleanup

**HTTP Client**

- File download functionality
- Duplicate file handling
- HTML content preview
- Redirect following (301/302)

**Docker Integration**

- Multi-service Docker Compose setup
- Volume mapping for persistence
- Network isolation
- Environment configuration

**Logging System**

- Dual output (console + file)
- Apache-style request logging
- Daily log rotation
- Docker logs integration

---

## Technical Implementation Notes

### Server Architecture

- Single-threaded HTTP server using Python sockets
- Request parsing and HTTP response generation
- Template-based HTML rendering for listings and errors
- Configurable via environment variables

### Client Features

- HTTP request construction and parsing
- Binary file handling for downloads
- Content-type detection and appropriate handling
- Robust error handling and retry logic

### Security Measures

- Path traversal prevention using `is_subpath()` validation
- File extension whitelist for served content
- Input sanitization for URL parameters
- Safe file handling with proper error catching

---

## Conclusion

This laboratory work successfully demonstrates the implementation of an HTTP file server and client system using TCP sockets in Python. The project covers the fundamental concepts of network programming and HTTP protocol implementation.

The server successfully handles HTTP requests, serves different file types (HTML, PNG, PDF), provides directory listings, and implements proper error handling with custom 404 pages. The client can download files from the server and handle various response types appropriately.

The implementation also includes modern development practices such as Docker containerization, logging systems, and proper project structure. Through this project, I gained practical experience in socket programming, HTTP protocol mechanics, and containerized application deployment.

The system works as expected, demonstrating a complete understanding of client-server communication patterns and web server fundamentals.

---

## Bibliography

1. **James F. Kurose & Keith W. Ross** (2022). _Computer Networking 8th edition_. https://networking.harshkapadia.me/files/books/computer-networking-a-top-down-approach-8th-edition.pdf

2. **Chuck Severance** (2019). _Building a Simple HTTP Server in Python_. https://www.youtube.com/watch?v=PNt8zXl7EJ0

3. **Python Software Foundation.** (2024). _Python 3 Documentation - Socket Programming HOWTO_. https://docs.python.org/3/howto/sockets.html

4. **Docker Inc.** (2024). _Docker Documentation - Docker Compose_. https://docs.docker.com/compose/
