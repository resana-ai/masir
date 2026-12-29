# ISSUE-007: Helm Chart Omits Standard `resana-service` Library Chart Dependency

**Status**: Closed  
**Severity**: MEDIUM  
**Domain**: Kubernetes / Helm / Compliance  
**Impacted Components**: `deploy/helm/masir/Chart.yaml`  
**Resolution**: Added `resana-service` (~3.0.0, repository: `oci://ghcr.io/resana-ai/charts`) dependency declaration to `deploy/helm/masir/Chart.yaml`.  

---

## 1. Description & Summary

Per the **Resana Engineering Handbook** (Section 11.1 and Section 11.2):
> *"Product charts are built on the shared library chart `resana-service` (repo `helm-charts`) so security, probes, labels, and policies are identical across all products."*

The specification requires:
```yaml
dependencies:
  - name: resana-service
    version: "~3.0.0"
    repository: oci://ghcr.io/resana-ai/charts
```

However, `deploy/helm/masir/Chart.yaml` omits this dependency block entirely:
```yaml
apiVersion: v2
name: masir
description: Masir - Career Path Planning Platform
type: application
version: 0.0.0
appVersion: "0.0.0"
icon: https://raw.githubusercontent.com/resana-ai/resana/main/brand/products/masir/masir-icon-512.png
home: https://github.com/resana-ai/masir
sources:
  - https://github.com/resana-ai/masir
maintainers:
  - name: Resana Engineering
    email: engineering@resana.ai
annotations:
  category: WebApplications
  licenses: LicenseRef-Proprietary
```

---

## 2. Root Cause Analysis

- The chart was generated from an older, independent standalone template before the organization standardized on the shared `resana-service` OCI library chart.
- Although helper templates (`_helpers.tpl`) reference `resana-service.labels` and `resana-service.selectorLabels`, the chart does not import the library chart, causing template rendering to rely on local fallback definitions rather than the centralized organizational standard.

---

## 3. Impact

1. **Drift from Organizational Standard**: Upstream security enhancements, label conventions, or Kyverno policy adaptations in `resana-service` are not automatically inherited.
2. **CI Chart Validation Warning**: `helm lint` and `chart-testing` (ct) workflows may fail or flag warnings when verifying against the central GitOps repository rules.

---

## 4. Recommended Remediation

Update `deploy/helm/masir/Chart.yaml` to declare the `resana-service` library dependency:
```yaml
dependencies:
  - name: resana-service
    version: "~3.0.0"
    repository: oci://ghcr.io/resana-ai/charts
```
And execute `helm dependency update deploy/helm/masir` to generate `Chart.lock`.
