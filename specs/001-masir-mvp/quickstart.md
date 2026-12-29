# Quickstart Validation Guide: Masir MVP

**Generated**: 2026-10-05 | **Feature**: Masir MVP - Career Path Planning Platform

## Overview

This guide provides runnable validation scenarios to verify that Masir MVP works end-to-end across all core user journeys. Each scenario includes prerequisites, setup commands, test procedures, and expected outcomes.

## Prerequisites

### Development Environment
```bash
# Required tools
- Docker 24+ with Compose V2
- Node.js 20+ with npm/yarn
- Python 3.14+ with uv
- PostgreSQL 18 client tools
- Kubernetes 1.37+ cluster (for deployment validation)

# Environment variables
export RESANA_PLATFORM_URL="https://staging-core.resana.ai"
export RESANA_CLIENT_ID="masir-staging"
export RESANA_CLIENT_SECRET="<from-vault>"
export DATABASE_URL="postgresql://masir:password@localhost:5432/masir_test"
export VALKEY_URL="redis://localhost:6379/1"
export KAFKA_BROKERS="localhost:9092"
```

### Test Data Setup
```bash
# Initialize test database with sample data
cd masir-api
uv run alembic upgrade head
uv run python scripts/seed_test_data.py

# Sample data includes:
# - 30 role templates (tech, design, marketing, finance)
# - 3,000+ learning resources with accessibility labels
# - Market demand snapshots (last 180 days)
# - Skill taxonomy (ESCO/ISCO mapped)
```

## Validation Scenarios

### Scenario 1: Role Discovery & Market Analysis

**Objective**: Verify role search, market data aggregation, and skill gap calculation

**Steps**:
1. **Start services**:
   ```bash
   docker compose up -d postgres valkey kafka
   cd masir-api && uv run uvicorn masir_api.main:app --reload &
   cd masir-web && npm run dev &
   ```

2. **Test role search (public endpoint)**:
   ```bash
   curl -X GET "http://localhost:3000/api/v1/roles?q=تحلیل%20داده&level=junior" \
     -H "Accept: application/json" | jq '.roles[0]'
   ```
   
   **Expected**: Returns role with `title_fa` containing "تحلیل‌گر داده", `level: "junior"`

3. **Test market data aggregation**:
   ```bash
   # Get market data for Data Analyst role
   ROLE_ID=$(curl -s "http://localhost:3000/api/v1/roles?q=data%20analyst" | jq -r '.roles[0].id')
   curl -X GET "http://localhost:3000/api/v1/roles/${ROLE_ID}/market" \
     -H "Authorization: Bearer ${TEST_TOKEN}" | jq '.skill_demands[0:3]'
   ```
   
   **Expected**: 
   - Returns skill demands with `sample_size >= 30` or `insufficient_data: true`
   - Each skill has `demand_percentage`, `observation_window`, `data_source`
   - SQL appears in top 3 skills with >70% demand

4. **Verify Persian/English normalization**:
   ```bash
   # Test Finglish search
   curl -s "http://localhost:3000/api/v1/roles?q=data%20analayzer" | jq '.roles | length'
   ```
   
   **Expected**: Returns similar results to "data analyst" (fuzzy matching works)

### Scenario 2: Complete User Journey (Goal to Roadmap)

**Objective**: Test full user workflow from goal creation to weekly planning

**Steps**:

1. **Create user account** (via Resana OAuth):
   ```bash
   # Simulate OAuth flow
   curl -X POST "http://localhost:3000/api/v1/auth/resana/callback" \
     -H "Content-Type: application/json" \
     -d '{
       "code": "test_auth_code",
       "state": "csrf_token_here"
     }'
   export USER_TOKEN="<received_token>"
   ```

2. **Assess current skills**:
   ```bash
   curl -X POST "http://localhost:3000/api/v1/me/skills" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{
       "skills": [
         {"skill_name": "Excel", "level": 3, "source": "manual"},
         {"skill_name": "SQL", "level": 1, "source": "manual"},
         {"skill_name": "آمار", "level": 2, "source": "manual"}
       ]
     }'
   ```

3. **Create career goal**:
   ```bash
   GOAL_RESPONSE=$(curl -X POST "http://localhost:3000/api/v1/goals" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{
       "role_id": "'${ROLE_ID}'",
       "weekly_hours": 7,
       "target_readiness": 0.72,
       "start_date": "2026-10-12"
     }')
   export GOAL_ID=$(echo $GOAL_RESPONSE | jq -r '.id')
   ```

4. **Generate roadmap**:
   ```bash
   ROADMAP_JOB=$(curl -X POST "http://localhost:3000/api/v1/roadmaps" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{
       "goal_id": "'${GOAL_ID}'",
       "preferences": {
         "persian_first": true,
         "free_only": false,
         "format_preference": ["video", "interactive"]
       }
     }')
   export JOB_ID=$(echo $ROADMAP_JOB | jq -r '.job_id')
   ```

