# Auth Setup Guide for FastAPI Backend

This file defines how the backend authentication system should be implemented.

The code assistant must follow this file when creating or modifying authentication-related backend code.

---

## 1. Goal

Build a production-ready authentication module for a FastAPI backend using:

- feature-driven architecture
- MVC-style separation
- consistent API responses
- secure password handling
- email verification
- JWT-based access and refresh tokens
- database-backed refresh token sessions
- clean error handling
- testable service-layer logic

Authentication must be implemented as a dedicated feature module.

---

## 2. Auth Feature Location

Use this structure:

```txt
app/
  features/
    auth/
      __init__.py
      router.py
      controller.py
      service.py
      repository.py
      models.py
      schemas.py
      dependencies.py
      security.py
      exceptions.py
      constants.py
      utils.py
      tests/
        test_auth_routes.py
        test_auth_service.py
```

Do not put authentication logic directly in `main.py`.

Do not mix auth code inside unrelated features such as users, partnerships, or wallpapers.

---

## 3. MVC Responsibilities

Use MVC-style separation inside the feature module.

### Router

File:

```txt
features/auth/router.py
```

Responsibilities:

- define FastAPI routes
- attach dependencies
- register endpoint paths
- delegate request handling to controller
- never contain business logic

### Controller

File:

```txt
features/auth/controller.py
```

Responsibilities:

- receive validated request schemas
- call service methods
- return standardized responses
- map expected exceptions to API errors only when needed
- no database queries directly

### Service

File:

```txt
features/auth/service.py
```

Responsibilities:

- business logic
- password hashing and verification flow
- email verification flow
- token generation flow
- refresh token rotation
- session invalidation
- partner-app-specific auth rules

### Repository

File:

```txt
features/auth/repository.py
```

Responsibilities:

- database access
- create users
- find users by email/id
- save verification tokens
- save refresh token sessions
- revoke sessions
- no business decision-making

### Models

File:

```txt
features/auth/models.py
```

Responsibilities:

- SQLAlchemy ORM models related to auth
- user auth fields
- email verification token model
- refresh token session model
- password reset token model if implemented

### Schemas

File:

```txt
features/auth/schemas.py
```

Responsibilities:

- Pydantic request schemas
- Pydantic response data schemas
- validation rules
- no database logic

---

## 4. API Response Pattern

All auth endpoints must use the same response pattern as the rest of the backend.

Use this shape for successful responses:

```json
{
  
  "message": "Human-readable success message.",
  "data": {},
  "status":{
    "success": true,
    "code": "SUCCESS_CODE",
    "details": {}
  }
}
```

Use this shape for failed responses:

```json
{
  "success": false,
  "message": "Human-readable error message.",
  "data": null,
  "error": {
    "success": false,
    "code": "ERROR_CODE",
    "details": {}
  }
}
```

Example success:

```json
{
  "success": true,
  "message": "Signup successful. Please verify your email.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "puneet@example.com",
      "email_verified": false
    }
  },
  "status":{
    "success": true,
    "code": "SUCCESS_CODE",
    "details": {}
  }
}
```

Example error:

```json
{
  "success": false,
  "message": "Invalid email or password.",
  "data": null,
  "status":{
    "success": false,
    "code": "ERROR_CODE",
    "details": {}
  }
}
```

Never return raw database models directly.

Never return password hashes, verification token hashes, refresh token hashes, or internal security fields.

---

## 5. Required Auth Endpoints

Implement these endpoints first.

```txt
POST   /api/v1/auth/signup
POST   /api/v1/auth/login
POST   /api/v1/auth/logout
POST   /api/v1/auth/refresh
GET    /api/v1/auth/me
POST   /api/v1/auth/verify-email
POST   /api/v1/auth/resend-verification-email

POST   /api/v1/auth/forgot-password
POST   /api/v1/auth/reset-password
POST   /api/v1/auth/change-password
GET    /api/v1/auth/sessions
DELETE /api/v1/auth/sessions/{session_id}
```

---

## 6. Signup Flow

Endpoint:

```txt
POST /api/v1/auth/signup
```

Request:

```json
{
  "email": "puneet@example.com",
  "password": "StrongPassword123!",
  "display_name": "Puneet"
}
```

Rules:

