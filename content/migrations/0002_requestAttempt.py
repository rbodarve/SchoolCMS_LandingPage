from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('content', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='RequestAttempt',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('attemptType', models.CharField(max_length=20)),
                ('clientAddress', models.CharField(max_length=45)),
                ('attemptedAt', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
        ),
    ]
