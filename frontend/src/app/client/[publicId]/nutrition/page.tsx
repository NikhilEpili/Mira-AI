"use client";

import { useEffect, useState } from "react";
import { apiFetch, MealSuggestions } from "@/lib/api";
import { getToken } from "@/lib/auth-storage";

export default function ClientNutritionPage() {
  const [meals, setMeals] = useState<MealSuggestions | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    void apiFetch<MealSuggestions>("/api/v1/client/meals/suggestions", { token })
      .then(setMeals)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <div className="flex-1 overflow-y-auto p-4 md:p-8">
      <h1 className="text-3xl font-semibold">Nutrition</h1>
      <p className="mt-2 text-zinc-400">
        Indian home-style meal ideas aligned with your diet and goals (no beef or pork).
      </p>
      {error ? <p className="mt-4 text-rose-400">{error}</p> : null}
      {meals ? (
        <div className="mt-8 space-y-4">
          <p className="text-sm text-zinc-500 capitalize">Diet: {meals.diet_type.replaceAll("_", " ")}</p>
          {meals.suggestions.map((s) => (
            <div key={s} className="rounded-2xl border border-white/10 bg-white/5 p-5 text-zinc-200">
              {s}
            </div>
          ))}
          <p className="text-xs text-zinc-500">{meals.disclaimer}</p>
        </div>
      ) : (
        <p className="mt-8 text-zinc-500">Loading suggestions…</p>
      )}
    </div>
  );
}