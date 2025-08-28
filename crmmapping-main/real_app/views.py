from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Count
from django.conf import settings

from .models import (Database, Table, Column, UserProfile, Activity, Company, 
                    FieldMapping, MigratedRecord, PredefinedModel, ModelParameter, 
                    UserModelSelection)
import datetime
import json
import uuid
from django.db import transaction

# Import Salesforce libraries
from simple_salesforce import Salesforce, SalesforceError
import pandas as pd

def create_default_predefined_models():
    """Create default predefined models with their parameters"""
    
    models_data = [
        {
            'name': 'case',
            'display_name': 'Case',
            'description': 'Customer service case management',
            'parameters': [
                {'name': 'individual_category', 'display_name': 'Individual Category', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'priority', 'display_name': 'Priority', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'type', 'display_name': 'Type', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'category', 'display_name': 'Category', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'case_origin', 'display_name': 'Case Origin', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'raised_by', 'display_name': 'Raised By', 'data_type': 'VARCHAR(255)', 'is_required': True},
            ]
        },
        {
            'name': 'lead',
            'display_name': 'Lead',
            'description': 'Sales lead management',
            'parameters': [
                {'name': 'last_name', 'display_name': 'Last Name', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'company', 'display_name': 'Company', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'email', 'display_name': 'Email', 'data_type': 'EMAIL', 'is_required': True},
                {'name': 'mobile', 'display_name': 'Mobile', 'data_type': 'PHONE', 'is_required': False},
                {'name': 'organization', 'display_name': 'Organization', 'data_type': 'VARCHAR(255)', 'is_required': True},
            ]
        },
        {
            'name': 'survey',
            'display_name': 'Survey',
            'description': 'Customer survey management',
            'parameters': [
                {'name': 'subject', 'display_name': 'Subject', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'department', 'display_name': 'Department', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'subject_detail', 'display_name': 'Subject Detail', 'data_type': 'TEXT', 'is_required': False},
                {'name': 'comments', 'display_name': 'Comments', 'data_type': 'TEXT', 'is_required': False},
            ]
        },
        {
            'name': 'business_center_booking',
            'display_name': 'Business Center Booking',
            'description': 'Meeting room and facility booking',
            'parameters': [
                {'name': 'meeting_start_date', 'display_name': 'Meeting Start Date', 'data_type': 'DATETIME', 'is_required': True},
                {'name': 'meeting_end_date', 'display_name': 'Meeting End Date', 'data_type': 'DATETIME', 'is_required': True},
                {'name': 'duration', 'display_name': 'Duration', 'data_type': 'INTEGER', 'is_required': True},
                {'name': 'room_name', 'display_name': 'Room Name', 'data_type': 'VARCHAR(255)', 'is_required': True},
                {'name': 'account_name', 'display_name': 'Account Name', 'data_type': 'VARCHAR(255)', 'is_required': True},
            ]
        },
        {
            'name': 'document_upload',
            'display_name': 'Document Upload',
            'description': 'Document upload management',
            'parameters': [
                {'name': 'upload', 'display_name': 'Upload', 'data_type': 'FILE', 'is_required': True},
            ]
        },
        {
            'name': 'document_download',
            'display_name': 'Document Download',
            'description': 'Document download tracking',
            'parameters': [
                {'name': 'download', 'display_name': 'Download', 'data_type': 'FILE', 'is_required': True},
            ]
        },
        {
            'name': 'knowledge_article',
            'display_name': 'Knowledge Article',
            'description': 'FAQ and knowledge base management - stores metadata only',
            'parameters': [
                {'name': 'faq', 'display_name': 'FAQ', 'data_type': 'TEXT', 'is_required': True},
            ]
        },
    ]
    
    for model_data in models_data:
        model, created = PredefinedModel.objects.get_or_create(
            name=model_data['name'],
            defaults={
                'display_name': model_data['display_name'],
                'description': model_data['description']
            }
        )
        
        if created:
            for i, param_data in enumerate(model_data['parameters']):
                ModelParameter.objects.create(
                    model=model,
                    name=param_data['name'],
                    display_name=param_data['display_name'],
                    data_type=param_data['data_type'],
                    is_required=param_data['is_required'],
                    order=i + 1
                )

