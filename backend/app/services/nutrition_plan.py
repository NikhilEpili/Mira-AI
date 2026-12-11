"""Structured training nutrition plans (macros / micros) — not restaurant menus."""

from __future__ import annotations

from app.models.fitness import FitnessProfile
from app.schemas.client import (
    MacroTargets,
    MealSlot,
    MicronutrientNote,
    NutritionDayPlan,
    NutritionPlanResponse,
)
from app.services.nutrition_policy import meal_text_allowed

DISCLAIMER = (
    "Training nutrition outline for education only — not medical advice or a prescription. "
    "Adjust portions with your trainer or a registered dietitian for clinical needs."
)

DAY_LABELS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_PROTEIN_G_PER_KG: dict[str, float] = {
    "weight_loss": 1.8,
    "muscle_gain": 2.0,
    "strength": 1.9,
    "general_fitness": 1.6,
    "endurance": 1.5,
}

_CALORIE_OFFSET: dict[str, int] = {
    "weight_loss": -350,
    "muscle_gain": 300,
    "strength": 200,
    "general_fitness": 0,
    "endurance": 150,
}


def _estimate_macros(profile: FitnessProfile) -> MacroTargets:
    weight = float(profile.weight_kg or 70.0)
    goal = profile.primary_goal or "general_fitness"
    protein_g = int(round(weight * _PROTEIN_G_PER_KG.get(goal, 1.6)))
    maintenance_kcal = int(round(weight * 30))
    calories_kcal = max(1400, maintenance_kcal + _CALORIE_OFFSET.get(goal, 0))
    protein_kcal = protein_g * 4
    fat_g = int(round(weight * 0.8))
    fat_kcal = fat_g * 9
    carbs_g = max(80, int(round((calories_kcal - protein_kcal - fat_kcal) / 4)))
    fiber_g = 28 if profile.diet_type in ("vegetarian", "vegan") else 25
    return MacroTargets(
        calories_kcal=calories_kcal,
        protein_g=protein_g,
        carbs_g=carbs_g,
        fat_g=fat_g,
        fiber_g=fiber_g,
    )


def _micros_for_profile(profile: FitnessProfile) -> list[MicronutrientNote]:
    diet = profile.diet_type or "non_vegetarian"
    items = [
        MicronutrientNote(
            name="Iron",
            amount="8–18 mg/day (higher for menstruating athletes)",
            note="Pair dals/spinach with vitamin C (lemon, amla) for absorption.",
        ),
        MicronutrientNote(
            name="Calcium",
            amount="~1000 mg/day",
            note="Curd, milk, ragi, sesame; tofu/paneer if dairy works for you.",
        ),
        MicronutrientNote(
            name="Magnesium",
            amount="310–420 mg/day",
            note="Supports recovery; nuts, seeds, whole grains, leafy greens.",
        ),
        MicronutrientNote(
            name="Vitamin D",
            amount="600–800 IU/day (sun + food)",
            note="Morning sun exposure when safe; fortified milk or supplements if deficient.",
        ),
    ]
    if diet in ("vegetarian", "vegan", "eggetarian"):
        items.append(
            MicronutrientNote(
                name="Vitamin B12",
                amount="2.4 mcg/day",
                note="Eggs/dairy for eggetarian; fortified foods or B12 supplement for vegan.",
            )
        )
    if diet == "non_vegetarian":
        items.append(
            MicronutrientNote(
                name="Omega-3 (EPA/DHA)",
                amount="250–500 mg/day from fish",
                note="Include oily fish 2–3×/week; flax/chia on veg-forward days.",
            )
        )
    return items


def _training_note(day_index: int, profile: FitnessProfile) -> str:
    training_days = min(max(profile.weekly_workout_days or 3, 1), 6)
    is_training_day = day_index < training_days
    if not is_training_day:
        return "Rest or light walk — slightly lower carbs, protein still steady."
    goal = profile.primary_goal or "general_fitness"
    if goal == "weight_loss":
        return "Training day — moderate carbs around the workout; keep protein high."
    if goal in ("muscle_gain", "strength"):
        return "Training day — place most carbs pre/post workout; protein each meal."
    return "Training day — hydrate well; protein + carbs around your session."


