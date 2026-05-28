from django.shortcuts import render
from django.contrib.auth.hashers import check_password
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from tasks.models import User, Task
from tasks.authentication import create_jwt_token
from datetime import datetime

# Frontend views
def index(request):
    return render(request, 'index.html')

# API endpoints
@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    name = request.data.get('name')
    email = request.data.get('email')
    mobile = request.data.get('mobile')
    password = request.data.get('password')
    
    if not all([name, email, mobile, password]):
        return Response({'error': 'All fields are required'}, status=status.HTTP_400_BAD_REQUEST)
    
    if User.get_by_email(email):
        return Response({'error': 'Email already exists'}, status=status.HTTP_400_BAD_REQUEST)
    
    user = User.create(name, email, mobile, password)
    token = create_jwt_token(user.id)
    
    return Response({
        'message': 'User registered successfully',
        'token': token,
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'mobile': user.mobile
        }
    }, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    email = request.data.get('email')
    password = request.data.get('password')
    
    if not all([email, password]):
        return Response({'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)
    
    user = User.get_by_email(email)
    if not user or not check_password(password, user.password):
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    
    token = create_jwt_token(user.id)
    
    return Response({
        'message': 'Login successful',
        'token': token,
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
            'mobile': user.mobile
        }
    })

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def task_list(request):
    user = request.user
    
    if request.method == 'GET':
        tasks = Task.objects.filter(user_id=user.id)
        tasks_data = [{
            'id': task.id,
            'title': task.title,
            'description': task.description,
            'status': task.status,
            'priority': task.priority,
            'due_date': task.due_date.isoformat() if task.due_date else None,
            'created_at': task.created_at.isoformat(),
            'updated_at': task.updated_at.isoformat()
        } for task in tasks]
        return Response({'tasks': tasks_data})
    
    elif request.method == 'POST':
        title = request.data.get('title')
        description = request.data.get('description', '')
        task_status = request.data.get('status', 'pending')
        priority = request.data.get('priority', 'medium')
        due_date_str = request.data.get('due_date')
        
        if not title:
            return Response({'error': 'Title is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Parse due_date if provided
        due_date = None
        if due_date_str:
            try:
                due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
            except (ValueError, TypeError):
                due_date = None
        
        task = Task.objects.create(
            user_id=user.id,
            title=title,
            description=description,
            status=task_status,
            priority=priority,
            due_date=due_date
        )
        
        return Response({
            'message': 'Task created',
            'task': {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'status': task.status,
                'priority': task.priority,
                'due_date': task.due_date.isoformat() if task.due_date else None,
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat()
            }
        }, status=status.HTTP_201_CREATED)

@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def task_detail(request, task_id):
    user = request.user
    
    try:
        task = Task.objects.get(id=task_id, user_id=user.id)
    except Task.DoesNotExist:
        return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'GET':
        return Response({
            'task': {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'status': task.status,
                'priority': task.priority,
                'due_date': task.due_date.isoformat() if task.due_date else None,
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat()
            }
        })
    
    elif request.method == 'PUT':
        if 'title' in request.data:
            task.title = request.data['title']
        if 'description' in request.data:
            task.description = request.data['description']
        if 'status' in request.data:
            if request.data['status'] not in ['pending', 'ongoing', 'completed']:
                return Response({'error': 'Invalid status'}, status=status.HTTP_400_BAD_REQUEST)
            task.status = request.data['status']
        if 'priority' in request.data:
            if request.data['priority'] not in ['low', 'medium', 'high']:
                return Response({'error': 'Invalid priority'}, status=status.HTTP_400_BAD_REQUEST)
            task.priority = request.data['priority']
        if 'due_date' in request.data:
            due_date_str = request.data['due_date']
            if due_date_str:
                try:
                    task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    task.due_date = None
            else:
                task.due_date = None
        
        task.save()
        
        return Response({
            'message': 'Task updated',
            'task': {
                'id': task.id,
                'title': task.title,
                'description': task.description,
                'status': task.status,
                'priority': task.priority,
                'due_date': task.due_date.isoformat() if task.due_date else None,
                'created_at': task.created_at.isoformat(),
                'updated_at': task.updated_at.isoformat()
            }
        })
    
    elif request.method == 'DELETE':
        task.delete()
        return Response({'message': 'Task deleted'}, status=status.HTTP_204_NO_CONTENT)
