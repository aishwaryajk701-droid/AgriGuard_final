# Codebase Conventions and Quality Standards

## Backend (Python / FastAPI)
- **Framework**: FastAPI with standard directory structuring (`app/routers`, `app/models`, `app/schemas`, `app/services`).
- **Data Validation & Serialization**: Pydantic v2 used via `schemas` to validate incoming requests and serialize responses.
- **ORM & Database**: SQLAlchemy 2.x is used. Tables are created directly via `Base.metadata.create_all(bind=engine)` at startup (seen in `main.py`).
- **Dependency Injection**: Extensively uses FastAPI's `Depends` for database sessions (`get_db`) and authentication (`get_current_user`).
- **Authentication**: JWT-based Bearer tokens. Has role-based access control checking (e.g., `"admin"` vs `"user"`).
- **Error Handling**: Uses `fastapi.HTTPException` with explicit HTTP status codes (e.g., `status.HTTP_400_BAD_REQUEST`).
- **Code Style**: Standard Python formatting, but no strict linter or formatter (e.g., `black`, `flake8`) is enforced in `requirements.txt`.
- **Typing**: Uses Python type hints (e.g., `List`, `Optional`) mostly on endpoint signatures and Pydantic models.

## Frontend (React / Vite)
- **Framework**: React 18 using Vite for the build system.
- **Language**: JavaScript (JSX). Although `@types` (like `@types/react`) exist in `devDependencies`, the codebase primarily uses `.jsx` files (e.g., `App.jsx`, `main.jsx`), indicating it is not a strict TypeScript project.
- **Styling**: TailwindCSS via PostCSS.
- **Structure**: Separated into functional modules: `components`, `context`, `data`, `services`, `utils`.
- **Dependencies**: Uses `leaflet` for mapping and `lucide-react` for icons.

## General Quality Observations
- **Modularity**: High. The backend relies on clean separation of concerns (Routers -> Services -> Models). The frontend follows standard React patterns.
- **Linting & Formatting**: Lacking automated enforcement. There are no Git hooks (Husky) or linting CI steps visible in the current configuration.
