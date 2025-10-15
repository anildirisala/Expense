from django.urls import path
from . import views


app_name = 'tracker'


urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('expenses/', views.ExpenseListCreateView.as_view(), name='expenses'),
    path('expenses/<int:pk>/', views.ExpenseDetailView.as_view(), name='expense-detail'),
    path('categories/', views.CategoryListCreateView.as_view(), name='categories'),
    path('expenses/create/', views.ExpenseCreateView.as_view(), name='expense-create'),
    path('categories/create/', views.CategoryCreateView.as_view(), name='category-create'),
    path('data/expenses/', views.expenses_data, name='expenses-data'),
    path('export/csv/', views.export_csv, name='export-csv'),
]
