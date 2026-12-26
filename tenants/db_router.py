
class TenantDatabaseRouter:

    central_apps = {'tenants'}

    def db_for_read(self, model, **hints):
        if model._meta.app_label in self.central_apps:
            return 'central'

        return 'default'

    def db_for_write(self, model, **hints):
        if model._meta.app_label in self.central_apps:
            return 'central'

        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        db1 = self._get_database(obj1)
        db2 = self._get_database(obj2)

        return db1 == db2

    def allow_migrate(self, db, app_label, model_name=None, **hints):

        if app_label in self.central_apps:
            return db == 'central'

        return db == 'default'

    def _get_database(self, obj):
        if obj._meta.app_label in self.central_apps:
            return 'central'

        return 'default'
