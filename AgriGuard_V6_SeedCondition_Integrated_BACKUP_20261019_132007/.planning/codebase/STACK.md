# Technology Stack

This document outlines the core technology stack used in the AgriGuard project.

## Frontend
*   **Framework/Library:** React (`react`, `react-dom`)
*   **Build Tool:** Vite
*   **Styling:** Tailwind CSS (`tailwindcss`, `postcss`, `autoprefixer`)
*   **Icons:** Lucide React (`lucide-react`)
*   **Mapping:** Leaflet (`leaflet`)

## Backend
*   **Framework:** FastAPI (`fastapi`, `uvicorn`)
*   **Data Validation:** Pydantic (`pydantic`, `pydantic-settings`)
*   **Database:** SQLite (default `agriguard.db`), managed via SQLAlchemy ORM
*   **Authentication:** JWT-based (`python-jose[cryptography]`, `passlib[bcrypt]`, `bcrypt`)
*   **Image Processing & ML:** NumPy (`numpy`), OpenCV (`opencv-python-headless`), Pillow (`pillow`)
*   **HTTP Clients:** Requests (`requests`), HTTPX (`httpx`)
*   **File Uploads:** `python-multipart`, `aiofiles`

## Tooling
*   **Package Management:** `npm` (Frontend), `pip` / `requirements.txt` (Backend)
*   **Environment Management:** `python-dotenv`
