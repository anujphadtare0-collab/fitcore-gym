from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import (
    DietPlan,
    DietPlanContent,
    MemberDiet,
    MemberWorkoutAssignment,
    WorkoutPlan,
    WorkoutPlanContent,
)

WEEK_ONE_DIET_NAME = "Week 1: Balanced Meal Ideas"
WEEK_ONE_WORKOUT_TITLE = "Week 1: Beginner Workout"

_FOOD_IMAGES = {
    # Each URL is intentionally keyed to the dish (never the meal slot). The
    # admin can replace any starter photo with a gym-owned upload.
    "Vegetable Poha": "https://5minutestodelhi.co.uk/cdn/shop/files/Poha_product_image_fina.jpg?v=1747648259&width=1445",
    "Oats with Banana": "https://media.fooducate.com/lists/images/699F2790-2B60-4AE3-4C1D-8318109F8FB4-5795.jpeg",
    "Idli and Sambar": "https://upload.wikimedia.org/wikipedia/commons/5/59/Idli_Sambar%28South_Indian%29.jpg",
    "Chapati, Dal, Rice and Salad": "https://images.unsplash.com/photo-1794468507547-1c193172d3c2?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Rajma Rice and Salad": "https://images.unsplash.com/photo-1626132647523-66f5bf380027?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Sprouts Chaat": "https://images.unsplash.com/photo-1758721217610-a5d729a319e9?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    # Verified photo of roasted chickpeas, served directly from the publisher.
    "Roasted Chana": "https://images.healthshots.com/healthshots/en/uploads/2022/09/19165004/roasted-chana-1600x900.jpg",
    "Roasted Makhana": "https://cdn2.foodviva.com/static-content/food-images/snacks-recipes/roasted-makhana-masala/roasted-makhana-masala.jpg",
    "Vegetable Khichdi with Curd": "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Paneer Bhurji and Chapati": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Palak Paneer and Chapati": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Peanut Chaat": "https://images.unsplash.com/photo-1601050690117-94f5f6fa8bd7?auto=format&fit=crop&fm=jpg&q=80&w=1800",
}

# Unique and dish-specific starter photos for every item in the 7-day example
# menu. Images are stored on their meal records, so replacing one never affects
# another meal in the same category.
_FOOD_IMAGES.update({
    "Apple and Almonds": "https://images.unsplash.com/photo-1568702846914-96b305d2aaeb?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Papaya": "https://images.unsplash.com/photo-1517282009859-f000ec3b26fe?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Guava": "https://images.unsplash.com/photo-1693399991519-bef70bed19a2?auto=format&fit=crop&fm=jpg&q=80&w=1200",
    "Orange": "https://images.unsplash.com/photo-1547514701-42782101795e?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Pear": "https://images.unsplash.com/photo-1514756331096-242fdeb70d4a?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Pomegranate": "https://images.unsplash.com/photo-1541344999736-83eca272f6fc?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Banana and Walnuts": "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Vegetable Pulao with Dal": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Besan Chilla": "https://images.unsplash.com/photo-1476224203421-9ac39bcb3327?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Chole, Rice and Salad": "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Mixed Vegetable Dalia": "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Ragi Dosa and Sambar": "https://images.unsplash.com/photo-1630383249896-424e482df921?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Paneer, Chapati and Vegetables": "https://images.unsplash.com/photo-1565299507177-b0ac66763828?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Corn Chaat": "https://images.unsplash.com/photo-1551754655-cd27e38d2076?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Moong Dal Khichdi": "https://images.unsplash.com/photo-1490645935967-10de6ba17061?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Vegetable Upma": "https://images.unsplash.com/photo-1601050690117-94f5f6fa8bd7?auto=format&fit=crop&fm=jpg&q=80&w=1800&ixid=upma",
    "Lemon Rice and Chana Salad": "https://images.unsplash.com/photo-1512058564366-18510be2db19?auto=format&fit=crop&fm=jpg&q=80&w=1800&ixid=lemon-rice",
    "Yogurt and Fruit": "https://images.unsplash.com/photo-1488477181946-6428a0291777?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Egg or Paneer Curry and Chapati": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?auto=format&fit=crop&fm=jpg&q=80&w=1800&ixid=curry",
    "Stuffed Vegetable Paratha": "https://images.unsplash.com/photo-1565557623262-b51c2513a641?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Spiced Roasted Makhana": "https://images.unsplash.com/photo-1576618148400-f54bed99fcfd?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Vegetable Soup and Tofu Chapati": "https://images.unsplash.com/photo-1643786661490-966f1877effa?fm=jpg&q=80&w=1200",
    "Dal Tadka, Rice and Vegetables": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Lemon Rice and Chana Salad": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Vegetable Upma": "https://images.unsplash.com/photo-1498837167922-ddd27525d352?auto=format&fit=crop&fm=jpg&q=80&w=1800",
    "Egg or Paneer Curry and Chapati": "https://images.unsplash.com/photo-1555939594-58d7cb561ad1?auto=format&fit=crop&fm=jpg&q=80&w=1800",
})


