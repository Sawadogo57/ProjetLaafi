from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import User


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    class Meta:
        model = User
        fields = ('email', 'password_confirm', 'first_name', 'last_name', 'role')

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = get_user_model().objects.create_user(**validated_data)
        return user
    
class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()
    has_verified_email = serializers.SerializerMethodField()
    class Meta:
        model = User
        fields = ('id', 'email', 'first_name', 'last_name', 'role', 'is_active',  'full_name', 'has_verified_email',
                 'is_online','last_seen', 'email_verified_at','created_at', 'updated_at')
        
    def get_has_verified_email(self, obj):
        return obj.is_verified_email
    
class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    
class EmailverificationSerializer(serializers.Serializer):
   token = serializers.UUIDField()
   
class ResendemailverificationSerializer(serializers.Serializer):
    email =serializers.EmailField()