from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.db.models import Avg, Min, Max, Count

from .models import BodyWeight, WeightGoal


@admin.register(BodyWeight)
class BodyWeightAdmin(admin.ModelAdmin):
    """Admin configuration for BodyWeight model."""
    
    list_display = (
        'user_email', 'weight', 'body_fat_percentage', 'measurement_date',
        'weight_change_display', 'bmi_display', 'created_at'
    )
    list_filter = (
        'measurement_date', 'created_at', 'user__is_staff', 'user__is_active'
    )
    search_fields = (
        'user__email', 'user__username', 'user__first_name', 'user__last_name',
        'notes'
    )
    date_hierarchy = 'measurement_date'
    ordering = ['-measurement_date']
    
    readonly_fields = (
        'created_at', 'updated_at', 'weight_change_display', 
        'bmi_display', 'weight_change_percentage_display'
    )
    
    fieldsets = (
        (_('User Information'), {
            'fields': ('user',)
        }),
        (_('Weight Measurement'), {
            'fields': ('weight', 'body_fat_percentage', 'measurement_date')
        }),
        (_('Additional Information'), {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        (_('Calculated Fields'), {
            'fields': (
                'weight_change_display', 'weight_change_percentage_display',
                'bmi_display'
            ),
            'classes': ('collapse',),
            'description': _('Automatically calculated values')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        """Display user email with link to user admin."""
        return format_html(
            '<a href="/admin/users/customuser/{}/change/">{}</a>',
            obj.user.pk, obj.user.email
        )
    user_email.short_description = _('User')
    user_email.admin_order_field = 'user__email'
    
    def weight_change_display(self, obj):
        """Display weight change with color coding."""
        change = obj.get_weight_change()
        if change is None:
            return _('No previous measurement')
        
        color = 'green' if change > 0 else 'red' if change < 0 else 'gray'
        sign = '+' if change > 0 else ''
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}{:.1f} kg</span>',
            color, sign, change
        )
    weight_change_display.short_description = _('Weight Change')
    
    def weight_change_percentage_display(self, obj):
        """Display weight change percentage."""
        percentage = obj.get_weight_change_percentage()
        if percentage is None:
            return _('N/A')
        
        color = 'green' if percentage > 0 else 'red' if percentage < 0 else 'gray'
        sign = '+' if percentage > 0 else ''
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}{:.1f}%</span>',
            color, sign, percentage
        )
    weight_change_percentage_display.short_description = _('Weight Change %')
    
    def bmi_display(self, obj):
        """Display BMI with category."""
        # For demo purposes, assuming average height of 1.75m
        # In real implementation, this should come from user profile
        bmi = obj.get_bmi(1.75)
        if bmi is None:
            return _('N/A')
        
        category = obj.get_bmi_category(1.75)
        color = 'green' if category == _('Normal weight') else 'orange'
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.1f} ({})</span>',
            color, bmi, category
        )
    bmi_display.short_description = _('BMI')
    
    def get_queryset(self, request):
        """Optimize queries."""
        return super().get_queryset(request).select_related('user')
    
    def get_readonly_fields(self, request, obj=None):
        """Make some fields readonly when editing."""
        if obj:  # Editing existing object
            return self.readonly_fields + ('user',)
        return self.readonly_fields


@admin.register(WeightGoal)
class WeightGoalAdmin(admin.ModelAdmin):
    """Admin configuration for WeightGoal model."""
    
    list_display = (
        'user_email', 'goal_type', 'target_weight', 'target_date',
        'progress_display', 'weekly_goal', 'is_active', 'created_at'
    )
    list_filter = (
        'goal_type', 'is_active', 'target_date', 'created_at'
    )
    search_fields = (
        'user__email', 'user__username', 'user__first_name', 'user__last_name'
    )
    date_hierarchy = 'target_date'
    ordering = ['-created_at']
    
    readonly_fields = (
        'created_at', 'updated_at', 'progress_display', 
        'weeks_remaining_display', 'current_weight_display'
    )
    
    fieldsets = (
        (_('User Information'), {
            'fields': ('user',)
        }),
        (_('Goal Details'), {
            'fields': ('goal_type', 'target_weight', 'target_date', 'weekly_goal')
        }),
        (_('Status'), {
            'fields': ('is_active',)
        }),
        (_('Progress Information'), {
            'fields': (
                'progress_display', 'current_weight_display', 
                'weeks_remaining_display'
            ),
            'classes': ('collapse',),
            'description': _('Automatically calculated progress information')
        }),
        (_('Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def user_email(self, obj):
        """Display user email with link to user admin."""
        return format_html(
            '<a href="/admin/users/customuser/{}/change/">{}</a>',
            obj.user.pk, obj.user.email
        )
    user_email.short_description = _('User')
    user_email.admin_order_field = 'user__email'
    
    def progress_display(self, obj):
        """Display progress with visual indicator."""
        progress = obj.get_progress_percentage()
        if progress is None:
            return _('No weight measurements')
        
        # Color coding based on progress
        if progress >= 100:
            color = 'green'
            status = _('✓ Goal Reached!')
        elif progress >= 75:
            color = 'blue'
            status = _('Almost there!')
        elif progress >= 50:
            color = 'orange'
            status = _('Good progress')
        elif progress >= 25:
            color = 'yellow'
            status = _('Getting started')
        else:
            color = 'red'
            status = _('Just beginning')
        
        # Create a simple progress bar
        bar_width = min(100, max(0, progress))
        progress_bar = format_html(
            '<div style="width: 100px; background-color: #ddd; border-radius: 3px;">'
            '<div style="width: {}%; background-color: {}; height: 20px; border-radius: 3px;"></div>'
            '</div>',
            bar_width, color
        )
        
        return format_html(
            '<div>{}<br>{} {:.1f}%</div>',
            progress_bar, status, progress
        )
    progress_display.short_description = _('Progress')
    
    def current_weight_display(self, obj):
        """Display current weight."""
        latest_weight = BodyWeight.objects.filter(
            user=obj.user
        ).order_by('-measurement_date').first()
        
        if latest_weight:
            return format_html(
                '{} kg<br><small>{}</small>',
                latest_weight.weight,
                latest_weight.measurement_date.strftime('%Y-%m-%d')
            )
        return _('No measurements')
    current_weight_display.short_description = _('Current Weight')
    
    def weeks_remaining_display(self, obj):
        """Display weeks remaining with color coding."""
        weeks = obj.get_weeks_remaining()
        if weeks is None:
            return _('Target date passed')
        
        if weeks <= 0:
            return format_html(
                '<span style="color: red; font-weight: bold;">{} {}</span>',
                abs(weeks), _('weeks overdue')
            )
        elif weeks <= 4:
            return format_html(
                '<span style="color: orange; font-weight: bold;">{} {}</span>',
                weeks, _('weeks')
            )
        else:
            return format_html(
                '<span style="color: green;">{} {}</span>',
                weeks, _('weeks')
            )
    weeks_remaining_display.short_description = _('Time Remaining')
    
    def get_queryset(self, request):
        """Optimize queries."""
        return super().get_queryset(request).select_related('user')
    
    def get_readonly_fields(self, request, obj=None):
        """Make some fields readonly when editing."""
        if obj:  # Editing existing object
            return self.readonly_fields + ('user',)
        return self.readonly_fields


# Customize admin site headers
admin.site.site_header = _('LiftStrict Administration')
admin.site.site_title = _('LiftStrict Admin')
admin.site.index_title = _('Welcome to LiftStrict Administration')