5. **Wait for roadmap completion**:
   ```bash
   # Poll job status (should complete in <30 seconds)
   while true; do
     STATUS=$(curl -s "http://localhost:3000/api/v1/jobs/${JOB_ID}" \
       -H "Authorization: Bearer ${USER_TOKEN}" | jq -r '.status')
     if [[ "$STATUS" == "completed" ]]; then break; fi
     echo "Roadmap generation: $STATUS"
     sleep 2
   done
   ```

6. **Verify roadmap structure**:
   ```bash
   ROADMAP_ID=$(curl -s "http://localhost:3000/api/v1/goals/${GOAL_ID}" \
     -H "Authorization: Bearer ${USER_TOKEN}" | jq -r '.active_roadmap_id')
   
   curl -X GET "http://localhost:3000/api/v1/roadmaps/${ROADMAP_ID}" \
     -H "Authorization: Bearer ${USER_TOKEN}" | jq '{
       estimated_weeks_min,
       estimated_weeks_max,
       milestones: .milestones | length,
       first_milestone: .milestones[0] | {title_fa, estimated_hours}
     }'
   ```
   
   **Expected**:
   - `estimated_weeks_min/max` in reasonable range (10-50 weeks for 7h/week)
   - At least 3 milestones with prerequisite ordering
   - First milestone targets biggest skill gap (likely SQL)

### Scenario 3: Weekly Planning & Jalali Calendar

**Objective**: Verify Jalali calendar integration and weekly task generation

**Steps**:

1. **Get current Jalali week**:
   ```bash
   # Convert current date to Jalali week
   CURRENT_WEEK=$(curl -s "http://localhost:3000/api/v1/calendar/current-week" \
     -H "Authorization: Bearer ${USER_TOKEN}" | jq -r '.jalali_week')
   echo "Current Jalali week: $CURRENT_WEEK"  # Format: "1405-W28"
   ```

2. **Generate weekly plan**:
   ```bash
   WEEK_YEAR=$(echo $CURRENT_WEEK | cut -d'-' -f1)
   WEEK_NUM=$(echo $CURRENT_WEEK | cut -d'W' -f2)
   
   curl -X GET "http://localhost:3000/api/v1/weekly-plans/${WEEK_YEAR}/${WEEK_NUM}" \
     -H "Authorization: Bearer ${USER_TOKEN}" | jq '{
       week_year,
       week_number,
       tasks: .tasks | length,
       total_hours: [.tasks[].estimated_hours] | add
     }'
   ```
   
   **Expected**:
   - Tasks total approximately user's weekly_hours (7)
   - 3-6 tasks with varied estimated_hours
   - Tasks reference milestones and resources from roadmap

3. **Test task completion**:
   ```bash
   TASK_ID=$(curl -s "http://localhost:3000/api/v1/weekly-plans/${WEEK_YEAR}/${WEEK_NUM}" \
     -H "Authorization: Bearer ${USER_TOKEN}" | jq -r '.tasks[0].id')
   
   curl -X POST "http://localhost:3000/api/v1/weekly-plans/${WEEK_YEAR}/${WEEK_NUM}/tasks/${TASK_ID}/complete" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{"status": "completed"}'
   ```

4. **Test busy week marking**:
   ```bash
   # Mark next week as busy (exams)
   NEXT_WEEK_NUM=$((WEEK_NUM + 1))
   curl -X POST "http://localhost:3000/api/v1/weekly-plans/${WEEK_YEAR}/${NEXT_WEEK_NUM}/busy" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -H "Content-Type: application/json" \
     -d '{
       "capacity_percentage": 25,
       "reason": "exams"
     }' | jq '.roadmap_adjusted'
   ```
   
   **Expected**: `roadmap_adjusted: true` and updated completion estimates

### Scenario 4: MCP Server Integration

**Objective**: Validate MCP tools work correctly with external clients

**Steps**:

1. **Start MCP server**:
   ```bash
   cd masir-api
   uv run uvicorn masir_api.mcp:app --port 8001 &
   ```

2. **Test MCP tool discovery**:
   ```bash
   curl -X POST "http://localhost:8001/mcp" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -d '{
       "jsonrpc": "2.0",
       "method": "tools/list",
       "id": 1
     }' | jq '.result.tools | length'
   ```
   
   **Expected**: Returns exactly 5 tools as specified

3. **Test role search tool**:
   ```bash
   curl -X POST "http://localhost:8001/mcp" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -d '{
       "jsonrpc": "2.0",
       "method": "tools/call",
       "params": {
         "name": "search_roles",
         "arguments": {
           "query": "data scientist",
           "level": "junior",
           "limit": 3
         }
       },
       "id": 2
     }' | jq '.result.content[0].text' | head -10
   ```
   
   **Expected**: Formatted text response with role details, market data, skill requirements

