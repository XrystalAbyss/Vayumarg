# VAYUMARG 3.0 — UNIFIED REPOSITORY PROJECT MAP

## 1. Directory Structure

```text
Vayumarg/
├── AGENTS.md                          # Principal multi-agent operational guidance & golden rules
├── pyproject.toml                     # Python packaging, dependencies, and build configuration
├── requirements.txt                   # Frozen locked production dependencies
├── uv.lock                            # Deterministic uv dependency lockfile
├── .python-version                    # Pinned Python version (3.12.10)
│
├── src/                               # Canonical application source code
│   └── vayumarg/
│       ├── api/                       # FastAPI modular backend, routers, and server CLI
│       │   ├── routers/               # Endpoints: storms, satellite, replay, datamodule, unified_v1
│       │   └── server.py              # Application lifecycle and middleware configuration
│       ├── catalog/                   # Data catalog service and asset query routines
│       ├── contracts/                 # Pydantic data schemas, enums, and API interfaces
│       ├── core/                      # Configuration, logging, security, and hashing primitives
│       ├── database/                  # SQLAlchemy schema, engine, pooling, and migrations
│       ├── ingestion/                 # MOSDAC client, date parsing, and acquisition utilities
│       ├── ml/                        # Machine learning core: vision, track, registry
│       │   ├── vision/                # CNN/ConvLSTM/Multispectral datasets, models, inference
│       │   └── track/                 # GRU/Hybrid residual models and track prediction
│       ├── module_a/                  # Module A: Satellite vision inference service & contracts
│       ├── module_b/                  # Module B: Causal track & intensity forecasting adapter
│       ├── satellite/                 # Radiometric LUTs, IMD categories, L1C geometry, solar zenith
│       └── services/                  # Application business services (cyclone, satellite, replay)
│
├── frontend/                          # Vite + React + TypeScript + Cesium 3D geospatial UI
│   ├── src/                           # UI screens, components, state management, Cesium viewer
│   ├── package.json                   # Node.js dependencies
│   └── package-lock.json              # Locked npm dependency tree
│
├── tests/                             # Comprehensive automated test suite
│   ├── unit/                          # 50+ unit test suites (math, contracts, causality, pipelines)
│   ├── integration/                   # Integration tests targeting modular backend and database
│   └── conftest.py                    # Shared pytest fixtures, engine isolation, synthetic generators
│
├── models/                            # Machine learning model weights and candidate store
│   ├── vayumarg/                      # Verified production checkpoints (.pt)
│   │   ├── vision/                    # CNN & ConvLSTM vision models
│   │   └── candidates/                # P1.4/P1.5 multispectral ablation and cross-validation candidates
│   └── checkpoints/                   # Checkpoint mirror directory for backward-compatibility
│
├── data/                              # Scientific datasets, granules, crops, and catalogs
│   ├── catalog/                       # SQLite file catalog database (file_catalog.db)
│   ├── indexes/                       # Search and file indexes (vayumarg_files.sqlite)
│   ├── manifests/                     # Authoritative data, benchmark, and review manifests
│   ├── processed/                     # Standardized multichannel and single-frame crops (.h5)
│   └── raw/                           # Raw authentic satellite archives (TCIR, INSAT-3D/3DR/3DS)
│
├── reports/                           # Comprehensive milestone reports and forensic evidence
│   ├── consolidation/                 # Phase U0, U1, U2 consolidation ledgers and summaries
│   │   └── U2/                        # Phase U2 authoritative reports, registry, and ledgers
│   ├── demo/                          # Demonstration layout captures, evidence, and run logs
│   └── v3/                            # V3 milestone technical reports (P1.1 through P1.5)
│
├── docs/                              # Project knowledge base, specifications, and architecture
│   ├── active/                        # Active living status, state, and architecture docs
│   ├── agent_context/                 # Domain-specific deep dive packs for engineering agents
│   ├── demo/                          # Demonstration artifacts, Stitch design refs, and screenshots
│   ├── ARCHITECTURE.md                # System architectural blueprint
│   ├── CURRENT_STATE.md               # Real-time state of components, models, and data
│   ├── DEVELOPMENT_WORKFLOW.md        # Development, testing, and deployment guidelines
│   ├── PROJECT_MAP.md                 # This file
│   └── SCIENTIFIC_CONTRACTS.md        # Meteorological standards, conventions, and invariants
│
└── scripts/                           # Operational, verification, and maintenance tooling
    ├── maintenance/                   # Documentation indexer, catalog builders
    ├── ml/                            # Model training, cross-validation, and diagnostic harnesses
    ├── mosdac/                        # Satellite archive discovery, budget, and download scripts
    └── verification/                  # Automated verification and statistical reproduction scripts
```
