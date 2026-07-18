from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Vendor, Tender, Bid, TenderApplication, Skill, VendorProfile, Project, ProjectTask, CategoryMilestone

class CategoryAdmin(admin.ModelAdmin):
  list_display = ('name',)
  search_fields = ('name',)

class VendorAdmin(admin.ModelAdmin):
  list_display = ('name', 'email', 'phone', 'address', 'created_at')  
  search_fields = ('name', 'email')
  list_filter = ('created_at',)


class TenderAdmin(admin.ModelAdmin):
  list_display = ('reference_no', 'title', 'status', 'opening_date', 'created_at', 'closing_date')
  search_fields = ('reference_no', 'title')
  list_filter = ('status', 'category', 'created_at')


class BidAdmin(admin.ModelAdmin):
  list_display = ('vendor', 'tender', 'amount', 'submitted_at', 'status', 'proposal')
  search_fields = ('vendor__name', 'tender__title')
  list_filter = ('tender', 'vendor', 'status')  



class TenderApplicationAdmin(admin.ModelAdmin):
    list_display = ('tender', 'applicant', 'vendor_link', 'proposed_amount', 'status', 'submitted_at')
    # ... other settings ...

    def vendor_link(self, obj):
        # We check if a vendor profile exists
        if obj.vendor:
            # FIX: Use obj.vendor.id and a field that EXISTS, like the applicant's username
            display_name = obj.applicant.username 
            
            return format_html(
                '<a href="/admin/tenders/vendorprofile/{}/change/" target="_blank">View {} Profile</a>',
                obj.vendor.id, display_name
            )
        return "No Vendor Profile"
    
    vendor_link.short_description = "Vendor Profile"

class ProjectTaskInline(admin.TabularInline):
    model = ProjectTask
    extra = 0  
    fields = ('title', 'is_finished', 'evidence', 'updated_at')
    readonly_fields = ('updated_at',)

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('tender', 'awarded_to', 'status', 'contract_value', 'start_date')
    list_filter = ('status', 'start_date')
    search_fields = ('tender__title', 'awarded_to__username', 'tender__reference_no')
    inlines = [ProjectTaskInline]
    
    fieldsets = (
        ('Core Information', {
            'fields': ('tender', 'awarded_to', 'application', 'status')
        }),
        ('Financials & Timing', {
            'fields': ('contract_value', 'start_date', 'completion_date')
        }),
        ('Closure & Invoicing', {
            'fields': ('final_invoice',),
            'classes': ('collapse',)
        }),
    )
    readonly_fields = ('start_date',)

@admin.register(ProjectTask)
class ProjectTaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'is_finished', 'updated_at')
    list_filter = ('is_finished', 'project__tender')
    search_fields = ('title', 'project__tender__title')


@admin.register(CategoryMilestone)
class CategoryMilestoneAdmin(admin.ModelAdmin):
    list_display = ('category', 'title', 'allocated_percentage', 'order')
    list_filter = ('category',)    

admin.site.register(Category, CategoryAdmin)
admin.site.register(Tender, TenderAdmin)
admin.site.register(Bid, BidAdmin)  
admin.site.register(TenderApplication, TenderApplicationAdmin)
admin.site.register(Skill)
admin.site.register(VendorProfile)
