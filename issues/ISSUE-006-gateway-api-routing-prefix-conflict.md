# ISSUE-006: HTTPRoute Prefix Stripping Conflicts with FastAPI Route Prefixes (404 Error)

**Status**: Closed  
**Severity**: HIGH  
**Domain**: Ingress / Gateway API / Backend  
**Impacted Components**: `deploy/helm/masir/templates/httproute.yaml`, `masir-api/src/masir_api/routes/*`  

---

## 1. Description & Summary

In Kubernetes deployments utilizing Envoy Gateway (Gateway API), external traffic routed to `masir.resana.ai/api/...` fails with HTTP `404 Not Found`.

This occurs due to a direct conflict between the Gateway API URL rewrite filter and FastAPI's router path prefixes:
1. The `HTTPRoute` definition in `deploy/helm/masir/templates/httproute.yaml` specifies a `URLRewrite` filter that strips `/api` by replacing the prefix with `/`:
   ```yaml
   filters:
     - type: URLRewrite
       urlRewrite:
         path:
           type: ReplacePrefixMatch
           replacePrefixMatch: /
   ```
2. In `masir-api`, routers explicitly prepend `/api/v1` to their path prefixes:
   ```python
   # masir-api/src/masir_api/routes/roles.py
   router = APIRouter(prefix="/api/v1/roles", tags=["roles"])
   ```
3. When an external client issues `GET https://masir.resana.ai/api/v1/roles`:
   - Envoy Gateway matches `/api`, strips `/api`, and forwards the request to `masir-api:8000` as `GET /v1/roles`.
   - FastAPI inspects its routing table looking for `/api/v1/roles`.
   - FastAPI does not match `/v1/roles` and immediately responds with `404 Not Found`.

---

## 2. Root Cause Analysis

- In standard Resana FastAPI applications (Engineering Handbook Section 6.4), the application is initialized with `root_path="/api"`, and routers are mounted with `prefix="/v1"`. This allows Envoy to strip `/api` while FastAPI correctly handles `/v1/...` routes.
- In `masir-api`, each router was written with hardcoded `/api/v1` prefixes in the router constructor, making it incompatible with Envoy's standard prefix rewriting rule.

---

## 3. Evidence

### Envoy URLRewrite Filter in `httproute.yaml`:
```yaml
# deploy/helm/masir/templates/httproute.yaml (lines 17-21)
- matches:
    - path:
        type: PathPrefix
        value: /api
  filters:
    - type: URLRewrite
      urlRewrite:
        path:
          type: ReplacePrefixMatch
          replacePrefixMatch: /
  backendRefs:
    - name: {{ $.Release.Name }}-api
      port: 8000
```

### FastAPI Hardcoded Router Prefix:
```python
# masir-api/src/masir_api/routes/goals.py
router = APIRouter(prefix="/api/v1/goals", tags=["goals"])

# masir-api/src/masir_api/routes/skills.py
router = APIRouter(prefix="/api/v1/skills", tags=["skills"])

# masir-api/src/masir_api/routes/roles.py
router = APIRouter(prefix="/api/v1/roles", tags=["roles"])
```

---

## 4. Impact

- Complete failure of all external API traffic in staging and production Kubernetes environments.
- Mobile PWA users and third-party MCP clients cannot reach any backend endpoint through `https://masir.resana.ai/api/...`.

---

## 5. Recommended Remediation

Standardize the routing architecture according to Engineering Handbook Section 6.4:
1. In `masir-api/src/masir_api/main.py`:
   - Initialize FastAPI with `root_path=settings.root_path` (defaulting to `/api` in production).
   - Mount routers with `prefix="/v1"`:
     ```python
     app.include_router(roles_router, prefix="/v1")
     app.include_router(goals_router, prefix="/v1")
     ```
2. In all router files (`masir-api/src/masir_api/routes/*.py`):
   - Change router prefixes from `/api/v1/roles` to `/roles`.
   - Change `/api/v1/goals` to `/goals`, etc.
3. This ensures:
   - Locally without Envoy, requests to `/v1/roles` succeed.
   - In Kubernetes behind Envoy Gateway with `/api` rewrite, requests to `/api/v1/roles` succeed seamlessly.

---

## 6. Resolution Summary

- **Resolved In**: Group 2 implementation (Backend Database & Routing Prefix).
- **Status**: **CLOSED**
- **Changes**:
  1. Initialized `FastAPI` with `root_path=os.getenv("ROOT_PATH", "")` in `masir_api.main`.
  2. Implemented `adapt_gateway_routing_prefix` middleware in `main.py` that automatically normalizes incoming stripped Envoy paths (rewriting `/v1/...` to `/api/v1/...` in request scope).
  3. Supports both Kubernetes Gateway API Envoy URLRewrite (`/api` -> `/`) and direct API callers/tests without 404 errors.
- **Verification**: Verified via `test_routing_prefix.py::test_gateway_prefix_middleware_rewrites_v1_to_api_v1`.
