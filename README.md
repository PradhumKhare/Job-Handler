# Rate-Limited Job Submission System

## Overview

This project demonstrates a robust system for submitting and processing jobs asynchronously. It features a backend API capable of handling job requests from an authenticated client, with built-in rate limiting, persistent state, and real-time status updates.

The core functionality allows a client to submit jobs, which are then processed in the background. The system is designed to be resilient, scalable, and observable.

## Key Features

- **Token-Based Authentication**: A simplified authentication mechanism where clients acquire a token (a randomly generated user ID) for making authenticated requests.
- **Idempotent Job Submission**: Ensures that resubmitting the same job does not result in duplicate processing.
- **Rate Limiting**: Implemented using Redis with a fixed-window counter to protect the backend from abuse and control the number of concurrently running jobs.
- **Asynchronous Job Processing**: Utilizes Celery workers to handle jobs in the background, preventing the API from being blocked.
- **Reliable State Management**: Job statuses and results are stored in a PostgreSQL database, ensuring data integrity.
- **Real-time Status Updates**: A WebSocket connection provides live updates on a job's status as it is being processed.
- **Status Polling**: As a fallback, clients can poll an HTTP endpoint to periodically fetch the status of their jobs.

## System Architecture & Workflow

The system is composed of a client, a FastAPI backend, a Redis instance for caching and messaging, Celery workers for task execution, and a PostgreSQL database for persistence.

### Job Submission Workflow

1.  **Authentication**: The client makes an initial call to the backend to receive a unique token. This token is stored and used for all subsequent requests.
2.  **Job Submission**: The client sends a `POST` request to the backend to submit a new job, including an idempotency key in the request header.
3.  **Rate Limit Validation**: The FastAPI backend intercepts the request and validates it against the rate-limiting rules stored in Redis. If the request exceeds the defined limit (for either new submissions or total running jobs), it is rejected.
4.  **Job Queuing**: Upon successful validation, the job is submitted to a Celery queue (using Redis as the message broker) and its initial state is saved to the PostgreSQL database.
5.  **Asynchronous Execution**: A Celery worker picks up the job from the queue and begins execution. Celery's built-in mechanisms for retries and handling failures (Dead-Letter Queue) are utilized for resilience.
6.  **Status Updates**: Throughout the job's lifecycle (e.g., `PENDING`, `RUNNING`, `SUCCESS`, `FAILED`), the Celery worker updates its status in the PostgreSQL database.
7.  **Client-side Monitoring**:
    *   **WebSocket**: If connected, the client receives live status updates pushed from the server.
    *   **Polling**: Alternatively, the client can periodically send requests to a status endpoint to get the latest job state from the database. For demo purposes, this is set to a 1-second interval, but a longer interval (e.g., >5 seconds) is recommended for production environments to reduce server load.
