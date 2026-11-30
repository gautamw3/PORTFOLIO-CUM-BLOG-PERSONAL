from django.db import migrations, models
import django_ckeditor_5.fields


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0033_alter_skillcategory_category_name"),
    ]

    operations = [
        migrations.CreateModel(
            name="TechnicalProject",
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
                ("project_name", models.CharField(max_length=100)),
                ("domain", models.CharField(max_length=100)),
                ("short_description", models.CharField(max_length=255)),
                ("description", django_ckeditor_5.fields.CKEditor5Field()),
                ("tools_and_technologies_used", models.TextField()),
                ("project_start_date", models.DateField()),
                ("project_end_date", models.DateField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Technical Project",
                "verbose_name_plural": "Technical Projects",
            },
        ),
    ]
