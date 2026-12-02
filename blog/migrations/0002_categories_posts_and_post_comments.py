from django.db import migrations, models
import django.db.models.deletion
import django_ckeditor_5.fields
from django.utils import timezone


POSTS = (
    {
        "title": "A practical guide to reliable Django APIs",
        "slug": "reliable-django-apis",
        "category": "engineering-notes",
        "excerpt": (
            "Build predictable endpoints by validating at the boundary, "
            "keeping business rules focused, and designing failure responses."
        ),
        "read_time_minutes": 8,
        "content": """
            <p>Reliable APIs are built from predictable boundaries. Validate incoming
            data before it reaches application logic, keep business decisions focused,
            and make failure states clear to both callers and maintainers.</p>
            <figure>
              <svg viewBox="0 0 760 150" role="img" aria-labelledby="api-flow-title">
                <title id="api-flow-title">Four stages in a reliable API request</title>
                <rect x="8" y="30" width="160" height="82" rx="14" fill="#edf2ff" stroke="#244bd2"/>
                <rect x="205" y="30" width="160" height="82" rx="14" fill="#e8faf6" stroke="#087e70"/>
                <rect x="402" y="30" width="160" height="82" rx="14" fill="#f3edff" stroke="#6941a5"/>
                <rect x="599" y="30" width="153" height="82" rx="14" fill="#fff5e8" stroke="#a65c00"/>
                <g fill="#172033" font-family="Arial,sans-serif" font-size="16" font-weight="700" text-anchor="middle">
                  <text x="88" y="78">Request</text>
                  <text x="285" y="78">Validate</text>
                  <text x="482" y="78">Apply rule</text>
                  <text x="675" y="78">Respond</text>
                </g>
                <g stroke="#64748b" stroke-width="3" marker-end="url(#api-arrow)">
                  <path d="M170 71h30"/><path d="M367 71h30"/><path d="M564 71h30"/>
                </g>
                <defs>
                  <marker id="api-arrow" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
                    <path d="M0 0L8 4L0 8z" fill="#64748b"/>
                  </marker>
                </defs>
              </svg>
              <figcaption>Keep every request boundary explicit and testable.</figcaption>
            </figure>
            <h2>Validate input at the boundary</h2>
            <p>Even requests from your own frontend should be treated as untrusted.
            Django forms and serializers provide a consistent place to reject malformed
            input and return actionable field errors.</p>
            <pre><code>def create_note(request):
    form = NoteForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    note = note_service.create(
        title=form.cleaned_data["title"],
        author=request.user,
    )
    return JsonResponse({"id": note.pk}, status=201)</code></pre>
            <h2>Make failures part of the design</h2>
            <p>Distinguish invalid input from missing resources and unexpected server
            errors. Log the details your team needs, return stable messages to clients,
            and avoid broad exception handling that hides defects.</p>
            <h2>Test observable behavior</h2>
            <p>Test response status codes, returned data, and validation behavior. These
            focused tests protect the contract while leaving implementation details free
            to evolve.</p>
        """,
    },
    {
        "title": "Mutable default arguments: why the same list keeps showing up",
        "slug": "mutable-default-arguments",
        "category": "python",
        "excerpt": (
            "A list or dictionary default is created once, not once per call. "
            "Here is how to spot and fix state leaking between function calls."
        ),
        "read_time_minutes": 5,
        "content": """
            <p>One of Python's most surprising everyday bugs comes from using a
            mutable object such as a list or dictionary as a default argument. Python
            evaluates default values when it defines the function, so every call
            shares the same object.</p>
            <figure>
              <svg viewBox="0 0 720 190" role="img" aria-labelledby="shared-list-title">
                <title id="shared-list-title">Two function calls append to one shared default list</title>
                <rect x="24" y="28" width="190" height="58" rx="12" fill="#edf2ff" stroke="#244bd2"/>
                <rect x="24" y="106" width="190" height="58" rx="12" fill="#edf2ff" stroke="#244bd2"/>
                <rect x="460" y="58" width="226" height="78" rx="14" fill="#fff5e8" stroke="#a65c00"/>
                <g fill="#172033" font-family="Arial,sans-serif" font-size="15" font-weight="700" text-anchor="middle">
                  <text x="119" y="63">Call 1: "python"</text>
                  <text x="119" y="141">Call 2: "django"</text>
                  <text x="573" y="91">Shared default list</text>
                  <text x="573" y="116">["python", "django"]</text>
                </g>
                <g stroke="#64748b" stroke-width="2.5" marker-end="url(#list-arrow)">
                  <path d="M220 57h224"/><path d="M220 135h224"/>
                </g>
                <defs>
                  <marker id="list-arrow" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
                    <path d="M0 0L8 4L0 8z" fill="#64748b"/>
                  </marker>
                </defs>
              </svg>
              <figcaption>Both calls mutate the same object when a list is used as the default.</figcaption>
            </figure>
            <h2>The state leak</h2>
            <p>This function keeps appending to one shared list. A later call can see
            values added by an earlier call, which makes the function's behavior
            depend on call history.</p>
            <pre><code>def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags

add_tag("python")  # ["python"]
add_tag("django")  # ["python", "django"]</code></pre>
            <h2>Use None as the sentinel</h2>
            <p>Use an immutable sentinel as the default, then create the mutable value
            inside the function. Each call now receives its own list unless the caller
            explicitly supplies one.</p>
            <pre><code>def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags</code></pre>
            <p>This pattern also works for dictionaries and sets. It preserves
            intentional caller-provided state while preventing accidental sharing.</p>
            <h2>When shared state is intentional</h2>
            <p>If a function truly needs state across calls, make that state explicit:
            use an object, a closure, or a cache with a clear lifecycle. An implicit
            mutable default is difficult for readers and tests to reason about.</p>
        """,
    },
    {
        "title": "Python's is vs ==: avoid identity-comparison bugs",
        "slug": "python-is-vs-equality",
        "category": "python",
        "excerpt": (
            "Use equality to compare values and identity only when you mean the "
            "very same object. Learn why `is` can behave inconsistently."
        ),
        "read_time_minutes": 5,
        "content": """
            <p>Python has two operators that look similar but answer different
            questions. <code>==</code> asks whether two values are equal.
            <code>is</code> asks whether both names refer to the exact same object.</p>
            <figure>
              <svg viewBox="0 0 720 160" role="img" aria-labelledby="identity-title">
                <title id="identity-title">Equal lists can be different objects</title>
                <rect x="40" y="35" width="235" height="84" rx="14" fill="#edf2ff" stroke="#244bd2"/>
                <rect x="445" y="35" width="235" height="84" rx="14" fill="#edf2ff" stroke="#244bd2"/>
                <g fill="#172033" font-family="Arial,sans-serif" font-size="16" font-weight="700" text-anchor="middle">
                  <text x="157" y="69">left → [1, 2]</text>
                  <text x="562" y="69">right → [1, 2]</text>
                  <text x="360" y="91" fill="#087e70">equal values (==)</text>
                  <text x="360" y="139" fill="#8b2f48">different identities (is False)</text>
                </g>
                <path d="M279 76h156" stroke="#087e70" stroke-width="2" stroke-dasharray="7 6"/>
              </svg>
              <figcaption>Equality compares contents; identity compares object references.</figcaption>
            </figure>
            <h2>Compare values with equality</h2>
            <p>Small integers and some strings may be reused internally by Python.
            That can make identity comparisons appear to work in a quick experiment,
            but it is not a guarantee about equal values.</p>
            <pre><code>left = [1, 2]
right = [1, 2]

print(left == right)  # True: equal contents
print(left is right)  # False: separate list objects</code></pre>
            <h2>Use identity for None</h2>
            <p><code>None</code> is a singleton, so the idiomatic check is
            <code>value is None</code> (or <code>value is not None</code>). For strings,
            numbers, collections, and other values, use equality or a domain-specific
            predicate.</p>
            <pre><code>if result is None:
    handle_missing_result()

if status == "ready":
    start_processing()</code></pre>
            <h2>A quick rule of thumb</h2>
            <p>Use <code>is</code> when object identity itself is the requirement,
            especially for <code>None</code>. Use <code>==</code> when you care about
            the value. This keeps conditions portable and avoids relying on
            implementation details.</p>
        """,
    },
)


