from django.db import migrations, models


def clear_legacy_static_avatars(apps, schema_editor):
    profile = apps.get_model('core', 'Profile')
    profile.objects.filter(avatar__startswith='img/').update(avatar='')


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='avatar',
            field=models.ImageField(
                blank=True,
                upload_to='avatars/',
                verbose_name='аватар',
            ),
        ),
        migrations.RunPython(
            clear_legacy_static_avatars,
            migrations.RunPython.noop,
        ),
    ]