- normalize email to lowercase
- validate email format
- enforce password strength
- reject duplicate email
- hash password using Argon2 or bcrypt
- create user with `email_verified = false`
- create email verification token
- send verification email
- do not automatically create partnership
- do not allow unverified users to use protected partner features

Response:

```json
{
  "success": true,
  "message": "Signup successful. Please verify your email.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "puneet@example.com",
      "display_name": "Puneet",
      "email_verified": false
    }
  },
  "error": null
}
```

---

## 7. Login Flow

Endpoint:

```txt
POST /api/v1/auth/login
```

Request:

```json
{
  "email": "puneet@example.com",
  "password": "StrongPassword123!"
}
```

Rules:

- normalize email to lowercase
- use generic invalid credentials error
- verify password hash
- allow login even if email is not verified
- return `email_verified` status in response
- issue access token
- issue refresh token
- store hashed refresh token in DB
- include session/device metadata if available

Response:

```json
{
  "success": true,
  "message": "Login successful.",
  "data": {
    "access_token": "jwt_access_token",
    "refresh_token": "opaque_refresh_token",
    "token_type": "Bearer",
    "expires_in": 900,
    "user": {
      "id": "uuid",
      "email": "puneet@example.com",
      "display_name": "Puneet",
      "email_verified": true,
      "active_partnership_id": null
    }
  },
  "error": null
}
```

Access tokens should be short-lived.

Recommended access token lifetime:

```txt
15 minutes
```

Recommended refresh token lifetime:

```txt
30 days
```

---

## 8. Email Verification Flow

Endpoint:

```txt
POST /api/v1/auth/verify-email
```

Request:

```json
{
  "token": "email_verification_token"
}
```

Rules:

- never store raw verification tokens
- store only token hash in database
- token should expire
- token should be single-use
- mark `email_verified = true`
- mark verification token as used
- return updated user object

Recommended verification token lifetime:

```txt
24 hours
```

Response:

```json
{
  "success": true,
  "message": "Email verified successfully.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "puneet@example.com",
      "email_verified": true
    }
  },
  "error": null
}
```

---

## 9. Resend Verification Email Flow

Endpoint:

```txt
POST /api/v1/auth/resend-verification-email
```

Request:

```json
{
  "email": "puneet@example.com"
}
```

Rules:

- normalize email
- return generic success even if email does not exist
- if user exists and is not verified, create a new token
- invalidate previous active verification tokens
- rate limit this endpoint
- do not reveal whether an email is registered

Response:

```json
{
  "success": true,
  "message": "If the account exists and needs verification, a verification email has been sent.",
  "data": null,
  "error": null
}
```

---

## 10. Refresh Token Flow

Endpoint:

```txt
POST /api/v1/auth/refresh
```

Request:

```json
{
  "refresh_token": "opaque_refresh_token"
}
```

Rules:

- refresh tokens should be opaque random strings, not JWTs
- store only hashed refresh tokens in DB
- validate token hash
- reject expired, revoked, or reused refresh tokens
- rotate refresh token on every refresh
- revoke old refresh token after successful rotation
- issue new access token
- issue new refresh token
- update session metadata

Response:

```json
{
  "success": true,
  "message": "Token refreshed successfully.",
  "data": {
    "access_token": "new_jwt_access_token",
    "refresh_token": "new_opaque_refresh_token",
    "token_type": "Bearer",
    "expires_in": 900
  },
  "error": null
}
```

---

## 11. Logout Flow

Endpoint:

```txt
POST /api/v1/auth/logout
```

Request:

```json
{
  "refresh_token": "opaque_refresh_token"
}
```

Rules:

- hash provided refresh token
- find active session
- revoke session if found
- return success even if session is already revoked
- logout should be idempotent

Response:

```json
{
  "success": true,
  "message": "Logout successful.",
  "data": null,
  "error": null
}
```

---

## 12. Current User Flow

Endpoint:

```txt
GET /api/v1/auth/me
```

Rules:

- requires valid access token
- return current authenticated user
- include email verification status
- include active partnership id
- do not include sensitive auth fields

Response:

```json
{
  "success": true,
  "message": "Current user fetched successfully.",
  "data": {
    "user": {
      "id": "uuid",
      "email": "puneet@example.com",
      "display_name": "Puneet",
      "avatar_url": null,
      "email_verified": true,
      "active_partnership_id": null,
      "created_at": "2026-06-23T10:00:00Z"
    }
  },
  "error": null
}
```

