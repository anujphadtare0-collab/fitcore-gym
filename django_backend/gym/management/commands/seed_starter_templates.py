from django.core.management.base import BaseCommand
from django.db import transaction

from gym.models import DietPlan, DietPlanContent, WorkoutPlan, WorkoutPlanContent


class Command(BaseCommand):
    help = "Add shared starter diet and workout templates without assigning them to members."

    def handle(self, *args, **options):
        counts = {"created": 0, "existing": 0}

        def ensure(model, lookup, defaults):
            item, created = model.objects.get_or_create(**lookup, defaults=defaults)
            counts["created" if created else "existing"] += 1
            return item

        diet_templates = [
            (
                "Starter Template: Balanced Meal Ideas",
                "Flexible balanced meal ideas",
                {
                    "breakfast": "Choose a familiar breakfast with fruit or vegetables if suitable.",
                    "morning_snack": "Optional snack that fits your preferences.",
                    "lunch": "A familiar meal with vegetables and a protein choice.",
                    "evening_snack": "Optional snack based on your routine.",
                    "dinner": "A comfortable, balanced meal based on your usual foods.",
                },
            ),
            (
                "Starter Template: Plant-Forward Meal Ideas",
                "Flexible plant-forward meal ideas",
                {
                    "breakfast": "Poha, oats, or another familiar breakfast.",
                    "morning_snack": "Fruit, roasted chana, or an option that suits you.",
                    "lunch": "Dal, rice or roti, and seasonal vegetables.",
                    "evening_snack": "Optional snack that fits your preferences.",
                    "dinner": "A familiar meal with lentils, beans, tofu, or paneer and vegetables.",
                },
            ),
        ]
        workout_templates = [
            (
                "Starter Template: Foundation Movement",
                "Build a steady beginner routine",
                {
                    "Monday": ["Comfortable bodyweight squat", "Incline push-up"],
                    "Wednesday": ["Glute bridge", "Bird dog"],
                    "Friday": ["Light dumbbell row", "Supported step-up"],
                },
            ),
            (
                "Starter Template: Cardio Foundations",
                "Build a comfortable cardio habit",
                {
                    "Monday": ["Easy stationary bike"],
                    "Wednesday": ["Comfortable treadmill walk"],
                    "Saturday": ["Easy rowing machine practice"],
                },
            ),
        ]

        with transaction.atomic():
            for name, goal, meals in diet_templates:
                plan = ensure(
                    DietPlan,
                    {"plan_name": name},
                    {
                        "goal": goal,
                        "daily_calories": None,
                        "description": "Unassigned starter template. Review member preferences, allergies, and individual needs before use.",
                    },
                )
                ensure(
                    DietPlanContent,
                    {"plan": plan},
                    {
                        "meals": meals,
                        "hydration_guidance": "Follow thirst and qualified professional guidance.",
                        "additional_notes": "Template only; adapt for the member and review allergies with a qualified nutrition professional. No calorie target is set.",
                    },
                )

            for title, goal, sessions in workout_templates:
                schedule = {
                    day: sessions.get(day, [])
                    for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
                }
                plan = ensure(
                    WorkoutPlan,
                    {"title": title},
                    {
                        "goal": goal,
                        "difficulty_level": "Beginner",
                        "description": "Unassigned starter template. Review readiness and exercise limitations before use.",
                    },
                )
                ensure(
                    WorkoutPlanContent,
                    {"plan": plan},
                    {
                        "duration_days": 28,
                        "weekly_schedule": schedule,
                        "trainer_instructions": "Adjust exercises and recovery to the member. Use comfortable ranges, request supervision, and stop if unwell.",
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Starter templates complete. Created {counts['created']} records; "
                f"left {counts['existing']} existing records unchanged. No members were assigned."
            )
        )
