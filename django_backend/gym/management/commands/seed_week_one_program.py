from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from gym.models import EquipmentCatalogEntry, Member, MemberDiet
from gym.starter_plans import ensure_week_one_assignments, ensure_week_one_templates


EQUIPMENT_GUIDES = [
    {
        "slug": "bench",
        "name": "Bench",
        "category": EquipmentCatalogEntry.Category.STRENGTH,
        "purpose": "A stable surface for supported strength exercises such as presses, rows, and incline push-ups.",
        "muscles_involved": "Depends on the exercise; common bench movements involve the chest, shoulders, arms, back, or legs.",
        "how_it_works": "The padded platform supports the body while the user moves bodyweight, dumbbells, or a barbell through a controlled exercise.",
        "usage_instructions": "Check that the bench is stable and positioned safely. Set it up for the chosen exercise, use a comfortable range, and return weights to their rack.",
        "safety_precautions": "Do not use a loose or damaged bench. Use a spotter and rack safety arms for challenging barbell presses. Keep the surrounding area clear.",
        "benefits": "Provides support and a consistent position for many strength and bodyweight exercises.",
        "trainer_guidance": "Ask a trainer to position the bench, show the setup, and supervise free-weight exercises when needed.",
    },
    {
        "slug": "exercise-mat",
        "name": "Exercise Mat",
        "category": EquipmentCatalogEntry.Category.ACCESSORIES,
        "purpose": "A cushioned, non-slip surface for floor exercises, stretching, and mobility work.",
        "muscles_involved": "Varies by movement; the mat provides a comfortable surface rather than resistance.",
        "how_it_works": "The mat creates a clean, cushioned surface between the user and the floor.",
        "usage_instructions": "Place the mat on a dry, level floor with enough clear space around it. Choose exercises that suit your comfort and ability.",
        "safety_precautions": "Do not use a torn or slippery mat. Keep it away from walkways and wipe it down after use.",
        "benefits": "Improves comfort and helps define a clean space for floor-based movement.",
        "trainer_guidance": "Ask a trainer to suggest comfortable exercise variations and check the surrounding space.",
    },
]


class Command(BaseCommand):
    help = "Create first-week member plans and missing usage guides without adding physical inventory."

    def handle(self, *args, **options):
        created_guides = 0
        existing_guides = 0
        created_diet_assignments = 0
        created_workout_assignments = 0
        today = timezone.localdate()

        with transaction.atomic():
            ensure_week_one_templates()
            for guide in EQUIPMENT_GUIDES:
                _, created = EquipmentCatalogEntry.objects.get_or_create(
                    slug=guide["slug"],
                    defaults=guide,
                )
                if created:
                    created_guides += 1
                else:
                    existing_guides += 1

            for member in Member.objects.filter(status__iexact="active").iterator():
                diet_before = MemberDiet.objects.filter(member=member).count()
                workout_before = member.workout_assignments.count()
                ensure_week_one_assignments(member, start_date=today)
                created_diet_assignments += max(
                    0, MemberDiet.objects.filter(member=member).count() - diet_before
                )
                created_workout_assignments += max(0, member.workout_assignments.count() - workout_before)

        self.stdout.write(self.style.SUCCESS(
            "Week-one setup complete. "
            f"Created {created_guides} equipment guides; left {existing_guides} existing guides unchanged. "
            f"Created {created_diet_assignments} diet and {created_workout_assignments} workout assignments. "
            "No physical equipment inventory or attendance records were added."
        ))
