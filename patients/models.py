from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid
from django.core.validators import RegexValidator

User = get_user_model()

class PatientProfile(models.Model):
    
    "patient-specific fields"

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('prefer_not_to_say', 'Prefer not to say'),
    ]
    BLOOD_TYPE_CHOICES = [
        ('A+', 'A+'),
        ('A-', 'A-'),
        ('B+', 'B+'),
        ('B-', 'B-'),
        ('AB+', 'AB+'),
        ('AB-', 'AB-'),
        ('O+', 'O+'),
        ('O-', 'O-'),
        ('unknown', 'Unknown'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='patient_profile',
    limit_choices_to={'role': 'patient'})
    
    avatar = models.ImageField(upload_to='patients/avatars/', null=True, blank=True)
    bio=models.TextField(max_length=500, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True)
    
    phone_regex = RegexValidator(regex=r'^\+?\d{8,15}$',
                                 message="Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed.")
    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=True)
    blood_type = models.CharField(max_length=3, choices=BLOOD_TYPE_CHOICES, blank=True)
    allergies = models.TextField(blank=True)
    chronic_conditions = models.TextField(blank=True)
    current_medications = models.TextField(blank=True)  
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    
    medical_record_number = models.CharField(max_length=100, unique=True, default=uuid.uuid4)
    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_phone = models.CharField(validators=[phone_regex], max_length=15, blank=True)
    address = models.TextField(max_length=500, blank=True)
    emergency_contact_relationship = models.CharField(max_length=50, blank=True)
    
    blood_type = models.CharField(max_length=3, choices=BLOOD_TYPE_CHOICES, blank=True)
    allergies = models.JSONField(default=list, blank=True, help_text="List of allergies separated by commas")
    chronic_conditions = models.JSONField(default=list, blank=True, help_text="List of chronic conditions separated by commas")
    current_medications = models.JSONField(default=list, blank=True, help_text="List of current medications separated by commas")
    medical_notes = models.TextField(blank=True ,help_text="Additional medical notes about the patient")
    share_medical_history = models.BooleanField(default=False, help_text="Consent to share medical history with consultants")
    allow_emergency_access = models.BooleanField(default=False, help_text="Consent to allow emergency access to medical records")
    preferred_language = models.CharField(max_length=50, blank=True, help_text="Preferred language for communication")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'PatientProfile'
        verbose_name = 'Patient Profile'
        verbose_name_plural = 'Patient Profiles'    
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['created_at']),
        ]
    def __str__(self):
        return f" {self.user.full_name} - Patient Profile"
    
    @property
    def avtar_url(self):
        if self.avatar and hasattr(self.avatar, 'url'):
            return self.avatar.url
        return None
    
    @property
    def age(self):
        """Calculate age based on date_of_birth."""
        if self.date_of_birth:
            today = timezone.now().date()
            age = today.year - self.date_of_birth.year - (
                (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
            )
            return age
        return None
    def clean(self):
        if self.user.role != 'patient':
            from django.core.exceptions import ValidationError
            raise ValidationError('Associated user must have the role of patient.') 
        
class PatientMedicalHistory(models.Model):
    "Model to store patient's medical history records."
    
    RECORD_TYPE_CHOICES = [
        ('diagnosis', 'Diagnosis'),
        ('consultation', 'Consultation'),
        ('test_result', 'Test Result'),
        ('hospitalization', 'Hospitalization'),
        ('treatment', 'Treatment'),
        ('surgery', 'Surgery'),
        ('immunization', 'Immunization'),
        ('allergy', 'Allergy'),
        ('medication', 'Medication'),
        ('other', 'Other'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='medical_histories')
    record_type = models.CharField(max_length=20, choices=RECORD_TYPE_CHOICES)
    title=models.CharField(max_length=200)
    condition = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_occurred = models.DateField(null=True, blank=True)
    healthcare_provider = models.CharField(max_length=200, blank=True)
    
    attachments= models.JSONField(default=list,blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'PatientMedicalHistory'
        ordering = ['-date_occurred', '-created_at']   
        
    
    def __str__(self):
        return f"{self.patient.user.first_name} - {self.title}"               
    