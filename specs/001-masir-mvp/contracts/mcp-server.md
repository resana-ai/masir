# MCP Server Contract

**Version**: 1.0.0 | **Generated**: 2026-10-05 | **Feature**: Masir MVP

## Server Configuration

```json
{
  "name": "masir-mcp",
  "version": "1.0.0",
  "description": "Masir Career Path Planning MCP Server",
  "protocol_version": "2024-11-05",
  "capabilities": {
    "tools": {},
    "prompts": {},
    "resources": {},
    "logging": {}
  }
}
```

## Server Endpoint

```
HTTP: https://masir.resana.ai/mcp
Transport: Server-Sent Events (SSE)
Authentication: Bearer token required
```

## Tool Definitions

As specified in the Masir spec, the MCP server provides exactly 5 tools for external integration:

### 1. search_roles

```json
{
  "name": "search_roles",
  "description": "Search for career roles using Persian, English, or mixed terms",
  "inputSchema": {
    "type": "object",
    "required": ["query"],
    "properties": {
      "query": {
        "type": "string",
        "description": "Search term in Persian, English, or Finglish"
      },
      "level": {
        "type": "string",
        "enum": ["intern", "junior", "mid", "senior"],
        "description": "Experience level filter"
      },
      "category": {
        "type": "string",
        "description": "Role category (tech, design, marketing, etc.)"
      },
      "limit": {
        "type": "integer",
        "default": 10,
        "maximum": 50,
        "description": "Maximum number of results"
      }
    }
  }
}
```

**Response Format:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "Found 12 matching roles:\n\n1. **Data Analyst (تحلیل‌گر داده)** - Junior Level\n   - Market demand: High (214 postings in last 6 months)\n   - Key skills: SQL (81%), Excel (74%), Power BI (46%)\n   - Role ID: uuid-here\n\n2. **Business Intelligence Analyst** - Mid Level\n   - Market demand: Medium (89 postings)\n   - Key skills: SQL (91%), Tableau (67%), Python (34%)\n   - Role ID: uuid-here"
    }
  ]
}
```

### 2. analyze_skill_gaps

```json
{
  "name": "analyze_skill_gaps",
  "description": "Analyze skill gaps for a specific role based on user's current skills",
  "inputSchema": {
    "type": "object",
    "required": ["role_id", "current_skills"],
    "properties": {
      "role_id": {
        "type": "string",
        "format": "uuid",
        "description": "Target role identifier"
      },
      "current_skills": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["skill_name", "level"],
          "properties": {
            "skill_name": {
              "type": "string",
              "description": "Skill name in Persian or English"
            },
            "level": {
              "type": "integer",
              "minimum": 0,
              "maximum": 4,
              "description": "Self-assessed skill level (0-4)"
            }
          }
        },
        "description": "User's current skills and levels"
      }
    }
  }
}
```

**Response Format:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "Skill Gap Analysis for Data Analyst:\n\n**Essential Skills (Missing or Low):**\n1. SQL - Current: 2, Required: 3, Priority: High\n   - Found in 81% of job postings\n   - Recommended: Advanced JOIN operations and window functions\n\n2. Power BI - Current: 0, Required: 2, Priority: Medium\n   - Found in 46% of job postings\n   - Dashboard creation and data modeling needed\n\n**Bonus Skills (Nice to Have):**\n- Python: Current 0, Target 2 (39% of postings)\n- Statistics: Current 1, Target 3 (28% of postings)\n\n**Readiness Estimate:** 45% of job requirements covered"
    }
  ]
}
```

### 3. generate_learning_plan

```json
{
  "name": "generate_learning_plan",
  "description": "Generate a personalized learning roadmap for career transition",
  "inputSchema": {
    "type": "object",
    "required": ["role_id", "weekly_hours", "current_skills"],
    "properties": {
      "role_id": {
        "type": "string",
        "format": "uuid",
        "description": "Target career role"
      },
      "weekly_hours": {
        "type": "integer",
        "minimum": 2,
        "maximum": 40,
        "description": "Available study hours per week"
      },
      "current_skills": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["skill_name", "level"],
          "properties": {
            "skill_name": {"type": "string"},
            "level": {"type": "integer", "minimum": 0, "maximum": 4}
          }
        }
      },
      "preferences": {
        "type": "object",
        "properties": {
          "free_only": {"type": "boolean", "default": false},
          "persian_first": {"type": "boolean", "default": true},
          "format_preference": {
            "type": "array",
            "items": {"type": "string", "enum": ["video", "text", "interactive"]}
          }
        }
      },
      "start_date": {
        "type": "string",
        "format": "date",
        "description": "Preferred start date"
      }
    }
  }
}
```

