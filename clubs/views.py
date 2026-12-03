from django.shortcuts import render

from rest_framework.viewsets import ModelViewSet

from config.permissions import IsStaffOrReadOnly

from .models import Club
from .serializers import ClubSerializer

# Create your views here.


class ClubViewSet(ModelViewSet):
    permission_classes = [IsStaffOrReadOnly]
    queryset = Club.objects.select_related("league").all()
    serializer_class = ClubSerializer