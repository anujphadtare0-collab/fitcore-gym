import uuid
from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from gym.models import (
    Attendance,
    ContactInquiry,
    DietPlan,
    DietPlanContent,
    Equipment,
    Member,
    MemberDiet,
    MemberWorkoutAssignment,
    MembershipPlan,
    Payment,
    Trainer,
    TrainerSchedule,
    WorkoutPlan,
    WorkoutPlanContent,
)


class Command(BaseCommand):
    help = "Add repeatable, synthetic FitCore demo records without changing existing records."

    def handle(self, *args, **options):
        today = timezone.localdate()
        counts = {}

        def ensure(label, model, lookup, defaults):
            summary = counts.setdefault(label, {"created": 0, "existing": 0})
            record, created = model.objects.get_or_create(**lookup, defaults=defaults)
            summary["created" if created else "existing"] += 1
            return record

        with transaction.atomic():
            plans = {}
            for name, days, price, description in [
                ("Basic", 30, "999.00", "A flexible monthly membership to build a consistent gym routine."),
                ("Premium", 30, "1999.00", "More coaching and class access to keep your progress moving."),
                ("Annual", 365, "8999.00", "A full year of training with our best long-term value."),
                ("Performance", 30, "2499.00", "Focused coaching and a personalized approach to performance."),
            ]:
                plans[name] = ensure(
                    "Membership plans",
                    MembershipPlan,
                    {"name": name},
                    {
                        "duration_days": days,
                        "price": price,
                        "description": description,
                        "is_active": True,
                    },
                )

            trainers = {}
            for name, email, specialization, experience in [
                ("Demo Coach Alex", "demo.coach.alex@example.test", "Strength and conditioning", 6),
                ("Demo Coach Sam", "demo.coach.sam@example.test", "Cardio and mobility", 4),
            ]:
                trainers[email] = ensure(
                    "Trainers",
                    Trainer,
                    {"email": email},
                    {
                        "trainer_name": name,
                        "specialization": specialization,
                        "experience": experience,
                        "status": "Active",
                    },
                )

            member_specs = [
                ("demo.member.01@example.test", "Demo Member One", "Other", "Basic", "Active", 18),
                ("demo.member.02@example.test", "Demo Member Two", "Female", "Performance", "Active", 42),
                ("demo.member.03@example.test", "Demo Member Three", "Male", "Annual", "Active", 210),
                ("demo.member.04@example.test", "Demo Member Four", "Female", "Basic", "Active", 7),
                ("demo.member.05@example.test", "Demo Member Five", "Other", "Performance", "Inactive", -5),
            ]
            members = []
            for index, (email, name, gender, plan_name, status, days_remaining) in enumerate(member_specs):
                members.append(ensure(
                    "Members",
                    Member,
                    {"email": email},
                    {
                        "full_name": name,
                        "gender": gender,
                        "join_date": today - timedelta(days=90 + index * 12),
                        "membership_type": plan_name,
                        "membership_end": today + timedelta(days=days_remaining),
                        "status": status,
                    },
                ))

            workout_specs = [
                (
                    "Demo: Foundation Strength",
                    "Build a steady strength routine",
                    "Beginner",
                    trainers["demo.coach.alex@example.test"],
                    "Practice comfortable, controlled movements and ask a trainer to check your setup.",
                    {"Monday": ["Bodyweight squat", "Incline push-up"], "Wednesday": ["Glute bridge", "Bird dog"], "Friday": ["Light dumbbell row", "Box squat"]},
                ),
                (
                    "Demo: Cardio Foundations",
                    "Build a consistent cardio habit",
                    "Beginner",
                    trainers["demo.coach.sam@example.test"],
                    "Choose a comfortable pace, take breaks as needed, and stop if you feel unwell.",
                    {"Monday": ["Stationary bike"], "Wednesday": ["Treadmill walk"], "Saturday": ["Rowing machine basics"]},
                ),
                (
                    "Demo: Mobility and Balance",
                    "Practice gentle mobility and balance",
                    "Beginner",
                    trainers["demo.coach.sam@example.test"],
                    "Use a stable support when needed and keep each movement within a comfortable range.",
                    {"Tuesday": ["Shoulder circles", "Supported balance"], "Thursday": ["Hip mobility", "Calf stretch"]},
                ),
            ]
            workouts = []
            for title, goal, difficulty, trainer, instructions, sessions in workout_specs:
                weekly_schedule = {day: sessions.get(day, []) for day in (
                    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
                )}
                workout = ensure(
                    "Workout plans",
                    WorkoutPlan,
                    {"title": title},
                    {
                        "trainer": trainer,
                        "goal": goal,
                        "difficulty_level": difficulty,
                        "description": "Sample training plan for FitCore demo data.",
                    },
                )
                workouts.append(workout)
                ensure(
                    "Workout plan details",
                    WorkoutPlanContent,
                    {"plan": workout},
                    {
                        "duration_days": 28,
                        "weekly_schedule": weekly_schedule,
                        "trainer_instructions": instructions,
                    },
                )

            diet_specs = [
                (
                    "Demo: Balanced Basics",
                    "General balanced meal ideas",
                    {
                        "breakfast": "Oats with fruit, or a familiar breakfast you enjoy.",
                        "morning_snack": "Fruit or another snack that suits your preferences.",
                        "lunch": "Rice or bread with vegetables and a protein you enjoy.",
                        "evening_snack": "A light snack of your choice.",
                        "dinner": "A balanced meal based on your usual preferences.",
                    },
                ),
                (
                    "Demo: Plant-Forward Choices",
                    "Plant-forward meal ideas",
                    {
                        "breakfast": "Poha or oats with fruit.",
                        "morning_snack": "Fruit or roasted chana.",
                        "lunch": "Dal, rice or roti, and seasonal vegetables.",
                        "evening_snack": "A snack that fits your preferences.",
                        "dinner": "A familiar meal with lentils, beans, or paneer and vegetables.",
                    },
                ),
                (
                    "Demo: Active Day Ideas",
                    "Flexible meal ideas for active days",
                    {
                        "breakfast": "A familiar breakfast with a source of protein.",
                        "morning_snack": "Fruit or yogurt, if suitable for you.",
                        "lunch": "A regular balanced meal with vegetables and a protein choice.",
                        "evening_snack": "A light snack and water as desired.",
                        "dinner": "A comfortable meal based on your usual food choices.",
                    },
                ),
            ]
            diets = []
            for name, goal, meals in diet_specs:
                diet = ensure(
                    "Diet plans",
                    DietPlan,
                    {"plan_name": name},
                    {
                        "goal": goal,
                        "daily_calories": None,
                        "description": "Sample meal ideas only; review allergies and individual needs with a qualified nutrition professional.",
                    },
                )
                diets.append(diet)
                ensure(
                    "Diet plan details",
                    DietPlanContent,
                    {"plan": diet},
                    {
                        "meals": meals,
                        "hydration_guidance": "Drink according to thirst and your professional guidance.",
                        "additional_notes": "Demo content only. Confirm allergies, preferences, and individual needs before use.",
                    },
                )

            for index, member in enumerate(members):
                workout = workouts[index % len(workouts)]
                ensure(
                    "Workout assignments",
                    MemberWorkoutAssignment,
                    {"member": member, "workout": workout},
                    {"notes": "Demo assignment; review with the assigned trainer."},
                )
                diet = diets[index % len(diets)]
                ensure(
                    "Diet assignments",
                    MemberDiet,
                    {"member": member, "diet_plan": diet, "start_date": today - timedelta(days=7)},
                    {
                        "end_date": today + timedelta(days=21),
                        "notes": "Demo assignment; confirm allergies and preferences with a qualified nutrition professional.",
                    },
                )

                for visit in range(2):
                    visit_date = today - timedelta(days=(index + visit * 2) % 7)
                    start_hour = 7 + index
                    in_time = time(hour=start_hour, minute=15)
                    ensure(
                        "Attendance records",
                        Attendance,
                        {"member": member, "visit_date": visit_date, "in_time": in_time},
                        {
                            "out_time": time(hour=start_hour + 1, minute=10),
                            "status": "Present",
                        },
                    )

                amount = plans[member_specs[index][3]].price
                ensure(
                    "Payments",
                    Payment,
                    {"reference": f"DEMO-PAYMENT-{index + 1:04d}"},
                    {
                        "member": member,
                        "amount": amount,
                        "payment_date": today - timedelta(days=index * 5),
                        "method": ["UPI", "Card", "UPI", "Cash", "UPI"][index],
                        "status": "Pending" if index == 4 else "Paid",
                    },
                )

            equipment_specs = [
                ("Treadmill", "Cardio", "Good", 80),
                ("Exercise Bike", "Cardio", "Good", 110),
                ("Dumbbells", "Free Weights", "Excellent", 45),
                ("Cable Crossover", "Strength", "Needs Maintenance", 150),
            ]
            for index, (name, category, condition, days_since_service) in enumerate(equipment_specs):
                ensure(
                    "Equipment inventory",
                    Equipment,
                    {"equipment_name": name},
                    {
                        "category": category,
                        "purchase_date": today - timedelta(days=500 + index * 30),
                        "last_maintenance_date": today - timedelta(days=days_since_service),
                        "next_maintenance_date": today - timedelta(days=1) if condition == "Needs Maintenance" else today + timedelta(days=90),
                        "condition_status": condition,
                        "notes": "Demo data for inventory and maintenance workflow.",
                    },
                )

            for index, trainer in enumerate(trainers.values()):
                for day_offset, hour in ((index + 1, 10), (index + 3, 14)):
                    schedule_date = today + timedelta(days=day_offset)
                    ensure(
                        "Trainer schedules",
                        TrainerSchedule,
                        {
                            "trainer": trainer,
                            "schedule_date": schedule_date,
                            "start_time": time(hour=hour),
                            "activity": f"Demo: Coaching block {day_offset}",
                        },
                        {"end_time": time(hour=hour + 1)},
                    )

            for index, (name, email, subject) in enumerate([
                ("Demo Visitor One", "demo.visitor.01@example.test", "Demo: Membership information"),
                ("Demo Visitor Two", "demo.visitor.02@example.test", "Demo: Trainer availability"),
            ]):
                submission_id = uuid.uuid5(uuid.NAMESPACE_URL, f"fitcore-demo-inquiry-{index + 1}")
                ensure(
                    "Contact inquiries",
                    ContactInquiry,
                    {"submission_id": submission_id},
                    {
                        "name": name,
                        "email": email,
                        "subject": subject,
                        "message": "Synthetic demo inquiry. No reply is expected.",
                        "status": ContactInquiry.Status.UNREAD if index == 0 else ContactInquiry.Status.READ,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Demo data is ready. Existing records were not updated."))
        for label, summary in counts.items():
            self.stdout.write(
                f"{label}: {summary['created']} created, {summary['existing']} already present"
            )
