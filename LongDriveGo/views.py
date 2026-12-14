from django.core.mail import send_mail
from rest_framework import serializers, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


class ContactInquirySerializer(serializers.Serializer):
    """Validate public contact form inquiries."""

    name = serializers.CharField(max_length=120)
    email = serializers.EmailField()
    subject = serializers.CharField(max_length=160)
    message = serializers.CharField(min_length=10, max_length=3000)


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Return service health status for LongDriveGo API."""
    return Response(
        {
            'status': 'ok',
            'message': 'LongDriveGo API is running',
        },
        status=status.HTTP_200_OK,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def contact_inquiry(request):
    """Accept and validate public contact inquiries."""
    serializer = ContactInquirySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    send_mail(
        subject=f"[LongDriveGo Contact] {data['subject']}",
        message=f"From: {data['name']} <{data['email']}>\n\n{data['message']}",
        from_email=None,
        recipient_list=['support@longdrivego.local'],
        fail_silently=True,
    )
    return Response(
        {'message': 'Thank you for contacting LongDriveGo. Our team will respond shortly.'},
        status=status.HTTP_200_OK,
    )