def create_default_database_structure(user, company_name):
    """
    Create default database structure with fixed tables and fields
    """
    # Create company
    company, created = Company.objects.get_or_create(
        name=company_name,
        defaults={'description': f'Default company for {user.username}'}
    )
    
    # Create default database
    database = Database.objects.create(
        name=company_name,
        description=f'Default database for {company_name}',
        user=user,
        company=company,
        is_default=True
    )
    
    # Create Appointment table
    appointment_table = Table.objects.create(
        name='Appointment',
        table_type='appointment',
        description='Appointment management table',
        database=database,
        is_system_table=True
    )
    
    # Create Appointment fields
    appointment_fields = [
        {'name': 'ID', 'data_type': 'INTEGER', 'is_primary_key': True, 'is_nullable': False},
        {'name': 'Name', 'data_type': 'VARCHAR(255)', 'is_nullable': False},
        {'name': 'Date', 'data_type': 'DATE', 'is_nullable': False},
        {'name': 'Time', 'data_type': 'TIME', 'is_nullable': False},
        {'name': 'Phone_no', 'data_type': 'PHONE', 'is_nullable': True},
    ]
    
    for field in appointment_fields:
        Column.objects.create(
            table=appointment_table,
            is_system_field=True,
            **field
        )
    
    # Create Case_Creation table
    case_table = Table.objects.create(
        name='Case_Creation',
        table_type='case_creation',
        description='Case creation and management table',
        database=database,
        is_system_table=True
    )
    
    # Create Case_Creation fields
    case_fields = [
        {'name': 'ID', 'data_type': 'INTEGER', 'is_primary_key': True, 'is_nullable': False},
        {'name': 'Type', 'data_type': 'VARCHAR(255)', 'is_nullable': False},
        {'name': 'Description', 'data_type': 'TEXT', 'is_nullable': True},
    ]
    
    for field in case_fields:
        Column.objects.create(
            table=case_table,
            is_system_field=True,
            **field
        )
    
    # Update user profile with company
    profile, created = UserProfile.objects.get_or_create(user=user)
    profile.company = company
    profile.save()
    
    return database

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Update last login and create activity
            profile, created = UserProfile.objects.get_or_create(user=user)
            profile.last_login = timezone.now()
            profile.save()

            Activity.objects.create(
                user=user,
                title="User logged in",
                description=f"Successful login from {request.META.get('REMOTE_ADDR', 'Unknown IP')}",
                activity_type='login',
                status='success'
            )

            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials')

    return render(request, 'auth/login.html')

def signup_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']
        company_name = request.POST.get('company_name', f"{username}'s Company")

        if password != confirm_password:
            messages.error(request, 'Passwords do not match')
            return render(request, 'auth/signup.html')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return render(request, 'auth/signup.html')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists')
            return render(request, 'auth/signup.html')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        # Create default database structure
        create_default_database_structure(user, company_name)
        
        # Create default predefined models
        create_default_predefined_models()

        # Create welcome activity
        Activity.objects.create(
            user=user,
            title="Account created",
            description="Welcome to CRM Platform! Default database structure and models created.",
            activity_type='login',
            status='success'
        )

        login(request, user)
        messages.success(request, 'Account created successfully with default database structure!')
        return redirect('dashboard')

    return render(request, 'auth/signup.html')

@login_required
def dashboard_view(request):
    # Get user statistics
    selected_models_count = UserModelSelection.objects.filter(user=request.user, is_active=True).count()
    total_models_count = PredefinedModel.objects.filter(is_active=True).count()
    recent_activities = Activity.objects.filter(user=request.user)[:5]

    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    context = {
        'selected_models_count': selected_models_count,
        'total_models_count': total_models_count,
        'recent_activities': recent_activities,
        'current_date': timezone.now(),
        'user_profile': profile,
    }
    return render(request, 'dashboard/dashboard.html', context)

