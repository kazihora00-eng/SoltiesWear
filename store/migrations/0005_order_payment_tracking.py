from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("store", "0004_order_orderitem")]

    operations = [
        migrations.AddField(
            model_name="order",
            name="gateway_transaction_id",
            field=models.CharField(blank=True, max_length=120),
        ),
        migrations.AddField(
            model_name="order",
            name="payment_status",
            field=models.CharField(
                choices=[
                    ("unpaid", "Unpaid"), ("pending", "Pending"),
                    ("paid", "Paid"), ("failed", "Failed"), ("refunded", "Refunded"),
                ],
                default="unpaid",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="order",
            name="stock_deducted",
            field=models.BooleanField(default=False),
        ),
    ]