---

## 13. Database Models

Use UUID primary keys.

Use timezone-aware timestamps.

Use soft-delete/revocation fields where needed.

---

### users

```sql
CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  email TEXT UNIQUE NOT NULL,
  display_name TEXT,
  avatar_url TEXT,

  password_hash TEXT NOT NULL,

  email_verified BOOLEAN NOT NULL DEFAULT FALSE,
  email_verified_at TIMESTAMPTZ,

  active_partnership_id UUID,

  status TEXT NOT NULL DEFAULT 'active'
    CHECK (status IN ('active', 'disabled', 'deleted')),

  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Required indexes:

```sql
CREATE UNIQUE INDEX users_email_unique_idx ON users (LOWER(email));
CREATE INDEX users_active_partnership_id_idx ON users (active_partnership_id);
```

---

### email_verification_tokens

```sql
CREATE TABLE email_verification_tokens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

  token_hash TEXT NOT NULL UNIQUE,

  expires_at TIMESTAMPTZ NOT NULL,
  used_at TIMESTAMPTZ,
  revoked_at TIMESTAMPTZ,

  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

Required indexes:

```sql
CREATE INDEX email_verification_tokens_user_id_idx
ON email_verification_tokens (user_id);

CREATE INDEX email_verification_tokens_token_hash_idx
ON email_verification_tokens (token_hash);
```

---

### refresh_token_sessions

```sql
CREATE TABLE refresh_token_sessions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

  refresh_token_hash TEXT NOT NULL UNIQUE,

  device_id TEXT,
  device_name TEXT,
  platform TEXT,
  user_agent TEXT,
  ip_address TEXT,

  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ,
  replaced_by_session_id UUID,

  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_used_at TIMESTAMPTZ
);
```

Required indexes:

```sql
CREATE INDEX refresh_token_sessions_user_id_idx
ON refresh_token_sessions (user_id);

CREATE INDEX refresh_token_sessions_refresh_token_hash_idx
ON refresh_token_sessions (refresh_token_hash);

CREATE INDEX refresh_token_sessions_expires_at_idx
ON refresh_token_sessions (expires_at);
```

---

### password_reset_tokens

Implement later if password reset is required.

```sql
CREATE TABLE password_reset_tokens (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

  token_hash TEXT NOT NULL UNIQUE,

  expires_at TIMESTAMPTZ NOT NULL,
  used_at TIMESTAMPTZ,
  revoked_at TIMESTAMPTZ,

  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 14. Pydantic Schemas

Create explicit request and response schemas.

Do not reuse database models as API schemas.

Recommended schemas:

```txt
SignupRequest
LoginRequest
VerifyEmailRequest
ResendVerificationEmailRequest
RefreshTokenRequest
LogoutRequest

AuthUserResponse
AuthTokenResponse
CurrentUserResponse
```

Example:

```python
class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=80)
```

Example:

```python
class AuthUserResponse(BaseModel):
    id: UUID
    email: EmailStr
    display_name: str | None
    avatar_url: str | None
    email_verified: bool
    active_partnership_id: UUID | None
