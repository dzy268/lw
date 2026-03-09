from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import User, Book, BorrowRecord
from django.utils import timezone
from datetime import timedelta
from functools import wraps
from django.shortcuts import redirect

def session_login_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            return redirect('/')  # 未登录跳转到登录页
        return view_func(request, *args, **kwargs)
    return wrapper

# ---------- 登录模块 ----------
def index(request):
    """首页视图，渲染登录页面"""
    return render(request, 'login.html')

@csrf_exempt
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        try:
            user = User.objects.get(username=username, password=password)
            # 设置 session
            request.session['user_id'] = user.id
            request.session['username'] = user.username
            request.session['role'] = user.role
            print(f"登录成功 - 用户名: {user.username}, 角色: {user.role}")  # 调试
            print("Session 内容:", dict(request.session))  # 调试
            return JsonResponse({'code': 200, 'msg': '登录成功', 'role': user.role})
        except User.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '用户名或密码错误'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

# ---------- 图书管理模块 ----------

@session_login_required
def book_list(request):
    print("book_list - session role:", request.session.get('role'))  # 调试
    books = Book.objects.all().order_by('name')
    role = request.session.get('role')
    return render(request, 'book_list.html', {'books': books, 'role': role})

from django.core.paginator import Paginator

def book_search(request):
    keyword = request.GET.get('kw', '')
    page = request.GET.get('page', 1)  # 获取当前页码，默认为1
    page_size = 7  # 每页显示10本

    if keyword:
        books = Book.objects.filter(name__icontains=keyword) | Book.objects.filter(author__icontains=keyword)
    else:
        books = Book.objects.all()

    books = books.order_by('name')  # 按书名排序，确保分页稳定
    paginator = Paginator(books, page_size)

    try:
        current_page = paginator.page(page)
    except:
        # 页码无效时返回第一页
        current_page = paginator.page(1)

    data = []
    for b in current_page.object_list:
        data.append({
            'id': b.id,
            'book_id': b.book_id,
            'name': b.name,
            'author': b.author,
            'category': b.category,
            'publisher': b.publisher,
            'stock': b.stock,
        })

    return JsonResponse({
        'code': 200,
        'data': data,
        'total_pages': paginator.num_pages,
        'current_page': current_page.number,
        'total_count': paginator.count
    })

def book_add(request):
    """添加图书表单页面"""
    return render(request, 'book_add.html')