def _meal(food_name, description, calories, protein, carbs, fat, fiber):
    meal = {
        "meal_id": "food-" + __import__("re").sub(r"[^a-z0-9]+", "-", food_name.lower()).strip("-"),
        "food_name": food_name,
        "description": description,
        "image_url": _FOOD_IMAGES.get(food_name, ""),
        "nutrition": {
            "calories_kcal": calories, "protein_g": protein,
            "carbohydrates_g": carbs, "fat_g": fat, "fiber_g": fiber,
        },
    }
    if food_name == "Roasted Chana":
        meal["image_credit"] = "HealthShots / Shutterstock"
        meal["image_source"] = "https://www.healthshots.com/healthy-eating/superfoods/5-health-benefits-of-snacking-on-roasted-chana/"
    return meal


# Portion-dependent estimates for illustration. The admin can edit each meal's
# description, photo, and macros; these are not individualized prescriptions.
WEEK_ONE_MEALS = {
    "week_1": {
        "Day 1": {
            "Breakfast": _meal("Vegetable Poha", "Vegetable poha with peanuts and lemon.", 310, 8, 52, 9, 5),
            "Mid-morning": _meal("Apple and Almonds", "One apple with a small portion of almonds.", 185, 5, 26, 9, 6),
            "Lunch": _meal("Chapati, Dal, Rice and Salad", "Chapati, dal, rice and salad.", 560, 19, 91, 14, 13),
            "Evening": _meal("Sprouts Chaat", "Sprouts chaat with tomato, cucumber and lemon.", 190, 12, 30, 3, 8),
            "Dinner": _meal("Paneer Bhurji and Chapati", "Paneer bhurji with chapati.", 430, 22, 43, 19, 6),
        },
        "Day 2": {
            "Breakfast": _meal("Oats with Banana", "Oats topped with banana and seeds.", 340, 11, 58, 8, 8),
            "Mid-morning": _meal("Papaya", "A bowl of ripe papaya.", 110, 2, 28, 1, 4),
            "Lunch": _meal("Rajma Rice and Salad", "Rajma with rice and fresh salad.", 540, 19, 91, 10, 15),
            "Evening": _meal("Roasted Chana", "Roasted chana with water or unsweetened tea.", 170, 9, 27, 3, 7),
            "Dinner": _meal("Vegetable Khichdi with Curd", "Vegetable khichdi with curd if suitable.", 410, 15, 67, 9, 8),
        },
        "Day 3": {
            "Breakfast": _meal("Idli and Sambar", "Idli with vegetable sambar.", 295, 10, 56, 4, 7),
            "Mid-morning": _meal("Guava", "One guava, washed and served fresh.", 100, 4, 21, 1, 9),
            "Lunch": _meal("Vegetable Pulao with Dal", "Vegetable pulao with a serving of dal.", 525, 17, 87, 12, 11),
            "Evening": _meal("Peanut Chaat", "Peanuts with chopped onion, tomato and coriander.", 220, 10, 18, 14, 5),
            "Dinner": _meal("Palak Paneer and Chapati", "Palak paneer with chapati.", 455, 24, 45, 20, 8),
        },
        "Day 4": {
            "Breakfast": _meal("Besan Chilla", "Besan chilla with curd if suitable.", 320, 16, 39, 11, 7),
            "Mid-morning": _meal("Orange", "A fresh orange.", 85, 2, 21, 0, 4),
            "Lunch": _meal("Chole, Rice and Salad", "Chole with rice and salad.", 565, 20, 94, 12, 16),
            "Evening": _meal("Roasted Makhana", "Roasted makhana with a light seasoning.", 150, 5, 27, 3, 4),
            "Dinner": _meal("Mixed Vegetable Dalia", "Savory dalia cooked with mixed vegetables.", 375, 13, 67, 7, 10),
        },
        "Day 5": {
            "Breakfast": _meal("Ragi Dosa and Sambar", "Ragi dosa with vegetable sambar.", 330, 10, 58, 7, 8),
            "Mid-morning": _meal("Pear", "One fresh pear.", 100, 1, 27, 0, 6),
            "Lunch": _meal("Paneer, Chapati and Vegetables", "Grilled paneer with chapati and seasonal vegetables.", 520, 27, 58, 19, 11),
            "Evening": _meal("Corn Chaat", "Corn chaat with tomato, coriander and lime.", 180, 6, 36, 3, 5),
            "Dinner": _meal("Moong Dal Khichdi", "Moong dal khichdi with vegetables.", 390, 17, 66, 7, 9),
        },
        "Day 6": {
            "Breakfast": _meal("Vegetable Upma", "Vegetable upma with peas and lemon.", 315, 8, 52, 9, 6),
            "Mid-morning": _meal("Pomegranate", "A small bowl of pomegranate arils.", 145, 3, 33, 2, 7),
            "Lunch": _meal("Dal Tadka, Rice and Vegetables", "Dal tadka with rice and cooked vegetables.", 545, 21, 88, 13, 14),
            "Evening": _meal("Yogurt and Fruit", "Plain yogurt with fruit if suitable for you.", 175, 9, 28, 4, 3),
            "Dinner": _meal("Egg or Paneer Curry and Chapati", "Egg or paneer curry with chapati, based on your preferences.", 445, 23, 47, 18, 7),
        },
        "Day 7": {
            "Breakfast": _meal("Stuffed Vegetable Paratha", "Stuffed vegetable paratha with curd if suitable.", 390, 12, 58, 13, 8),
            "Mid-morning": _meal("Banana and Walnuts", "A banana with a few walnuts.", 220, 5, 32, 10, 5),
            "Lunch": _meal("Lemon Rice and Chana Salad", "Lemon rice with chana salad.", 490, 16, 79, 13, 12),
            "Evening": _meal("Spiced Roasted Makhana", "A small bowl of spiced roasted makhana.", 145, 5, 26, 3, 4),
            "Dinner": _meal("Vegetable Soup and Tofu Chapati", "Vegetable soup with tofu and chapati.", 405, 21, 52, 13, 10),
        },
    }
}