```

---

## 15. Password Policy

Minimum password requirements:

```txt
minimum length: 8
maximum length: 128
must include at least one letter
must include at least one number
```

Recommended stronger policy:

```txt
minimum length: 10
maximum length: 128
must include uppercase letter
must include lowercase letter
must include number
must include special character
```

For MVP, use the minimum policy first.

Do not log raw passwords.

Do not return password validation internals in excessive detail.

---

## 16. Password Hashing

Use Argon2 if available.

Acceptable libraries:

```txt
pwdlib
argon2-cffi
passlib with bcrypt
```

Preferred:

```txt
Argon2id
```

Rules:

- never store plaintext passwords
- never encrypt passwords
- always hash passwords using a password hashing algorithm
- use constant-time verification from the library
- keep password hashing inside `security.py`

Example responsibilities for `security.py`:

```txt
hash_password(password)
verify_password(password, password_hash)
create_access_token(subject, claims)
decode_access_token(token)
generate_secure_token()
hash_token(token)
```

---

## 17. JWT Access Token Rules

Access token should be a JWT.

Required claims:

```json
{
  "sub": "user_uuid",
  "type": "access",
  "iat": 1780000000,
  "exp": 1780000900
}
```

Optional claims:

```json
{
  "email_verified": true,
  "active_partnership_id": "uuid"
}
```

Rules:

- use HS256 or RS256
- keep JWT secret in environment variables
- do not hardcode secrets
- access token must expire
- reject tokens with wrong `type`
- reject expired tokens
- derive authenticated user from token subject
- still verify user exists and is active when loading protected user

Recommended environment variables:

```env
JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30
```

---

## 18. Refresh Token Rules

Refresh tokens should be opaque random strings.

Example:

```txt
64+ characters of secure random entropy
```

Rules:

- do not use JWT as refresh token
- store only hashed refresh token in DB
- rotate refresh token on refresh
- revoke old token after use
- detect reuse where possible
- expose logout endpoint to revoke token
- optionally allow user to revoke all sessions

---

## 19. Auth Dependencies

Create dependencies in:

```txt
features/auth/dependencies.py
```

Required dependencies:

```txt
get_current_user
require_authenticated_user
require_verified_user
```

Behavior:

### get_current_user

- extract Bearer token
- decode and validate access token
- load user from DB
- reject if user is disabled or deleted
- return user object

### require_authenticated_user

- same as `get_current_user`
- used by any logged-in endpoint

### require_verified_user

- requires authenticated user
- rejects user if `email_verified = false`
- use for partnership, pairing, wallpaper, assets, and collaboration endpoints

Unverified users may access:

```txt
GET /api/v1/auth/me
POST /api/v1/auth/resend-verification-email
POST /api/v1/auth/verify-email
POST /api/v1/auth/logout
```

Unverified users must not access:

```txt
POST /api/v1/pairing-codes
POST /api/v1/pairing-codes/join
POST /api/v1/wallpapers
POST /api/v1/assets/upload-url
Socket.IO partnership rooms
```

---

## 20. Socket.IO Authentication

Socket.IO connections must authenticate using the access token.

Client handshake example:

```json
{
  "auth": {
    "accessToken": "jwt_access_token"
  }
}
```

Server-side rules:

- validate access token during connection
- reject invalid or expired token
- load user
- reject disabled/deleted users
- require verified email before joining partnership rooms
- verify partnership membership before joining room
- never trust `userId` sent from client socket events

Socket context should store:

```txt
user_id
email
email_verified
active_partnership_id
```

---

## 21. Auth Error Codes

Use consistent error codes.

```txt
EMAIL_ALREADY_EXISTS
INVALID_CREDENTIALS
EMAIL_NOT_VERIFIED
INVALID_OR_EXPIRED_TOKEN
TOKEN_REVOKED
UNAUTHORIZED
FORBIDDEN
USER_DISABLED
VALIDATION_ERROR
RATE_LIMITED
```

Do not leak sensitive details.

Bad:

```json
{
  "message": "User exists but password is wrong."
}
```

Good:

```json
{
  "message": "Invalid email or password."
}
```

---

## 22. HTTP Status Codes

Use predictable HTTP statuses:

| Case | Status |
|---|---:|
| Signup success | 201 |
| Login success | 200 |
| Logout success | 200 |
| Refresh success | 200 |
| Verify email success | 200 |
| Validation error | 422 |
| Invalid credentials | 401 |
| Missing/invalid token | 401 |
| Email not verified | 403 |
| Disabled user | 403 |
| Duplicate email | 409 |
| Rate limited | 429 |
| Server error | 500 |

---

## 23. Rate Limiting

Add rate limiting for auth-sensitive endpoints.

Recommended limits:

```txt
POST /auth/login: 5 attempts per minute per IP/email
POST /auth/signup: 5 attempts per hour per IP
POST /auth/resend-verification-email: 3 attempts per hour per email
POST /auth/forgot-password: 3 attempts per hour per email
POST /auth/refresh: reasonable per-session limit
```

Use Redis for production rate limiting.

Do not rely only on in-memory limits if multiple backend instances are used.

---

## 24. Email Sending

Use an email provider abstraction.

Do not call provider SDK directly inside controller.

Recommended structure:

```txt
app/
  core/
    email/
      service.py
      templates/
        verify_email.html
        reset_password.html
