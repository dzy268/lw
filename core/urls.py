from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('login/', views.login_view, name='login'),

    path('books/', views.book_list, name='book_list'),
    path('books/search/', views.book_search, name='book_search'),
    path('books/add/', views.book_add, name='book_add'),
    path('books/add/submit/', views.book_add_submit, name='book_add_submit'),
    path('books/edit/<int:book_id>/', views.book_edit, name='book_edit'),
    path('books/edit/submit/', views.book_edit_submit, name='book_edit_submit'),
    path('books/delete/<int:book_id>/', views.book_delete, name='book_delete'),
    path('borrow/<int:book_id>/', views.borrow_book, name='borrow_book'),
    path('borrow_records/', views.borrow_records, name='borrow_records'),
    path('return/<int:record_id>/', views.return_book, name='return_book'),
    path('my_borrow/', views.my_borrow, name='my_borrow'),
    path('analysis/hot/', views.hot_books_analysis, name='hot_books'),
    path('hot_books/', views.hot_books_page, name='hot_books_page'),
    path('recommend/', views.recommend_books, name='recommend_books'),
    path('analysis/trend/', views.trend_analysis, name='trend_analysis'),
    path('trend/', views.trend_page, name='trend_page'),
    path('api/borrow_records/', views.borrow_records_json, name='borrow_records_json'),
]