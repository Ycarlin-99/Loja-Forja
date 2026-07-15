from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'provider', 'status', 'amount', 'updated_at']
    list_filter = ['status', 'provider']
    readonly_fields = ['raw_response', 'created_at', 'updated_at']
    search_fields = ['order__id', 'external_payment_id', 'preference_id']