**Response Format:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "📚 Learning Plan: Transition to Data Analyst\n\n⏱️ **Timeline:** 22-26 weeks (7 hours/week)\n🎯 **Target Readiness:** 70% job market coverage\n\n**Milestone 1: SQL Fundamentals (Weeks 1-6)**\n- Outcome: \"I can write complex queries with JOINs and subqueries\"\n- Resources: \n  • SQL آموزش کامل (Persian, Video, 24h) - Direct access\n  • SQLBolt Interactive Tutorial (English) - Free\n- Practice: Sales data analysis project\n\n**Milestone 2: Data Visualization with Power BI (Weeks 7-12)**\n- Outcome: \"I can create interactive dashboards with multiple data sources\"\n- Resources:\n  • Power BI راهنمای جامع (Persian, Mixed, 18h)\n  • Microsoft Learn Power BI (English, Interactive)\n- Practice: Customer analytics dashboard\n\n**Milestone 3: Statistical Analysis (Weeks 13-18)**\n- Outcome: \"I can perform hypothesis testing and regression analysis\"\n- Resources: [continues...]\n\n**Expected Readiness:** 72% market coverage after completion"
    }
  ]
}
```

### 4. check_resource_accessibility

```json
{
  "name": "check_resource_accessibility",
  "description": "Check if learning resources are accessible from Iran",
  "inputSchema": {
    "type": "object",
    "required": ["resources"],
    "properties": {
      "resources": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["url", "title"],
          "properties": {
            "url": {
              "type": "string",
              "format": "uri",
              "description": "Resource URL to check"
            },
            "title": {
              "type": "string",
              "description": "Resource title for reference"
            }
          }
        },
        "maxItems": 20,
        "description": "List of resources to check accessibility"
      },
      "check_alternatives": {
        "type": "boolean",
        "default": true,
        "description": "Whether to suggest alternatives for blocked resources"
      }
    }
  }
}
```

**Response Format:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "🌍 Resource Accessibility Check:\n\n✅ **Accessible (Direct)**\n- آموزش SQL کامل - Faradars (faradars.org)\n- Python Crash Course - Local mirror available\n\n⚠️ **Limited Access (May require VPN)**\n- Coursera Data Science Specialization\n  💡 Alternative: Maktabkhooneh Data Science Course (Persian)\n\n❌ **Requires Foreign Payment**\n- Udemy Premium Courses\n  💡 Alternative: Quera Pro subscription (Toman payment)\n\n📊 **Summary:** 3/5 resources directly accessible, 2 alternatives suggested"
    }
  ]
}
```

### 5. track_progress

```json
{
  "name": "track_progress",
  "description": "Track and analyze learning progress toward career goals",
  "inputSchema": {
    "type": "object",
    "required": ["user_goals"],
    "properties": {
      "user_goals": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["goal_id", "role_title"],
          "properties": {
            "goal_id": {
              "type": "string",
              "format": "uuid",
              "description": "Goal identifier"
            },
            "role_title": {
              "type": "string",
              "description": "Target role title"
            }
          }
        },
        "description": "User's active career goals"
      },
      "time_period": {
        "type": "string",
        "enum": ["week", "month", "quarter", "all"],
        "default": "month",
        "description": "Progress tracking period"
      }
    }
  }
}
```

**Response Format:**
```json
{
  "content": [
    {
      "type": "text",
      "text": "📈 Progress Report (Last Month):\n\n🎯 **Goal: Data Analyst**\n- Current Readiness: 58% → 67% (+9%)\n- Completed Milestones: 2/5\n- Weekly Adherence: 78% (avg 5.5/7 hours)\n- Next Milestone: \"Statistical Analysis Fundamentals\"\n\n📚 **Learning Activity:**\n- Video content: 18 hours completed\n- Interactive exercises: 12 completed\n- Practice projects: 1 submitted\n\n⚡ **Velocity:**\n- On track to reach 70% readiness in 8-10 weeks\n- Slightly behind schedule due to 2 busy weeks marked\n\n🎉 **Achievements:**\n- ✅ SQL Fundamentals milestone completed\n- ✅ First dashboard published to portfolio\n- 📊 Market readiness increased by 9 percentage points\n\n⏭️ **Next Week Focus:**\n- Complete hypothesis testing module (4 hours)\n- Start regression analysis tutorial (3 hours)"
    }
  ]
}
```

## Prompt Templates

The MCP server provides pre-configured prompts for common career guidance scenarios:

### career_transition_assessment

```json
{
  "name": "career_transition_assessment",
  "description": "Comprehensive assessment for career transition planning",
  "arguments": [
    {
      "name": "current_role",
      "description": "User's current job role or field",
      "required": false
    },
    {
      "name": "target_interests",
      "description": "Areas of career interest",
      "required": false
    }
  ]
}
```

### skill_development_strategy

```json
{
  "name": "skill_development_strategy",
  "description": "Strategic planning for skill development based on market demand",
  "arguments": [
    {
      "name": "target_role",
      "description": "Desired career role",
      "required": true
    },
    {
      "name": "timeline",
      "description": "Available timeline for transition",
      "required": false
    }
  ]
}
```

## Error Handling

MCP errors follow the standard protocol format:

```json
{
  "error": {
    "code": -32600,
    "message": "Invalid Request",
    "data": {
      "type": "https://masir.resana.ai/problems/invalid-skill-level",
      "detail": "Skill level must be between 0 and 4"
    }
  }
}
```

## Rate Limiting & Authentication

- All tool calls require valid Resana platform authentication
- Rate limits: 100 tool calls per hour per user
- Progress tracking limited to 10 calls per day
- Resource accessibility checks: 50 URLs per request

## Capabilities

- **Streaming responses**: Long roadmap generations use SSE streaming
- **Persian/English support**: All responses adapt to user's preferred language
- **Offline data**: Uses cached market data when real-time unavailable
- **Privacy compliance**: No personal data stored; all analysis done in-session