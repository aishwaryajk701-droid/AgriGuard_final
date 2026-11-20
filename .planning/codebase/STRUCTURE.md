# Codebase Structure: AgriGuard

The repository is divided into two primary directories: `backend` and `frontend`.

## Root Structure
- `backend/`: Python/FastAPI backend application.
- `frontend/`: React/Vite frontend application.
- `run_backend.bat`, `run_frontend.bat`, `start_agriguard.bat`: Scripts to easily spin up the application on Windows.
- `.planning/`: Planning and documentation directory.

## Backend Structure (`backend/`)
- **`app/`**: Core application logic.
  - `main.py`: Entry point for the FastAPI application, mounts routers, static files, and middleware.
  - `config.py`: Application configuration settings (environment variables).
  - `database.py`: SQLAlchemy database setup and connections.
  - **`models/`**: SQLAlchemy database models representing tables.
  - **`schemas/`**: Pydantic models for data validation and API request/response structures.
  - **`routers/`**: FastAPI route definitions, organized by domain (`auth`, `fields`, `satellite`, etc.).
  - **`services/`**: Business logic, database interactions, and external integrations.
- **`uploads/`**: Directory for user-uploaded media and data (categorized into `satellite`, `seeds`, `soil`, etc.).
- `agriguard.db`: SQLite database file.
- `requirements.txt`: Python dependencies.
- `test_*.py`: Test scripts for various modules.

## Frontend Structure (`frontend/`)
- **`src/`**: Source code for the React application.
  - **`components/`**: Reusable React UI components (e.g., buttons, forms, specific features).
  - **`context/`**: React context providers for global state management.
  - **`data/`**: Static JSON data or mock data.
  - **`services/`**: Functions for making HTTP requests to the backend API.
  - **`utils/`**: Helper functions and general utilities.
  - `App.jsx`: Main application component, handling top-level routing or layout.
  - `main.jsx`: Entry point for rendering the React application to the DOM.
  - `index.css`: Global styles including Tailwind directives.
- `index.html`: Base HTML template.
- `package.json` & `package-lock.json`: Node dependencies and scripts.
- `vite.config.js`: Configuration for the Vite bundler.
- `tailwind.config.js` & `postcss.config.js`: CSS processing and styling framework configuration.
