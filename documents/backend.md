# Backend Development Guide

Use this document as the backend engineering standard for this project. The backend must be written as production-ready FastAPI code using a feature-driven architecture with MVC-style separation.

## 1. Core Principles

Build the backend with these rules:

- Use **FastAPI** with Python 3.11+.
- Use **feature-driven architecture**, not a flat technical-folder structure.
- Follow an **MVC-style pattern** inside each feature:
  - **Model**: SQLAlchemy ORM models and database entities.
  - **View/Schema**: Pydantic request and response schemas.
  - **Controller**: FastAPI routers/controllers that expose HTTP endpoints.
  - **Service**: business logic layer.
  - **Repository**: database access layer.
- Keep route handlers thin.
- Keep business logic out of controllers.
- Keep raw database queries out of controllers and services where possible.
- Use dependency injection for database sessions, auth context, settings, and reusable services.
- Use consistent API response shapes across all endpoints.
- Use strict validation with Pydantic.
- Use database transactions for multi-step writes.
- Use structured errors and predictable status codes.
- Write code that is easy to test, extend, and maintain.

## 2. Suggested Tech Stack

Use this stack unless there is a clear project-level reason to choose otherwise:

```txt
Framework: FastAPI
Server: Uvicorn / Gunicorn + Uvicorn workers
ORM: SQLAlchemy 2.x async
Migrations: Alembic
Validation: Pydantic v2
Database: PostgreSQL
Cache : Redis
Realtime:  FastAPI WebSocket layer or Socket.IO server
Background jobs: Celery, RQ, Dramatiq, or FastAPI BackgroundTasks for small jobs
Storage: S3 / Cloudflare R2 / Supabase Storage
Testing: Pytest + HTTPX
Linting/formatting: Ruff
Type checking: Pyright or mypy
```

For this project, prefer:

```txt
PostgreSQL for persistent relational data
Redis for presence, temporary locks, rate limits, and Socket.IO scaling
Object storage for user-uploaded images and rendered wallpaper assets
```

## 3. Project Structure

Use feature-driven folders.

```txt
app/
  main.py
  core/
    config.py
    security.py
    database.py
    redis.py
    logging.py
    exceptions.py
    responses.py
    pagination.py
    rate_limit.py
  shared/
    dependencies.py
    enums.py
    utils.py
    types.py
  features/
    auth/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
      dependencies.py
    users/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    pairing/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    partnerships/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    wallpapers/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    messaging/
        router.py
        schemas.py
        service.py
        repository.py
        models.py
        dependencies.py
        constants.py
        exceptions.py
    assets/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    devices/
      router.py
      schemas.py
      service.py
      repository.py
      models.py
    realtime/
      socket.py
      events.py
      schemas.py
      service.py
  db/
    base.py
    migrations/
  tests/
    conftest.py
    features/
      pairing/
      wallpapers/
```

Rules:

- `app/core` contains infrastructure and cross-cutting concerns.
- `app/shared` contains reusable helpers and shared types.
- `app/features/<feature>` contains all code for a domain feature.
- Do not put all models in one global `models.py` file.
- Do not put all schemas in one global `schemas.py` file.
- Do not put all routers in one giant router file.

## 4. MVC-style Layer Responsibilities

Each feature should use these layers.

### 4.1 Router / Controller

File:

```txt
features/<feature>/router.py
```

Responsibilities:

- Define HTTP routes.
- Validate request bodies through Pydantic schemas.
- Inject dependencies.
- Call services.
- Return standardized responses.
- Do not contain business logic.
- Do not directly query the database except for trivial read-only health checks.

Example:

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.responses import success_response
from app.features.auth.dependencies import get_current_user
from app.features.users.models import User
from app.features.pairing.schemas import CreatePairingCodeResponse
from app.features.pairing.service import PairingService

