from datetime import datetime, timedelta
from django.conf import settings
from rest_framework import authentication, exceptions
from tasks.models import User

class AuthenticatedUser:
    """Wrapper to make user dict compatible with DRF permissions"""
    def __init__(self, user_obj):
        self.id = user_obj.id
        self.name = user_obj.name
        self.email = user_obj.email
        self.mobile = user_obj.mobile
        self.is_authenticated = True
        self.is_active = True
        self._obj = user_obj
    
    def __getitem__(self, key):
        return getattr(self._obj, key)

class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        
        if not auth_header:
            return None
        
        try:
            import jwt
            token = auth_header.split(' ')[1]
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            user_id = payload.get('user_id')
            
            if not user_id:
                raise exceptions.AuthenticationFailed('Invalid token')
            
            user_obj = User.get_by_id(user_id)
            if not user_obj:
                raise exceptions.AuthenticationFailed('User not found')
            
            user = AuthenticatedUser(user_obj)
            return (user, None)
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token expired')
        except (jwt.InvalidTokenError, IndexError):
            raise exceptions.AuthenticationFailed('Invalid token')

def create_jwt_token(user_id):
    import jwt
    payload = {
        'user_id': user_id,
        'exp': datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRATION_HOURS),
        'iat': datetime.utcnow()
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token
