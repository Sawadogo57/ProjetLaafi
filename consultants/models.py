from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import RegexValidator,MaxValueValidator,MaxLengthValidator,MinValueValidator, ValidationError 
from django.utils import timezone
import uuid
from django.db.models import Avg
User = get_user_model()


class Speciality(models.Model):
    
    "medical speciality"
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name_plural = "Specialities"
        db_table = "Specialities"
        ordering = ['name']

    def __str__(self):
        return self.name
    
class ConsultantProfile(models.Model):
    """Profile model for medical consultants."""
    CONSULTATION_TYPE_CHOICES = [
        ('video', 'Video Consultation'),
        ('audio', 'Audio only'),
        ('chat', 'Chat Consultation'),
        ('all', 'All Types' ),
    ]
    
    id=models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='consultant_profile', limit_choices_to={'role': 'consultant'})
    speciality = models.ForeignKey(Speciality, on_delete=models.PROTECT, related_name='consultants')
    license_number = models.CharField(max_length=100, unique=True)
    years_of_experience = models.PositiveIntegerField(validators=[MaxValueValidator(100)], null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='consultant_avatars/', null=True, blank=True)
    medical_degree = models.CharField(max_length=200, blank=True)
    board_certifications = models.JSONField(default=list, blank=True)
    additional_qualifications = models.JSONField(default=list, blank=True)
    phone_regex = RegexValidator(regex=r'^\+?\d{8,15}$', message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.")
    phone_number= models.CharField(validators=[phone_regex], max_length=17, blank=True)
    clinic_name = models.CharField(max_length=200, blank=True)
    clinic_address = models.TextField(blank=True)
    clinic_city = models.CharField(max_length=100, blank=True)
    clinic_country = models.CharField(max_length=100, blank=True)
    is_available = models.BooleanField(default=True)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, blank=True, validators=[MaxValueValidator(10000)])
    consultation_duration = models.PositiveIntegerField(default=30, help_text="Duration in minutes", validators=[MaxValueValidator(240)])
    consultation_type = models.CharField(max_length=10, choices=CONSULTATION_TYPE_CHOICES, default='all')
    languages_spoken = models.JSONField(default=list, blank=True)
    availability_schedule = models.JSONField(default=dict, blank=True, help_text="JSON structure defining weekly availability")
    
    rating = models.FloatField(max_digits=3, decimal_places=2, default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    total_consultations = models.PositiveIntegerField(default=0)
    total_reviews = models.PositiveIntegerField(default=0)
    
    is_verified = models.BooleanField(default=False)
    verification_date = models.DateTimeField(null=True, blank=True)
    is_featured = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ConsultantProfile'
        verbose_name = 'Consultant Profile'
        verbose_name_plural = 'Consultant Profiles'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['speciality']),
            models.Index(fields=['is_available', 'is_verified']),
            models.Index(fields=['rating']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Dr.{self.user.full_name} - {self.speciality.name}"
    
    @property
    def avtar_url(self):
        if self.avatar and hasattr(self.avatar, 'url'):
            return self.avatar.url
        return None
    
    def verify_consultant(self):
        """Mark the consultant as verified."""
        self.is_verified = True
        self.verification_date = timezone.now()
        self.save(update_fields=['is_verified', 'verification_date'])
        
    def update_rating(self, new_rating):    
        """Update the consultant's rating based on a new review."""
        
        Avg_rating = self.rewiews.aggregate(Avg('rating'))['rating__avg']
        
        if Avg_rating:
            self.rating = round(Avg_rating, 2)
            self.save(update_fields=['rating'])
                
    def clean(self):
        """Custom validation logic."""
        if self.user.role != 'consultant':
            raise ValidationError("Associated user must have the role of 'consultant'.")    

class ConsultantReview(models.Model):
        
        RATING_CHOICES = [(i,f"{i} Star {'s' if i!=1 else ''}") for i in range(1,6)]  
        id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
        consultant = models.ForeignKey(ConsultantProfile, on_delete=models.CASCADE, related_name='rewiews')
        patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consultant_reviews  ', limit_choices_to={'role': 'patient'})
        rating = models.PositiveIntegerField(choices=RATING_CHOICES)
        review_text = models.TextField(max_length=1000, blank=True)   
        is_verified = models.BooleanField(default=False)
        is_anonymous = models.BooleanField(default=False)
        created_at = models.DateTimeField(auto_now_add=True)
        
        class Meta:
            db_table = 'ConsultantReview'
            unique_together = ('consultant', 'patient')
            ordering = ['-created_at']
            
            indexes = [
                models.Index(fields=['consultant','rating']),
                models.Index(fields=['created_at']),
            ]
            
        def __str__(self):
            patient_name = "Anonymous" if self.is_anonymous else self.patient.full_name
            return f"Review by {patient_name} for Dr.{self.consultant.user.full_name}"
        
        def save(self, *args, **kwargs):
            """Override save to update consultant's rating and review count."""
            super().save(*args, **kwargs)
            self.consultant.update_rating(self.rating)
            
            
class ConsultantAvailability(models.Model):
    
        DAY_CHOICES = [
            ('monday', 'Monday'),
            ('tuesday', 'Tuesday'),
            ('wednesday', 'Wednesday'),
            ('thursday', 'Thursday'),
            ('friday', 'Friday'),
            ('saturday', 'Saturday'),
            ('sunday', 'Sunday'),
        ]
        
        id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
        consultant = models.ForeignKey(ConsultantProfile, on_delete=models.CASCADE, related_name='availabilities')
        day_of_week = models.CharField(max_length=10, choices=DAY_CHOICES)
        start_time = models.TimeField()
        end_time = models.TimeField()
        is_active = models.BooleanField(default=True)
        created_at = models.DateTimeField(auto_now_add=True)
        updated_at = models.DateTimeField(auto_now=True)
        
        
        class Meta:
            db_table = 'ConsultantAvailability'
            unique_together = ('consultant', 'day_of_week', 'start_time')
            ordering = ['day_of_week', 'start_time']
            
            
        def __str__(self):
            return f"Dr.{self.consultant.user.full_name} - {self.get_day_of_week_display()} {self.start_time} to {self.end_time}"
        