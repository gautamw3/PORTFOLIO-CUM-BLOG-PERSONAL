from django.db import migrations, models


CATEGORY_LABELS = {
    "PLBE": "Programming languages",
    "PLFE": "Frontend Programming languages",
    "FRME": "Frameworks",
    "DBMS": "Databases",
    "OPRS": "Operating systems",
    "MCHL": "Machine learning",
    "NLPR": "Natural language processing",
    "WEBT": "Web Technologies",
    "DVPS": "DevOps",
    "VCS": "Version Control System",
    "AGIL": "Agile Development Tools",
}


def expand_category_names(apps, schema_editor):
    SkillCategory = apps.get_model("portfolio", "SkillCategory")
    for code, label in CATEGORY_LABELS.items():
        SkillCategory.objects.using(schema_editor.connection.alias).filter(
            category_name=code
        ).update(category_name=label)


class Migration(migrations.Migration):
    dependencies = [
        ("portfolio", "0038_alter_technicalproject_domain"),
    ]

    operations = [
        migrations.AlterField(
            model_name="skillcategory",
            name="category_name",
            field=models.CharField(max_length=100),
        ),
        migrations.RunPython(expand_category_names),
    ]