# Assign stable IDs to each record, including repeat dishes on different days.
for _day, _menu in WEEK_ONE_MEALS["week_1"].items():
    for _slot, _record in _menu.items():
        _record["meal_id"] = f"{_day.lower().replace(' ', '-')}-{_slot.lower().replace(' ', '-')}-" + _record["meal_id"]


def _exercise(name, equipment, description):
    return {
        "name": name,
        "equipment": equipment,
        "sets": 3,
        "reps_or_duration": "10-12 reps",
        "rest": "60-90 seconds",
        "description": description,
    }


WEEK_ONE_WORKOUT_SCHEDULE = {
    "Day 1 - Chest and triceps": [
        _exercise("Push-ups", "Bodyweight or bench", "Use an incline variation if needed."),
        _exercise("Bench press", "Bench and light barbell", "Ask a trainer to set the rack and spot you."),
        _exercise("Dumbbell fly", "Dumbbells and bench", "Use a comfortable range without forcing the shoulders."),
        _exercise("Triceps pushdown", "Cable machine", "Keep elbows comfortable and use light resistance."),
    ],
    "Day 2 - Back and biceps": [
        _exercise("Lat pulldown", "Lat pulldown machine", "Pull toward the upper chest; do not pull behind the neck."),
        _exercise("Seated row", "Cable machine", "Sit tall and return the handle under control."),
        _exercise("Dumbbell curl", "Dumbbells", "Keep the movement controlled without swinging."),
    ],
    "Day 3 - Legs": [
        _exercise("Squat", "Bodyweight or light barbell", "Use a comfortable depth and ask a trainer to check your form."),
        _exercise("Leg press", "Leg press machine", "Learn the safety stops and keep knees tracking with toes."),
        _exercise("Lunges", "Bodyweight", "Use support or a shorter range if needed."),
        _exercise("Calf raises", "Bodyweight or light dumbbells", "Hold a stable support when needed."),
    ],
    "Day 4 - Shoulders and abs": [
        _exercise("Shoulder press", "Light dumbbells", "Use a comfortable range without arching your back."),
        _exercise("Lateral raise", "Light dumbbells", "Raise only as high as feels comfortable."),
        _exercise("Plank", "Exercise mat", "Use a shorter hold or knees-down variation if needed."),
        _exercise("Crunch", "Exercise mat", "Move gently and avoid pulling on your neck."),
    ],
    "Day 5 - Full body and cardio": [
        _exercise("Treadmill walk or easy cycling", "Treadmill or exercise bike", "20 minutes at a comfortable pace."),
        _exercise("Bodyweight squat", "Bodyweight", "Use a comfortable range."),
        _exercise("Incline push-up", "Bench", "Choose a height that lets you keep control."),
        _exercise("Light dumbbell row", "Dumbbells", "Use light weights and a stable stance."),
    ],
    "Day 6 - Rest": [],
    "Day 7 - Rest": [],
}


