from django.db import migrations


SERVICE_PAGES = [
    {
        "title": "Custom Software Development",
        "slug": "custom-software-development",
        "tagline": "Purpose-built web software designed around your workflows, users, and practical constraints.",
        "summary": "Plan and deliver web applications that solve a defined business problem, with clear scope, maintainable code, and a sensible path for future change.",
        "seo_title": "Custom Software Development | Gautam Kumar",
        "seo_description": "Custom web application development focused on clear requirements, secure engineering, maintainability, and practical delivery.",
        "display_order": 1,
        "content": """
<h2>Software shaped around the work</h2>
<p>When off-the-shelf tools do not fit a process, custom software can connect the people, data, and systems involved. Work starts by understanding the desired outcome, users, existing systems, and constraints before settling on an implementation.</p>
<h2>A practical delivery approach</h2>
<ul>
<li>Clarify requirements, priorities, and acceptance criteria.</li>
<li>Design the application structure, data model, and integration boundaries.</li>
<li>Build in reviewable increments with automated checks and deployment planning.</li>
<li>Document operation and maintenance needs so the application can evolve.</li>
</ul>
<p>Security should be part of the development process rather than a final-stage add-on. The <a href="https://csrc.nist.gov/pubs/sp/800/218/final" target="_blank" rel="noopener noreferrer">NIST Secure Software Development Framework</a> provides a useful set of practices for integrating security into the software development lifecycle.</p>
<h2>Start with a conversation</h2>
<p>Share the problem you are trying to solve, who will use the software, and any systems or deadlines that matter. We can then discuss a realistic scope and next steps.</p>
""",
        "is_published": True,
    },
    {
        "title": "Python & Django Application Development",
        "slug": "python-django-development",
        "tagline": "Develop and extend Python web applications and APIs with a focus on clarity, reliability, and maintainability.",
        "summary": "Build or improve Django applications, data-backed workflows, and APIs using established framework practices and a testable development process.",
        "seo_title": "Python & Django Development | Gautam Kumar",
        "seo_description": "Python and Django development for web applications, APIs, integrations, and maintainable backend systems.",
        "display_order": 2,
        "content": """
<h2>Build on proven framework capabilities</h2>
<p>Django provides a mature foundation for data-driven web applications. I can help plan a new project or extend an existing one, including application structure, models, admin workflows, forms, APIs, and integrations.</p>
<h2>Engineering work can include</h2>
<ul>
<li>Application and API design aligned to user and business requirements.</li>
<li>Data models, migrations, permissions, and backend workflows.</li>
<li>Automated tests and improvements to existing code quality.</li>
<li>Deployment preparation, configuration review, and operational documentation.</li>
</ul>
<p>For production readiness, Django documents important configuration topics in its <a href="https://docs.djangoproject.com/en/stable/howto/deployment/checklist/" target="_blank" rel="noopener noreferrer">deployment checklist</a>. Database changes should also be managed deliberately using <a href="https://docs.djangoproject.com/en/stable/topics/migrations/" target="_blank" rel="noopener noreferrer">Django migrations</a>.</p>
<h2>For new and existing projects</h2>
<p>Whether you are starting with a short brief or inheriting a running application, the first step is to understand the current state and agree on a manageable, testable next increment.</p>
""",
        "is_published": True,
    },
    {
        "title": "Software Support & Maintenance",
        "slug": "software-support-maintenance",
        "tagline": "Keep existing applications understandable, supported, and ready for change.",
        "summary": "Get help investigating defects, maintaining dependencies, improving observability, and planning safe updates for software already in use.",
        "seo_title": "Software Support & Maintenance | Gautam Kumar",
        "seo_description": "Ongoing application support and maintenance, including defect investigation, dependency updates, and release readiness.",
        "display_order": 3,
        "content": """
<h2>Dependable care for software in use</h2>
<p>Applications need attention after launch: dependencies change, user needs evolve, and production issues require careful investigation. Support begins with understanding the system, its operating environment, and the level of service the team needs.</p>
<h2>Typical maintenance activities</h2>
<ul>
<li>Investigate bugs and trace behavior across application components.</li>
<li>Plan framework and dependency updates with relevant tests.</li>
<li>Review logs, error reporting, configuration, and backup or recovery practices.</li>
<li>Improve documentation and release procedures to reduce operational uncertainty.</li>
</ul>
<p>Maintenance work should be prioritized and released with an appropriate validation plan. Django's <a href="https://docs.djangoproject.com/en/stable/internals/release-process/" target="_blank" rel="noopener noreferrer">release process</a> explains supported versions and release cadence; the <a href="https://docs.djangoproject.com/en/stable/howto/deployment/checklist/" target="_blank" rel="noopener noreferrer">deployment checklist</a> is a helpful reference when reviewing production configuration.</p>
<h2>Set expectations clearly</h2>
<p>Support arrangements should define scope, access, priorities, communication, and response expectations up front. Share your current pain points and operating context to begin that discussion.</p>
""",
        "is_published": True,
    },
    {
        "title": "Legacy Modernization & API Integration",
        "slug": "legacy-modernization-api-integration",
        "tagline": "Improve existing systems incrementally and connect services without losing sight of security or continuity.",
        "summary": "Assess legacy applications, plan lower-risk modernization steps, and integrate APIs with explicit attention to contracts, access control, and failure handling.",
        "seo_title": "Legacy Modernization & API Integration | Gautam Kumar",
        "seo_description": "Incremental legacy application modernization and secure API integration, planned around system dependencies and business continuity.",
        "display_order": 4,
        "content": """
<h2>Modernize with the existing system in view</h2>
<p>Replacing a legacy application all at once can be costly and disruptive. A measured approach starts with the current architecture, dependencies, operational risks, and the changes that would provide the most value.</p>
<h2>Incremental improvement</h2>
<ul>
<li>Map critical workflows, data ownership, and system boundaries.</li>
<li>Identify practical steps such as test coverage, dependency updates, modularization, or data migration.</li>
<li>Use clear API contracts and plan for timeouts, retries, and partial failures.</li>
<li>Review authentication, authorization, input validation, and sensitive-data handling.</li>
</ul>
<p>API integrations require security controls at the object, function, and data levels. The <a href="https://owasp.org/www-project-api-security/" target="_blank" rel="noopener noreferrer">OWASP API Security project</a> summarizes common API risks and is a useful starting point for a review.</p>
<h2>Plan around continuity</h2>
<p>Modernization should account for deployment, rollback, observability, and the needs of users who depend on the existing system. Describe the systems involved and the outcome you want; the next step is a scoped assessment, not an assumed rewrite.</p>
""",
        "is_published": True,
    },
]


def create_service_pages(apps, schema_editor):
    ServicePage = apps.get_model("services", "ServicePage")
    for page in SERVICE_PAGES:
        defaults = {key: value for key, value in page.items() if key != "slug"}
        ServicePage.objects.get_or_create(slug=page["slug"], defaults=defaults)


class Migration(migrations.Migration):
    dependencies = [
        ("services", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_service_pages, migrations.RunPython.noop),
    ]