```

Email service should expose:

```txt
send_verification_email(email, token)
send_password_reset_email(email, token)
```

Email verification link format:

```txt
APP_FRONTEND_URL/verify-email?token=<token>
```

Environment variables:

```env
APP_FRONTEND_URL=
EMAIL_FROM=
EMAIL_PROVIDER=
SMTP_HOST=
SMTP_PORT=
SMTP_USERNAME=
SMTP_PASSWORD=
```

For local development:

- log the verification URL
- or use a local email testing tool
- never disable the verification flow entirely

---

## 25. Environment Variables

Required:

```env
DATABASE_URL=
JWT_SECRET_KEY=
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30
EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS=24
APP_FRONTEND_URL=
EMAIL_FROM=
```

Optional:

```env
REDIS_URL=
SMTP_HOST=
SMTP_PORT=
SMTP_USERNAME=
SMTP_PASSWORD=
AUTH_RATE_LIMIT_ENABLED=true
```

Do not commit `.env` files.

Provide `.env.example`.

---

## 26. Migrations

Use Alembic migrations for auth tables.

Rules:

- every model change must have a migration
- do not rely on `create_all()` in production
- use indexes for email and token lookups
- use constraints for statuses
- use UUID columns consistently

Expected migrations:

```txt
create_users_table
create_email_verification_tokens_table
create_refresh_token_sessions_table
create_password_reset_tokens_table
```

---

## 27. Protected Feature Rules for This App

This app uses one-to-one partnerships.

Auth must support these product rules:

```txt
Only verified users can create pairing codes.
Only verified users can join pairing codes.
Only verified users can access wallpaper features.
Only verified users can upload assets.
Only verified users can join collaboration sockets.
Each user can have only one active partnership.
```

Do not allow an unverified user to create a pairing code.

Do not allow an unverified user to join a pairing code.

---

## 28. Recommended Auth Implementation Order

Implement auth in this order:

```txt
1. Create auth feature folder
2. Create user model
3. Create password hashing utilities
4. Create signup endpoint
5. Create email verification token model
6. Add verification email generation
7. Create verify-email endpoint
8. Create login endpoint
9. Create JWT access token utility
10. Create refresh token session model
11. Create refresh endpoint with rotation
12. Create logout endpoint
13. Create get_current_user dependency
14. Create require_verified_user dependency
15. Protect pairing/wallpaper routes
16. Add rate limiting
17. Add tests
```

---

## 29. Testing Requirements

Write tests for:

```txt
signup success
signup duplicate email
signup invalid password
login success
login wrong password
login unknown email
verify email success
verify email expired token
verify email used token
resend verification email generic response
refresh token success
refresh token rotation
refresh token reuse rejected
logout success
me with valid token
me with invalid token
verified-only dependency rejects unverified user
```

Use factories for users and tokens.

Do not use production email sending in tests.

Mock email service.

---

## 30. Security Checklist

Before considering auth complete, verify:

```txt
Passwords are hashed.
Raw passwords are never logged.
JWT secret is not hardcoded.
Access tokens expire.
Refresh tokens are opaque random strings.
Refresh tokens are stored only as hashes.
Refresh tokens rotate.
Email verification tokens are stored only as hashes.
Verification tokens expire.
Verification tokens are single-use.
Duplicate email registration is handled.
Login errors do not reveal account existence.
Unverified users cannot create or join partnerships.
Socket.IO validates access token.
Protected endpoints use dependencies.
Rate limiting exists on sensitive routes.
Auth tests cover success and failure cases.
```

---

## 31. Code Style Rules

Follow the backend architecture file.

Additional auth-specific rules:

- keep security utilities isolated in `security.py`
- keep token creation out of controllers
- keep email sending out of controllers
- keep database queries inside repositories
- keep business logic inside services
- use typed functions
- use async database calls if the backend is async
- use explicit transactions for signup, verification, and refresh rotation
- use clear exception classes for expected auth errors
- never catch broad exceptions silently

---

## 32. Definition of Done

The auth feature is complete when:

```txt
Users can sign up.
Users receive or can request verification emails.
Users can verify their email.
Users can log in.
Users receive access and refresh tokens.
Users can refresh tokens.
Users can log out.
Protected routes reject unauthenticated users.
Verified-only routes reject unverified users.
Refresh tokens are stored securely.
The response pattern is consistent.
Tests cover critical auth flows.
Alembic migrations exist.
Environment variables are documented.
```
