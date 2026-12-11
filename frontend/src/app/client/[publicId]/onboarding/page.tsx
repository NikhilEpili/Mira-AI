"use client";

import { FormEvent, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { apiFetch } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";
import { clientPath } from "@/lib/routes";

type WorkoutLocation = "gym" | "home";

const WORKOUT_LOCATIONS: Record<
  WorkoutLocation,
  { label: string; hint: string; training_environment: string }
> = {
  gym: {
    label: "I train at a gym",
    hint: "Mira assumes full gym equipment (barbells, machines, cables, cardio).",
    training_environment: "gym",
  },
  home: {
    label: "I train at home",
    hint: "List only equipment you already have — workouts will match what you own.",
    training_environment: "home",
  },
};

export default function ClientOnboardingPage() {
  const router = useRouter();
  const params = useParams();
  const publicId = typeof params.publicId === "string" ? params.publicId : "";
  const [fitnessLevel, setFitnessLevel] = useState("beginner");
  const [primaryGoal, setPrimaryGoal] = useState("general_fitness");
  const [weeklyDays, setWeeklyDays] = useState(3);
  const [workoutLocation, setWorkoutLocation] = useState<WorkoutLocation>("gym");
  const [dietType, setDietType] = useState("non_vegetarian");
  const [homeEquipment, setHomeEquipment] = useState("");
  const [weightKg, setWeightKg] = useState("");
  const [allergies, setAllergies] = useState("");
  const [injuries, setInjuries] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const location = WORKOUT_LOCATIONS[workoutLocation];
      const equipment_available =
        workoutLocation === "home"
          ? homeEquipment
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean)
          : [];

      if (workoutLocation === "home" && equipment_available.length === 0) {
        setError("List the equipment you have at home (or type bodyweight if you have none).");
        setLoading(false);
        return;
      }

      await apiFetch("/api/v1/profile", {
        method: "PUT",
        token,
        body: {
          fitness_level: fitnessLevel,
          primary_goal: primaryGoal,
          weekly_workout_days: weeklyDays,
          training_environment: location.training_environment,
          diet_type: dietType,
          equipment_available,
          weight_kg: weightKg ? Number(weightKg) : null,
          allergies: allergies || null,
          injuries_notes: injuries || null,
        },
      });
      router.push(publicId ? clientPath(publicId) : "/coach");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="scroll-main safe-px safe-pb p-4 md:p-8">
      <h1 className="text-3xl font-semibold">Tell Mira about you</h1>
      <p className="mt-2 max-w-2xl text-zinc-400">
        Save your goals and diet so your trainer and Mira can coach you. Your trainer will share your workout plan when
        it&apos;s ready.
      </p>
      <form onSubmit={onSubmit} className="mt-8 grid gap-4 rounded-2xl border border-white/10 bg-white/5 p-6 md:grid-cols-2">
        <Field label="Fitness level">
          <select value={fitnessLevel} onChange={(e) => setFitnessLevel(e.target.value)} className="field-input">
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
        </Field>
        <Field label="Primary goal">
          <select value={primaryGoal} onChange={(e) => setPrimaryGoal(e.target.value)} className="field-input">
            <option value="general_fitness">General fitness</option>
            <option value="weight_loss">Weight loss</option>
            <option value="muscle_gain">Muscle gain</option>
            <option value="endurance">Endurance</option>
            <option value="strength">Strength</option>
          </select>
        </Field>
        <Field label="Diet type">
          <select value={dietType} onChange={(e) => setDietType(e.target.value)} className="field-input">
            <option value="non_vegetarian">Non-vegetarian</option>
            <option value="vegetarian">Vegetarian</option>
            <option value="vegan">Vegan</option>
            <option value="eggetarian">Eggetarian</option>
          </select>
        </Field>
        <Field label="Workouts per week">
          <input
            type="number"
            min={1}
            max={7}
            value={weeklyDays}
            onChange={(e) => setWeeklyDays(Number(e.target.value))}
            className="field-input"
          />
        </Field>
        <Field label="Current weight (kg)">
          <input type="number" step="0.1" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} className="field-input" />
        </Field>
        <div className="md:col-span-2">
          <span className="block text-sm text-zinc-400">Where do you train?</span>
          <div className="mt-2 grid gap-3 sm:grid-cols-2">
            {(Object.entries(WORKOUT_LOCATIONS) as [WorkoutLocation, (typeof WORKOUT_LOCATIONS)["gym"]][]).map(
              ([key, cfg]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setWorkoutLocation(key)}
                  className={`rounded-xl border px-4 py-3 text-left transition ${
                    workoutLocation === key
                      ? "border-emerald-500/50 bg-emerald-500/10 ring-1 ring-emerald-500/30"
                      : "border-white/10 bg-black/20 hover:border-white/20"
                  }`}
                >
                  <span
                    className={`block text-sm font-semibold ${workoutLocation === key ? "text-emerald-300" : "text-zinc-200"}`}
                  >
                    {cfg.label}
                  </span>
                  <span className="mt-0.5 block text-xs text-zinc-500">{cfg.hint}</span>
                </button>
              ),
            )}
          </div>
        </div>
        {workoutLocation === "home" ? (
          <div className="md:col-span-2">
            <Field label="Equipment you have at home (comma-separated)">
              <input
                value={homeEquipment}
                onChange={(e) => setHomeEquipment(e.target.value)}
                placeholder="resistance bands, dumbbells, yoga mat, bodyweight"
                className="field-input"
                required
              />
            </Field>
          </div>
        ) : null}
        <div className="md:col-span-2">
          <Field label="Allergies">
            <input value={allergies} onChange={(e) => setAllergies(e.target.value)} className="field-input" />
          </Field>
        </div>
        <div className="md:col-span-2">
          <Field label="Injuries or limitations">
            <textarea value={injuries} onChange={(e) => setInjuries(e.target.value)} rows={3} className="field-input" />
          </Field>
        </div>
        {error ? <p className="text-sm text-rose-400 md:col-span-2">{error}</p> : null}
        <div className="md:col-span-2">
          <button
            type="submit"
            disabled={loading}
            className="rounded-xl bg-lime-400 px-6 py-2.5 font-medium text-black hover:bg-lime-300 disabled:opacity-60"
          >
            {loading ? "Saving…" : "Save profile & chat with Mira"}
          </button>
        </div>
      </form>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="text-zinc-400">{label}</span>
      <div className="mt-1">{children}</div>
    </label>
  );
}