@transaction.atomic
def ensure_week_one_templates():
    diet, _ = DietPlan.objects.get_or_create(
        plan_name=WEEK_ONE_DIET_NAME,
        defaults={
            "goal": "General balanced meal ideas",
            "daily_calories": None,
            "description": "Flexible, general meal ideas for a member's first week.",
        },
    )
    content, created = DietPlanContent.objects.get_or_create(
        plan=diet,
        defaults={
            "meals": WEEK_ONE_MEALS,
            "hydration_guidance": "Drink according to thirst and any guidance from your clinician; fluid needs vary.",
            "additional_notes": (
                "General meal ideas only, not a medical diet or calorie prescription. "
                "Nutrition figures are approximate per-meal estimates. Adapt for allergies, "
                "preferences, health conditions, and dietary restrictions with a qualified nutrition professional."
            ),
        },
    )
    if not created and _is_legacy_repeated_week(content.meals):
        content.meals = WEEK_ONE_MEALS
        content.save(update_fields=["meals"])

    workout, _ = WorkoutPlan.objects.get_or_create(
        title=WEEK_ONE_WORKOUT_TITLE,
        defaults={
            "goal": "Learn beginner exercise form and build a comfortable routine",
            "difficulty_level": "Beginner",
            "description": "Five light sessions with two rest days for the first week.",
        },
    )
    WorkoutPlanContent.objects.get_or_create(
        plan=workout,
        defaults={
            "duration_days": 7,
            "weekly_schedule": WEEK_ONE_WORKOUT_SCHEDULE,
            "trainer_instructions": (
                "Aim for 45-60 minutes including a 5-minute warm-up and gentle stretching after each session. "
                "Use light resistance while learning form with a trainer. Adjust or stop for pain, dizziness, "
                "or other concerning symptoms; adapt the plan to individual limitations."
            ),
        },
    )
    return diet, workout


def _is_legacy_repeated_week(meals):
    week = (meals or {}).get("week_1", {})
    if len(week) != 7:
        return False
    menus = list(week.values())
    return bool(menus) and all(menu == menus[0] for menu in menus[1:]) and all(
        isinstance(value, str) for value in menus[0].values()
    )


@transaction.atomic
def ensure_week_one_assignments(member, start_date=None):
    diet, workout = ensure_week_one_templates()
    start_date = start_date or member.join_date or timezone.localdate()
    today = timezone.localdate()

    has_current_diet = MemberDiet.objects.filter(member=member).filter(
        Q(start_date__isnull=True) | Q(start_date__lte=today)
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    ).exists()
    if not has_current_diet:
        MemberDiet.objects.create(
            member=member,
            diet_plan=diet,
            start_date=start_date,
            notes="Week 1 starter plan. Review dietary needs and allergies before following.",
        )

    has_current_workout = MemberWorkoutAssignment.objects.filter(member=member).filter(
        Q(start_date__lte=today) | Q(start_date__isnull=True, assigned_at__lte=today)
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=today)
    ).exists()
    if not has_current_workout:
        assignment, created = MemberWorkoutAssignment.objects.get_or_create(
            member=member,
            workout=workout,
            defaults={
                "start_date": start_date,
                "notes": "Week 1 starter plan. Ask a trainer to adapt it to your needs.",
            },
        )
        if not created and assignment.end_date is not None:
            assignment.start_date = start_date
            assignment.end_date = None
            assignment.notes = "Week 1 starter plan. Ask a trainer to adapt it to your needs."
            assignment.save(update_fields=["start_date", "end_date", "notes"])
