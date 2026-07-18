from django.db import migrations

def create_default_skills(apps, schema_editor):
    # We get the Skill model from the versioned app registry
    Skill = apps.get_model('tenders', 'Skill')
    
    # These are the 10 categories we discussed
    categories = [
        "ICT Services",
        "Construction & Renovations",
        "Consultancy",
        "Supply of Office Stationery",
        "Furniture & Fittings",
        "Lab Equipment & Chemicals",
        "Catering & Hospitality",
        "Security Services",
        "Electrical Works",
        "Other"
    ]

    for name in categories:
        Skill.objects.get_or_create(name=name)

class Migration(migrations.Migration):

    dependencies = [
        ('tenders', '0010_vendorprofile_email_vendorprofile_phone_no_and_more'), 
    ]

    operations = [
        migrations.RunPython(create_default_skills),
    ]