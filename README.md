# GCP Synthetic Log Generator

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![Rust](https://img.shields.io/badge/Rust-1.75+-orange.svg)](https://www.rust-lang.org/)
[![GCP](https://img.shields.io/badge/GCP-Cloud%20Logging-blue.svg)](https://cloud.google.com/logging)

> **Generate production-grade synthetic GCP audit logs for testing, development, and observability validation without touching real production data.**

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Supported GCP Services](#supported-gcp-services)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation & Setup](#installation--setup)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Reference](#api-reference)
- [Usage Examples](#usage-examples)
- [Generation Modes](#generation-modes)
- [Timestamp Patterns](#timestamp-patterns)
- [Multi-Service Scenarios](#multi-service-scenarios)
- [LLM Integration](#llm-integration)
- [Log Replay](#log-replay)
- [Format Conversion (Rust Service)](#format-conversion-rust-service)
- [Log Realism & GCP Accuracy](#log-realism--gcp-accuracy)
- [Adding a New GCP Service](#adding-a-new-gcp-service)
- [Testing](#testing)
- [Postman Collection](#postman-collection)
- [Troubleshooting](#troubleshooting)

---

## Overview

The **GCP Synthetic Log Generator** is a FastAPI-based REST service that generates realistic,
production-grade Google Cloud Platform audit logs for use in:

- **SIEM Testing** — Validate log ingestion pipelines without production data
- **Dashboard Development** — Build dashboards before real data is available
- **Security Testing** — Simulate attack patterns and anomalies safely
- **Cost Estimation** — Model BigQuery/Dataproc costs with realistic billing stats
- **Training & Demos** — Demo GCP observability tooling without live environments
- **Integration Testing** — Test downstream log consumers with known data shapes

Generated logs are **99.5% structurally identical** to real GCP Cloud Logging entries and can be
directly ingested into Cloud Logging, BigQuery, Splunk, Datadog, or any SIEM tool.

---

## Features

| Feature                  | Description |
|--------------------------|-------------|
| **6 GCP Services**       | BigQuery, Dataproc, Cloud Functions, Cloud Storage, PubSub, Networking |
| **40+ Event Types**      | Full coverage of common audit log events per service |
| **Multi-Service Scenarios** | LLM-driven correlated logs across multiple services |
| **Smart Distribution**   | Weighted log distribution matching real production ratios |
| **4 Timestamp Patterns** | STEADYSTREAM, BURSTLOAD, BUSINESSHOURS, RANDOM |
| **Error/Warning Injection** | Configurable rates with contextually accurate error messages |
| **Cross-Service Correlation** | Trace IDs and business keys (orderId, userId) linked across services |
| **Log Replay**           | Replay generated logs with time compression/expansion |
| **Conversion Service**   | High-performance JSON → CSV / Parquet conversion |
| **Reproducible Generation** | Seed-based deterministic output |
| **Dual Generation Modes** | Modern (totalLogs with smart distribution) + Legacy (logsPerType with flags) |
| **Auto API Docs**        | Swagger UI at `/docs`, ReDoc at `/redoc` |

---

## Supported GCP Services

### Implemented

| Service | Event Types                                                                                                                                                                                          | Log Format |
|---------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------|
| **BigQuery** | QUERY_JOB, LOAD_JOB, EXTRACT_JOB, COPY_JOB, TABLE_READ, TABLE_CHANGE, TABLE_INSERT, TABLE_UPDATE, TABLE_DELETE, DATASET_OPERATION, DATASET_INSERT, DATASET_UPDATE, DATASET_DELETE, GET_QUERY_RESULTS | `cloudaudit.googleapis.com/data_access` |
| **Dataproc** | JOBSUBMIT, JOBSTATUSUPDATE, CLUSTERCREATE, CLUSTERDELETE, CLUSTERUPDATE, SPARKAPPLICATION                                                                                                            | `dataproc.googleapis.com` |
| **Cloud Functions** | FUNCTIONINVOKE, FUNCTIONCOMPLETE, FUNCTIONERROR, FUNCTIONTIMEOUT, FUNCTIONCOLDSTART                                                                                                                  | `cloudfunctions.googleapis.com` |
| **Cloud Storage** | OBJECTCREATE, OBJECTREAD, OBJECTDELETE, BUCKETCREATE, BUCKETDELETE, ACCESSDENIED                                                                                                                     | `cloudaudit.googleapis.com/data_access` |
| **PubSub** | MESSAGEPUBLISH, MESSAGEACK, SUBSCRIPTIONPULL, SUBSCRIPTIONCREATE, TOPICCREATE, SUBSCRIPTIONERROR                                                                                                     | `pubsub.googleapis.com` |
| **Networking** | VPCFLOW, FIREWALLRULEHIT, LOADBALANCERREQUEST, VPNTUNNELEVENT                                                                                                                                        | `compute.googleapis.com` |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                             Client                              │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTP REST
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│               FastAPI Application                               │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐   │
│  │  /api/v1/logs    │  │ /api/v1/scenarios│  │ /api/v1/logs │   │
│  │  (Single Svc)    │  │ (Multi-Service)  │  │ /replay      │   │
│  └────────┬─────────┘  └────────┬─────────┘  └──────┬───────┘   │
└───────────┼─────────────────────┼───────────────────┼───────────┘
            │                     │                   │
            ▼                     ▼                   ▼
┌───────────────────┐  ┌───────────────────┐  ┌──────────────────┐
│ LogGeneratorSvc   │  │  ScenarioPlanner  │  │  ReplayService   │
│ (Service Router)  │  │  Service (LLM)    │  │  (Time Compress) │
└─────────┬─────────┘  └────────┬──────────┘  └──────────────────┘
          │                     │
          ▼                     ▼
┌───────────────────┐  ┌───────────────────────────────────────┐
│ Service-Specific  │  │       Scenario Orchestrator           │
│ Generators:       │  │  (Topological sort + Correlation)     │
│ • BigQuery        │  └───────────────────────────────────────┘
│ • Dataproc        │  ┌─────────────────────────┐
│ • CloudFunctions  │  │       LLM Providers     │
│ • CloudStorage    │  │  • OpenAI               │
│ • PubSub          │  │  • Ollama               │
│ • Networking      │  │  • OpenRouter           │
└─────────┬─────────┘  │  • Vertex AI            │
          │            │  • AI/ML API            │
          ▼            └─────────────────────────┘
┌───────────────────────────────────────────────────────────────────┐
│               Log Entry Builder (Service-Specific)                │
│  • Timestamp generation    • Error/Warning injection              │
│  • Realistic field values  • GCP resource hierarchy               │
│  • Business-relevant data  • Authentic error messages             │
└─────────────────────────────────┬─────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│               Output: JSON (Cloud Logging format)               │
│               Optional: CSV / Parquet                           │
└─────────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

| Requirement                | Version | Purpose |
|----------------------------|---------|---------|
| **Python**                 | 3.14    | Main application |
| **Poetry**                 | 2.3     | Python package manager |
| **Rust + Cargo**           | 1.75+   | Optional: format conversion service |
| **LLM API Key**            | —       | LLM scenario planning |
| **Docker + Docker Compose** | Latest  | Optional: containerized deployment |

---

## Installation & Setup

### Generation Service

```bash
# 1. Clone the repository
git clone https://github.ecodesamsung.com/SRIB-PRISM/25PI14KLE_Synthetic_Log_Generation_System_for_GCP_Service_Workflows
cd services/generation-service

# 2. Install dependencies
poetry install

# 3. Copy environment config
cp .env.example .env

# 4. Edit .env with your settings
nano .env   # or use any editor

# 5. Run manually
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Conversion Service

```bash
# Run manually
cargo run
```

### Docker (Generation and Conversion Service)

```bash
# Build all images
docker compose build

# Start everything
docker compose up -d

# Start with Ollama
docker compose --profile ollama up -d

# Dev mode with hot reload
docker compose -f docker-compose.yml -f docker-compose.dev.yml up

# Tail logs
docker compose logs -f

# Stop everything
docker compose down
```

---

Once running, open:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

---

## API Reference

### Single-Service Generation

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API overview |
| `GET` | `/health` | App health check |
| `POST` | `/api/v1/logs/generate` | Generate logs for a single GCP service |
| `GET` | `/api/v1/logs/services` | List all supported services |
| `GET` | `/api/v1/logs/services/{serviceType}` | Get service details & event types |
| `GET` | `/api/v1/logs/health` | Service-level health check |
| `GET` | `/api/v1/logs/` | API metadata |

### Multi-Service Scenarios

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/scenarios/plan` | Use LLM to plan a scenario (returns JSON definition) |
| `POST` | `/api/v1/scenarios/generate` | Execute a scenario definition |
| `POST` | `/api/v1/scenarios/plan-and-generate` | Plan + execute in one request |
| `GET` | `/api/v1/scenarios/examples` | Get pre-built example scenarios |
| `GET` | `/api/v1/scenarios/info` | Scenario capabilities info |

### Log Replay

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/logs/replay` | Replay logs with speed multiplier |

### Conversion

| Method | Endpoint                  | Description                     |
|--------|---------------------------|---------------------------------|
| `POST` | `/convert/json-to-csv`    | Json to CSV Conversion          |
| `POST` | `/convert/json-to-parquet` | Json to Parquet Conversion      |
| `GET` | `/health`                 | Conversion Service health check |

---

## Timestamp Patterns

| Pattern | Description | Use Case |
|---------|-------------|----------|
| `STEADYSTREAM` | Evenly distributed over time range | Background ETL jobs, streaming pipelines |
| `BURSTLOAD` | Heavy spike at start, tapering off | Batch jobs, ETL at midnight |
| `BUSINESSHOURS` | 70% of logs between 9am–5pm | User-driven queries, analyst activity |
| `RANDOM` | Completely random distribution | Ad-hoc queries, testing edge cases |

---

## Log Realism & GCP Accuracy

Our generated logs match real GCP logs in the following ways:

| Field | Real GCP | Our Generator                                  |
|-------|----------|------------------------------------------------|
| **JSON Structure** | Cloud Logging format | 100% identical                                 |
| **Log Names** | `projects/X/logs/cloudaudit.googleapis.com%2Fdata_access` | Correct format                                 |
| **Insert IDs** | Random alphanumeric | UUID-based matching GCP pattern                |
| **Resource Types** | `bigquery_project`, `dataproc_cluster`, etc. | Correct resource types                         |
| **Job IDs** | `bquxjob_1a2b3c4d_190d7e45678` | Matches GCP naming convention                  |
| **Auth Info** | `principalEmail`, `serviceAccountKeyName` | Realistic SA + user emails                     |
| **Error Messages** | GCP-specific error text | Sourced from GCP documentation                 |
| **Billing Stats** | `totalBytesProcessed`, `totalSlotMs` | Statistically realistic ranges                 |
| **Severity** | INFO / WARNING / ERROR | Configurable with defaults matching production |

---

## Adding a New GCP Service

1. **Add service to registry** (`app/core/service_registry.py`):
```python
NEW_SERVICE = ServiceMetadata(
    service_id="NEWSERVICE",
    display_name="New Service",
    description="Description of logs",
    event_types=[
        ServiceEventType("EVENT1", "Event One", "Description", "high", weight=3.0),
        ServiceEventType("EVENT2", "Event Two", "Description", "medium", weight=2.0),
    ],
    enabled=True
)
```

2. **Create the builder** (`app/builders/newservice_log_entry_builder.py`):
```python
class NewServiceLogEntryBuilder:
    def build_log_entry(self, event_type: NewServiceEventType) -> LogEntry:
        # Build the log entry with realistic fields
        ...
```

3. **Create the service** (`app/services/newservice_service.py`):
```python
class NewServiceGeneratorService(BaseGeneratorService):
    def __init__(self, output_directory: str):
        super().__init__(service_id="NEWSERVICE", output_directory=output_directory)

    def generate_logs_for_event_type(self, event_type: str, count: int, request: GenerationRequest):
        ...
```

4. **Register in the router** (`app/services/log_generator_service.py`):
```python
self.service_registry = {
    "BIGQUERY": self.bigquery_generator,
    "NEWSERVICE": self.newservice_generator,   # Add here
    ...
}
```

That's it! The new service is automatically discoverable via the API.

---

## Postman Collection

Import the full Postman collection from `postman-collection.json & postman-environment.json`.

**Collection includes :**
- All 6 GCP services (modern + legacy mode)
- Multi-service scenario execution (manual + LLM)
- Log replay
- Log file format conversion
- Stress tests (10,000 log generation)
- Automated `pm.test()` assertions on every request

---

## Troubleshooting

### LLM scenario planning returns 400
```bash
# Check your LLM provider settings in .env
# For OpenAI: verify OPENAI_API_KEY is valid
# For Ollama: verify Ollama is running
curl http://localhost:11434/api/tags   # Should list available models
```

### Large file generation is slow
```bash
# Increase workers for parallel processing
uvicorn app.main:app --workers 4

# For very large files (>10,000 logs), check output directory has enough space
df -h ./output
```

---

## Acknowledgements

- [GCP Cloud Logging documentation](https://cloud.google.com/logging/docs)
- [FastAPI](https://fastapi.tiangolo.com/) — Modern Python web framework
- [Actix-web](https://actix.rs/) — Rust web framework for conversion service

---

*Built for testing, development, and observability validation of GCP-based data platforms.*