router = APIRouter(prefix="/pairing-codes", tags=["Pairing Codes"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_pairing_code(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await PairingService(db).create_pairing_code(current_user)
    return success_response(
        data=CreatePairingCodeResponse.model_validate(result),
        message="Pairing code created successfully",
    )
```

### 4.2 Service

File:

```txt
features/<feature>/service.py
```

Responsibilities:

- Own business rules.
- Coordinate multiple repositories.
- Validate permissions and domain constraints.
- Open transactions for multi-step operations.
- Raise application exceptions.
- Never return raw SQLAlchemy internals when a schema or domain DTO is expected.

Example responsibilities:

- A user cannot create a pairing code if they already have an active partnership.
- A pairing code cannot be used by its creator.
- A pairing code must be active, unexpired, and single-use.
- A partnership can have only two users.

### 4.3 Repository

File:

```txt
features/<feature>/repository.py
```

Responsibilities:

- Encapsulate database access.
- Contain SQLAlchemy queries.
- Return ORM models or lightweight DTOs.
- Avoid business decision logic.
- Support row-level locking where needed.

Example:

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.pairing.models import PairingCode


class PairingCodeRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_code_for_update(self, code: str) -> PairingCode | None:
        stmt = (
            select(PairingCode)
            .where(PairingCode.code == code)
            .with_for_update()
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
```

### 4.4 Model

File:

```txt
features/<feature>/models.py
```

Responsibilities:

- Define SQLAlchemy ORM models.
- Define relationships.
- Define indexes and constraints where appropriate.
- Do not include business workflows.

### 4.5 Schema

File:

```txt
features/<feature>/schemas.py
```

Responsibilities:

- Define Pydantic request schemas.
- Define Pydantic response schemas.
- Validate input shape and basic field constraints.
- Do not perform database checks inside schemas.

Use Pydantic v2 style:

```python
from pydantic import BaseModel, ConfigDict, Field


class CreatePairingCodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    expires_at: str
```

## 5. API Response Pattern

All successful API responses should follow this shape:

```json
{
  "success": true,
  "message": "Human-readable message",
  "data": {},
  "meta": null
}
```

For list responses:

```json
{
  "success": true,
  "message": "Items fetched successfully",
  "data": [],
  "meta": {
    "page": 1,
    "limit": 20,
    "total": 100,
    "hasNextPage": true
  }
}
```

For errors:

```json
{
  "success": false,
  "message": "Human-readable error message",
  "error": {
    "code": "PAIRING_CODE_EXPIRED",
    "details": null
  }
}
```

Create helpers in:

```txt
app/core/responses.py
```

Example:

```python
from typing import Any


def success_response(
    *,
    data: Any = None,
    message: str = "Request completed successfully",
    meta: dict | None = None,
) -> dict:
    return {
        "success": True,
        "message": message,
        "data": data,
        "meta": meta,
    }


def error_response(
    *,
    message: str,
    code: str,
    details: Any = None,
) -> dict:
    return {
        "success": False,
        "message": message,
        "error": {
            "code": code,
            "details": details,
        },
    }
```

## 6. Error Handling

Create application exceptions in:

```txt
app/core/exceptions.py
```

Use typed exceptions instead of random `HTTPException` usage throughout the codebase.

Example:

```python
class AppException(Exception):
    def __init__(self, message: str, code: str, status_code: int = 400, details=None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details


class ForbiddenException(AppException):
    def __init__(self, message: str = "Forbidden", code: str = "FORBIDDEN", details=None):
        super().__init__(message=message, code=code, status_code=403, details=details)


class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found", code: str = "NOT_FOUND", details=None):
        super().__init__(message=message, code=code, status_code=404, details=details)
```

Register a global exception handler in `main.py`:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from app.core.responses import error_response

app = FastAPI()


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(
            message=exc.message,
            code=exc.code,
            details=exc.details,
        ),
    )
```

Use clear error codes:

```txt
EMAIL_NOT_VERIFIED
USER_ALREADY_HAS_PARTNER
PAIRING_CODE_NOT_FOUND
PAIRING_CODE_EXPIRED
PAIRING_CODE_ALREADY_USED
CANNOT_JOIN_OWN_CODE
PARTNERSHIP_NOT_FOUND
WALLPAPER_NOT_FOUND
UNAUTHORIZED_WALLPAPER_ACCESS
INVALID_OPERATION_VERSION
ASSET_UPLOAD_FAILED
```

## 7. Authentication Rules

- Use JWT-based authentication from the selected auth provider or your own auth implementation.
- Derive `current_user` from the token.
- Never trust `user_id` sent by the client for protected actions.
- Require verified email before pairing or collaboration actions.
- Keep auth dependencies in `features/auth/dependencies.py` or `shared/dependencies.py`.

Dependency example:

```python
async def get_verified_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.email_verified:
        raise ForbiddenException(
            message="Please verify your email before continuing",
            code="EMAIL_NOT_VERIFIED",
        )
    return current_user
```

## 8. Database Transaction Rules

Use transactions for any operation that writes multiple tables.

Examples that require transactions:

- Creating a partnership from a pairing code.
- Marking a pairing code as used.
- Setting `active_partnership_id` on both users.
- Creating wallpaper plus default layers.
- Applying wallpaper operations and incrementing version.
- Saving rendered wallpaper assets.

For pairing, the service must:

```txt
1. Start transaction
2. Lock pairing code row
3. Lock creator user row
4. Lock joining user row
5. Validate both users have no active partnership
6. Validate code is active and unexpired
7. Create partnership
8. Create two partnership members
9. Set active_partnership_id for both users
10. Mark code as used
11. Commit
```

## 9. Domain Model for This App

Use these main entities:

```txt
User
PairingCode
Partnership
PartnershipMember
Wallpaper
WallpaperLayer
WallpaperOperation
Asset
Device
```

### Required Business Rules

```txt
Only verified users can create a pairing code.
Only verified users can join a pairing code.
A user can have only one active partner.
A partnership can have only two members.
A pairing code is single-use.
A pairing code expires.
A user cannot join their own pairing code.
Only partnership members can access partnership wallpapers.
Only partnership members can upload assets for that partnership.
Only partnership members can send realtime wallpaper operations.
Wallpaper changes must increment wallpaper.version.
Large files must be stored in object storage, not PostgreSQL.
```

## 10. API Route Naming

Use REST-style route names.

```txt
GET    /health
GET    /me

POST   /pairing-codes
DELETE /pairing-codes/current
POST   /pairing-codes/join

GET    /partnerships/current
DELETE /partnerships/current

GET    /wallpapers/current
POST   /wallpapers
DELETE /wallpapers/{wallpaper_id}

POST   /assets/upload-url
POST   /assets/confirm

POST   /devices/register
PATCH  /devices/{device_id}
```

Use plural nouns for resources.
Use path parameters for resource identity.
Use request bodies for commands that need structured data.

## 11. Socket / Realtime Guidelines

Use HTTP APIs for durable actions like uploads and initial fetches.
Use Socket.IO or WebSockets for realtime collaboration events.

Realtime events should use rooms:

```txt
partnership:{partnership_id}
wallpaper:{wallpaper_id}
```

Minimum events:

```txt
partnership:join
partnership:leave
wallpaper:operation
wallpaper:operation_applied
wallpaper:operation_rejected
wallpaper:sync_required
wallpaper:rendered_updated
```

All socket events must:

- Authenticate the user.
- Verify partnership membership.
- Validate event payloads.
- Avoid trusting `userId` from the client.
- Write durable operations to the database.
- Broadcast only after the operation is persisted.

## 12. Wallpaper Operation Rules

Use an operation log for collaborative editing.

Each operation must include:

```txt
wallpaper_id
partnership_id
user_id
version
base_version
type
payload
client_operation_id
client_id
client_timestamp
created_at
```

Operation types for MVP:

```txt
wallpaper.set_background_image
wallpaper.set_background_color
wallpaper.delete
layer.create
layer.update
layer.delete
layer.reorder
stroke.add
stroke.delete
render.completed
```

Conflict strategy for MVP:

```txt
Server orders operations.
Server increments wallpaper.version.
Last write wins for background and layer updates.
Additive operations like stroke.add are safe.
If the client is too stale, return wallpaper:sync_required.
```

## 13. File Upload Rules

Do not send large files through JSON request bodies.
Do not store base64 images in the database.
Use signed upload URLs.

Recommended flow:

```txt
1. Client requests signed upload URL.
2. Client uploads file directly to object storage.
3. Client confirms upload with backend.
4. Backend creates Asset row.
5. Client uses asset_id in wallpaper operation.
```

## 14. Configuration

Use environment variables through Pydantic settings.

File:

```txt
app/core/config.py
```

Required config categories:

```txt
APP_ENV
DATABASE_URL
REDIS_URL
JWT_SECRET or auth provider config
CORS_ORIGINS
S3/R2/Supabase storage keys
FCM credentials
LOG_LEVEL
```

Never hard-code secrets.
Never commit `.env` files.
Provide `.env.example` with placeholder values.

## 15. Logging

Use structured logging.

Log:

- request id
- user id where available
- route
- status code
- latency
- important domain events
- failed auth attempts
- failed uploads
- failed realtime events

Do not log:

- passwords
- full JWTs
- private tokens
- signed upload URLs
- sensitive image metadata beyond what is needed

## 16. Security Checklist

Implement these before production:

```txt
CORS allowlist
JWT validation
Email verification checks
Rate limiting on auth and pairing endpoints
Pairing code expiration
Pairing code single-use enforcement
Membership checks on every protected endpoint
Socket authentication
Upload file type validation
Upload file size limits
Object storage private bucket or controlled public access
Database constraints and indexes
Request body size limits
Global exception handling
Audit-friendly logs
```

## 17. Testing Requirements

Every feature should have tests for:

- successful requests
- validation failures
- permission failures
- not found cases
- transaction edge cases
- duplicate/race-like cases where possible

Minimum tests for pairing:

```txt
Verified user can create pairing code
Unverified user cannot create pairing code
User with active partner cannot create pairing code
User can join valid code
User cannot join expired code
User cannot join used code
User cannot join own code
User cannot join if already partnered
Creator cannot be paired if already partnered
Pairing creates partnership and two members
Pairing marks code as used
```

Minimum tests for wallpapers:

```txt
Only partnership members can fetch wallpaper
Member can set background color
Member can set background image with valid asset
Non-member cannot update wallpaper
Operation increments version
Duplicate client_operation_id is idempotent
Stale operation either applies safely or triggers sync_required
```

## 18. Code Quality Rules

- Use type hints everywhere.
- Prefer explicit return types.
- Keep functions small.
- Avoid circular imports.
- Avoid global mutable state.
- Avoid hidden database commits inside repositories unless explicitly agreed.
- Services should control transactions.
- Repositories should usually call `flush`, not `commit`.
- Use enums for repeated string values.
- Use constants for error codes.
- Use Alembic migrations for every schema change.

## 19. Naming Conventions

Use these conventions:

```txt
Database tables: snake_case plural, e.g. pairing_codes
Python files: snake_case.py
Classes: PascalCase
Functions: snake_case
Variables: snake_case
Pydantic request schemas: ActionNameRequest
Pydantic response schemas: ActionNameResponse
Services: FeatureService
Repositories: FeatureRepository
Routers: router
```

Examples:

```txt
CreatePairingCodeResponse
JoinPairingCodeRequest
PairingCodeRepository
PairingService
WallpaperOperationRepository
WallpaperService
```

## 20. Production Readiness Definition

Code is not production-ready unless it has:

```txt
Clear feature folder structure
Thin routers
Service-layer business logic
Repository-layer database access
Consistent response pattern
Global exception handling
Auth and membership checks
Database transactions for multi-table writes
Alembic migrations
Tests for main success and failure paths
Structured logging
Environment-based config
No hard-coded secrets
No base64 image storage in DB
No trusted client-side user_id
```



## 21. Instruction to Coding Assistant

When generating backend code for this project:

- Follow this document unless explicitly instructed otherwise.
- Do not generate quick prototype code when production-ready code is requested.
- Create or update files in the feature-driven structure.
- Keep API responses consistent.
- Use FastAPI idioms correctly.
- Use async SQLAlchemy patterns correctly.
- Add schemas, services, repositories, and models for each feature.
- Include migrations when database schema changes.
- Add tests for important behavior.
- Add TODO comments only for external credentials or unavailable provider-specific details.
- add logging to debug and for production
- Do not leave core business rules unenforced.