def _non_veg_day(day_index: int, macros: MacroTargets, profile: FitnessProfile) -> NutritionDayPlan:
    animal_meals = day_index % 2 == 0
    if animal_meals:
        lunch_protein = "Grilled chicken breast (100–120 g) with brown rice and beans sabzi"
        dinner_protein = "Fish curry (rohu/salmon) with roti and sautéed greens"
        breakfast = MealSlot(
            name="Breakfast",
            foods="2 eggs scrambled + veg omelette, 1 multigrain toast, orange",
            purpose="Protein-forward start; steady energy before work/training.",
        )
    else:
        lunch_protein = "Dal tadka + quinoa/millets + mixed salad + 2 boiled eggs"
        dinner_protein = "Paneer tikka (moderate oil) with roti and cucumber raita"
        breakfast = MealSlot(
            name="Breakfast",
            foods="Greek-style curd bowl: curd, banana, peanuts, chia",
            purpose="Recovery-focused; protein + probiotics.",
        )
    return NutritionDayPlan(
        day_label=DAY_LABELS[day_index],
        training_note=_training_note(day_index, profile),
        meals=[
            breakfast,
            MealSlot(
                name="Pre-workout (60–90 min before)",
                foods="Banana or poha with peanuts; water 500 ml",
                purpose="Easy carbs — avoid heavy fat right before lifting.",
            ),
            MealSlot(
                name="Lunch",
                foods=f"{lunch_protein}; add raw salad",
                purpose="Main protein hit (~35–45 g) + complex carbs.",
            ),
            MealSlot(
                name="Post-workout",
                foods="Protein shake or lassi + fruit; or chicken/fish with rice if main meal",
                purpose=f"Target ~{max(25, macros.protein_g // 4)} g protein within 2 hours.",
            ),
            MealSlot(
                name="Dinner",
                foods=f"{dinner_protein}",
                purpose="Lean protein + vegetables; lighter carbs if evening training.",
            ),
            MealSlot(
                name="Hydration",
                foods="2.5–3 L water; pinch salt on long sessions",
                purpose="Replace sweat losses; urine pale yellow.",
            ),
        ],
        macros=macros,
        micronutrients=_micros_for_profile(profile),
    )


def _vegetarian_day(day_index: int, macros: MacroTargets, profile: FitnessProfile) -> NutritionDayPlan:
    _ = day_index
    return NutritionDayPlan(
        day_label=DAY_LABELS[day_index],
        training_note=_training_note(day_index, profile),
        meals=[
            MealSlot(
                name="Breakfast",
                foods="Vegetable besan chilla + mint chutney + curd",
                purpose="Protein + fiber; steady morning glucose.",
            ),
            MealSlot(
                name="Pre-workout",
                foods="Apple or soaked almonds (10) + coconut water",
                purpose="Light fuel; easy digestion.",
            ),
            MealSlot(
                name="Lunch",
                foods="Rajma/chana masala + brown rice + kachumber; palak on the side",
                purpose="Plant protein combo (~18–22 g) + iron from legumes/greens.",
            ),
            MealSlot(
                name="Post-workout",
                foods="Sattu or paneer smoothie with banana",
                purpose="Fast protein + carbs for glycogen refill.",
            ),
            MealSlot(
                name="Dinner",
                foods="Millet khichdi with moong dal + sautéed vegetables",
                purpose="Gentle dinner; complete amino profile via dal + grain.",
            ),
            MealSlot(
                name="Hydration",
                foods="2.5 L water; herbal tea if desired",
                purpose="Recovery and digestion support.",
            ),
        ],
        macros=macros,
        micronutrients=_micros_for_profile(profile),
    )