@csrf_exempt
def book_add_submit(request):
    """处理添加图书请求"""
    if request.method == 'POST':
        book_id = request.POST.get('book_id')
        name = request.POST.get('name')
        author = request.POST.get('author')
        category = request.POST.get('category')
        publisher = request.POST.get('publisher')
        stock = request.POST.get('stock', 1)

        if not all([book_id, name, author, category]):
            return JsonResponse({'code': 400, 'msg': '请填写必填项（编号、书名、作者、分类）'})
        if Book.objects.filter(book_id=book_id).exists():
            return JsonResponse({'code': 400, 'msg': '图书编号已存在'})
        try:
            stock = int(stock)
        except ValueError:
            stock = 1
        Book.objects.create(
            book_id=book_id,
            name=name,
            author=author,
            category=category,
            publisher=publisher,
            stock=stock,
        )
        return JsonResponse({'code': 200, 'msg': '添加成功'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

def book_edit(request, book_id):
    """编辑图书表单页面"""
    book = get_object_or_404(Book, id=book_id)
    return render(request, 'book_edit.html', {'book': book})

@csrf_exempt
def book_edit_submit(request):
    """处理编辑图书请求"""
    if request.method == 'POST':
        book_id = request.POST.get('id')
        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '图书不存在'})

        book.book_id = request.POST.get('book_id', book.book_id)
        book.name = request.POST.get('name', book.name)
        book.author = request.POST.get('author', book.author)
        book.category = request.POST.get('category', book.category)
        book.publisher = request.POST.get('publisher', book.publisher)
        try:
            stock = int(request.POST.get('stock', book.stock))
            book.stock = stock if stock >= 0 else book.stock
        except ValueError:
            pass
        book.save()
        return JsonResponse({'code': 200, 'msg': '修改成功'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

@csrf_exempt
def book_delete(request, book_id):
    """处理删除图书请求"""
    if request.method == 'POST':
        try:
            book = Book.objects.get(id=book_id)
            book.delete()
            return JsonResponse({'code': 200, 'msg': '删除成功'})
        except Book.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '图书不存在'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

# ---------- 借书功能 ----------
@csrf_exempt
def borrow_book(request, book_id):
    """处理借书请求"""
    if request.method == 'POST':
        # 从 session 获取当前登录用户的 ID
        user_id = request.session.get('user_id')
        if not user_id:
            return JsonResponse({'code': 401, 'msg': '未登录'})

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '用户不存在'})

        try:
            book = Book.objects.get(id=book_id)
        except Book.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '图书不存在'})

        if book.stock <= 0:
            return JsonResponse({'code': 400, 'msg': '库存不足'})

        borrow_date = timezone.now()
        due_date = borrow_date + timedelta(days=30)
        record = BorrowRecord.objects.create(
            user=user,
            book=book,
            borrow_date=borrow_date,
            due_date=due_date,
            return_date=None,
            is_overdue=False
        )
        print(f"借书 - user_id: {user_id}, book_id: {book_id}")  # 调试
        print(f"借阅记录创建成功: id={record.id}")               # 调试
        book.stock -= 1
        book.save()
        print(f"库存更新后: {book.stock}")                      # 调试

        return JsonResponse({'code': 200, 'msg': '借书成功'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

@session_login_required
def borrow_records(request):
    """显示所有未归还的借阅记录（仅管理员可见）"""
    # 检查用户是否为管理员
    if request.session.get('role') != 'admin':
        return render(request, '403.html', status=403)  # 需要创建403模板，或直接返回错误信息
    records = BorrowRecord.objects.filter(return_date__isnull=True).select_related('user', 'book')
    return render(request, 'borrow_records.html', {'records': records})

@session_login_required
@csrf_exempt
def return_book(request, record_id):
    """处理还书请求（仅管理员可操作）"""
    if request.method == 'POST':
        # 检查权限
        if request.session.get('role') != 'admin':
            return JsonResponse({'code': 403, 'msg': '无权限'})
        try:
            record = BorrowRecord.objects.get(id=record_id, return_date__isnull=True)
        except BorrowRecord.DoesNotExist:
            return JsonResponse({'code': 400, 'msg': '借阅记录不存在或已归还'})

        # 更新归还日期
        record.return_date = timezone.now()
        if record.return_date > record.due_date:
            record.is_overdue = True
        else:
            record.is_overdue = False
        record.save()

        # 增加库存
        book = record.book
        book.stock += 1
        book.save()

        return Jsmy_borrowonResponse({'code': 200, 'msg': '还书成功'})
    return JsonResponse({'code': 405, 'msg': '仅支持POST请求'})

@session_login_required
def my_borrow(request):
    """读者查看自己的借阅记录"""
    user_id = request.session.get('user_id')
    records = BorrowRecord.objects.filter(user_id=user_id).select_related('book').order_by('-borrow_date')
    print(f"my_borrow - user_id: {user_id}, 记录数: {records.count()}")  # 调试输出移到 return 前
    return render(request, 'my_borrow.html', {'records': records})

#热门图书分析模块
import pandas as pd
from django.db.models import Count


@session_login_required
def hot_books_analysis(request):
    """热门图书数据接口（仅管理员可见）"""
    if request.session.get('role') != 'admin':
        return JsonResponse({'code': 403, 'msg': '无权限'}, status=403)

    from django.db.models import Count
    hot_data = BorrowRecord.objects.values('book_id').annotate(count=Count('book_id')).order_by('-count')[:10]

    book_ids = [item['book_id'] for item in hot_data]
    books = Book.objects.filter(id__in=book_ids)
    book_dict = {b.id: b for b in books}

    data = []
    for item in hot_data:
        book = book_dict.get(item['book_id'])
        if book:
            data.append({
                'name': book.name,
                'count': item['count']
            })
    return JsonResponse({'code': 200, 'data': data})
@session_login_required
def hot_books_page(request):
    """渲染热门图书排行页面（仅管理员可见）"""
    if request.session.get('role') != 'admin':
        return render(request, '403.html', status=403)
    return render(request, 'hot_books.html')

from django.db.models import Count

@session_login_required
def recommend_books(request):
    """个性化推荐接口：根据当前用户借阅历史推荐图书"""
    user_id = request.session.get('user_id')
    if not user_id:
        return JsonResponse({'code': 401, 'msg': '未登录'})

    # 获取用户最近一次借阅的图书（用于确定偏好分类）
    last_borrow = BorrowRecord.objects.filter(user_id=user_id).select_related('book').order_by('-borrow_date').first()

    if last_borrow:
        # 有借阅记录：推荐同分类下的其他热门图书
        category = last_borrow.book.category
        # 排除用户已经借阅过的图书
        borrowed_book_ids = BorrowRecord.objects.filter(user_id=user_id).values_list('book_id', flat=True)
        recommend_books = Book.objects.filter(category=category).exclude(id__in=borrowed_book_ids).annotate(
            borrow_count=Count('borrow_records')
        ).order_by('-borrow_count', 'name')[:5]
    else:
        # 新用户无借阅记录：推荐全局热门图书（按借阅次数排序）
        recommend_books = Book.objects.annotate(
            borrow_count=Count('borrow_records')
        ).order_by('-borrow_count', 'name')[:5]

    data = [{
        'id': book.id,
        'name': book.name,
        'author': book.author,
        'category': book.category,
        'stock': book.stock
    } for book in recommend_books]

    return JsonResponse({'code': 200, 'data': data})

from django.db.models import Count
from django.db.models.functions import TruncMonth

@session_login_required
def trend_analysis(request):
    """借阅趋势数据接口（仅管理员可见）"""
    if request.session.get('role') != 'admin':
        return JsonResponse({'code': 403, 'msg': '无权限'}, status=403)

    trend_data = BorrowRecord.objects.annotate(
        month=TruncMonth('borrow_date')
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')

    months = []
    counts = []
    for item in trend_data:
        if item['month']:
            months.append(item['month'].strftime('%Y-%m'))
            counts.append(item['count'])

    return JsonResponse({'code': 200, 'months': months, 'counts': counts})

@session_login_required
def trend_page(request):
    """渲染借阅趋势页面（仅管理员可见）"""
    if request.session.get('role') != 'admin':
        return render(request, '403.html', status=403)
    return render(request, 'trend.html')

@session_login_required
def borrow_records_json(request):
    if request.session.get('role') != 'admin':
        return JsonResponse({'code': 403, 'msg': '无权限'})
    records = BorrowRecord.objects.filter(return_date__isnull=True).select_related('user', 'book')
    data = [{
        'id': r.id,
        'user_name': r.user.username,
        'book_name': r.book.name,
        'borrow_date': r.borrow_date.strftime('%Y-%m-%d'),
        'due_date': r.due_date.strftime('%Y-%m-%d'),
    } for r in records]
    return JsonResponse({'code': 200, 'data': data})