@login_required
def models_view(request):
    """Model selection view"""
    # Get all predefined models with user selections
    all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')
    user_selections = UserModelSelection.objects.filter(user=request.user, is_active=True)
    selected_model_ids = user_selections.values_list('model_id', flat=True)
    
    # Create default models if they don't exist
    if not all_models.exists():
        create_default_predefined_models()
        all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')
    
    context = {
        'models': all_models,
        'selected_model_ids': list(selected_model_ids),
        'selected_count': len(selected_model_ids),
    }
    return render(request, 'dashboard/models.html', context)

@login_required
def select_model(request):
    """AJAX endpoint to select a model"""
    if request.method == 'POST':
        model_id = request.POST.get('model_id')
        try:
            model = get_object_or_404(PredefinedModel, id=model_id, is_active=True)
            selection, created = UserModelSelection.objects.get_or_create(
                user=request.user,
                model=model,
                defaults={'is_active': True}
            )
            
            if not created and not selection.is_active:
                selection.is_active = True
                selection.save()
            
            Activity.objects.create(
                user=request.user,
                title=f"Model '{model.display_name}' selected",
                description=f"Selected model: {model.display_name}",
                activity_type='model',
                status='success'
            )
            
            return JsonResponse({'success': True, 'message': f'Model "{model.display_name}" selected successfully!'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def deselect_model(request):
    """AJAX endpoint to deselect a model"""
    if request.method == 'POST':
        model_id = request.POST.get('model_id')
        try:
            model = get_object_or_404(PredefinedModel, id=model_id, is_active=True)
            selection = UserModelSelection.objects.filter(
                user=request.user,
                model=model
            ).first()
            
            if selection:
                selection.is_active = False
                selection.save()
                
                Activity.objects.create(
                    user=request.user,
                    title=f"Model '{model.display_name}' deselected",
                    description=f"Deselected model: {model.display_name}",
                    activity_type='model',
                    status='success'
                )
                
                return JsonResponse({'success': True, 'message': f'Model "{model.display_name}" deselected successfully!'})
            else:
                return JsonResponse({'success': False, 'error': 'Model not found in selections'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def crm_view(request):
    """CRM login view - focused only on Salesforce authentication"""
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    context = {
        'user_profile': profile,
    }
    return render(request, 'dashboard/crm.html', context)
@login_required
def crm_mapping_view(request):
    """CRM mapping view with models and Salesforce objects in one section"""
    # Get models
    all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')

    # Get selected models from DB
    user_selections = UserModelSelection.objects.filter(
        user=request.user, 
        is_active=True
    ).select_related('model').prefetch_related('model__parameters')
    
    # Get existing mappings
    existing_mappings = FieldMapping.objects.filter(
        user=request.user,
        is_active=True
    ).select_related('predefined_model', 'model_parameter')

    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    # Create defaults if no models exist
    if not all_models.exists():
        create_default_predefined_models()
        all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')

    # --- Fetch Salesforce objects if connected ---
    sf_objects_data = []
    if profile.salesforce_username and profile.salesforce_password and profile.salesforce_token:
        try:
            domain = 'test' if (profile.selected_org or '').lower() in ('sandbox', 'test') else 'login'
            sf = Salesforce(
                username=profile.salesforce_username,
                password=profile.salesforce_password,
                security_token=profile.salesforce_token,
                domain=domain
            )

            # Describe all objects
            for obj in sf.describe()['sobjects']:
                if (obj['queryable'] 
                    and not obj['name'].endswith(('Share', 'History', 'Feed'))
                    and not obj['name'].startswith('__')):
                    sf_objects_data.append({
                        'name': obj['label'],
                        'api': obj['name']
                    })
        except Exception as e:
            print(f"Error fetching Salesforce objects: {e}")

    context = {
        'all_models': all_models,
        'sf_objects_data': sf_objects_data,
        'user_selections': list(user_selections.values_list('model_id', flat=True)),  # for pre-selecting in JS
        'existing_mappings': existing_mappings,
        'user_profile': profile,
    }
    return render(request, 'dashboard/crm_mapping.html', context)

# @login_required
# def crm_mapping_view(request):
#     """CRM mapping view with 3-phase progress navigator"""
#     # Get all predefined models (for phase 1)
#     all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')
    
#     # Get user's selected models
#     user_selections = UserModelSelection.objects.filter(
#         user=request.user, 
#         is_active=True
#     ).select_related('model').prefetch_related('model__parameters')
    
#     # Get existing mappings
#     existing_mappings = FieldMapping.objects.filter(
#         user=request.user,
#         is_active=True
#     ).select_related('predefined_model', 'model_parameter')
    
#     profile, created = UserProfile.objects.get_or_create(user=request.user)
    
#     # Create default models if they don't exist
#     if not all_models.exists():
#         create_default_predefined_models()
#         all_models = PredefinedModel.objects.filter(is_active=True).prefetch_related('parameters')
    
#     context = {
#         'all_models': all_models,
#         'user_selections': user_selections,
#         'existing_mappings': existing_mappings,
#         'user_profile': profile,
#     }
#     return render(request, 'dashboard/crm_mapping.html', context)

@login_required
def add_model_parameter(request):
    """AJAX endpoint to add a new parameter to a model"""
    if request.method == 'POST':
        model_id = request.POST.get('model_id')
        parameter_name = request.POST.get('parameter_name', '').strip()
        parameter_display_name = request.POST.get('parameter_display_name', '').strip()
        data_type = request.POST.get('data_type', 'VARCHAR(255)')
        is_required = request.POST.get('is_required') == 'true'
        description = request.POST.get('description', '').strip()
        
        if not all([model_id, parameter_name, parameter_display_name]):
            return JsonResponse({'success': False, 'error': 'Missing required fields'})
        
        try:
            model = get_object_or_404(PredefinedModel, id=model_id, is_active=True)
            
            # Check if parameter name already exists for this model
            if ModelParameter.objects.filter(model=model, name=parameter_name).exists():
                return JsonResponse({'success': False, 'error': 'Parameter name already exists for this model'})
            
            # Get the next order number
            max_order = ModelParameter.objects.filter(model=model).aggregate(
                max_order=models.Max('order')
            )['max_order'] or 0
            
            # Create the parameter
            parameter = ModelParameter.objects.create(
                model=model,
                name=parameter_name,
                display_name=parameter_display_name,
                data_type=data_type,
                is_required=is_required,
                description=description,
                order=max_order + 1
            )
            
            Activity.objects.create(
                user=request.user,
                title=f"Parameter '{parameter_display_name}' added",
                description=f"Added parameter to model: {model.display_name}",
                activity_type='model',
                status='success'
            )
            
            return JsonResponse({
                'success': True, 
                'message': f'Parameter "{parameter_display_name}" added successfully!',
                'parameter': {
                    'id': parameter.id,
                    'name': parameter.name,
                    'display_name': parameter.display_name,
                    'data_type': parameter.data_type,
                    'is_required': parameter.is_required,
                    'description': parameter.description,
                }
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

@login_required
def salesforce_login(request):
    """
    Enhanced Salesforce login with proper validation and AJAX response
    """
    if request.method == 'POST':
        sf_username = request.POST.get('sf_username', '').strip()
        sf_password = request.POST.get('sf_password', '').strip()
        sf_token = request.POST.get('sf_token', '').strip()
        org_type = request.POST.get('org_type', '').strip()

        # Check if this is an AJAX request
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

        # Validate required fields
        if not all([sf_username, sf_password, sf_token, org_type]):
            error_msg = 'All fields are required (Username, Password, Security Token, Organization Type)'
            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'error': error_msg
                })
            else:
                messages.error(request, error_msg)
                return redirect('crm')

        try:
            # Determine domain based on org type
            domain = 'test' if org_type.lower() in ('sandbox', 'test', 'qa') else 'login'
            
            # Attempt Salesforce connection
            sf = Salesforce(
                username=sf_username,
                password=sf_password,
                security_token=sf_token,
                domain=domain
            )

            # Test the connection by getting user info
            user_query = f"SELECT Id, Name, Username, Email FROM User WHERE Username = '{sf_username}' LIMIT 1"
            user_info = sf.query(user_query)
            
            if not user_info.get('records'):
                error_msg = 'Unable to verify user credentials. Please check your username.'
                if is_ajax:
                    return JsonResponse({
                        'success': False,
                        'error': error_msg
                    })
                else:
                    messages.error(request, error_msg)
                    return redirect('crm')

            # Get Salesforce objects
            all_sf_objects = sf.describe()['sobjects']
            sf_objects_data = []

            # Filter and prepare objects for the frontend
            for obj in all_sf_objects:
                if (obj['queryable'] and 
                    not obj['name'].endswith('Share') and 
                    not obj['name'].endswith('History') and 
                    not obj['name'].endswith('Feed') and
                    not obj['name'].startswith('__')):
                    
                    icon_map = {
                        'Account': 'building', 'Contact': 'user', 'Opportunity': 'chart-line',
                        'Lead': 'user-plus', 'Case': 'ticket-alt', 'User': 'user-circle',
                        'Product2': 'box', 'Order': 'shopping-cart', 'Campaign': 'bullhorn',
                        'Task': 'tasks', 'Event': 'calendar', 'Note': 'sticky-note'
                    }
                    color_map = {
                        'Account': 'blue', 'Contact': 'green', 'Opportunity': 'yellow',
                        'Lead': 'purple', 'Case': 'red', 'User': 'indigo',
                        'Product2': 'orange', 'Order': 'teal', 'Campaign': 'pink',
                        'Task': 'gray', 'Event': 'cyan', 'Note': 'lime'
                    }

                    sf_objects_data.append({
                        'name': obj['label'],
                        'api': obj['name'],
                        'icon': icon_map.get(obj['name'], 'cloud'),
                        'color': color_map.get(obj['name'], 'gray')
                    })

            # Save credentials only after successful connection
            profile, created = UserProfile.objects.get_or_create(user=request.user)
            profile.salesforce_username = sf_username
            profile.salesforce_password = sf_password
            profile.salesforce_token = sf_token
            profile.selected_org = org_type
            profile.save()

            # Log successful connection
            Activity.objects.create(
                user=request.user,
                title="Salesforce connection established",
                description=f"Successfully connected to {org_type} organization with {len(sf_objects_data)} objects available",
                activity_type='crm',
                status='success'
            )

            success_msg = f'Successfully connected to Salesforce! Found {len(sf_objects_data)} available objects.'
            user_data = {
                'name': user_info['records'][0].get('Name', 'Unknown'),
                'email': user_info['records'][0].get('Email', 'Unknown'),
                'org_type': org_type
            }

            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': success_msg,
                    'user_info': user_data,
                    'sf_objects': sf_objects_data
                })
            else:
                messages.success(request, success_msg)
                return redirect('crm')

        except SalesforceError as e:
            error_message = str(e)
            if 'INVALID_LOGIN' in error_message:
                error_message = 'Invalid username, password, or security token. Please check your credentials.'
            elif 'API_DISABLED_FOR_ORG' in error_message:
                error_message = 'API access is disabled for this organization. Please contact your Salesforce administrator.'
            elif 'INVALID_GRANT' in error_message:
                error_message = 'Invalid credentials or expired session. Please verify your username, password, and security token.'
            
            Activity.objects.create(
                user=request.user,
                title="Salesforce login failed",
                description=f"Error: {error_message}",
                activity_type='crm',
                status='failure'
            )
            
            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'error': error_message
                })
            else:
                messages.error(request, error_message)
                return redirect('crm')
            
        except Exception as e:
            error_message = f'An unexpected error occurred: {str(e)}'
            
            Activity.objects.create(
                user=request.user,
                title="Salesforce login error",
                description=error_message,
                activity_type='crm',
                status='failure'
            )
            
            if is_ajax:
                return JsonResponse({
                    'success': False,
                    'error': error_message
                })
            else:
                messages.error(request, error_message)
                return redirect('crm')

    # Handle GET requests or invalid methods
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': False,
            'error': 'Invalid request method'
        })
    else:
        return redirect('crm')

