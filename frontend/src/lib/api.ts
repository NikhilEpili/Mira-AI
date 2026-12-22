import { clearSession, getCsrfToken, getToken, setSession } from "@/lib/auth-storage";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function csrfHeaders(): Record<string, string> {
  const csrf = getCsrfToken();
  return csrf ? { "X-Mira-CSRF": csrf } : {};
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  token?: string | null;
};

async function parseError(response: Response): Promise<string> {
  let detail = response.statusText;
  try {
    const data = (await response.json()) as { detail?: string | Array<{ msg?: string }> };
    if (typeof data.detail === "string") detail = data.detail;
  } catch {
    /* ignore */
  }
  return detail;
}

async function refreshAccessToken(): Promise<string | null> {
  const response = await fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", ...csrfHeaders() },
  });
  if (!response.ok) return null;
  const data = (await response.json()) as { access_token: string; csrf_token: string };
  const meResponse = await fetch(`${API_BASE}/api/v1/auth/me`, {
    credentials: "include",
    headers: { Authorization: `Bearer ${data.access_token}` },
  });
  if (!meResponse.ok) return data.access_token;
  const me = (await meResponse.json()) as User;
  setSession(data.access_token, me.display_name, me.role, me.public_id, data.csrf_token);
  return data.access_token;
}

export async function logoutSession(): Promise<void> {
  try {
    await fetch(`${API_BASE}/api/v1/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...csrfHeaders() },
    });
  } catch {
    /* ignore network errors on logout */
  } finally {
    clearSession();
  }
}

export async function restoreSession(): Promise<string | null> {
  const existing = getToken();
  if (existing) return existing;
  try {
    return await refreshAccessToken();
  } catch {
    return null;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestOptions = {},
  retried = false,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  const token = options.token ?? getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (path.startsWith("/api/v1/auth/")) {
    Object.assign(headers, csrfHeaders());
  }
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: options.method ?? "GET",
      headers,
      credentials: "include",
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    });
  } catch {
    throw new ApiError(
      `Cannot reach API at ${API_BASE}. Is the backend running on port 8000?`,
      0,
    );
  }
  if (
    response.status === 401 &&
    !retried &&
    path !== "/api/v1/auth/refresh" &&
    path !== "/api/v1/auth/login"
  ) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return apiFetch<T>(path, { ...options, token: refreshed }, true);
    }
  }
  if (!response.ok) {
    throw new ApiError(await parseError(response), response.status);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export type User = {
  id: number;
  public_id: string;
  email: string;
  display_name: string;
  role: string;
  trainer_id: number | null;
  invite_code?: string | null;
  must_change_password?: boolean;
  llm_data_consent_at?: string | null;
};

export type FitnessProfile = {
  id: number;
  user_id: number;
  age: number | null;
  height_cm: number | null;
  weight_kg: number | null;
  fitness_level: string;
  primary_goal: string;
  weekly_workout_days: number;
  training_environment: string;
  equipment_available: string[];
  diet_type: string;
  allergies: string | null;
  food_exclusions: string | null;
  injuries_notes: string | null;
};

export type CoachMessage = {
  id: number;
  role: string;
  content: string;
  created_at: string;
};

export type WorkoutSession = {
  id: number;
  scheduled_on: string | null;
  day_label: string;
  exercises: Array<{
    name: string;
    sets: number;
    reps: string;
    rest_sec: number;
    notes?: string;
  }>;
  status: string;
  completed_at: string | null;
  skipped_at: string | null;
  skip_reason: string | null;
  schedule_adjustment_note: string | null;
  notes: string | null;
};

export type WorkoutPlan = {
  id: number;
  title: string;
  description: string | null;
  focus: string;
  duration_weeks: number;
  schedule: Record<string, unknown>;
  is_active: boolean;
  is_published?: boolean;
  published_at?: string | null;
  sessions: WorkoutSession[];
};

export type DashboardStats = {
  active_plan_title: string | null;
  workouts_completed_this_week: number;
  coach_messages_count: number;
  latest_weight_kg: number | null;
  streak_days: number;
};

export type ClientDashboard = {
  welcome_message: string;
  stats: DashboardStats;
  profile: FitnessProfile | null;
  today_session: WorkoutSession | null;
  active_plan: WorkoutPlan | null;
};

export type TrainerDashboardStats = {
  total_clients: number;
  active_clients: number;
  workouts_completed_this_week: number;
  pending_modification_requests: number;
  invite_code?: string | null;
};

export type ClientSummary = {
  id: number;
  public_id: string;
  email: string;
  display_name: string;
  primary_goal: string | null;
  fitness_level: string | null;
  workouts_completed: number;
  workouts_skipped: number;
  pending_sessions: number;
};

export type ClientDetail = {
  id: number;
  public_id: string;
  email: string;
  display_name: string;
  profile: FitnessProfile | null;
  active_plan: WorkoutPlan | null;
  draft_plan: WorkoutPlan | null;
};

export type ModificationRequest = {
  id: number;
  client_id: number;
  client_name: string;
  session_id: number | null;
  request_type: string;
  description: string;
  status: string;
  trainer_response: string | null;
  created_at: string;
};

export type MacroTargets = {
  calories_kcal: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
};

export type MicronutrientNote = {
  name: string;
  amount: string;
  note: string;
};

export type MealSlot = {
  name: string;
  foods: string;
  purpose: string;
};

export type NutritionDayPlan = {
  day_label: string;
  training_note: string;
  meals: MealSlot[];
  macros: MacroTargets;
  micronutrients: MicronutrientNote[];
};

export type NutritionPlan = {
  diet_type: string;
  primary_goal: string;
  goal_summary: string;
  daily_targets: MacroTargets;
  days: NutritionDayPlan[];
  disclaimer: string;
};

/** @deprecated use NutritionPlan */
export type MealSuggestions = NutritionPlan;

export type ProgressEntry = {
  id: number;
  recorded_on: string;
  weight_kg: number | null;
  body_fat_pct: number | null;
  workouts_completed: number;
  notes: string | null;
};

export type SetPerformed = {
  reps: number | null;
  weight_kg: number | null;
  completed: boolean;
};

export type ExerciseLogItem = {
  name: string;
  prescription_sets?: number | null;
  prescription_reps?: string | null;
  prescription_rest_sec?: number | null;
  sets_performed: SetPerformed[];
};

export type RoutineProgressLog = {
  id: number;
  session_id: number;
  plan_id: number;
  performed_on: string;
  day_label: string;
  scheduled_on: string | null;
  session_status: string;
  exercises: ExerciseLogItem[];
  client_notes: string | null;
  anomaly_flags: string[];
  revision: number;
  created_at: string;
  updated_at: string;
};