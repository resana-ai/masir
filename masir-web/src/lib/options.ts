/** The fixed choices of the API, in the order people see them. Their names are messages under the same keys. */
export const LEVELS = [0, 1, 2, 3, 4] as const;
export const ROLE_LEVELS = ["intern", "junior", "mid", "senior"] as const;
export const CATEGORIES = [
  "software_engineering",
  "mobile_development",
  "data_ai",
  "infrastructure",
  "security",
  "design",
  "product_management",
  "marketing",
  "content_operations",
  "hardware_iot",
] as const;
export const LANGUAGES = ["fa", "en", "mixed"] as const;
export const FORMATS = ["video", "text", "interactive", "book"] as const;
/** Something of the person's own: not begun, begun, finished. */
export const LIBRARY_STATES = ["new", "reading", "finished"] as const;
export const LIBRARY_SORTS = ["newest", "title", "progress"] as const;
export const RESOURCE_LEVELS = ["beginner", "intermediate", "advanced"] as const;
export const ACCESS = ["direct", "limited", "fx_payment", "unchecked"] as const;
export const SORTS = ["best", "cheapest", "shortest", "rating", "newest"] as const;
/** The highest price in toman and the longest course in hours that can be asked for. */
export const PRICES = ["500000", "1000000", "3000000"] as const;
export const LENGTHS = ["5", "20", "50"] as const;
export const EXERCISE_LEVELS = ["easy", "medium", "hard"] as const;
/** Topics of the exercise bank (`masir_api.sources.words.TOPICS`). */
export const TOPICS = ["python", "django", "golang", "front-end", "react", "android", "database", "linux", "devops", "machine-learning", "data-processing", "text-preprocessing", "llm"] as const;
export const WANTS = ["cheaper", "shorter", "persian"] as const;
/** Courses that can stand side by side. */
export const SIDE_BY_SIDE = 3;
export const CHANNELS = ["bale", "telegram", "email", "sms", "in_app"] as const;
export const BUSY_REASONS = ["exams", "travel", "personal", "holidays", "nowruz", "ramadan"] as const;
export const CAPACITIES = [0, 25, 50] as const;
export const DIFFICULTIES = ["easy", "normal", "hard"] as const;
/** Weekdays as the API counts them: Saturday is 0. */
export const WEEKDAYS = [0, 1, 2, 3, 4, 5, 6] as const;

/** Weeks ahead that can be planned. */
export const WEEKS_AHEAD = 8;
/** Below this many people an organisation sees no totals. */
export const PRIVACY_FLOOR = 10;
/** Job posts needed before a share of demand is shown, and the days they are taken from. */
export const MARKET_FLOOR = 30;
export const MARKET_DAYS = 180;
/** How resources are ordered (`masir_api.services.resource_service`); an affiliate link weighs nothing. */
export const WEIGHTS = { relevance: 0.35, quality: 0.3, access: 0.2, language: 0.1, format: 0.05, affiliate: 0 } as const;
