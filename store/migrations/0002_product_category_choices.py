from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("store", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="product",
            name="category",
            field=models.CharField(
                choices=[
                    ("hoodies", "Hoodies"),
                    ("shoes", "Shoes"),
                    ("socks", "Socks"),
                    ("belts", "Belts"),
                    ("pants", "Pants"),
                    ("t-shirts", "T-Shirts"),
                    ("boxers", "Boxers"),
                    ("sweaters", "Sweaters"),
                    ("jackets", "Jackets"),
                    ("Unisex", "Unisex / Other (existing products)"),
                ],
                default="t-shirts",
                max_length=80,
            ),
        ),
    ]
