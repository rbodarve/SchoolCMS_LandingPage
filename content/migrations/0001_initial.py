import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='ContactMessage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('senderFirstName', models.CharField(max_length=80)),
                ('senderLastName', models.CharField(max_length=80)),
                ('senderEmail', models.EmailField(max_length=254)),
                ('messageText', models.TextField(max_length=2000)),
                ('receivedAt', models.DateTimeField(auto_now_add=True)),
                ('isRead', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['-receivedAt'],
            },
        ),
        migrations.CreateModel(
            name='Event',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('published', 'Published')], default='draft', max_length=10)),
                ('updatedAt', models.DateTimeField(auto_now=True)),
                ('eventTitle', models.CharField(max_length=200)),
                ('eventLocation', models.CharField(max_length=200)),
                ('startsAt', models.DateTimeField()),
            ],
            options={
                'ordering': ['startsAt'],
            },
        ),
        migrations.CreateModel(
            name='News',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('published', 'Published')], default='draft', max_length=10)),
                ('updatedAt', models.DateTimeField(auto_now=True)),
                ('newsTitle', models.CharField(max_length=200)),
                ('newsBody', models.TextField()),
                ('newsImage', models.ImageField(blank=True, upload_to='news/')),
                ('publishDate', models.DateField(default=django.utils.timezone.localdate)),
            ],
            options={
                'verbose_name_plural': 'news',
                'ordering': ['-publishDate', '-id'],
            },
        ),
        migrations.CreateModel(
            name='Program',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('published', 'Published')], default='draft', max_length=10)),
                ('updatedAt', models.DateTimeField(auto_now=True)),
                ('programName', models.CharField(max_length=150)),
                ('programLevel', models.CharField(choices=[('undergraduate', 'Undergraduate'), ('graduate', 'Graduate'), ('certificate', 'Certificate')], max_length=20)),
                ('programSummary', models.TextField(max_length=400)),
                ('programImage', models.ImageField(blank=True, upload_to='programs/')),
                ('displayOrder', models.PositiveIntegerField(default=0)),
            ],
            options={
                'ordering': ['displayOrder', 'programName'],
            },
        ),
        migrations.CreateModel(
            name='SiteSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('schoolName', models.CharField(max_length=150)),
                ('schoolTagline', models.CharField(max_length=200)),
                ('heroHeading', models.CharField(max_length=150)),
                ('heroText', models.TextField(max_length=400)),
                ('heroImage', models.ImageField(blank=True, upload_to='site/')),
                ('aboutHeading', models.CharField(max_length=150)),
                ('aboutText', models.TextField()),
                ('aboutImage', models.ImageField(blank=True, upload_to='site/')),
                ('addressComplete', models.CharField(max_length=250)),
                ('zipCode', models.CharField(max_length=10)),
                ('phoneNumber', models.CharField(max_length=40)),
                ('schoolEmail', models.EmailField(max_length=254)),
            ],
            options={
                'verbose_name_plural': 'site settings',
                'permissions': [('publish_content', 'Can publish content')],
            },
        ),
        migrations.CreateModel(
            name='Testimonial',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('published', 'Published')], default='draft', max_length=10)),
                ('updatedAt', models.DateTimeField(auto_now=True)),
                ('studentFirstName', models.CharField(max_length=80)),
                ('studentLastName', models.CharField(max_length=80)),
                ('studentCourse', models.CharField(max_length=150)),
                ('quoteText', models.TextField(max_length=400)),
                ('studentPhoto', models.ImageField(blank=True, upload_to='testimonials/')),
            ],
            options={
                'ordering': ['studentLastName', 'studentFirstName'],
            },
        ),
    ]
