# Testing Strategy and Standards

## Backend Testing
- **Approach**: The backend does NOT use standard testing frameworks like `pytest` or `unittest`.
- **Custom E2E Suite**: Uses a custom script `test_e2e_workflows.py` that utilizes `fastapi.testclient.TestClient`.
- **Assertions**: Uses standard Python `assert` statements directly within functions to validate API behaviors.
- **Test Coverage**: The E2E script is comprehensive, covering 10 major workflow areas including:
  - System Health (`/api/health`)
  - Authentication (Registration, Strict Password Validation, Login)
  - Field Creation (Spatial JSON processing)
  - Satellite & Soil Analysis
  - Computer Vision Analysis for Seed Quality
  - Dashboard & History modules
  - Data Isolation (Multi-tenant data leak prevention)
- **Mocking**: No extensive mocking is observed in the E2E tests (real endpoints are hit, though some image bytes are generated on the fly for uploads using `Pillow`).
- **Other Scripts**: There are manual verification scripts like `test_detect.py` that use the `requests` library to test external services (e.g., Overpass API).

## Frontend Testing
- **Approach**: There are currently **no automated tests** implemented for the frontend.
- **Dependencies**: `package.json` does not include testing frameworks such as Jest, Vitest, React Testing Library, or Cypress.
- **Recommendation**: To improve quality, a testing framework like Vitest (compatible with the existing Vite build) and React Testing Library should be introduced to unit-test components and services.

## Quality Assurance Gaps
- Lack of standard CI/CD pipelines (no GitHub Actions or similar CI configs visible).
- Missing automated unit tests for core backend services and utility functions (tests are primarily E2E).
- Frontend requires a complete test setup from scratch.