def create_seed_content(apps, schema_editor):
    BlogCategory = apps.get_model("blog", "BlogCategory")
    BlogPost = apps.get_model("blog", "BlogPost")
    BlogComment = apps.get_model("blog", "BlogComment")

    category_specs = {
        "engineering-notes": (
            "Engineering Notes",
            "Practical articles about reliable software engineering.",
        ),
        "python": (
            "Python",
            "Common Python pitfalls and patterns for everyday development.",
        ),
    }
    categories = {}
    alias = schema_editor.connection.alias
    category_manager = BlogCategory.objects.using(alias)
    for slug, (name, description) in category_specs.items():
        categories[slug], _ = category_manager.get_or_create(
            slug=slug,
            defaults={"name": name, "description": description},
        )

    posts = {}
    post_manager = BlogPost.objects.using(alias)
    for post_data in POSTS:
        post = post_data.copy()
        category_slug = post.pop("category")
        post["category_id"] = categories[category_slug].pk
        post["published_at"] = timezone.now()
        posts[post["slug"]], _ = post_manager.get_or_create(
            slug=post["slug"],
            defaults={**post, "is_published": True},
        )

    comments = BlogComment.objects.using(alias).all()
    for comment in comments.iterator():
        linked_post = posts.get(comment.article_slug, posts["reliable-django-apis"])
        comment.post_id = linked_post.pk
        comment.save(update_fields=["post"])


def restore_comment_slugs(apps, schema_editor):
    BlogComment = apps.get_model("blog", "BlogComment")
    alias = schema_editor.connection.alias
    comments = BlogComment.objects.using(alias).select_related("post")
    for comment in comments.iterator():
        comment.article_slug = comment.post.slug
        comment.save(update_fields=["article_slug"])


class Migration(migrations.Migration):
    dependencies = [
        ("blog", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="BlogCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(max_length=120, unique=True)),
                ("description", models.CharField(blank=True, max_length=240)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "blog category",
                "verbose_name_plural": "blog categories",
                "ordering": ["name"],
            },
        ),
        migrations.CreateModel(
            name="BlogPost",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("title", models.CharField(max_length=200)),
                ("slug", models.SlugField(max_length=220, unique=True)),
                ("excerpt", models.TextField(max_length=400)),
                (
                    "content",
                    django_ckeditor_5.fields.CKEditor5Field(config_name="extends"),
                ),
                ("read_time_minutes", models.PositiveSmallIntegerField(default=5)),
                ("is_published", models.BooleanField(default=False)),
                ("published_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "category",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="posts",
                        to="blog.blogcategory",
                    ),
                ),
            ],
            options={
                "verbose_name": "blog post",
                "verbose_name_plural": "blog posts",
                "ordering": ["-published_at", "-created_at"],
            },
        ),
        migrations.AddField(
            model_name="blogcomment",
            name="post",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="comments",
                to="blog.blogpost",
            ),
        ),
        migrations.RunPython(create_seed_content, restore_comment_slugs),
        migrations.RemoveField(
            model_name="blogcomment",
            name="article_slug",
        ),
        migrations.AlterField(
            model_name="blogcomment",
            name="post",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="comments",
                to="blog.blogpost",
            ),
        ),
    ]
