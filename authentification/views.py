from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from django.contrib.auth import get_user_model
from .serializers import UserRegistrationSerializer, LoginSerializer, UserSerializer, EmailverificationSerializer, ResendemailverificationSerializer
from .services import AuthenticationService, EmailVerificationService
from rest_framework.permissions import IsAuthenticated


User = get_user_model()

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Register a new user."""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user , error = AuthenticationService.register_user(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password'],
            first_name=serializer.validated_data['first_name'],
            last_name=serializer.validated_data['last_name'],
            role=serializer.validated_data.get('role', 'patient')
        )
        if user:
            try:
                EmailVerificationService.send_verification_email(user)
                
            except Exception as e:
                pass
            
            auth_data, auth_error = AuthenticationService.authenticate_user(
                email=serializer.validated_data['email'],
                password=serializer.validated_data['password']
            )
            if auth_data:
                AuthenticationService.update_user_status(auth_data['user'],is_online=True)
                
                return Response(
                    {
                    'message': 'User registered succesful . Please check your email to verify your account ',
                    'user':UserSerializer(auth_data['user']).data,
                    'access_token':auth_data['access_token'],
                    'refresh_token':auth_data['refresh_token'],
                    },
                    status=status.HTTP_201_CREATED
               )
            else:
                return Response({
                    'error':f'Registration successful but login failed :{auth_error}'
                    
                    
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        else:           
            return Response ({
                'error': error,
                
            },status=status.HTTP_400_BAD_REQUEST)
    return Response( serializer.errors, status=status.HTTP_400_BAD_REQUEST)
@api_view(['POST'])
@permission_classes ([AllowAny])
def login (request ):
    serializer=LoginSerializer(data= request.datat)
    if serializer.is_valid():
        auth_data ,error = AuthenticationService.authenticate_user(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )
        if auth_data:
            AuthenticationService.update_user_status(auth_data['user'], is_online=True)
            return Response({
                'message':'Login successful',
                'user':UserSerializer(auth_data['user']).data,
                'access_token':auth_data['access_token'],
                'refresh_token':auth_data['refresh_token']
            },
            status=status.HTTP_200_OK
        )
        else:
            return Response ({
                'error': error,
                
            },status=status.HTTP_401_UNAUTHORIZED)
    return Response (serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view (['POST'])
@permission_classes ([IsAuthenticated])
def logout (request):
    try:
        refresh_token = request.data.get("refresh_token")
        if not refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except (TokenError, InvalidToken):
                pass
        AuthenticationService.update_user_status(request.user, is_online=False)
        return Response ({
            'message':'Logout successful'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        AuthenticationService.update_user_status(request.user, is_online=False)
        return Response ({
           'message':'Logout successful'
        }, status=status.HTTP_200_OK)

@api_view (['GET'])
@permission_classes ([IsAuthenticated])
def validated_token (request):
    try:
        user= request.user
        AuthenticationService.update_user_status(user, is_online=True)
        return Response ({
            'valid':True,
            'user':UserSerializer(user).data,
            'message':'Token is valid'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return Response ({
            'valid':False,
            'error':'Token validation failed',
            'message':str(e)    
        }, status=status.HTTP_401_UNAUTHORIZED)

@api_view (['GET'])
@permission_classes ([IsAuthenticated])
def user_profile (request):
    
    return Response ({
        'user':UserSerializer(request.user).data
    }, status=status.HTTP_200_OK)

@api_view (['GET'])
@permission_classes ([AllowAny])
def token_refresh_custom (request):
    try:
        refresh_token = request.data.get ("refresh_token")
        
        if not refresh_token:
            return Response ({
                'error':'Refresh token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        try:
            token = RefreshToken(refresh_token)
            access_token = str(token.access_token)
            
            user_id = refresh_token.payload.get('user_id')
            user = User.objects.get(id=user_id)
            AuthenticationService.update_user_status(user, is_online=True)
            return Response ({
                'access_token': access_token,
                'user':UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        except (TokenError, InvalidToken, User.DoesNotExist) as e:
            return Response ({
                'error':'Invalid refresh token',
                'message': str(e)
            }, status=status.HTTP_401_UNAUTHORIZED)
            
    except Exception as e:
        return Response ({
            'error':'Token refresh failed',
            'message': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
@api_view(['POST'])
@permission_classes([AllowAny])
def verify_email(request):
    serializer = EmailverificationSerializer(data=request.data)
    if serializer.is_valid():
        token = serializer.validated_data['token']
        user, error = EmailVerificationService.verify_email_token(token)
        if user:
            return Response ({
                'message':'Email verified successfully',
                'user':UserSerializer(user).data,
                'verified':True
            }, status=status.HTTP_200_OK)
        else:
            return Response ({
                'error': error,
                'verified':False
            }, status=status.HTTP_400_BAD_REQUEST)
    return Response (serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view (['POST'])
@permission_classes ([AllowAny])
def resend_verification_email (request):
    serializer = ResendemailverificationSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        try:
            user = User.objects.get (email=email)
            success, message    = EmailVerificationService.resend_verification_email (user)
            
            if success:
                return Response ({
                    'message':'Verification email resent successfully',
                    'email_sent':True
                }, status=status.HTTP_200_OK)
            else:
                return Response ({
                    'error': message,
                    'email_sent':False
                }, status=status.HTTP_400_BAD_REQUEST)
        except User.DoesNotExist:
            return Response ({
                'error':'User with this email does not exist',
                'email_sent':False
            }, status=status.HTTP_404_NOT_FOUND)
    return Response (serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view (['GET'])
@permission_classes ([IsAuthenticated])
def sent_verfication_email_authenticated (request):
    user = request.user
    
    if user.is_email_verified:
        return Response ({
            'message':'Email is already verified',
            'email_sent': False
        }, status=status.HTTP_400_BAD_REQUEST)
    success, message = EmailVerificationService.resend_verification_email(user)
    if success:
        return Response({
            'message': message,
            'email_sent': True
            
        },status=status.HTTP_200_OK)
        
    else:
        return Response ({
            'error':message,
            'email_sent':False
        },status=status.HTTP_400_BAD_REQUEST)
    