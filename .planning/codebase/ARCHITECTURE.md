# Architecture Overview: AgriGuard

## System Architecture
AgriGuard follows a classic client-server architecture with a monolithic backend and a single-page application frontend.

### Backend (Python / FastAPI)
- **Framework**: FastAPI is used for building high-performance asynchronous APIs.
- **Database**: SQLite, accessed via SQLAlchemy ORM (`database.py`, `models/`).
- **Structure**: 
  - Domain-driven routers design (`app.routers`): APIs separated logically into `auth`, `fields`, `satellite`, `soil_analysis`, `crop_engine`, `seed_ai`, `history`, `dashboard`, `images`, `disaster`, and `government`.
  - Services (`app.services`): Encapsulate business logic and interactions with external tools or libraries (e.g., OpenCV, STAC, ISRIC SoilGrids).
- **Storage**: Local filesystem for handling uploads (images, seed samples, satellite images, soil data) mounted as static files in FastAPI.

### Frontend (React / Vite)
- **Framework**: React 18, utilizing Vite for fast builds and hot-module reloading.
- **Styling**: Tailwind CSS for utility-first styling.
- **Mapping**: Leaflet (`leaflet`) integration for displaying geographical data, likely tied to satellite/field data from the backend.
- **Icons**: `lucide-react` for a consistent UI iconography.
- **Architecture**:
  - `components`: Reusable UI components.
  - `context`: React Context for state management.
  - `services`: API client integrations to communicate with the FastAPI backend.
  - `utils`: Utility functions and helpers.

## Key Services / Sub-systems
- **Authentication**: Managing user identity and access (`auth` router).
- **Agricultural Intelligence**:
  - `seed_ai`: Uses OpenCV for computer vision analysis on seed samples.
  - `soil_analysis`: Integrates with ISRIC SoilGrids for soil quality metrics.
  - `satellite`: Uses Real STAC services for remote sensing.
  - `crop_engine` & `fields`: Managing crop growth cycles and farming fields.
  - `disaster` & `government`: Modules handling natural disaster alerts and government-related agricultural interactions.
