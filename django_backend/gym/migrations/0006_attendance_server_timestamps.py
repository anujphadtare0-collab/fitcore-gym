from django.db import migrations


def add_server_timestamp_columns(apps, schema_editor):
    connection = schema_editor.connection
    table = "attendance"
    if table not in set(connection.introspection.table_names()):
        return
    quote = schema_editor.quote_name
    with connection.cursor() as cursor:
        cursor.execute(f"SHOW COLUMNS FROM {quote(table)}")
        columns = {row[0] for row in cursor.fetchall()}
        for column in ("check_in_at", "check_out_at"):
            if column not in columns:
                cursor.execute(f"ALTER TABLE {quote(table)} ADD COLUMN {quote(column)} datetime NULL")


class Migration(migrations.Migration):
    dependencies = [("gym", "0005_member_plans_equipment_maintenance")]
    operations = [migrations.RunPython(add_server_timestamp_columns, migrations.RunPython.noop)]
