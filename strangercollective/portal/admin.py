from django.contrib import admin

from .models import Deliverable, DownloadLog, Issue, Project, ProjectAccess


class AccessInline(admin.TabularInline):
    model = ProjectAccess
    extra = 1
    autocomplete_fields = ['user']


class IssueInline(admin.TabularInline):
    model = Issue
    extra = 0
    show_change_link = True


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'client')
    search_fields = ('code', 'name', 'client')
    inlines = [AccessInline, IssueInline]


class DeliverableInline(admin.TabularInline):
    model = Deliverable
    extra = 1
    fields = ('title', 'file', 'restricted')


@admin.register(Issue)
class IssueAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'date', 'published', 'n_files')
    list_filter = ('published', 'project')
    actions = ['publish', 'unpublish']
    inlines = [DeliverableInline]

    @admin.display(description='Files')
    def n_files(self, obj):
        return obj.deliverables.count()

    @admin.action(description='Publish selected issues to clients')
    def publish(self, request, queryset):
        queryset.update(published=True)

    @admin.action(description='Hide selected issues from clients')
    def unpublish(self, request, queryset):
        queryset.update(published=False)


@admin.register(DownloadLog)
class DownloadLogAdmin(admin.ModelAdmin):
    list_display = ('when', 'user', 'deliverable')
    list_filter = ('user', 'deliverable__issue__project')
    date_hierarchy = 'when'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