def _eggetarian_day(day_index: int, macros: MacroTargets, profile: FitnessProfile) -> NutritionDayPlan:
    return NutritionDayPlan(
        day_label=DAY_LABELS[day_index],
        training_note=_training_note(day_index, profile),
        meals=[
            MealSlot(
                name="Breakfast",
                foods="Anda bhurji (2 eggs) + 2 roti + tomato",
                purpose="High protein breakfast (~20 g).",
            ),
            MealSlot(
                name="Pre-workout",
                foods="Banana + buttermilk",
                purpose="Carbs + electrolytes.",
            ),
            MealSlot(
                name="Lunch",
                foods="Dal + rice + seasonal sabzi; side curd",
                purpose="Balanced veg base with B12 from eggs at other meals.",
            ),
            MealSlot(
                name="Post-workout",
                foods="Boiled eggs (2) + fruit OR egg curry small portion",
                purpose="Protein within recovery window.",
            ),
            MealSlot(
                name="Dinner",
                foods="Paneer/tofu stir-fry + millet roti + salad",
                purpose="Mixed protein sources; fiber for satiety.",
            ),
            MealSlot(
                name="Hydration",
                foods="2.5 L water",
                purpose="Training performance and recovery.",
            ),
        ],
        macros=macros,
        micronutrients=_micros_for_profile(profile),
    )


def _vegan_day(day_index: int, macros: MacroTargets, profile: FitnessProfile) -> NutritionDayPlan:
    return NutritionDayPlan(
        day_label=DAY_LABELS[day_index],
        training_note=_training_note(day_index, profile),
        meals=[
            MealSlot(
                name="Breakfast",
                foods="Oats upma with peas, peanuts, and flax",
                purpose="Fiber + plant protein (~15 g).",
            ),
            MealSlot(
                name="Pre-workout",
                foods="Dates (2) + water",
                purpose="Quick carbs.",
            ),
            MealSlot(
                name="Lunch",
                foods="Masoor dal + jeera rice + aloo gobi; lemon wedge",
                purpose="Iron + vitamin C pairing.",
            ),
            MealSlot(
                name="Post-workout",
                foods="Soy/tofu wrap or chana salad with vegetables",
                purpose="25 g plant protein target.",
            ),
            MealSlot(
                name="Dinner",
                foods="Vegetable pulao with sprouted moong + coconut chutney",
                purpose="Complete protein via grains + legumes.",
            ),
            MealSlot(
                name="Hydration",
                foods="2.5–3 L water",
                purpose="Supports kidney function on higher fiber intake.",
            ),
        ],
        macros=macros,
        micronutrients=_micros_for_profile(profile),
    )


def _non_vegetarian_day(day_index: int, macros: MacroTargets, profile: FitnessProfile) -> NutritionDayPlan:
    day = _non_veg_day(day_index, macros, profile)
    day.meals = [m for m in day.meals if meal_text_allowed(m.foods)]
    return day


def _day_builder(diet: str):
    return {
        "vegetarian": _vegetarian_day,
        "vegan": _vegan_day,
        "eggetarian": _eggetarian_day,
        "non_vegetarian": _non_vegetarian_day,
    }.get(diet, _non_vegetarian_day)


def nutrition_plan_for_profile(profile: FitnessProfile) -> NutritionPlanResponse:
    diet = profile.diet_type or "non_vegetarian"
    macros = _estimate_macros(profile)
    build_day = _day_builder(diet)
    days: list[NutritionDayPlan] = []
    for i in range(7):
        day = build_day(i, macros, profile)
        day.meals = [m for m in day.meals if meal_text_allowed(m.foods)]
        days.append(day)

    if diet == "non_vegetarian":
        weekly = (
            "Non-vegetarian training plan: most days emphasize poultry, fish, or eggs with Indian sides "
            "(dal, rice/roti, vegetables). One to two days are veg-heavy with eggs or paneer for balance."
        )
    elif diet == "vegetarian":
        weekly = "Vegetarian only — legumes, dairy (unless vegan), whole grains, and vegetables at every meal."
    elif diet == "vegan":
        weekly = "Plant-only plates with soy, legumes, nuts, and fortified foods for B12/D."
    else:
        weekly = "Eggetarian plan: eggs daily for protein; vegetarian curries and grains for carbs and fiber."

    goal = (profile.primary_goal or "general_fitness").replace("_", " ")
    return NutritionPlanResponse(
        diet_type=diet,
        primary_goal=profile.primary_goal or "general_fitness",
        goal_summary=f"Targets support {goal} at ~{macros.calories_kcal} kcal/day with {macros.protein_g} g protein.",
        daily_targets=macros,
        days=days,
        disclaimer=DISCLAIMER,
    )