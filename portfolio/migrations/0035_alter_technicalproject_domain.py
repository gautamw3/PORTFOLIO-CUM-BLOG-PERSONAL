from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0034_technicalproject"),
    ]

    operations = [
        migrations.AlterField(
            model_name="technicalproject",
            name="domain",
            field=models.CharField(
                choices=[
                    ("BFSI", "BFSI"),
                    ("HEALTH_CARE_LIFE_SCIENCES", "Health Care & Life Sciences"),
                    ("RETAIL_E_COMMERCE", "Retail & E-Commerce"),
                    ("AUTOMOTIVE", "Automotive"),
                    ("AEROSPACE_MANUFACTURING", "Aerospace & Manufacturing"),
                    ("TELECOMMUNICATIONS_MEDIA", "Telecommunications & Media"),
                    ("EDTECH_GOVTECH_TRAVEL", "EdTech, GovTech & Travel"),
                ],
                max_length=30,
            ),
        ),
    ]
