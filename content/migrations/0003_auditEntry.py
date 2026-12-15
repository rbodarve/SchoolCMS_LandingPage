from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('content', '0002_requestAttempt'),
    ]

    operations = [
        migrations.CreateModel(
            name='AuditEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('username', models.CharField(max_length=150)),
                ('action', models.CharField(max_length=30)),
                ('itemType', models.CharField(max_length=30)),
                ('itemName', models.CharField(max_length=200)),
                ('recordedAt', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'ordering': ['-id'],
                'default_permissions': [],
            },
        ),
    ]
