from django.contrib.auth import authenticate
from django.core.cache import cache
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken
from .models import User, EmailVerificationToken
from consultants.models import ConsultantProfile
from django.conf import settings
from django.template.loader import render_to_string
from django.core.mail import send_mail
import uuid
import logging

logger = logging.getLogger(__name__)

class AuthenticationService:
    @staticmethod
    def register_user(email, password, first_name, last_name, role='patient'):
       try:
           if User.objects.filter(email=email).exists():
               raise ValueError("A user with this email already exists.")
           user = User.objects.create_user(
               email=email,
               password=password,
               first_name=first_name,
               last_name=last_name,
               role=role
           )
           if role == 'consultant':
               ConsultantProfile.objects.create(user=user)
           
           logger.error(f"Registered new user: {email} with role {role}")
           return user
       except Exception as e:
              logger.error(f"Error registering user {email}: {str(e)}")
              return None, str(e)
    @staticmethod
    def authenticate_user(email, password):
        try:
            user = authenticate(email=email, password=password)
            if user:
                if not user.is_active:
                    return None, "User account is disabled." 
                refresh = RefreshToken.for_user(user)  
                user.last_seen = timezone.now()
                user.save(update_fields=['last_seen'])
                
                logger.info(f"User {email} authenticated successfully.")
                return {
                       'user': user,
                       'access_token': str(refresh.access_token),
                       'refresh_token': str(refresh)
                }, None 
            else:
                logger.warning(f"Authentication failed for user {email}.")
                return None, "Invalid email or password."
        except Exception as e:
            logger.warning(f"Error authenticating user {email}: {str(e)}")
            return None, f"An error occurred during authentication: {str(e)}"
        
    @staticmethod
    def update_user_status(user, is_online=True):
        try:
            user.is_online = is_online
            user.last_seen = timezone.now()
            user.save(update_fields=['is_online', 'last_seen'])
            
            
            cache_key =f"user_status_{user.id}"
            cache.set(cache_key,{
                'is_online':is_online,
                'last_seen':user.last_seen.isoformat()
            }, timeout=3600) 
            logger.debug(f"Updated user status for{user.email}:online ={is_online}")
        except Exception as e:
            logger.error (f"Failed to update user status for {user.email}: {str(e)} ")
            
        
            
        
        
class EmailVerificationService:
    @staticmethod
    def create_email_verification_token(user):
        try:
            EmailVerificationToken.objects.filter(user=user, is_used=False).update(is_used=True)
            verification_token = EmailVerificationToken.objects.create(user=user)
            subject = f'Verify your email address - {getattr(settings, "APP_NAME", "Laafi plus")}'
            verification_url = f"{getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')}/verify-email/?token={verification_token.token}"
            
            html_message = render_to_string('emails/verify_email.html', {
                'user': user,
                'verification_url': verification_url,
                'app_name': getattr(settings, 'APP_NAME', 'Laafi plus')
            })
            plain_message = f"Hi {user.full_name},Thank you for signing up for {getattr(settings, 'APP_NAME', 'Laafi plus')}. Please verify your email address by clicking the link below:\n\n{verification_url} This link will expire in 24 hours.\n\nIf you did not sign up for this account, please ignore this email.\n\nBest regards,\nThe {getattr(settings, 'APP_NAME', 'Laafi plus')} Team"
            
            send_mail(
                subject=subject,
                message=plain_message,      
                html_message=html_message,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@laafiplus.com'),   
                recipient_list=[user.email],
                fail_silently=False,
            )
            logger.info(f"Sent verification email to {user.email}")
            return verification_token
        except Exception as e:
            logger.error(f"Error creating email verification token for {user.email}: {str(e)}")
            return False
        
    @staticmethod
    def verify_email_token(token):
        try:
            verification_token = EmailVerificationToken.objects.get(token=token, is_used=False)
            if not verification_token.is_valid():
               if verification_token.is_expired():
                   return None, "Verification token has expired."
               else:
                   return None, "verification link has already been used."
            verification_token.is_used = True
            verification_token.save()
            
            user = verification_token.user
            user.mark_email_verified()
            logger.info(f"Email verified for user {user.email}")
            return user, None
        except EmailVerificationToken.DoesNotExist:
            logger.warning(f"Invalid email verification token: {token}")
            return None, "Invalid verification token."
        except Exception as e:
            logger.error(f"Error verifying email token {token}: {str(e)}")
            return None, f"An error occurred during email verification: {str(e)}"


        @staticmethod
        def resend_verification_email(user):
            if user.is_email_verified:
                return False, "Email is already verified."
            
            recent_token = EmailVerificationToken.objects.filter(user=user, is_used=False).order_by('-created_at').first()
            if recent_token and (timezone.now() - recent_token.created_at).total_seconds() < 300:
                return False, "A verification email was recently sent. Please check your inbox."
            
            success = EmailVerificationService.send_verification_email(user)
            if success:
                return True, "Verification email resent successfully."
            
            else:
                return False, "Failed to resend verification email."
            