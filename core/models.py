from django.db import models

# Create your models here.

# core/models.py
from django.db import models
from django.utils import timezone

class User(models.Model):
    ROLE_CHOICES = (
        ('admin', '管理员'),
        ('reader', '读者'),
    )
    username = models.CharField(max_length=50, unique=True, verbose_name='用户名')
    password = models.CharField(max_length=128, verbose_name='密码')  # 实际应加密，这里简化
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='reader', verbose_name='角色')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = '用户'

class Book(models.Model):
    book_id = models.CharField(max_length=20, unique=True, verbose_name='图书编号')
    name = models.CharField(max_length=200, verbose_name='书名')
    author = models.CharField(max_length=100, verbose_name='作者')
    category = models.CharField(max_length=50, verbose_name='分类')
    publisher = models.CharField(max_length=100, blank=True, null=True, verbose_name='出版社')
    publish_date = models.DateField(blank=True, null=True, verbose_name='出版日期')
    stock = models.IntegerField(default=1, verbose_name='库存数量')
    cover = models.ImageField(upload_to='covers/', blank=True, null=True, verbose_name='封面')
    description = models.TextField(blank=True, null=True, verbose_name='简介')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.book_id})"

    class Meta:
        db_table = 'book'
        verbose_name = '图书'
        verbose_name_plural = '图书'

class BorrowRecord(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrow_records', verbose_name='借阅用户')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrow_records', verbose_name='借阅图书')
    borrow_date = models.DateTimeField(default=timezone.now, verbose_name='借阅日期')
    due_date = models.DateTimeField(verbose_name='应还日期')  # 例如借期30天
    return_date = models.DateTimeField(blank=True, null=True, verbose_name='实际归还日期')
    is_overdue = models.BooleanField(default=False, verbose_name='是否逾期')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} 借阅 {self.book.name}"

    class Meta:
        db_table = 'borrow_record'
        verbose_name = '借阅记录'
        verbose_name_plural = '借阅记录'
