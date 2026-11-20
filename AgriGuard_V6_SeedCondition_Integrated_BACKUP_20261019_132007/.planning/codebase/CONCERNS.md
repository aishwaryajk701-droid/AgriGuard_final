# Codebase Concerns and Technical Debt

This document outlines key concerns, security vulnerabilities, and technical debt found in the AgriGuard codebase.

## Security Vulnerabilities
1. **Hardcoded Secrets**: The fallback for `SECRET_KEY` in `backend/app/config.py` is hardcoded to a default value (`agriguard_super_secure_jwt_secret_key_production_2026_salt`). If the environment variable is missing, the application defaults to an insecure, known key in production.
2. **CORS Configuration**: In `backend/app/main.py`, the CORS configuration is completely open (`allow_origins=["*"]`), which leaves the API vulnerable to Cross-Origin Resource Sharing attacks.
3. **Denial of Service (DoS) in File Uploads**: In `backend/app/services/storage_service.py`, the entire uploaded file is read into memory (`contents = file.file.read()`) *before* its size is validated against `MAX_UPLOAD_SIZE_MB`. An attacker could upload an extremely large file, causing memory exhaustion and crashing the server.
4. **Token Storage**: The frontend stores JWT access tokens in `localStorage` (`frontend/src/context/AuthContext.jsx`). This exposes the tokens to Cross-Site Scripting (XSS) attacks. Using `HttpOnly` cookies would be much safer.

## Scalability and Architecture
1. **In-Memory Cache**: The Aadhaar OTP mechanism in `backend/app/routers/auth.py` uses an in-memory dictionary (`AADHAAR_OTP_CACHE = {}`). This introduces state to the backend, which will block multi-instance horizontal scaling and cause data loss during restarts.
2. **Database Choice**: The system defaults to SQLite (`agriguard.db`) in `backend/app/config.py` and `backend/.env.example`. While fine for development, it will struggle with concurrent writes and high loads in production.

## Code Quality
1. **Error Handling & Statefulness**: There are a few caught-and-ignored exceptions in the file reading/validation logic that could make debugging harder.
2. **Hardcoded Roles & Fallbacks**: Logic around roles and authentication occasionally relies on hardcoded string fallbacks which can lead to maintainability issues in the future.