4. **Test skill gap analysis**:
   ```bash
   curl -X POST "http://localhost:8001/mcp" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer ${USER_TOKEN}" \
     -d '{
       "jsonrpc": "2.0",
       "method": "tools/call",
       "params": {
         "name": "analyze_skill_gaps",
         "arguments": {
           "role_id": "'${ROLE_ID}'",
           "current_skills": [
             {"skill_name": "SQL", "level": 1},
             {"skill_name": "Excel", "level": 3},
             {"skill_name": "Python", "level": 0}
           ]
         }
       },
       "id": 3
     }' | jq '.result.content[0].text'
   ```
   
   **Expected**: Gap analysis with prioritized skills, market percentages, readiness estimate

### Scenario 5: PWA & Offline Functionality

**Objective**: Verify Progressive Web App works offline for weekly plans

**Steps**:

1. **Build and serve PWA**:
   ```bash
   cd masir-web
   npm run build
   npm run start &
   ```

2. **Test PWA manifest and service worker**:
   ```bash
   curl -s "http://localhost:3000/manifest.json" | jq '.name'
   curl -I "http://localhost:3000/sw.js" | grep "200 OK"
   ```

3. **Test offline caching** (requires browser automation):
   ```javascript
   // Use Playwright for offline testing
   const { chromium } = require('playwright');
   
   (async () => {
     const browser = await chromium.launch();
     const context = await browser.newContext();
     const page = await context.newPage();
     
     // Load app and authenticate
     await page.goto('http://localhost:3000/app');
     await page.fill('[data-testid="login"]', TEST_TOKEN);
     
     // Cache weekly plan
     await page.goto(`/app/week`);
     await page.waitForLoadState('networkidle');
     
     // Go offline and verify cached content
     await context.setOffline(true);
     await page.reload();
     
     const weekTasks = await page.locator('[data-testid="week-task"]').count();
     console.log(`Offline week tasks: ${weekTasks}`);
     // Expected: > 0 tasks visible offline
     
     await browser.close();
   })();
   ```

### Scenario 6: Multi-Theme & RTL Support

**Objective**: Validate theme switching and Persian RTL layout

**Steps**:

1. **Test theme switching**:
   ```bash
   # Test all three required themes
   for theme in day night dark-blue; do
     curl -s "http://localhost:3000/api/v1/me/preferences" \
       -X PUT \
       -H "Authorization: Bearer ${USER_TOKEN}" \
       -H "Content-Type: application/json" \
       -d '{"theme": "'$theme'"}' | jq '.theme'
   done
   ```

2. **Test RTL layout** (requires browser):
   ```javascript
   // Set Persian language
   await page.goto('http://localhost:3000/app/settings');
   await page.selectOption('[data-testid="language-select"]', 'fa');
   
   // Verify RTL layout
   const bodyDir = await page.getAttribute('body', 'dir');
   console.log(`Body direction: ${bodyDir}`); // Expected: "rtl"
   
   // Test mirrored icons and layout
   const sidebarPosition = await page.locator('[data-testid="sidebar"]').boundingBox();
   console.log(`Sidebar on right: ${sidebarPosition.x > window.innerWidth / 2}`); // Expected: true
   ```

## Expected Performance Metrics

### API Response Times
- Role search: < 100ms p95
- Market data: < 200ms p95 (with caching)
- Roadmap generation: < 30s p95
- Weekly plan: < 50ms p95

### Database Queries
- Role search with full-text: < 10ms
- Skill gap calculation: < 20ms
- Market aggregation: < 100ms (cached)

### Frontend Metrics
- Initial page load: < 2s (3G)
- Theme switching: < 100ms
- Offline capability: Weekly plans cached
- Bundle size: < 500KB gzipped

## Error Scenarios to Test

### Rate Limiting
```bash
# Test API rate limits
for i in {1..1100}; do
  curl -s -o /dev/null -w "%{http_code}\n" \
    "http://localhost:3000/api/v1/roles" \
    -H "Authorization: Bearer ${USER_TOKEN}"
done | tail -1
# Expected: 429 (Too Many Requests)
```

### Invalid Skill Levels
```bash
curl -X POST "http://localhost:3000/api/v1/me/skills" \
  -H "Authorization: Bearer ${USER_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"skills": [{"skill_name": "SQL", "level": 5}]}' \
  | jq '.type'
# Expected: "https://masir.resana.ai/problems/invalid-skill-level"
```

### Prerequisite Violations
```bash
# Try to move milestone before its prerequisite
curl -X PUT "http://localhost:3000/api/v1/roadmaps/${ROADMAP_ID}/milestones/${MILESTONE_ID}" \
  -H "Authorization: Bearer ${USER_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"order_index": 0}' | jq '.title'
# Expected: "Prerequisite Violation"
```

## Cleanup

```bash
# Stop all services
docker compose down -v
pkill -f "uvicorn\|npm"

# Clean test data
dropdb masir_test
createdb masir_test
```

## Success Criteria

✅ **All scenarios complete without errors**  
✅ **Performance metrics within targets**  
✅ **PWA passes Lighthouse audit (score > 90)**  
✅ **RTL layout works correctly in Persian**  
✅ **MCP tools return expected data formats**  
✅ **Error handling follows RFC 9457 standard**  
✅ **No employment guarantees or probability claims in outputs**