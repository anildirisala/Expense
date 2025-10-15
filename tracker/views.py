from django.views import View
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseForbidden
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from .models import Expense, Category
from django.urls import reverse_lazy
import csv
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.http import JsonResponse
from django.utils.dateparse import parse_date


class DashboardView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'tracker/dashboard.html'

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user).order_by('-date')[:20]
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # totals and counts for the dashboard
        totals = Expense.objects.filter(user=self.request.user).aggregate(total_amount=Sum('amount'))
        ctx['total_amount'] = totals.get('total_amount') or 0
        ctx['categories_count'] = Category.objects.filter(user=self.request.user).count()
        ctx['categories'] = Category.objects.filter(user=self.request.user)
        ctx['recent_expenses'] = Expense.objects.filter(user=self.request.user).order_by('-date')[:10]
        return ctx


class CategoryListCreateView(LoginRequiredMixin, ListView):
    model = Category
    template_name = 'tracker/categories.html'

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)


class ExpenseListCreateView(LoginRequiredMixin, ListView):
    model = Expense
    template_name = 'tracker/expenses.html'

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user).order_by('-date')


class ExpenseDetailView(LoginRequiredMixin, DetailView):
    model = Expense
    template_name = 'tracker/expense_detail.html'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset=queryset)
        if obj.user != self.request.user:
            raise HttpResponseForbidden()
        return obj


def export_csv(request):
    if not request.user.is_authenticated:
        return HttpResponseForbidden()

    expenses = Expense.objects.filter(user=request.user).order_by('-date')
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="expenses.csv"'

    writer = csv.writer(response)
    writer.writerow(['Date', 'Category', 'Amount', 'Currency', 'Description'])
    for e in expenses:
        writer.writerow([e.date, e.category.name if e.category else '', e.amount, e.currency, e.description])

    return response


class ExpenseCreateView(LoginRequiredMixin, CreateView):
    model = Expense
    fields = ['category', 'amount', 'currency', 'date', 'description', 'receipt']
    template_name = 'tracker/expense_form.html'

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('tracker:dashboard')


class CategoryCreateView(LoginRequiredMixin, CreateView):
    model = Category
    fields = ['name', 'description']
    template_name = 'tracker/category_form.html'

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('tracker:categories')


def expenses_data(request):
    """Return JSON with totals, monthly chart data and recent expenses for the
    logged-in user. Accepts optional GET params: start (YYYY-MM-DD), end (YYYY-MM-DD), category (id).
    """
    user = request.user
    if not user.is_authenticated:
        return JsonResponse({'error': 'unauthenticated'}, status=403)

    start = request.GET.get('start')
    end = request.GET.get('end')
    category = request.GET.get('category')

    qs = Expense.objects.filter(user=user)
    if start:
        d = parse_date(start)
        if d:
            qs = qs.filter(date__gte=d)
    if end:
        d = parse_date(end)
        if d:
            qs = qs.filter(date__lte=d)
    if category:
        try:
            cid = int(category)
            qs = qs.filter(category_id=cid)
        except ValueError:
            pass

    totals = qs.aggregate(total_amount=Sum('amount'))
    grouped = qs.annotate(month=TruncMonth('date')).values('month').annotate(total=Sum('amount')).order_by('month')

    chart = []
    for g in grouped:
        month = g['month']
        chart.append({'month': month.strftime('%Y-%m') if month else '', 'total': float(g['total'] or 0)})

    recent_qs = qs.order_by('-date')[:10]
    recent = []
    for e in recent_qs:
        recent.append({
            'id': e.id,
            'date': e.date.isoformat(),
            'amount': float(e.amount),
            'currency': e.currency,
            'description': e.description,
            'category': e.category.name if e.category else None,
        })

    return JsonResponse({
        'total_amount': float(totals.get('total_amount') or 0),
        'chart': chart,
        'recent': recent,
    })
