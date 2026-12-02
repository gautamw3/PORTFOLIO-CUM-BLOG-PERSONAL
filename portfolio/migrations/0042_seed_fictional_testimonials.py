from django.db import migrations


SAMPLE_REVIEWS = (
    (
        "Aanya Menon",
        "Gautam has a strong grasp of Python and Django, and he explains architectural choices in a way that makes trade-offs easy to understand. His approach is thoughtful, practical, and focused on building systems that remain maintainable as requirements grow.",
    ),
    (
        "Daniel Mercer",
        "The API design was clear and consistent, with careful attention to validation and error handling. I was especially impressed by the way complex requirements were translated into a straightforward implementation without overengineering the solution.",
    ),
    (
        "Farah Siddiqui",
        "Gautam brings a calm, methodical approach to challenging technical work. His experience with cloud-native systems and AWS comes through in the way he considers reliability, deployment, and operational needs alongside the code itself.",
    ),
    (
        "Mateo Alvarez",
        "What stands out is the combination of backend depth and genuine care for the people using the product. The proposed improvements were technically sound, clearly explained, and grounded in the needs of the team and its users.",
    ),
    (
        "Kavita Rao",
        "Gautam is excellent at breaking down large engineering problems into manageable steps. His Python and Django recommendations were specific, easy to act on, and supported by a clear understanding of long-term maintenance.",
    ),
    (
        "Omar Haddad",
        "The delivery process felt organized from the outset. Communication was consistent, risks were raised early, and the final design balanced performance, security, and simplicity rather than optimizing for just one dimension.",
    ),
    (
        "Sofia Bennett",
        "I appreciated Gautam's ability to connect application-level design with deployment and infrastructure. His perspective on AWS, CI/CD, and observability helped make the overall solution more dependable and easier to operate.",
    ),
    (
        "Arjun Nair",
        "Gautam takes the time to understand the underlying problem before suggesting a solution. The resulting backend design was clean and well structured, with sensible boundaries and a practical plan for evolving it over time.",
    ),
    (
        "Grace Kim",
        "His technical judgment is balanced and pragmatic. He can discuss API design, data modeling, and system reliability in detail while keeping the conversation accessible to colleagues with different levels of experience.",
    ),
    (
        "Zain Malik",
        "The code review feedback was precise and constructive. Rather than focusing on style alone, Gautam highlighted meaningful improvements around edge cases, reliability, and the clarity of the implementation.",
    ),
    (
        "Olivia Carter",
        "Gautam combines hands-on Python expertise with a broader understanding of software delivery. His recommendations helped clarify priorities and move the work forward without compromising maintainability.",
    ),
    (
        "Rahul Desai",
        "His experience with distributed services and cloud deployments shows in the questions he asks. He considers failure modes, scaling needs, and how a system will be supported after launch, not just how quickly it can be built.",
    ),
    (
        "Nadia Rahman",
        "Gautam communicates technical decisions clearly and treats collaboration as part of the engineering work. The solution was carefully structured, and the reasoning behind key choices was easy for the whole team to follow.",
    ),
    (
        "Ethan Brooks",
        "The backend implementation demonstrated a solid understanding of Django, data integrity, and API behavior. The result was dependable and readable, with sensible safeguards around invalid input and unexpected conditions.",
    ),
    (
        "Meera Iyer",
        "I was impressed by Gautam's practical approach to cloud migrations and automation. He identified the important operational details early and laid out a measured path that kept reliability and maintainability in view.",
    ),
    (
        "Lucas Ferreira",
        "Gautam is thoughtful about both system design and execution. He turns ambiguous requests into clear technical steps, checks assumptions, and keeps communication open as the implementation develops.",
    ),
    (
        "Chloe Martin",
        "His attention to detail is matched by a strong sense of proportion. Gautam knows when a problem needs a robust architectural answer and when a smaller, clearer change is the better engineering choice.",
    ),
    (
        "Imran Qureshi",
        "The guidance around performance and reliability was detailed without being theoretical. Gautam connected the technical recommendations to practical monitoring and deployment considerations that teams can actually maintain.",
    ),
    (
        "Priya Kulkarni",
        "Gautam is a dependable technical partner who listens carefully and communicates openly. His experience across Python, APIs, and cloud services helped shape an approach that was both realistic and forward-looking.",
    ),
    (
        "Marcus Reed",
        "The work reflected strong engineering fundamentals: clear interfaces, thoughtful error handling, and an understanding of how individual changes affect the wider system. The collaboration was professional and well organized.",
    ),
    (
        "Leila Haddad",
        "Gautam brings a useful mix of technical depth and clear communication. He makes complex backend and infrastructure topics understandable, then follows through with practical, maintainable implementation choices.",
    ),
)


def seed_fictional_reviews(apps, schema_editor):
    Review = apps.get_model("portfolio", "Review")
    database = schema_editor.connection.alias
    Review.objects.using(database).bulk_create(
        [
            Review(
                reviewer_name=name,
                reviewer_rating="5",
                review_description=description,
                is_approved=True,
                is_sample=True,
            )
            for name, description in SAMPLE_REVIEWS
        ]
    )


def remove_fictional_reviews(apps, schema_editor):
    Review = apps.get_model("portfolio", "Review")
    Review.objects.using(schema_editor.connection.alias).filter(is_sample=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("portfolio", "0041_update_testimonials"),
    ]

    operations = [
        migrations.RunPython(seed_fictional_reviews, remove_fictional_reviews),
    ]
