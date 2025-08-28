from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Company(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name_plural = "Companies"

# Predefined Models for Mock Data
class PredefinedModel(models.Model):
    """Base class for predefined data models"""
    MODEL_CHOICES = [
        ('case', 'Case'),
        ('lead', 'Lead'),
        ('survey', 'Survey'),
        ('business_center_booking', 'Business Center Booking'),
        ('document_upload', 'Document Upload'),
        ('document_download', 'Document Download'),
        ('knowledge_article', 'Knowledge Article'),
    ]
    
    name = models.CharField(max_length=50, choices=MODEL_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.display_name
    
    class Meta:
        verbose_name_plural = "Predefined Models"

class ModelParameter(models.Model):
    """Parameters for each predefined model"""
    DATA_TYPE_CHOICES = [
        ('VARCHAR(255)', 'Text (Short)'),
        ('TEXT', 'Text (Long)'),
        ('INTEGER', 'Number (Integer)'),
        ('DECIMAL', 'Number (Decimal)'),
        ('BOOLEAN', 'Yes/No (Boolean)'),
        ('DATETIME', 'Date & Time'),
        ('DATE', 'Date Only'),
        ('TIME', 'Time Only'),
        ('PHONE', 'Phone Number'),
        ('EMAIL', 'Email Address'),
        ('FILE', 'File Upload'),
    ]
    
    model = models.ForeignKey(PredefinedModel, on_delete=models.CASCADE, related_name='parameters')
    name = models.CharField(max_length=100)
    display_name = models.CharField(max_length=150)
    data_type = models.CharField(max_length=50, choices=DATA_TYPE_CHOICES)
    is_required = models.BooleanField(default=False)
    is_system_field = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.model.display_name}.{self.display_name}"
    
    class Meta:
        ordering = ['order', 'name']
        unique_together = ('model', 'name')

class UserModelSelection(models.Model):
    """Track which models a user has selected"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    model = models.ForeignKey(PredefinedModel, on_delete=models.CASCADE)
    selected_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        unique_together = ('user', 'model')

class Database(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Table(models.Model):
    TABLE_TYPES = [
        ('appointment', 'Appointment'),
        ('case_creation', 'Case Creation'),
    ]
    
    name = models.CharField(max_length=100)
    table_type = models.CharField(max_length=20, choices=TABLE_TYPES)
    description = models.TextField(blank=True, null=True)
    database = models.ForeignKey(Database, on_delete=models.CASCADE, related_name='tables')
    is_system_table = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.database.name}.{self.name}"

class Column(models.Model):
    DATA_TYPE_CHOICES = [
        ('VARCHAR(255)', 'VARCHAR(255)'),
        ('TEXT', 'TEXT'),
        ('INTEGER', 'INTEGER'),
        ('DECIMAL', 'DECIMAL'),
        ('BOOLEAN', 'BOOLEAN'),
        ('DATETIME', 'DATETIME'),
        ('DATE', 'DATE'),
        ('TIME', 'TIME'),
        ('PHONE', 'PHONE'),
    ]
    
    name = models.CharField(max_length=100)
    data_type = models.CharField(max_length=50, choices=DATA_TYPE_CHOICES)
    is_nullable = models.BooleanField(default=True)
    is_primary_key = models.BooleanField(default=False)
    is_system_field = models.BooleanField(default=False)
    description = models.TextField(blank=True, null=True)
    table = models.ForeignKey(Table, on_delete=models.CASCADE, related_name='columns')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.table.name}.{self.name}"

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True)
    salesforce_username = models.CharField(max_length=255, blank=True, null=True)
    salesforce_password = models.CharField(max_length=255, blank=True, null=True)
    salesforce_token = models.CharField(max_length=255, blank=True, null=True)
    selected_org = models.CharField(max_length=50, blank=True, null=True)
    last_login = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.user.username} Profile"

class Activity(models.Model):
    ACTIVITY_TYPES = [
        ('login', 'Login'),
        ('database', 'Database'),
        ('crm', 'CRM'),
        ('table', 'Table'),
        ('field', 'Field'),
        ('model', 'Model'),
        ('mapping', 'Mapping'),
    ]
    
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('failure', 'Failure'),
        ('pending', 'Pending'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"
    
    class Meta:
        verbose_name_plural = "Activities"
        ordering = ['-created_at']

class FieldMapping(models.Model):
    """
    Stores mapping between Salesforce objects/fields and predefined models/parameters.
    Only stores metadata, object name, and field row ID of mapped fields with field name.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    salesforce_object_name = models.CharField(max_length=255)  # SF object display name
    salesforce_object_api_name = models.CharField(max_length=255)  # SF object API name
    salesforce_field_name = models.CharField(max_length=255)  # SF field display name
    salesforce_field_api_name = models.CharField(max_length=255)  # SF field API name
    
    # Local model mapping
    predefined_model = models.ForeignKey(PredefinedModel, on_delete=models.CASCADE)
    model_parameter = models.ForeignKey(ModelParameter, on_delete=models.CASCADE)
    
    # Metadata storage
    field_row_id = models.CharField(max_length=50, blank=True, null=True)  # For tracking
    mapping_metadata = models.JSONField(default=dict)  # Store additional metadata
    
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = (
            'user', 'salesforce_object_api_name', 'salesforce_field_api_name',
            'predefined_model', 'model_parameter'
        )

    def __str__(self):
        return f"{self.salesforce_object_name}.{self.salesforce_field_name} → {self.predefined_model.display_name}.{self.model_parameter.display_name}"

class MigratedRecord(models.Model):
    """
    Generic JSON store for migrated Salesforce rows per predefined model.
    We upsert by Salesforce record Id (sf_id) and merge mapped fields.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    predefined_model = models.ForeignKey(PredefinedModel, on_delete=models.CASCADE)
    salesforce_object_api_name = models.CharField(max_length=255)
    sf_id = models.CharField(max_length=36, db_index=True)   # Salesforce record Id
    data = models.JSONField(default=dict)                    # { parameter_name: value, ... }
    metadata = models.JSONField(default=dict)                # Additional metadata
    last_synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'predefined_model', 'salesforce_object_api_name', 'sf_id')

    def __str__(self):
        return f"{self.predefined_model.display_name} <— {self.salesforce_object_api_name} [{self.sf_id}]"