@login_required 
def get_sf_object_fields(request): 
    """ 
    AJAX endpoint to fetch fields for a specific Salesforce object. 
    """ 
    object_api_name = request.GET.get('object_api_name') 
    if not object_api_name: 
        return JsonResponse({'error': 'object_api_name parameter is required'}, status=400) 

    # Get Salesforce credentials from the logged-in user's profile 
    profile = get_object_or_404(UserProfile, user=request.user) 

    if not (profile.salesforce_username and profile.salesforce_password and profile.salesforce_token): 
        return JsonResponse({'error': 'Salesforce credentials not found. Please connect first.'}, status=401) 

    try: 
        # Choose correct domain based on org type 
        domain = 'test' if getattr(profile, 'selected_org', '').lower() in ('sandbox', 'test') else 'login' 

        # Connect to Salesforce 
        sf = Salesforce( 
            username=profile.salesforce_username, 
            password=profile.salesforce_password, 
            security_token=profile.salesforce_token, 
            domain=domain 
        ) 

        # Access the object directly from the sf instance
        try: 
            sf_object = getattr(sf, object_api_name)
        except AttributeError: 
            return JsonResponse( 
                {'error': f"Object '{object_api_name}' not found or API name is incorrect."}, 
                status=400 
            ) 

        # Get object metadata 
        object_describe = sf_object.describe() 

        # Extract the fields 
        fields = [] 
        for field in object_describe['fields']: 
            fields.append({ 
                'name': field['name'], 
                'label': field['label'], 
                'type': field['type'], 
                'length': field.get('length'), 
                'nillable': field['nillable'], 
                'externalId': field['externalId'], 
            }) 

        return JsonResponse({'fields': fields}) 

    except SalesforceError as e: 
        Activity.objects.create( 
            user=request.user, 
            title=f"Failed to fetch Salesforce fields for {object_api_name}", 
            description=f"Error: {e}", 
            activity_type='crm', 
            status='failure' 
        ) 
        return JsonResponse({'error': f'Salesforce API error: {e}'}, status=500) 

    except Exception as e: 
        Activity.objects.create( 
            user=request.user, 
            title=f"Unexpected error fetching Salesforce fields for {object_api_name}", 
            description=f"Error: {e}", 
            activity_type='crm', 
            status='failure' 
        ) 
        return JsonResponse({'error': f'An unexpected error occurred: {e}'}, status=500) 

