# ISSUE-005: Frontend Decoupled from Backend API with Hard-Coded In-Memory Data

**Status**: Closed  
**Severity**: MEDIUM  
**Domain**: Frontend / API Integration  
**Impacted Components**: `masir-web/src/app/*`, `masir-web/src/lib/api`  
**Resolution**: Added `openapi-fetch` and `openapi-typescript` packages, generated full `schema.d.ts` from FastAPI OpenAPI spec, implemented typed `apiClient` with role/goal/plan helpers in `masir-web/src/lib/api/client.ts`, wired `RolesDirectoryPage` to fetch live roles with fallback, added `api:types` script in `package.json`, and added unit tests in `tests/unit/api-client.test.ts`.  

---

## 1. Description & Summary

Per the **Resana Engineering Handbook** (Section 7.1 and Section 7.7):
> *"Typed from backend to UI: the API client is generated from the same FastAPI OpenAPI using openapi-fetch and openapi-typescript."*

Inspection of `masir-web` reveals that almost all pages currently render static, hardcoded in-memory state rather than calling the live `masir-api` endpoints:
- In `masir-web/src/app/roles/page.tsx`: Roles are rendered from a static constant array `ROLES_CATALOG = [...]` containing only 3 dummy roles, rather than calling `GET /api/v1/roles`.
- In `masir-web/src/app/app/goals/[id]/page.tsx`: State is initialized with a static mock `goal` object (`id: 'goal-1'`), rather than fetching real user goals from `GET /api/v1/goals/{id}`.
- In `masir-web/src/app/app/week/page.tsx`: Weekly schedules and milestones are hardcoded rather than fetched from `GET /api/v1/weekly-plans`.
- There is no typed API client (`src/lib/api/client.ts`) or generated OpenAPI schema (`schema.d.ts`).

---

## 2. Root Cause Analysis

- The frontend pages were developed as isolated UI prototypes to validate layouts and typography (Cube and IRANYekan fonts) and were never hooked up to the backend FastAPI endpoints before branch integration.
- The npm workspace lacks the code generation script (`api:types`) to generate TypeScript types from the FastAPI `openapi.json`.

---

## 3. Evidence from `masir-web`

### Hardcoded Catalog in `masir-web/src/app/roles/page.tsx`:
```tsx
const ROLES_CATALOG: PublicRoleItem[] = [
  {
    id: 'r-1',
    slug: 'frontend-developer',
    titleFa: 'توسعه‌دهنده فرانت‌اند (React / Next.js)',
    ...
  },
  // Only 3 static mock roles present
];
```

### Static State in `masir-web/src/app/app/goals/[id]/page.tsx`:
```tsx
const [goal, setGoal] = useState({
  id: goalId,
  roleTitleFa: 'توسعه‌دهنده فرانت‌اند (React / Next.js)',
  weeklyHours: 12,
  hoursInvested: 42.5,
  ...
});
```

---

## 4. Impact

1. **User Experience Disconnect**: Real data saved via the API (or seeded via `masir_api.scripts.seed_roles`) is invisible to users browsing `masir-web`.
2. **Untested Integration Layer**: E2E tests cannot validate real data persistence across goal creation, milestone progress updates, and readiness score recalculations.

---

## 5. Recommended Remediation

1. **Implement Typed Client**:
   - Create `masir-web/src/lib/api/client.ts` using `openapi-fetch` per Handbook Section 7.7.
2. **Add Code Generation Script**:
   - Add `"api:types": "openapi-typescript http://localhost:8000/openapi.json -o src/lib/api/schema.d.ts"` to `masir-web/package.json`.
3. **Refactor App Router Pages**:
   - Convert public pages (`/roles`, `/roles/[slug]`) to Server Components utilizing `openapi-fetch` to query `API_INTERNAL_URL` with ISR / cache tagging.
   - Refactor client pages in `/app` to use TanStack React Query hooks against `/api/v1/...`.
