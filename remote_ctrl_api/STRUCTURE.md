# Remote Control API - Project Structure

## Overview
This project follows a modular architecture with clear separation of concerns:

```
remote_ctrl_api/
├── api/                     # Application factory and main entry points
│   ├── __init__.py
│   └── app_factory.py       # Creates and configures the FastAPI app
├── models/                  # Data models and Pydantic schemas
│   ├── __init__.py
│   └── device.py           # Device-related data models
├── services/               # Business logic layer
│   ├── __init__.py
│   ├── device_service.py   # Device management business logic
│   └── websocket_service.py # WebSocket connection management
├── routers/                # API route handlers
│   ├── __init__.py
│   └── devices.py          # Device-related API endpoints and WebSocket handlers
├── utils/                  # Utility functions and helpers
│   └── __init__.py
├── config.py              # Configuration management
├── main.py                # Main application entry point
├── start_system.py        # System startup script
├── STRUCTURE.md           # This file
└── requirements.txt       # Dependencies
```

## Layer Responsibilities

### 1. API Layer (`api/`)
- Contains the application factory pattern
- Centralizes app creation and configuration
- Separates concerns from route definition

### 2. Models Layer (`models/`)
- Defines Pydantic data models
- Contains request/response schemas
- Ensures data validation and serialization

### 3. Services Layer (`services/`)
- Implements business logic
- Encapsulates domain-specific operations
- Provides clean interfaces for routers

### 4. Routers Layer (`routers/`)
- Defines API endpoints
- Handles HTTP requests and responses
- Integrates with services layer

### 5. Utils Layer (`utils/`)
- Contains reusable utility functions
- Helper classes and methods
- Cross-cutting concerns

## Key Benefits

1. **Modularity**: Each layer has a clear responsibility
2. **Maintainability**: Changes in one layer don't affect others
3. **Testability**: Each component can be tested independently
4. **Scalability**: Easy to add new features or modify existing ones
5. **Readability**: Clear separation makes code easier to understand

## Architecture Patterns

- **Dependency Injection**: Services are injected where needed
- **Single Responsibility**: Each class/function has one purpose
- **Factory Pattern**: Application creation is centralized
- **Layered Architecture**: Clear separation between presentation, business, and data layers