@login_required
def get_model_parameters(request):
    """
    AJAX endpoint to fetch parameters for a specific predefined model.
    """
    model_id = request.GET.get('model_id')
    if not model_id:
        return JsonResponse({'error': 'model_id parameter is required'}, status=400)

    try:
        model = get_object_or_404(PredefinedModel, id=model_id, is_active=True)
        parameters = []
        for param in model.parameters.all():
            parameters.append({
                'id': param.id,
                'name': param.name,
                'display_name': param.display_name,
                'data_type': param.data_type,
                'is_required': param.is_required,
                'is_system_field': param.is_system_field,
                'description': param.description,
            })
        return JsonResponse({'parameters': parameters})
    except Exception as e:
        return JsonResponse({'error': f'Error fetching model parameters: {e}'}, status=500)

@login_required
def save_field_mapping(request):
    """
    Save Salesforce → Predefined Model mapping with metadata storage
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)

    sf_object_api_name = request.POST.get('sf_object_api_name')
    sf_object_name = request.POST.get('sf_object_name')
    sf_field_api_name = request.POST.get('sf_field_api_name')
    sf_field_name = request.POST.get('sf_field_name')
    sf_field_type = request.POST.get('sf_field_type')
    model_id = request.POST.get('model_id')
    parameter_id = request.POST.get('parameter_id')

    if not all([sf_object_api_name, sf_field_api_name, model_id, parameter_id]):
        return JsonResponse({'success': False, 'error': 'Missing required parameters.'}, status=400)

    try:
        model = get_object_or_404(PredefinedModel, id=model_id, is_active=True)
        parameter = get_object_or_404(ModelParameter, id=parameter_id, model=model)

        # Generate a field row ID for tracking
        field_row_id = str(uuid.uuid4())[:8]

        # Create metadata JSON
        mapping_metadata = {
            'created_date': timezone.now().isoformat(),
            'sf_object_display': sf_object_name or sf_object_api_name,
            'sf_field_display': sf_field_name or sf_field_api_name,
            'sf_field_type': sf_field_type,
            'model_display': model.display_name,
            'parameter_display': parameter.display_name,
            'parameter_data_type': parameter.data_type,
            'field_row_id': field_row_id,
            'user_id': request.user.id,
            'username': request.user.username,
        }

        # Create or update mapping
        mapping, created = FieldMapping.objects.get_or_create(
            user=request.user,
            salesforce_object_api_name=sf_object_api_name,
            salesforce_field_api_name=sf_field_api_name,
            predefined_model=model,
            model_parameter=parameter,
            defaults={
                'salesforce_object_name': sf_object_name or sf_object_api_name,
                'salesforce_field_name': sf_field_name or sf_field_api_name,
                'field_row_id': field_row_id,
                'mapping_metadata': mapping_metadata,
            }
        )

        if not created:
            # Update existing mapping
            mapping.salesforce_object_name = sf_object_name or sf_object_api_name
            mapping.salesforce_field_name = sf_field_name or sf_field_api_name
            mapping.mapping_metadata = mapping_metadata
            mapping.save()

        # Save metadata to JSON file (optional - for backup/export)
        try:
            import os
            from django.conf import settings
            
            # Create mappings directory if it doesn't exist
            mappings_dir = os.path.join(settings.BASE_DIR, 'mappings_data')
            os.makedirs(mappings_dir, exist_ok=True)
            
            # Create filename based on user and timestamp
            filename = f"mapping_{request.user.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.json"
            filepath = os.path.join(mappings_dir, filename)
            
            # Save mapping data to JSON file
            with open(filepath, 'w') as f:
                json.dump(mapping_metadata, f, indent=2)
                
        except Exception as json_error:
            # Log the error but don't fail the mapping save
            print(f"Warning: Could not save JSON file: {json_error}")

        if created:
            Activity.objects.create(
                user=request.user,
                title=f"Field mapping created",
                description=f"Mapped {sf_object_name or sf_object_api_name}.{sf_field_name or sf_field_api_name} → {model.display_name}.{parameter.display_name}",
                activity_type='mapping',
                status='success'
            )

        msg = f"Mapping {'created' if created else 'updated'}: {sf_object_name or sf_object_api_name}.{sf_field_name or sf_field_api_name} → {model.display_name}.{parameter.display_name}"
        return JsonResponse({
            'success': True, 
            'message': msg, 
            'mapping_id': mapping.id,
            'field_row_id': field_row_id,
            'metadata': mapping_metadata
        })

    except Exception as e:
        return JsonResponse({'success': False, 'error': f'Error saving mapping: {e}'}, status=500)

@login_required
def delete_field_mapping(request, mapping_id):
    """
    AJAX endpoint to delete an existing field mapping.
    """
    if request.method == 'POST':
        try:
            mapping = get_object_or_404(FieldMapping, id=mapping_id, user=request.user)
            mapping_description = f"{mapping.salesforce_object_name}.{mapping.salesforce_field_name} → {mapping.predefined_model.display_name}.{mapping.model_parameter.display_name}"
            
            mapping.delete()
            
            Activity.objects.create(
                user=request.user,
                title="Field mapping deleted",
                description=f"Deleted mapping: {mapping_description}",
                activity_type='mapping',
                status='success'
            )
            
            return JsonResponse({'success': True, 'message': 'Mapping deleted successfully!'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': f'Error deleting mapping: {e}'}, status=500)
    return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)

def logout_view(request):
    if request.user.is_authenticated:
        Activity.objects.create(
            user=request.user,
            title="User logged out",
            description="User session ended",
            activity_type='login',
            status='success'
        )
    logout(request)
    return redirect('login')
