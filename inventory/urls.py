from django.urls import path
from . import views

urlpatterns = [
    path('products/', views.ProductListCreateView.as_view()),
    path('products/<int:pk>/', views.ProductDetailView.as_view()),
    path('dealers/', views.DealerListCreateView.as_view()),
    path('dealers/<int:pk>/', views.DealerDetailView.as_view()),
    path('orders/', views.OrderListCreateView.as_view()),
    path('orders/<int:pk>/', views.OrderDetailView.as_view()),
    path('orders/<int:pk>/confirm/', views.confirm_order),
    path('orders/<int:pk>/deliver/', views.deliver_order),
    path('inventory/', views.InventoryListView.as_view()),
    path('inventory/<int:product_id>/', views.InventoryUpdateView.as_view()),
]