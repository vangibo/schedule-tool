from django.db import migrations

RLS_TABLES = [
    'schedule_classtemplate',
    'schedule_gymclass',
    'schedule_scheduleauditlog',
    'gyms_gymmembership',
    'gyms_gyminvitation',
    'gyms_gymlocation',
    'gyms_classcategory',
    'gyms_coachavailability',
]


def enable_postgresql_rls(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    with schema_editor.connection.cursor() as cursor:
        for table in RLS_TABLES:
            policy_name = f'tenant_isolation_{table}'
            cursor.execute(f'ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;')
            cursor.execute(f'DROP POLICY IF EXISTS {policy_name} ON {table};')
            cursor.execute(
                f"""
                CREATE POLICY {policy_name} ON {table}
                USING (
                    current_setting('app.rls_bypass', true) = 'on'
                    OR NULLIF(current_setting('app.current_gym_id', true), '') IS NULL
                    OR gym_id = current_setting('app.current_gym_id', true)::bigint
                )
                WITH CHECK (
                    current_setting('app.rls_bypass', true) = 'on'
                    OR NULLIF(current_setting('app.current_gym_id', true), '') IS NULL
                    OR gym_id = current_setting('app.current_gym_id', true)::bigint
                );
                """
            )


def disable_postgresql_rls(apps, schema_editor):
    if schema_editor.connection.vendor != 'postgresql':
        return
    with schema_editor.connection.cursor() as cursor:
        for table in RLS_TABLES:
            policy_name = f'tenant_isolation_{table}'
            cursor.execute(f'DROP POLICY IF EXISTS {policy_name} ON {table};')
            cursor.execute(f'ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;')


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0004_alter_classtemplate_gym_alter_gymclass_gym_and_more'),
    ]

    operations = [
        migrations.RunPython(enable_postgresql_rls, disable_postgresql_rls),
    ]
