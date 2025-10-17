from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

User = get_user_model()


class BodyWeight(models.Model):
    """
    Model for tracking body weight measurements over time.
    
    This model allows users to track their weight progress with additional
    context like body fat percentage, notes, and photos.
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='body_weights',
        verbose_name=_('user')
    )
    
    weight = models.DecimalField(
        _('weight'),
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(20.0, message=_('Weight must be at least 20 kg')),
            MaxValueValidator(500.0, message=_('Weight must be less than 500 kg'))
        ],
        help_text=_('Weight in kilograms')
    )
    
    body_fat_percentage = models.DecimalField(
        _('body fat percentage'),
        max_digits=4,
        decimal_places=1,
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1.0, message=_('Body fat must be at least 1%')),
            MaxValueValidator(100.0, message=_('Body fat must be less than 100%'))
        ],
        help_text=_('Body fat percentage (optional)')
    )
    
    measurement_date = models.DateTimeField(
        _('measurement date'),
        help_text=_('Date and time of measurement')
    )
    
    notes = models.TextField(
        _('notes'),
        max_length=1000,
        blank=True,
        help_text=_('Additional notes about this measurement')
    )
    
    # Photo fields (commented out since Pillow is not installed)
    # front_photo = models.ImageField(
    #     _('front photo'),
    #     upload_to='body_weight_photos/',
    #     blank=True,
    #     null=True,
    #     help_text=_('Front view photo')
    # )
    # 
    # side_photo = models.ImageField(
    #     _('side photo'),
    #     upload_to='body_weight_photos/',
    #     blank=True,
    #     null=True,
    #     help_text=_('Side view photo')
    # )
    
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    
    class Meta:
        verbose_name = _('Body Weight')
        verbose_name_plural = _('Body Weights')
        ordering = ['-measurement_date']
        unique_together = ['user', 'measurement_date']
    
    def __str__(self):
        return f"{self.user.email} - {self.weight}kg on {self.measurement_date.strftime('%Y-%m-%d')}"
    
    def clean(self):
        """Custom validation for the model."""
        super().clean()
        
        # Ensure measurement_date is not in the future
        from django.utils import timezone
        if self.measurement_date > timezone.now():
            raise ValidationError(_('Measurement date cannot be in the future'))
    
    def get_weight_change(self, previous_weight=None):
        """
        Calculate weight change from previous measurement.
        
        Args:
            previous_weight: Previous weight value (optional). If not provided,
                           will get the most recent previous measurement.
        
        Returns:
            float: Weight change in kg (positive for gain, negative for loss)
            None: If no previous measurement found
        """
        if previous_weight is None:
            previous_entry = BodyWeight.objects.filter(
                user=self.user,
                measurement_date__lt=self.measurement_date
            ).order_by('-measurement_date').first()
            
            if previous_entry:
                previous_weight = previous_entry.weight
            else:
                return None
        
        if previous_weight:
            return float(self.weight - previous_weight)
        return None
    
    def get_weight_change_percentage(self, previous_weight=None):
        """
        Calculate weight change percentage from previous measurement.
        
        Args:
            previous_weight: Previous weight value (optional)
        
        Returns:
            float: Weight change percentage
            None: If no previous measurement found
        """
        change = self.get_weight_change(previous_weight)
        if change is None or previous_weight is None:
            return None
        
        if previous_weight == 0:
            return None
        
        return (change / float(previous_weight)) * 100
    
    def get_bmi(self, height_meters=None):
        """
        Calculate BMI (Body Mass Index).
        
        Args:
            height_meters: Height in meters. If not provided, user should have
                          a height field in their profile.
        
        Returns:
            float: BMI value
            None: If height not provided
        """
        if height_meters is None:
            # Try to get height from user profile (assuming user has height field)
            # This would need to be implemented based on your user model
            return None
        
        if height_meters <= 0:
            return None
        
        return float(self.weight) / (height_meters ** 2)
    
    def get_bmi_category(self, height_meters=None):
        """
        Get BMI category based on calculated BMI.
        
        Args:
            height_meters: Height in meters
        
        Returns:
            str: BMI category
            None: If BMI cannot be calculated
        """
        bmi = self.get_bmi(height_meters)
        if bmi is None:
            return None
        
        if bmi < 18.5:
            return _('Underweight')
        elif 18.5 <= bmi < 25:
            return _('Normal weight')
        elif 25 <= bmi < 30:
            return _('Overweight')
        else:
            return _('Obese')


class WeightGoal(models.Model):
    """
    Model for tracking user's weight goals.
    """
    
    GOAL_TYPES = [
        ('lose', _('Lose Weight')),
        ('gain', _('Gain Weight')),
        ('maintain', _('Maintain Weight')),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='weight_goal',
        verbose_name=_('user')
    )
    
    goal_type = models.CharField(
        _('goal type'),
        max_length=10,
        choices=GOAL_TYPES,
        default='maintain'
    )
    
    target_weight = models.DecimalField(
        _('target weight'),
        max_digits=5,
        decimal_places=2,
        validators=[
            MinValueValidator(20.0, message=_('Target weight must be at least 20 kg')),
            MaxValueValidator(500.0, message=_('Target weight must be less than 500 kg'))
        ],
        help_text=_('Target weight in kilograms')
    )
    
    target_date = models.DateField(
        _('target date'),
        help_text=_('Date by which you want to reach your target weight')
    )
    
    weekly_goal = models.DecimalField(
        _('weekly goal'),
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_('Weekly weight change goal in kg (positive for gain, negative for loss)')
    )
    
    is_active = models.BooleanField(_('active'), default=True)
    
    created_at = models.DateTimeField(_('created at'), auto_now_add=True)
    updated_at = models.DateTimeField(_('updated at'), auto_now=True)
    
    class Meta:
        verbose_name = _('Weight Goal')
        verbose_name_plural = _('Weight Goals')
    
    def __str__(self):
        return f"{self.user.email} - {self.get_goal_type_display()}: {self.target_weight}kg"
    
    def get_progress_percentage(self):
        """
        Calculate progress towards goal based on latest weight measurement.
        
        Returns:
            float: Progress percentage (0-100)
            None: If no weight measurements found
        """
        latest_weight = BodyWeight.objects.filter(
            user=self.user
        ).order_by('-measurement_date').first()
        
        if not latest_weight:
            return None
        
        if self.goal_type == 'maintain':
            # For maintenance, progress is based on stability
            return 100.0  # Always 100% for maintenance goals
        
        # Get starting weight (first measurement)
        starting_weight = BodyWeight.objects.filter(
            user=self.user
        ).order_by('measurement_date').first()
        
        if not starting_weight:
            return None
        
        if self.goal_type == 'lose':
            total_change = float(starting_weight.weight - self.target_weight)
            current_change = float(starting_weight.weight - latest_weight.weight)
        else:  # gain
            total_change = float(self.target_weight - starting_weight.weight)
            current_change = float(latest_weight.weight - starting_weight.weight)
        
        if total_change == 0:
            return 100.0
        
        progress = (current_change / total_change) * 100
        return max(0, min(100, progress))  # Clamp between 0 and 100
    
    def get_weeks_remaining(self):
        """
        Calculate weeks remaining until target date.
        
        Returns:
            int: Weeks remaining
            None: If target date is in the past
        """
        from django.utils import timezone
        today = timezone.now().date()
        
        if self.target_date <= today:
            return None
        
        delta = self.target_date - today
        return delta.days // 7
