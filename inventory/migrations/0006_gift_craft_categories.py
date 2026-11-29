from django.db import migrations


CATEGORY_RENAMES = (
    (
        "Diagnostic Equipment",
        "Gift Packages",
        "Curated gifts for birthdays, celebrations, care packages, and special occasions.",
    ),
    (
        "Reagents & Kits",
        "Gift Add-ons",
        "Personal touches such as greeting cards, treats, keepsakes, and small extras.",
    ),
    (
        "Consumables",
        "Gift Wrapping & Presentation",
        "Gift boxes, wrapping, ribbon, and other finishing touches.",
    ),
)


def rename_categories(apps, schema_editor):
    Category = apps.get_model("inventory", "Category")
    Product = apps.get_model("inventory", "Product")
    database = schema_editor.connection.alias

    for old_name, new_name, description in CATEGORY_RENAMES:
        old_category = Category.objects.using(database).filter(name=old_name).first()
        new_category, _ = Category.objects.using(database).get_or_create(
            name=new_name,
            defaults={"description": description},
        )
        if not new_category.description:
            new_category.description = description
            new_category.save(using=database, update_fields=["description"])

        if old_category and old_category.pk != new_category.pk:
            Product.objects.using(database).filter(category_id=old_category.pk).update(
                category_id=new_category.pk
            )
            old_category.delete(using=database)


class Migration(migrations.Migration):

    dependencies = [
        ("inventory", "0005_remove_sample_prefixes"),
    ]

    operations = [
        migrations.RunPython(rename_categories, migrations.RunPython.noop),
    ]
