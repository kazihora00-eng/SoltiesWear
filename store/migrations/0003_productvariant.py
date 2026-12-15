from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("store", "0002_product_category_choices")]
    operations = [
        migrations.CreateModel(
            name="ProductVariant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("size", models.CharField(choices=[("XS", "XS"), ("S", "S"), ("M", "M"), ("L", "L"), ("XL", "XL"), ("XXL", "XXL"), ("XXXL", "XXXL"), ("Free Size", "Free Size")], max_length=20)),
                ("color", models.CharField(choices=[("Black", "Black"), ("White", "White"), ("Red", "Red"), ("Blue", "Blue"), ("Navy", "Navy"), ("Grey", "Grey"), ("Green", "Green"), ("Brown", "Brown"), ("Beige", "Beige"), ("Pink", "Pink"), ("Yellow", "Yellow"), ("Other", "Other")], max_length=30)),
                ("stock", models.PositiveIntegerField(default=0, help_text="यो Size र Color को बाँकी संख्या")),
                ("sku", models.CharField(blank=True, max_length=64)),
                ("product", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="variants", to="store.product")),
            ],
            options={"ordering": ["size", "color"]},
        ),
        migrations.AddConstraint(
            model_name="productvariant",
            constraint=models.UniqueConstraint(fields=("product", "size", "color"), name="unique_product_size_color"),
        ),
    ]
