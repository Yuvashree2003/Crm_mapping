from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('models/', views.models_view, name='models'),
    path('select-model/', views.select_model, name='select_model'),
    path('deselect-model/', views.deselect_model, name='deselect_model'),
    path('add-model-parameter/', views.add_model_parameter, name='add_model_parameter'),
    path('crm/', views.crm_view, name='crm'),
    path('crm-mapping/', views.crm_mapping_view, name='crm_mapping'),
    path('salesforce-login/', views.salesforce_login, name='salesforce_login'),
    path('logout/', views.logout_view, name='logout'),
    path('get-sf-object-fields/', views.get_sf_object_fields, name='get_sf_object_fields'),
    path('get-model-parameters/', views.get_model_parameters, name='get_model_parameters'),
    path('save-field-mapping/', views.save_field_mapping, name='save_field_mapping'),
    path('delete-field-mapping/<int:mapping_id>/', views.delete_field_mapping, name='delete_field_mapping'),
]
